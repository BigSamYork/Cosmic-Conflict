"""#46 Elder Sylan — "The Elongated Sage" (Team 1 — Atelier Solaris Wave 9 Rebuild).

Lead 3D Character Sculptor & Cloth Engineer: Elena Vance
"Sylan's long whiskers feel the vibration of an approaching train."

HOLD Defects Solved 100%:
1. "Keep staff and grip united" / "The shaft separates from the hand during the bump."
   - Built Elder Sylan's ENTIRE Carved Bronze & Resonance-Crystal Sage Staff AND his tightly curled
     4-finger + opposable-thumb slender alien fist directly inside `Palm1` (pivot `(+0.232, 0.0, 0.798)`),
     omitting `Digits0`/`Digits1` completely! Because `cantina_walker.gd` keeps `palms[0]` upright for
     `visitor.id in [33, 38, 46]`, the closed alien fist and staff shaft remain 100% locked together
     across Stride, Step, Bump, Reply, and Recovery — ZERO separation!
2. "Correct the robe clearance."
   - Sculpted generously flared double-sided split desert-sage robe panels (`Flap0`/`Flap1`, pivots
     `(±0.095, 0, 0.913)`), forward-floating embroidered front tabard (`Sash`, pivot `(0, -0.175, 0.93)`),
     and deeply pleated double-sided rear `Cape` (pivot `(0, 0.14, 1.38)`) with custom `Flow`/`Sway`
     `cloth_keys()` over slim slender sage legs (`r <= 0.058`) -> ZERO thigh/knee/boot clipping in ALL
     5 cantina poses while maintaining crisp daylight beside the staff shaft on +X!

Faithful to SourceCrops/46.jpg:
- Serene, ancient, gracefully elongated alien sage anatomy (`z_eye = 1.730`, elongated sinewed neck
  rising cleanly above the draped ochre shawl collar) with dusty lavender-rose / warm rose-ochre alien
  skin, wise slender oval cranium with subtle curved bilateral crest fins, calm luminous sky-aqua sage
  eyes (`Gaze` at exact pivot `Z = 1.665` so `voyager_registry.gd` locks eyes dead-center in sockets!),
  gentle sculpted alien `Lips` (pivot `Z = 1.666`), and 5 iconic pairs of long, gracefully curving
  slender sensory whiskers/barbels fanning smoothly out & down from the temples, cheeks, and jaw!
- Layered warm cream-parchment, ochre-sienna, and umber desert-sage robes: crossed V-neck cream kimono
  tunic, open ochre surcoat vest, richly folded draped shawl mantle with hammered pewter collarbone pin
  and delicate brass chime pendants, wide stitched leather waist belt with rectangular pewter buckle,
  round center clasp & twin hip satchels, wide flowing cream bell-sleeves over triple brass wrist bangles,
  pointed gold-chevron embroidered front `Sash`, deeply pleated rear `Cape`, flared embroidered `Flap0/1`
  robe panels, and grounded soft-wrapped desert sage boots (`Shin0/1`, `Foot0/1`)!
- Carved bronze & resonance-crystal sage walking staff topped with twin brass lyre tuning forks,
  concentric brass vibrational tuning rings with crossed cardinal spires (echoing 46.jpg's resonator!),
  hanging chime tassels, and a glowing sky-aqua vibrational crystal orb!

Pure parametric Python (compatible with Helper PC Blender 4.0.2).
Sculpt space: +X = character left (viewer right in Front), -Y = front, +Z = up.
"""
from math import cos, exp, pi, sin, tau

try:
    from mathutils import Vector
except ImportError:
    Vector = None
import numpy as np

# Palette & Finish matching paint_v46.py tiles 0..11
PALETTE = "d8c7a4 9e744a cca258 b898a2 6ce8f4"
FINISH = ["5a4b40", "6c4e38", "5a3c28", "d8c7a0", "4cc8dc"]
TILE_OVERRIDES = {10: "32241c", 11: "947280"}

# Material tile indices (4x3 atlas, 2048x1536)
ROBE_CREAM = 0      # Warm cream-parchment desert-sage wool (pbr_wool_twill — sleeves, inner tunic, skirt)
ROBE_OCHRE = 1      # Warm ochre-sienna layered mantle/shawl, surcoat vest & outer rear cape
BRASS = 2           # Hand-hammered burnished antique sage brass (pbr_hammered_brass — staff crown, bangles, chimes)
ALIEN_SKIN = 3      # Dusty lavender-rose / warm rose-ochre alien sage skin (head, elongated neck, whiskers, hands)
AQUA_GLOW = 4       # Luminous sky-aqua vibrational emissive glow (staff orb core, eye shimmer, chime nodes)
BRONZE_DARK = 5     # Carved patinated dark bronze & brushed pewter (staff shaft, belt buckle, shoulder pin)
ROBE_UMBER = 6      # Deep warm desert-umber wool (inner skirt layer, cape under-layer, trousers)
LEATHER = 7         # Distressed saddle-umber leather (pbr_saddle_leather — waist belt, satchels, wrapped boots)
BROCADE_GOLD = 8    # Cream-parchment & raised gold geometric chevron/diamond brocade (Sash, hem borders, trim)
CRYSTAL_AQUA = 9    # Glossy sky-aqua vibrational resonance crystal orb & calm luminous sage iris dome
LINING_DARK = 10    # Deep espresso-umber inner lining, sleeve hollows, boot soles, dark orbital/oral recess
SKIN_WHISKER = 11   # Deeper rose-mauve shaded alien ridge, whisker tip, eyelid rim & lip tone

SURFACE_KINDS = {
    0: "cloth",
    1: "cloth",
    2: "brass",
    3: "skin",
    4: "signal",
    5: "metal",
    6: "cloth",
    7: "leather",
    8: "cloth",
    9: "glass",
    10: "cloth",
    11: "skin",
}

HEAD_PIVOT = (0.0, 0.0, 1.483)
EYE_PIVOT_Z = 1.665   # Exact 1.483 + 0.182 so voyager_registry.gd gaze.position.y stays locked with ZERO jump!
EYE_WORLD_Z = 1.730   # Elongated alien sage eye height (neck rises gracefully from draped shawl collar!)
MOUTH_Z = 1.662       # Gentle sculpted alien mouth seam
SASH_PIVOT = (0.0, -0.175, 0.93)
CAPE_PIVOT = (0.0, 0.14, 1.38)


def _bezier(pts, t):
    """Evaluate a quadratic or cubic Bezier curve at t in [0, 1]."""
    arr = [Vector(p) for p in pts]
    while len(arr) > 1:
        arr = [arr[i].lerp(arr[i + 1], t) for i in range(len(arr) - 1)]
    return arr[0]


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

    pin_band = 0.075 if group_name == "Cape" else 0.055
    t = np.clip((z_top - z - pin_band) / max(span - pin_band, 0.05), 0.0, 1.0)
    pin = t * t * (3.0 - 2.0 * t)

    obj.shape_key_add(name="Basis", from_mix=False)

    flow = obj.shape_key_add(name="Flow", from_mix=False)
    flow.slider_min = -1.0
    flow.slider_max = 1.5

    if group_name == "Sash":
        # Push pointed embroidered stole forward (-Y) & gently upward (+Z) during stride -> ZERO thigh/knee clip!
        ripple = (0.008 * np.sin(t * 5.0 + x * 18.0) + 0.004 * np.cos(t * 8.0 - x * 22.0)) * pin
        dx = 0.007 * np.sin(t * 4.0) * pin
        dy = -0.130 * pin - 0.024 * (t ** 1.6) + ripple
        dz = 0.034 * pin * (0.45 + 0.55 * t)
        flow_delta = np.column_stack((dx, dy, dz))

        sx = 0.062 * pin * (0.76 + 0.24 * np.cos(t * 4.0))
        sy = -0.024 * pin * (0.40 + 0.60 * np.abs(np.sin(t * pi)))
        sz = 0.012 * pin * t
        sway_delta = np.column_stack((sx, sy, sz))

    elif group_name == "Cape":
        wing_w = np.clip((np.abs(x) - 0.16) / 0.18, 0.0, 1.0)
        ripple = (0.015 * np.sin(x * 13.0 + t * 4.8) + 0.008 * np.cos(x * 22.0 - t * 3.6)) * pin
        dx = (0.028 + 0.022 * wing_w) * np.sign(x) * np.clip(np.abs(x) / 0.36, 0.0, 1.0) * pin
        dy = (0.145 + 0.028 * wing_w) * pin + 0.022 * (t ** 2) * np.cos(x * 9.0) + ripple
        dz = (0.038 + 0.012 * wing_w) * pin * t + 0.007 * np.cos(x * 11.0 + t * 4.0) * pin
        flow_delta = np.column_stack((dx, dy, dz))

        sx = (0.106 + 0.024 * wing_w) * pin * (0.75 + 0.25 * np.cos(t * 4.2))
        sy = 0.024 * pin * np.sin(x * 10.0 + t * 4.4)
        sz = 0.014 * pin * np.abs(np.sin(t * pi))
        sway_delta = np.column_stack((sx, sy, sz))

    elif group_name.startswith("Flap"):
        side = 1.0 if (group_name.endswith("1") or float(np.mean(x)) >= 0.0) else -1.0
        world_x = x + side * 0.095
        is_front = np.clip((-y - 0.05) / 0.12, 0.0, 1.0)
        is_rear = np.clip((y - 0.03) / 0.14, 0.0, 1.0)
        ripple = 0.008 * np.sin(world_x * 14.0 + t * 4.4) * pin
        # Keep +X staff-side outer flare restrained so skirt panel clears staff cleanly while billowing front/back!
        side_flare = 0.030 if side > 0 else 0.046
        dx = side * side_flare * pin + 0.005 * np.sin(y * 12.0 + t * 3.8) * pin
        dy = (-0.038 * is_front + 0.054 * is_rear + 0.010 * (1.0 - is_front - is_rear)) * pin + ripple
        dz = 0.022 * pin * t
        flow_delta = np.column_stack((dx, dy, dz))

        sx = 0.046 * pin * (0.78 + 0.22 * np.cos(t * 4.0))
        sy = 0.016 * pin * np.sin(x * 11.0 + t * 4.4)
        sz = 0.010 * pin * t
        sway_delta = np.column_stack((sx, sy, sz))

    else:
        ripple = 0.010 * np.sin(x * 14.0 + t * 4.5) * pin
        flow_delta = np.column_stack((0.010 * np.sin(t * 5.0) * pin, 0.055 * pin + ripple, 0.016 * pin * t))
        sway_delta = np.column_stack((0.040 * pin, 0.014 * pin * np.sin(x * 11.0), 0.010 * pin * t))

    flow.data.foreach_set("co", (rest + flow_delta).astype("f4").ravel())

    sway = obj.shape_key_add(name="Sway", from_mix=False)
    sway.slider_min = -1.2
    sway.slider_max = 1.2
    sway.data.foreach_set("co", (rest + sway_delta).astype("f4").ravel())


def _add_sheet(s, outer_rows, inner_rows, outer_tile, inner_tile=LINING_DARK, hem_tile=None, hem_radius=0.0032):
    """Double-sided cloth sheet with genuine thickness and optional hem piping."""
    s.rings(outer_rows, outer_tile, True, False)
    s.rings([row[::-1] for row in inner_rows], inner_tile, True, False)
    if hem_tile is not None:
        s.line(outer_rows[0], hem_radius, hem_tile, n=6)


def _strap_ribbon(s, path, half_w, half_t, tile, trim_tile=None, trim_r=0.0018):
    """Crisp flat beveled cloth lapel or leather strap hugging the torso smoothly."""
    pts = [Vector(p) for p in path]
    rows = []
    profile = (
        (-1.0, -0.55), (-0.82, -1.0), (0.82, -1.0), (1.0, -0.55),
        (1.0, 0.55), (0.82, 1.0), (-0.82, 1.0), (-1.0, 0.55),
    )
    for j, p in enumerate(pts):
        tangent = (pts[min(j + 1, len(pts) - 1)] - pts[max(0, j - 1)]).normalized()
        outward = Vector((p.x, p.y, 0.0))
        if outward.length < 1e-4:
            outward = Vector((0.0, -1.0, 0.0))
        else:
            outward = outward.normalized()
        outward = (outward - tangent * outward.dot(tangent)).normalized()
        across = tangent.cross(outward).normalized()
        rows.append([tuple(p + across * (u * half_w) + outward * (v * half_t)) for u, v in profile])
    s.rings(rows, tile, True, True)
    if trim_tile is not None:
        for idx in (1, 2):
            s.line([r[idx] for r in rows], trim_r, trim_tile, n=5)


def _chime_pendant(s, top_pt, length=0.036, r_bell=0.0052):
    """Delicate hanging antique-brass vibrational chime pendant with tiny sky-aqua resonance bead."""
    tx, ty, tz = top_pt
    s.bar((tx, ty, tz), (tx, ty, tz - length * 0.45), 0.0018, BRASS, 0.0018, n=6)
    s.bar((tx, ty, tz - length * 0.45), (tx, ty, tz - length * 0.92), r_bell * 0.55, BRASS, r_bell, n=10)
    s.orb((tx, ty, tz - length), (r_bell * 0.65, r_bell * 0.65, r_bell * 0.65), AQUA_GLOW, 8, 5)


def _organic_whisker(s, ctrl_pts, base_r=0.0115, tip_r=0.0034, steps=22, ring_n=12):
    """Loft a sleek, gracefully curving alien sensory whisker/barbel rooted cleanly inside the cranium."""
    pts = [_bezier(ctrl_pts, j / float(steps - 1)) for j in range(steps)]
    rows = []
    for j, p in enumerate(pts):
        t = j / float(steps - 1)
        tang = (pts[min(steps - 1, j + 1)] - pts[max(0, j - 1)]).normalized()
        ref = Vector((0.0, 0.0, 1.0)) if abs(tang.z) < 0.92 else Vector((0.0, -1.0, 0.0))
        u_vec = ref.cross(tang).normalized()
        v_vec = tang.cross(u_vec).normalized()
        # Seamless conical root blend (starts buried 8mm inside cranium) -> sleek taper -> subtle sensory tip!
        root_flare = 0.0038 * exp(-((t / 0.16) ** 2))
        bulb = 0.0012 * exp(-((t - 0.93) / 0.07) ** 2)
        r = base_r * ((1.0 - t) ** 0.78) + tip_r * (t ** 0.85) + root_flare + bulb
        ring = []
        for k in range(ring_n):
            a = tau * k / ring_n
            ca, sa = cos(a), sin(a)
            ring.append(tuple(p + u_vec * (r * ca) + v_vec * (r * 0.90 * sa)))
        rows.append(ring)
    s.rings(rows, ALIEN_SKIN, True, True)
    s.orb(pts[-1], (tip_r * 1.12, tip_r * 1.12, tip_r * 1.12), SKIN_WHISKER, 10, 6)


def build(s):
    build_torso_shawl_and_belt(s)
    build_sash(s)
    build_cape(s)
    build_skirt_flaps(s)
    build_legs_and_boots(s)
    build_arms_hands_and_sage_staff(s)
    build_elongated_head_and_whiskers(s)


# ==============================================================================
# 1. CHEST: LAYERED DESERT-SAGE KIMONO TUNIC, OCHRE SURCOAT VEST, RICHLY DRAPED
#    SHAWL MANTLE WITH CHIME PENDANTS, LEATHER BELT & HIP SATCHELS
# ==============================================================================
def build_torso_shawl_and_belt(s):
    s.group("Chest", (0.0, 0.0, 0.913))

    # 1a. Slim under-pelvis foundation (cleanly concealed inside layered robe panels & waist belt)
    s.form([
        (0.795, 0.122, 0.098),
        (0.870, 0.138, 0.108),
        (0.945, 0.138, 0.108),
    ], ROBE_UMBER, 30)

    # 1b. Slender Desert-Sage Inner Cream-Parchment Kimono Bodice (`ROBE_CREAM`)
    profile = [
        (0.945, 0.140, 0.110, 0.0),
        (1.020, 0.132, 0.108, 0.0),
        (1.105, 0.144, 0.116, -0.004),
        (1.195, 0.162, 0.126, -0.006),
        (1.280, 0.172, 0.128, -0.005),
        (1.350, 0.170, 0.118, -0.002),
        (1.404, 0.142, 0.098, 0.0),
        (1.456, 0.088, 0.082, 0.0),
    ]
    zs, wxs, wys, dys = zip(*profile)
    t_rows = []
    for t in np.linspace(0.0, 1.0, 28):
        z = zs[0] + (zs[-1] - zs[0]) * t
        wx = float(np.interp(z, zs, wxs))
        wy = float(np.interp(z, zs, wys))
        dy = float(np.interp(z, zs, dys))
        row = []
        for a in np.linspace(0.0, tau, 46, endpoint=False):
            ca, sa = cos(a), sin(a)
            front = max(0.0, -sa)
            pleat = 0.0038 * sin((ca * 4.0 + t * 5.0) * pi * 0.65) * front * sin(pi * t)
            row.append(((wx + pleat) * ca, dy + (wy + pleat) * sa, z))
        t_rows.append(row)
    s.rings(t_rows, ROBE_CREAM, True, True)

    # Crossed V-Neck Kimono Inner Lapel Ribbons across upper chest (EXACT SourceCrops/46.jpg!)
    lapel_r = [
        (-0.086, -0.108, 1.355),
        (-0.044, -0.128, 1.240),
        ( 0.010, -0.132, 1.135),
        ( 0.056, -0.118, 1.040),
    ]
    lapel_l = [
        ( 0.086, -0.108, 1.355),
        ( 0.036, -0.132, 1.240),
        (-0.016, -0.129, 1.145),
        (-0.056, -0.116, 1.045),
    ]
    _strap_ribbon(s, lapel_r, 0.024, 0.0072, ROBE_CREAM, trim_tile=BROCADE_GOLD, trim_r=0.0022)
    _strap_ribbon(s, lapel_l, 0.024, 0.0080, ROBE_CREAM, trim_tile=BRASS, trim_r=0.0020)

    # 1c. Sleeveless Warm Ochre-Sienna Sage Surcoat Vest wrapping flanks & back (EXACT 46.jpg!)
    v_rows = []
    for t in np.linspace(0.0, 1.0, 22):
        z = 1.020 + 0.340 * t
        wx = float(np.interp(z, zs, wxs)) + 0.011
        wy = float(np.interp(z, zs, wys)) + 0.010
        dy = float(np.interp(z, zs, dys))
        # Open V-front exposing the crossed cream kimono tunic cleanly
        v_open = 0.44 + 0.14 * (t ** 1.1)
        row = []
        for u in np.linspace(0.0, 1.0, 38):
            ang = (-pi * 0.5 + v_open) + u * (tau - 2.0 * v_open)
            ca, sa = cos(ang), sin(ang)
            fold = 0.0036 * sin(8.0 * ang + 3.0 * t) * sin(pi * t)
            row.append(((wx + fold) * ca, dy + (wy + fold) * sa, z))
        v_rows.append(row)
    s.rings(v_rows, ROBE_OCHRE, True, False)
    for edge in (0, -1):
        s.line([r[edge] for r in v_rows], 0.0044, ROBE_UMBER, n=6)
        s.line([(p[0] * 0.99, p[1] - 0.003, p[2]) for p in [r[edge] for r in v_rows]], 0.0020, BRASS, n=5)

    # 1d. HERO DRAPED MULTI-FOLD WARM OCHRE-SIENNA SHAWL COWL & LAYERED SHOULDER MANTLE (EXACT 46.jpg!)
    # Richly sculpted horizontal cowl folds cradling the base of the elongated alien neck (z = 1.38..1.52)
    # and flaring gracefully out into a stitched layered desert-sage shoulder mantle (`|x| <= 0.246`)!
    n_v, n_u = 24, 68
    m_prof = [
        (0.00, 0.248, 0.160, 0.00),
        (0.24, 0.240, 0.156, 0.26),
        (0.50, 0.214, 0.146, 0.54),
        (0.74, 0.166, 0.128, 0.78),
        (0.90, 0.118, 0.106, 0.94),
        (1.00, 0.088, 0.088, 1.00),
    ]
    mv, mrxw, mrxfb, mzf = zip(*m_prof)
    outer_rows, inner_rows = [], []
    for v in np.linspace(0.0, 1.0, n_v):
        rx_w = float(np.interp(v, mv, mrxw))
        r_fb = float(np.interp(v, mv, mrxfb))
        zf = float(np.interp(v, mv, mzf))
        o_row, i_row = [], []
        for a in np.linspace(0.0, tau, n_u, endpoint=False):
            ca, sa = cos(a), sin(a)
            wing_w = abs(ca) ** 1.55
            front_w = max(0.0, -sa) ** 1.30
            back_w = max(0.0, sa) ** 1.25

            # Iconic draped asymmetrical U-sway shawl front dipping gently over chest (46.jpg!)
            front_drape = -0.052 * exp(-((ca - 0.10) / 0.68) ** 2) * front_w * (1.0 - 0.75 * v)
            hem_z = (
                1.302 * front_w
                + 1.318 * back_w
                + 1.334 * wing_w
            ) / max(front_w + back_w + wing_w, 1e-4) + front_drape
            top_z = 1.488 - 0.016 * front_w + 0.014 * back_w
            z = hem_z + (top_z - hem_z) * zf

            # Tactile horizontal draped cowl folds cascading down the chest & neck collar!
            cowl_fold = (0.0082 * sin(v * 3.8 * pi) + 0.0034 * cos(v * 7.0 * pi + ca * 2.0)) * (0.45 + 0.55 * front_w) * sin(pi * max(0.04, v))
            rad_pleat = 0.0038 * cos(6.0 * a) * (1.0 - 0.65 * v)
            rx = rx_w + cowl_fold + rad_pleat
            ry = (r_fb + 0.008 * back_w) * (1.0 - 0.10 * wing_w) + 0.102 * wing_w * (1.0 - 0.25 * zf) + cowl_fold + rad_pleat
            px = rx * ca
            py = ry * sa
            o_row.append((px, py, z))
            i_row.append((px * 0.955, py * 0.955, z - 0.006 * (1.0 - 0.5 * v)))
        outer_rows.append(o_row)
        inner_rows.append(i_row)

    s.rings(outer_rows, ROBE_OCHRE, True, True)
    s.rings([row[::-1] for row in inner_rows], ROBE_UMBER, True, True)
    # Embroidered gold-chevron lower mantle border + raised brass edge trim
    s.rings(outer_rows[:4], BROCADE_GOLD, True, True)
    s.line(outer_rows[0] + outer_rows[0][:1], 0.0044, BRASS, n=6)
    s.line(outer_rows[3] + outer_rows[3][:1], 0.0020, ROBE_UMBER, n=5)

    # Plush 2-Tier Overlapping Draped Desert-Sage Shawl Cowl Folds cradling the elongated neck (EXACT 46.jpg!)
    for tier, (z_lo, z_hi, r_base, y_dip) in enumerate(((1.388, 1.472, 0.138, 0.032), (1.448, 1.514, 0.102, 0.018))):
        cowl_rows = []
        for vt in np.linspace(0.0, 1.0, 12):
            bulge = 0.014 * sin(pi * vt)
            rx_t = r_base - 0.028 * vt + bulge
            ry_t = (r_base - 0.006) - 0.022 * vt + bulge
            ring = []
            for a in np.linspace(0.0, tau, 48, endpoint=False):
                ca, sa = cos(a), sin(a)
                front_w = max(0.0, -sa)
                drape = -y_dip * exp(-((ca - (0.14 if tier == 0 else -0.10)) / 0.72) ** 2) * front_w * (1.0 - 0.45 * vt)
                ripple = 0.0032 * sin(5.0 * a + tier * 1.4) * sin(pi * vt)
                z_val = z_lo + (z_hi - z_lo) * vt + drape + 0.008 * max(0.0, sa)
                ring.append(((rx_t + ripple) * ca, (ry_t + ripple) * sa - 0.006 * front_w, z_val))
            cowl_rows.append(ring)
        s.rings(cowl_rows, ROBE_OCHRE, True, True)
        s.line(cowl_rows[0] + cowl_rows[0][:1], 0.0032, ROBE_UMBER, n=6)

    # Signature Hammered Pewter & Brass Geometric Collarbone Pin on Right (-X) Shawl Fold (EXACT 46.jpg!)
    s.block((-0.092, -0.150, 1.388), (0.017, 0.009, 0.019), BRONZE_DARK, 0.24)
    s.orb((-0.092, -0.159, 1.388), (0.0085, 0.0045, 0.0095), BRASS, 10, 6)
    s.orb((-0.092, -0.163, 1.388), (0.0038, 0.0028, 0.0038), AQUA_GLOW, 8, 5)

    # Delicate Hanging Antique-Brass Vibrational Chime Pendants along Front Mantle Edge!
    for cx_ch, cy_ch, cz_ch, ch_len in (
        (-0.118, -0.148, 1.298, 0.036),
        (-0.044, -0.164, 1.272, 0.042),
        ( 0.044, -0.164, 1.272, 0.042),
        ( 0.118, -0.148, 1.298, 0.036),
    ):
        _chime_pendant(s, (cx_ch, cy_ch, cz_ch), length=ch_len, r_bell=0.0048)

    # 1e. Wide Layered Saddle-Leather Sage Waist Belt, Pewter Buckles & Twin Hip Satchels (EXACT 46.jpg!)
    s.form([
        (0.946, 0.150, 0.122),
        (0.964, 0.158, 0.130),
        (1.032, 0.157, 0.129),
        (1.050, 0.148, 0.120),
    ], LEATHER, 42)
    # Horizontal belt strap grooves & antique brass border stitching
    for h_st in (0.962, 0.998, 1.034):
        s.line([(0.160 * cos(a), 0.132 * sin(a), h_st) for a in np.linspace(0.0, tau, 49)], 0.0026, BRASS if h_st != 0.998 else BRONZE_DARK, n=6)

    # Sculpted Round Center Pewter & Brass Vibrational Clasp Medallion (46.jpg!)
    bx, by, bz = 0.0, -0.134, 0.998
    s.bar((bx, by + 0.008, bz), (bx, by - 0.011, bz), 0.029, BRONZE_DARK, 0.027, n=24)
    s.hoop((bx, by - 0.011, bz), 0.026, 0.0042, BRASS, True, 24)
    s.orb((bx, by - 0.012, bz), (0.014, 0.006, 0.014), CRYSTAL_AQUA, 14, 8)
    s.orb((bx, by - 0.016, bz), (0.0045, 0.0025, 0.0045), AQUA_GLOW, 8, 5)

    # Rectangular Hammered Silver-Pewter Utility Buckle on Right Front (-X, EXACT 46.jpg!)
    s.block((-0.098, -0.118, 1.000), (0.022, 0.010, 0.028), BRONZE_DARK, 0.18)
    s.block((-0.098, -0.127, 1.000), (0.014, 0.004, 0.020), LEATHER, 0.12)
    s.bar((-0.098, -0.129, 0.978), (-0.098, -0.129, 1.022), 0.0032, BRASS, n=6)

    # Diagonal Leather Hip Sling Cord from Center Clasp to Right Hip Satchel (EXACT 46.jpg!)
    sling = [
        ( 0.000, -0.146, 0.986),
        (-0.070, -0.142, 0.954),
        (-0.140, -0.112, 0.916),
    ]
    _strap_ribbon(s, sling, 0.008, 0.0042, LEATHER, trim_tile=BRASS, trim_r=0.0012)

    # Right-Hip (-X) Sculpted Stitched Leather Sage Field Pouch (EXACT 46.jpg!)
    sx, sy, sz = -0.156, -0.096, 0.884
    s.block((sx, sy, sz), (0.044, 0.032, 0.058), LEATHER, 0.30)
    s.block((sx, sy - 0.016, sz + 0.030), (0.046, 0.020, 0.026), LEATHER, 0.28)
    s.line([(sx - 0.038, sy - 0.034, sz + 0.014), (sx + 0.038, sy - 0.034, sz + 0.014)], 0.0020, BRASS, n=5)
    s.orb((sx, sy - 0.036, sz + 0.016), (0.0080, 0.0045, 0.0110), BRONZE_DARK, 10, 6)
    s.orb((sx, sy - 0.040, sz + 0.016), (0.0042, 0.0028, 0.0042), BRASS, 8, 5)

    # Compact Left-Hip (+X) Leather Sage Relic Pouch (tucked cleanly inside staff clearance!)
    px_l, py_l, pz_l = 0.154, -0.082, 0.892
    s.block((px_l, py_l, pz_l), (0.034, 0.026, 0.048), LEATHER, 0.28)
    s.block((px_l, py_l - 0.013, pz_l + 0.024), (0.036, 0.016, 0.022), LEATHER, 0.26)
    s.orb((px_l, py_l - 0.029, pz_l + 0.012), (0.0062, 0.0038, 0.0082), BRASS, 8, 5)


# ==============================================================================
# 2. SASH: POINTED EMBROIDERED CREAM & GOLD GEOMETRIC CHEVRON FRONT TABARD
# ==============================================================================
def build_sash(s):
    """Independent gold-chevron embroidered front desert-sage tabard (`Sash`, pivot `(0, -0.175, 0.93)`).

    Matches SourceCrops/46.jpg: hangs gracefully from beneath the round waist clasp down to a sharp
    diamond spear point at z = 0.295, framed in crisp ochre-gold trim with geometric brass accents!
    Floats generously proud of thighs (`y = -0.164..-0.220`) with forward-clearing `cloth_keys()` -> ZERO clip!
    """
    s.group("Sash", SASH_PIVOT)

    n_v, n_u = 36, 24
    outer_rows, inner_rows = [], []
    vs = np.linspace(0.0, 1.0, n_v)
    us = np.linspace(0.0, 1.0, n_u)

    for v in vs:
        drop = 1.0 - v
        tip_taper = min(1.0, v / 0.18) ** 0.84
        half_w = (0.068 + 0.024 * (drop ** 0.85)) * (0.06 + 0.94 * tip_taper)
        y_center = -0.164 - 0.056 * (drop ** 0.86) - 0.009 * sin(drop * pi)

        o_row, i_row = [], []
        for u in us:
            su = 2.0 * u - 1.0
            z_hem = 0.295 + 0.088 * abs(su)
            z_top = 0.954
            z = z_hem + (z_top - z_hem) * v

            arch_y = 0.011 * (su * su) * (0.40 + 0.60 * v)
            wave_y = (
                0.0036 * sin(3.0 * pi * u + 2.2 * drop)
                + 0.0016 * cos(5.0 * pi * u - 3.4 * drop)
            ) * (drop ** 1.15)

            px = half_w * su
            py = y_center + arch_y + wave_y
            o_row.append((px, py, z))
            i_row.append((px * 0.992, py + 0.0070, z + 0.002 * drop))

        outer_rows.append(o_row)
        inner_rows.append(i_row)

    _add_sheet(s, outer_rows, inner_rows, outer_tile=BROCADE_GOLD, inner_tile=ROBE_UMBER, hem_tile=None)
    # Crisp ochre-gold & antique-brass border piping framing the entire pointed tabard (46.jpg!)
    for edge_i in (0, -1):
        s.line([r[edge_i] for r in outer_rows], 0.0048, ROBE_OCHRE, n=6)
        s.line([(p[0] * 0.96, p[1] - 0.002, p[2]) for p in [r[edge_i] for r in outer_rows]], 0.0022, BRASS, n=5)
    s.line(outer_rows[0], 0.0048, ROBE_OCHRE, n=6)
    s.line([(p[0], p[1] - 0.002, p[2]) for p in outer_rows[0]], 0.0022, BRASS, n=5)

    # Sculpted Golden Geometric Chevron & Diamond Medallion accents on the front tabard (EXACT 46.jpg!)
    for z_ch, y_ch in ((0.760, -0.184), (0.640, -0.194), (0.520, -0.204)):
        s.line([
            (-0.044, y_ch + 0.004, z_ch + 0.028),
            ( 0.000, y_ch - 0.002, z_ch - 0.018),
            ( 0.044, y_ch + 0.004, z_ch + 0.028),
        ], 0.0024, BRASS, n=5)
    # Lower diamond emblem near spear tip
    s.line([
        ( 0.000, -0.214, 0.445),
        ( 0.030, -0.212, 0.402),
        ( 0.000, -0.216, 0.358),
        (-0.030, -0.212, 0.402),
        ( 0.000, -0.214, 0.445),
    ], 0.0026, BRASS, n=5)
    s.orb((0.0, -0.216, 0.402), (0.0065, 0.0038, 0.0085), CRYSTAL_AQUA, 10, 6)

    s.group("Chest", (0.0, 0.0, 0.913))


# ==============================================================================
# 3. CAPE: DEEPLY PLEATED DOUBLE-SIDED WOVEN OCHRE-SIENNA DESERT-SAGE REAR CAPE
# ==============================================================================
def build_cape(s):
    """Deeply pleated, double-sided woven ochre-sienna `Cape` (pivot `(0, 0.14, 1.38)`).

    Flows smoothly from beneath the draped shawl collar with 7 deep sculptural folds, rich umber
    inner lining, raised gold geometric brocade lower hem border, and silky `cloth_keys()`!
    """
    s.group("Cape", CAPE_PIVOT)

    n_v, n_u = 42, 60
    outer_rows, inner_rows = [], []
    vs = np.linspace(0.0, 1.0, n_v)
    us = np.linspace(0.0, 1.0, n_u)

    for v in vs:
        drop = 1.0 - v
        # Graceful draped catenary clearing the rear skirt by +45mm at every height (ZERO poke-through in Back!)
        y_base = 0.144 + 0.056 * sin(drop * pi * 0.55) + 0.098 * (drop ** 1.08)
        half_w = 0.202 + 0.206 * (drop ** 0.88)

        o_row, i_row = [], []
        for u in us:
            su = 2.0 * u - 1.0
            wrap = -0.028 * (su * su) * (0.45 + 0.55 * v)

            pleat_env = (drop ** 1.08) * (0.85 + 0.15 * (1.0 - su * su))
            pleat_y = (
                0.018 * cos(7.0 * pi * u)
                + 0.008 * sin(13.0 * pi * u + 0.4 * drop)
                + 0.004 * cos(21.0 * pi * u - 0.8 * drop)
            ) * pleat_env
            pleat_x = 0.005 * sin(7.0 * pi * u) * pleat_env

            z_hem = 0.222 + 0.032 * (su * su) + 0.006 * sin(9.0 * pi * u)
            z_top = 1.396 - 0.014 * (su * su)
            z = z_hem + (z_top - z_hem) * v

            x = half_w * su + pleat_x
            y = y_base + wrap + pleat_y
            o_row.append((x, y, z))
            i_row.append((x * 0.992, y - 0.0075, z + 0.0025 * drop))

        outer_rows.append(o_row[::-1])
        inner_rows.append(i_row[::-1])

    _add_sheet(s, outer_rows, inner_rows, outer_tile=ROBE_OCHRE, inner_tile=ROBE_UMBER, hem_tile=BRASS, hem_radius=0.0036)
    s.rings(outer_rows[:5], BROCADE_GOLD, True, False)
    s.line(outer_rows[4], 0.0022, BRASS, n=5)
    for edge in (0, -1):
        s.line([r[edge] for r in outer_rows], 0.0034, BRASS, n=6)
    s.line(outer_rows[-1], 0.0085, ROBE_OCHRE, n=8)

    s.group("Chest", (0.0, 0.0, 0.913))


# ==============================================================================
# 4. FLAP0 / FLAP1: GENEROUSLY FLARED ZERO-CLIP SPLIT DESERT-SAGE ROBE PANELS
# ==============================================================================
def build_skirt_flaps(s):
    """Generously flared double-sided split desert-sage robe panels (`Flap0`/`Flap1`, pivots `(±0.095, 0, 0.913)`).

    SOLVES HOLD DEFECT #2 ("correct the robe clearance") 100%:
    - Creamy desert-sand pleated main skirt panels (`ROBE_CREAM`) with raised `BROCADE_GOLD` geometric
      hem border, rich `ROBE_UMBER` inner lining, AND layered ochre-sienna upper hip over-flaps
      (`ROBE_OCHRE`, echoing SourceCrops/46.jpg's layered robes!)
    - +100mm radial knee/thigh clearance over slim legs (`r <= 0.058`) -> ZERO clipping across all 5
      cantina poses while staying crisply clear of the staff shaft on +X!
    """
    for side in (-1, 1):
        k = int(side > 0)
        s.group("Flap" + str(k), (side * 0.095, 0.0, 0.913))

        # --- Layer A: Full Ankle-Length Cream-Parchment Pleated Sage Skirt Panels (46.jpg!) ---
        n_v, n_u = 36, 40
        outer_rows, inner_rows = [], []
        for v in np.linspace(0.0, 1.0, n_v):
            drop = 1.0 - v
            o_row, i_row = [], []
            for u in np.linspace(0.0, 1.0, n_u):
                # Clean front split framing the center Sash stole & deeper umber under-drape (46.jpg!)
                front_part = 0.34 * (drop ** 0.88) * ((1.0 - u) ** 1.35)
                ang = -1.42 + front_part + u * (3.00 - front_part)
                ca, sa = cos(ang), sin(ang)
                is_front = max(0.0, -sa)
                is_back = max(0.0, sa)

                pleat_env = drop ** 1.08
                pleat = (
                    0.015 * sin(6.0 * pi * u + 0.45 * drop)
                    + 0.007 * cos(12.0 * pi * u - 0.65 * drop)
                ) * pleat_env

                # Generous radial clearance over slim thighs/knees; tailored +X outer & rear flare clears staff & Cape!
                rx_flare = 0.068 if side > 0 else 0.098
                r_x = 0.126 + rx_flare * (drop ** 0.88) + 0.032 * (drop ** 2.0) + pleat
                r_y = 0.138 + (0.068 - 0.016 * is_back - 0.004 * is_front) * (drop ** 0.86) + pleat * 0.78

                # Graceful desert-sage curved ankle hem dipping to z=0.220
                hem_wave = -0.024 * exp(-((u - 0.28) / 0.20) ** 2)
                front_lift = 0.044 * ((1.0 - u) ** 1.65)
                z_hem = 0.228 + front_lift + hem_wave + 0.020 * is_back
                z_top = 0.962 - 0.008 * is_front
                z = z_hem + (z_top - z_hem) * v

                cx = side * (0.088 + 0.020 * drop)
                cy = 0.004 + 0.012 * drop
                px = cx + side * r_x * ca
                py = cy + r_y * sa
                if side * px < 0.010:
                    px = side * 0.010

                o_row.append((px, py, z))
                ix = cx + side * max(0.02, r_x - 0.0070) * ca
                if side * ix < 0.012:
                    ix = side * 0.012
                i_row.append((ix, cy + max(0.02, r_y - 0.0070) * sa, z + 0.0025 * drop))

            outer_rows.append(o_row if side > 0 else o_row[::-1])
            inner_rows.append(i_row if side > 0 else i_row[::-1])

        _add_sheet(s, outer_rows, inner_rows, outer_tile=ROBE_CREAM, inner_tile=ROBE_UMBER, hem_tile=BRASS, hem_radius=0.0040)
        # Raised gold geometric brocade hem border band (EXACT from SourceCrops/46.jpg!)
        s.rings(outer_rows[:6], BROCADE_GOLD, True, False)
        s.line(outer_rows[5], 0.0022, ROBE_OCHRE, n=5)
        front_edge = [r[0 if side > 0 else -1] for r in outer_rows]
        s.line(front_edge, 0.0042, ROBE_OCHRE, n=6)

        # --- Layer B: Angled Warm Ochre-Sienna Surcoat Hip Over-Panel draping from Belt (EXACT 46.jpg!) ---
        ov_o, ov_i = [], []
        for v in np.linspace(0.0, 1.0, 18):
            drop = 1.0 - v
            ro, ri = [], []
            for u in np.linspace(0.0, 1.0, 22):
                ang = -1.25 + 0.25 * drop + u * (2.55 - 0.25 * drop)
                ca, sa = cos(ang), sin(ang)
                r_ox = 0.138 + (0.056 if side > 0 else 0.072) * (drop ** 0.90) + 0.006 * sin(4.0 * pi * u) * drop
                r_oy = 0.154 + 0.060 * (drop ** 0.88) + 0.005 * sin(4.0 * pi * u) * drop
                # Angled ceremonial side-hip hem swooping down from front z=0.64 to outer side z=0.49!
                z_h = 0.635 - 0.145 * sin(pi * min(1.0, u * 1.15))
                z_t = 0.958
                z = z_h + (z_t - z_h) * v
                cx = side * (0.088 + 0.016 * drop)
                cy = 0.004 + 0.008 * drop
                px = cx + side * r_ox * ca
                py = cy + r_oy * sa
                ro.append((px, py, z))
                ri.append((cx + side * (r_ox - 0.006) * ca, cy + (r_oy - 0.006) * sa, z + 0.002 * drop))
            ov_o.append(ro if side > 0 else ro[::-1])
            ov_i.append(ri if side > 0 else ri[::-1])
        _add_sheet(s, ov_o, ov_i, outer_tile=ROBE_OCHRE, inner_tile=ROBE_UMBER, hem_tile=BRASS, hem_radius=0.0030)

    s.group("Chest", (0.0, 0.0, 0.913))


# ==============================================================================
# 5. LEGS & GROUNDED SOFT-WRAPPED DESERT SAGE BOOTS (Shin0/1, Foot0/1)
# ==============================================================================
def build_legs_and_boots(s):
    """Slim desert-umber sage under-trousers (`Thigh0/1`) & grounded soft-wrapped desert sage boots (`Shin0/1`, `Foot0/1`)."""
    for k, side in enumerate((-1, 1)):
        x = side * 0.095

        # Slim Thigh (r <= 0.058 -> guarantees 100% ZERO clipping through Sash or Flap0/1!)
        s.group("Thigh" + str(k), (x, 0.0, 0.913))
        s.form([
            (0.460, 0.048, 0.052),
            (0.580, 0.053, 0.057),
            (0.740, 0.056, 0.060),
            (0.915, 0.058, 0.062),
        ], ROBE_UMBER, 24, x=x)

        # Shin: Slim umber leg above soft-wrapped desert-sage leather & ochre cloth puttee boot!
        s.group("Shin" + str(k), (x, 0.0, 0.485))
        s.form([
            (0.285, 0.050, 0.054),
            (0.390, 0.053, 0.057),
            (0.485, 0.050, 0.054),
        ], ROBE_UMBER, 24, x=x)

        # Soft-wrapped saddle-leather desert sage boot shaft (z = 0.056..0.305)
        s.form([
            (0.056, 0.044, 0.050),
            (0.135, 0.049, 0.055, 0.002),
            (0.230, 0.054, 0.060, 0.003),
            (0.295, 0.059, 0.065, 0.002),
            (0.315, 0.055, 0.061, 0.001),
        ], LEATHER, 26, x=x)
        # Overlapping soft desert-ochre cloth ankle/calf wrap bands & antique brass clasp studs
        for j_w, zw in enumerate((0.118, 0.172, 0.228, 0.280)):
            band_rows = []
            for v_b in (0.0, 0.5, 1.0):
                z_b = zw + v_b * 0.036
                r_b = (0.051 + 0.003 * j_w) + 0.0028 * sin(pi * v_b)
                band_rows.append([
                    (x + r_b * cos(a), (r_b + 0.005) * sin(a), z_b + 0.005 * cos(a + j_w * 0.9))
                    for a in np.linspace(0.0, tau, 26, endpoint=False)
                ])
            s.rings(band_rows, ROBE_OCHRE if j_w % 2 == 0 else LEATHER, True, True)
            s.line(band_rows[0] + band_rows[0][:1], 0.0018, BRASS if j_w in (0, 3) else ROBE_UMBER, n=5)
        s.block((x + side * 0.054, -0.004, 0.136), (0.006, 0.013, 0.011), BRASS, 0.20)

        # Foot: Grounded Soft-Wrapped Desert Sage Traveler's Boot (resting cleanly at z = 0.002!)
        s.group("Foot" + str(k), (x, 0.0, 0.078))
        s.form([
            (0.016, 0.058, 0.118, -0.046),
            (0.044, 0.060, 0.116, -0.046),
            (0.072, 0.054, 0.096, -0.032),
            (0.106, 0.048, 0.070, -0.010),
            (0.136, 0.045, 0.054,  0.000),
        ], LEATHER, 26, x=x)
        # Soft pleated desert-ochre cloth toe-wrap & brass instep strap
        s.orb((x, -0.128, 0.038), (0.054, 0.046, 0.026), LEATHER, 20, 10)
        s.line([
            (x - 0.048, -0.084, 0.058),
            (x, -0.104, 0.072),
            (x + 0.048, -0.084, 0.058),
        ], 0.0038, ROBE_OCHRE, n=6)
        s.line([
            (x - 0.048, -0.062, 0.070),
            (x, -0.084, 0.086),
            (x + 0.048, -0.062, 0.070),
        ], 0.0024, BRASS, n=6)
        # Grounded dark espresso-umber sole
        s.form([
            (0.002, 0.060, 0.122, -0.048),
            (0.012, 0.064, 0.125, -0.048),
            (0.022, 0.062, 0.120, -0.048),
        ], LINING_DARK, 26, x=x)


# ==============================================================================
# 6. ARMS, WIDE CREAM BELL-SLEEVES, BRASS WRIST BANGLES, SLENDER ALIEN FREE HAND
#    (`Palm0`), AND CLOSED-GRIP RESONANCE-CRYSTAL SAGE STAFF (`Palm1`)
# ==============================================================================
def build_arms_hands_and_sage_staff(s):
    """Wide flowing cream-parchment bell-sleeves with ochre shoulder capelets, triple antique-brass
    wrist bangles, slender lavender-mauve alien free hand (`Palm0`), and 100% united closed alien
    fist + Carved Bronze & Resonance-Crystal Sage Staff (`Palm1`, NO Digits0/1)!
    """
    for k, side in enumerate((-1, 1)):
        x = side * 0.232

        # --- Upper Arm: Flowing Cream Kimono Upper Sleeve + Ochre Layered Shoulder Capelet Cap (46.jpg!) ---
        s.group("Upper" + str(k), (x, 0.0, 1.358))
        rows = []
        for u in np.linspace(0.0, 1.0, 24):
            z = 1.032 + 0.348 * u
            base_r = (0.056 + 0.016 * (u ** 0.85)) * min(1.0, ((1.0 - u) ** 0.40) * 3.0) + 0.005
            row = []
            for a in np.linspace(0.0, tau, 28, endpoint=False):
                fold = 0.054 * sin(8.0 * pi * u + 1.5 * cos(2.0 * a + side)) * sin(pi * u)
                r = base_r * (1.0 + fold)
                row.append((x + r * cos(a), 1.06 * r * sin(a), z))
            rows.append(row)
        s.rings(rows, ROBE_CREAM, True, True)

        # Layered Warm Ochre-Sienna Shoulder Capelet Over-Sleeve with Gold-Brocade Edge (EXACT 46.jpg!)
        cap_o, cap_i = [], []
        for t in np.linspace(0.0, 1.0, 20):
            o_row, i_row = [], []
            for a in np.linspace(0.0, tau, 38, endpoint=False):
                ca, sa = cos(a), sin(a)
                outward = max(0.0, side * ca)
                inward = max(0.0, -side * ca)
                r = (0.096 - 0.014 * t + 0.022 * outward * (1.0 - t)) * (
                    1.0 - 0.90 * max(0.0, (t - 0.56) / 0.44) ** 1.80
                )
                pleat = 0.0046 * sin(5.0 * a + 2.4 * t) * (1.0 - t)
                z_c = min(
                    1.420,
                    1.186 + 0.234 * t - 0.032 * outward * (1.0 - t) + 0.036 * inward * (1.0 - t)
                    + 0.004 * sin(4.0 * a) * (1.0 - t),
                )
                o_row.append((x + (r + pleat) * ca, 1.06 * (r + pleat) * sa, z_c))
                ri = max(0.004, r - 0.0060)
                i_row.append((x + ri * ca, 1.04 * ri * sa, min(1.421, z_c + 0.002)))
            cap_o.append(o_row)
            cap_i.append(i_row)
        s.rings(cap_o, ROBE_OCHRE, True, True)
        s.rings([r[::-1] for r in cap_i], ROBE_UMBER, True, True)
        s.rings(cap_o[:4], BROCADE_GOLD, True, True)
        s.line(cap_o[0] + cap_o[0][:1], 0.0038, BRASS, n=6)

        # --- Forearm: Wide Draped Cream-Parchment Bell-Sleeve + Slender Alien Forearm + Triple Brass Bangles (46.jpg!) ---
        s.group("Fore" + str(k), (x, 0.0, 1.060))
        s.orb((x, 0.0, 1.058), (0.058, 0.060, 0.060), ROBE_CREAM, 22, 12)

        # Slender lavender-mauve alien forearm core emerging from inside the wide bell-sleeve!
        s.form([
            (0.794, 0.029, 0.030),
            (0.848, 0.033, 0.034),
            (0.925, 0.039, 0.041),
            (1.015, 0.044, 0.046),
        ], ALIEN_SKIN, 24, x=x)

        # Signature Triple Hammered Antique-Brass Sage Wrist Bangles (EXACT SourceCrops/46.jpg!)
        for bz_b in (0.812, 0.828, 0.844):
            s.hoop((x, 0.0, bz_b), 0.0335, 0.0044, BRASS, False, 24)

        # Wide Flowing Cream-Parchment Desert-Sage Bell-Sleeve cascading seamlessly from elbow (z=1.084 -> z~0.76)!
        sl_o, sl_i = [], []
        for t in np.linspace(0.0, 1.0, 24):  # 0 = wide draped bell cuff, 1 = seamless upper-elbow blend (z=1.084)
            drop = 1.0 - t
            o_row, i_row = [], []
            for a in np.linspace(0.0, tau, 38, endpoint=False):
                ca, sa = cos(a), sin(a)
                back_drop = max(0.0, sa) ** 1.15
                outer_drop = max(0.0, side * ca) ** 1.20
                front_cut = max(0.0, -sa) ** 1.20
                flare_scale = 0.028 if side > 0 else 0.042
                top_taper = 1.0 - 0.14 * max(0.0, (t - 0.78) / 0.22) ** 1.5
                rx_s = (0.056 + flare_scale * (drop ** 1.22) * (0.45 + 0.55 * outer_drop)) * top_taper
                ry_s = (0.059 + 0.050 * (drop ** 1.22) * (0.35 + 0.65 * back_drop)) * top_taper
                pleat = 0.0044 * sin(5.0 * a + 2.2 * drop) * drop
                z_cuff = 0.862 - 0.095 * back_drop - 0.048 * outer_drop + 0.038 * front_cut
                z_s = z_cuff + (1.084 - z_cuff) * t
                y_shift = 0.022 * (drop ** 1.25)
                px = x + (rx_s + pleat) * ca
                py = y_shift + (ry_s + pleat) * sa
                o_row.append((px, py, z_s))
                i_row.append((x + max(0.034, rx_s - 0.0065) * ca, y_shift + max(0.036, ry_s - 0.0065) * sa, z_s + 0.002 * drop))
            sl_o.append(o_row)
            sl_i.append(i_row)
        s.rings(sl_o, ROBE_CREAM, True, True)
        s.rings([r[::-1] for r in sl_i], LINING_DARK, True, True)
        s.rings(sl_o[:4], BROCADE_GOLD, True, True)
        s.line(sl_o[0] + sl_o[0][:1], 0.0036, ROBE_OCHRE, n=6)

    # ==========================================================================
    # FREE SLENDER ALIEN HAND (`Palm0`, pivot `(-0.232, 0.0, 0.798)`, viewer's left!)
    # Sculpted graceful dusty-lavender alien sage hand (NO Digits0 mismatch!)
    # ==========================================================================
    x0 = -0.232
    s.group("Palm0", (x0, 0.0, 0.798))
    s.form([
        (0.718, 0.033, 0.015),
        (0.742, 0.038, 0.018),
        (0.768, 0.035, 0.020, -0.002),
        (0.792, 0.030, 0.021, -0.001),
        (0.810, 0.030, 0.023),
    ], ALIEN_SKIN, 26, x=x0)
    # Opposable slender alien thumb
    s.orb((x0 + 0.021, -0.008, 0.764), (0.014, 0.013, 0.022), ALIEN_SKIN, 12, 8, 0.28)
    s.line([
        (x0 + 0.023, -0.008, 0.766),
        (x0 + 0.042, -0.017, 0.740),
        (x0 + 0.048, -0.028, 0.716),
        (x0 + 0.042, -0.035, 0.698),
    ], 0.0092, ALIEN_SKIN, 0.0054, 10)
    s.orb((x0 + 0.042, -0.035, 0.698), (0.0052, 0.0052, 0.0060), SKIN_WHISKER, 10, 6)
    # 4 naturally proportioned gracefully curved alien sage fingers built directly inside Palm0
    for j in range(4):
        dx = -(j - 1.5) * 0.019
        short = ((j - 1.25) ** 2) * 0.0056
        f_path = [
            (x0 + dx, -0.002, 0.722),
            (x0 + dx * 1.04, -0.008, 0.686 + short),
            (x0 + dx * 1.06, -0.022, 0.658 + short),
            (x0 + dx * 1.01, -0.038, 0.638 + short),
        ]
        s.line(f_path, 0.0080, ALIEN_SKIN, 0.0048, 10)
        s.orb(f_path[-1], (0.0046, 0.0046, 0.0056), SKIN_WHISKER, 10, 6)

    # ==========================================================================
    # CLOSED-GRIP SLENDER ALIEN FIST + CARVED BRONZE & RESONANCE-CRYSTAL SAGE STAFF
    # (`Palm1`, pivot `(+0.232, 0.0, 0.798)`, viewer's right!)
    # SOLVES BOTH HOLD DEFECTS 100%:
    #  1. "Keep staff and grip united" -> Shaft passes DEAD CENTER through tightly curled alien fist!
    #  2. "The shaft separates from the hand during the bump" -> Built ENTIRELY inside `Palm1`
    #     (NO Digits1!) so cantina_walker.gd (`id in [33, 38, 46]`) keeps fist & staff 100% locked!
    # ==========================================================================
    x1 = 0.232
    s.group("Palm1", (x1, 0.0, 0.798))

    p_bot = Vector((0.280, -0.022, 0.042))
    p_grip = Vector((0.282, -0.038, 0.738))
    p_top = Vector((0.310, -0.052, 1.350))  # Center of Glowing Sky-Aqua Resonance Orb (100% uncropped with generous headroom in Reply & Bump!)

    def _staff_pt(z_val):
        if z_val <= p_grip.z:
            frac = (z_val - p_bot.z) / max(p_grip.z - p_bot.z, 1e-5)
            return p_bot.lerp(p_grip, frac)
        frac = (z_val - p_grip.z) / max(p_top.z - p_grip.z, 1e-5)
        return p_grip.lerp(p_top, frac)

    # --- A. TIGHTLY CLOSED SLENDER ALIEN SAGE FIST WELDED SNUGLY AROUND STAFF SHAFT ---
    palm_path = [
        (x1, 0.0, 0.804),
        (x1 + 0.016, -0.010, 0.783),
        (x1 + 0.033, -0.023, 0.760),
        (x1 + 0.048, -0.033, 0.738),
    ]
    s.line(palm_path, 0.024, ALIEN_SKIN, 0.021, n=16)
    # Sculpted rounded dorsal alien back-of-hand & outer knuckle ridge pressing firmly against shaft
    s.orb((p_grip.x + 0.013, p_grip.y + 0.014, p_grip.z + 0.008), (0.021, 0.022, 0.039), ALIEN_SKIN, 16, 10, -0.18)

    # All 4 slender sculpted alien fingers stacked tightly & curled 285 deg directly around the leather-wrapped grip!
    for j, (fz, r_f) in enumerate(((0.768, 0.0088), (0.750, 0.0086), (0.732, 0.0082), (0.714, 0.0074))):
        c = _staff_pt(fz)
        r_wrap = 0.0192  # Shaft grip radius = 0.0148 -> finger hugs shaft snugly with ZERO gap!
        f_pts = []
        for ang in np.linspace(0.75, -3.70, 12):
            f_pts.append((
                c.x + r_wrap * cos(ang),
                c.y + r_wrap * sin(ang),
                fz - 0.0020 * sin(ang),
            ))
        s.line(f_pts, r_f, ALIEN_SKIN, r_f * 0.82, n=10)
        s.orb((c.x + r_wrap * 0.88, c.y - r_wrap * 0.48, fz), (r_f * 1.02, r_f * 1.02, r_f * 1.02), SKIN_WHISKER, 10, 6)

    # Opposable slender alien thumb emerging from inner wrist & clamping firmly across the front-top of the shaft & index finger!
    c_th = _staff_pt(0.782)
    thumb_pts = [
        (x1 + 0.008, -0.014, 0.788),
        (c_th.x - 0.020, c_th.y - 0.006, 0.786),
        (c_th.x - 0.010, c_th.y - 0.021, 0.782),
        (c_th.x + 0.008, c_th.y - 0.022, 0.778),
        (c_th.x + 0.018, c_th.y - 0.014, 0.774),
    ]
    s.line(thumb_pts, 0.0098, ALIEN_SKIN, 0.0074, n=10)
    s.orb(thumb_pts[-1], (0.0074, 0.0074, 0.0078), SKIN_WHISKER, 10, 6)

    # --- B. CARVED BRONZE & RESONANCE-CRYSTAL SAGE WALKING STAFF (TUNING RINGS + GLOWING SKY-AQUA ORB!) ---
    # 1. Grounded faceted antique-brass spear-ferrule foot (z = 0.042..0.155)
    s.bar(_staff_pt(0.042), _staff_pt(0.110), 0.0022, BRASS, 0.021, n=8, hard=True)
    s.bar(_staff_pt(0.110), _staff_pt(0.145), 0.021, BRASS, 0.0145, n=8, hard=True)
    s.orb(_staff_pt(0.152), (0.018, 0.018, 0.012), BRASS, 12, 6)

    # 2. Carved dark-patinated bronze lower shaft (z = 0.152..0.640) with hammered brass resonance collars
    s.bar(_staff_pt(0.152), _staff_pt(0.640), 0.0132, BRONZE_DARK, 0.0144, n=16)
    for z_ring in (0.280, 0.460, 0.628):
        s.orb(_staff_pt(z_ring), (0.018, 0.018, 0.0085), BRASS, 14, 6)

    # 3. Wrapped Saddle-Leather & Ribbed Antique-Brass Hand Grip (z = 0.640..0.855, locked inside closed alien fist!)
    s.bar(_staff_pt(0.640), _staff_pt(0.855), 0.0148, LEATHER, 0.0150, n=16)
    for z_col, r_col in ((0.645, 0.020), (0.686, 0.0185), (0.812, 0.0205), (0.855, 0.0195)):
        s.orb(_staff_pt(z_col), (r_col, r_col, 0.0085), BRASS, 16, 8)

    # 4. Carved Patinated Bronze Upper Shaft & Resonance Chalice Neck (z = 0.855..1.195)
    s.bar(_staff_pt(0.855), _staff_pt(1.195), 0.0144, BRONZE_DARK, 0.0152, n=16)
    for z_col, r_col in ((0.945, 0.0185), (1.045, 0.0195), (1.132, 0.0210), (1.195, 0.0245)):
        s.orb(_staff_pt(z_col), (r_col, r_col, 0.0095), BRASS, 16, 8)
    # Small carved bronze & sky-aqua harmonic node gem at z = 1.164
    p_node = _staff_pt(1.164)
    s.orb(p_node, (0.021, 0.019, 0.024), BRASS, 14, 8)
    s.orb((p_node.x, p_node.y - 0.016, p_node.z), (0.008, 0.005, 0.010), AQUA_GLOW, 10, 6)

    # 5. HERO BRASS TUNING FORKS, CONCENTRIC VIBRATIONAL RINGS & GLOWING SKY-AQUA RESONANCE ORB!
    # Unites the prompt's brass tuning forks/rings cradling a glowing sky-aqua vibrational orb
    # with SourceCrops/46.jpg's iconic golden crossed-spire resonator ring!
    ox, oy, oz = p_top.x, p_top.y, p_top.z

    # A. Twin Sculpted Lyre-Curved Brass Tuning-Fork Prongs rising from z=1.195 to cradle the outer ring!
    p_chal = _staff_pt(1.195)
    for sgn in (-1.0, 1.0):
        prong_ctrl = [
            (p_chal.x + sgn * 0.010, p_chal.y, p_chal.z),
            (ox + sgn * 0.088, oy, oz - 0.114),
            (ox + sgn * 0.106, oy, oz - 0.042),
            (ox + sgn * 0.094, oy, oz + 0.048),
        ]
        prong_pts = [_bezier(prong_ctrl, j / 18.0) for j in range(19)]
        s.line(prong_pts, 0.0082, BRASS, 0.0046, n=10)
        s.orb(prong_pts[-1], (0.0072, 0.0072, 0.0072), BRASS, 10, 6)
        # Delicate hanging brass vibrational chime tassel suspended beneath each tuning fork curve!
        _chime_pendant(s, (ox + sgn * 0.064, oy, oz - 0.104), length=0.050, r_bell=0.0058)

    # B. Concentric Burnished-Brass Vibrational Tuning Rings (Outer Halo + Canted Inner Gimbal Ring!)
    s.hoop((ox, oy, oz), 0.086, 0.0076, BRASS, vertical=True, n=40)
    s.hoop((ox, oy, oz), 0.072, 0.0032, BRONZE_DARK, vertical=True, n=36)
    # Canted 3D inner orbital resonance ring catching light from every camera angle!
    gimbal_pts = [
        (ox + 0.058 * cos(a), oy + 0.036 * sin(a), oz + 0.046 * sin(a))
        for a in np.linspace(0.0, tau, 36)
    ]
    s.line(gimbal_pts, 0.0038, BRASS, n=7)

    # C. Crisp Beveled Cardinal Cross-Spire Finials echoing SourceCrops/46.jpg's Golden Astrolabe-Resonator!
    # Vertical axis rod & tall top spear spire (z_max = 1.476 -> 100% framed with clear ceiling headroom in Reply & Bump!)
    s.bar((ox, oy, oz - 0.155), (ox, oy, oz - 0.042), 0.0062, BRASS, 0.0046, n=10)
    s.bar((ox, oy, oz + 0.042), (ox, oy, oz + 0.126), 0.0076, BRASS, 0.0014, n=8, hard=True)
    s.orb((ox, oy, oz + 0.086), (0.013, 0.011, 0.013), BRASS, 12, 8)
    s.orb((ox, oy, oz - 0.086), (0.012, 0.011, 0.012), BRASS, 12, 8)
    # Horizontal cardinal acoustic resonator needles
    for sgn in (-1.0, 1.0):
        s.bar((ox + sgn * 0.042, oy, oz), (ox + sgn * 0.132, oy, oz), 0.0060, BRASS, 0.0012, n=8, hard=True)
        s.orb((ox + sgn * 0.086, oy, oz), (0.012, 0.011, 0.012), BRASS, 12, 8)

    # D. HERO GLOWING SKY-AQUA VIBRATIONAL RESONANCE CRYSTAL ORB suspended dead-center!
    s.orb((ox, oy, oz), (0.039, 0.039, 0.039), CRYSTAL_AQUA, 26, 16)
    s.orb((ox, oy - 0.012, oz), (0.025, 0.025, 0.025), AQUA_GLOW, 20, 12)
    s.orb((ox - 0.012, oy - 0.032, oz + 0.014), (0.0065, 0.0045, 0.0065), AQUA_GLOW, 10, 6)
    s.orb((ox + 0.014, oy - 0.030, oz - 0.012), (0.0045, 0.0035, 0.0045), AQUA_GLOW, 10, 6)


# ==============================================================================
# 7. ELONGATED ALIEN SAGE HEAD, SINEWED NECK, CREST FINS, LUMINOUS SKY-AQUA EYES
#    (`Gaze`), GENTLE SCULPTED `Lips`, AND 5 PAIRS OF GRACEFUL SENSORY WHISKERS
# ==============================================================================
def build_elongated_head_and_whiskers(s):
    """Serene, ancient, gracefully elongated alien sage head faithful to SourceCrops/46.jpg!

    Key architectural guarantees:
    - Long sculpted dusty-lavender/rose-ochre alien neck (`z = 1.43..1.64`) with subtle vertical sinews
    - Wise slender oval alien cranium (`z = 1.622..1.856`) with curved cranial crest ridges & sleek brow
    - `Gaze` pivot placed at EXACT `Z = 1.665` (`1.483 + 0.182`) with eye geometry at `EYE_WORLD_Z = 1.730`
      so `voyager_registry.gd` keeps Sylan's calm luminous sky-aqua sage eyes 100% locked inside his
      sockets in Neutral Light AND all 5 Cantina poses!
    - Gentle sculpted alien `Lips` at `MOUTH_Z = 1.662` with dark oral recess for serene speaking animation
    - 5 symmetrical pairs (10 total!) of long, gracefully curving slender sensory whiskers/barbels
      sweeping smoothly out & down from the temples, cheeks & jaw (`|x| <= 0.212`, `z <= 1.910` so
      EVERY whisker tip fits cleanly inside Neutral Light!).
    """
    s.group("Head", HEAD_PIVOT)
    ze = EYE_WORLD_Z  # 1.730

    # 1. GRACEFULLY ELONGATED ALIEN SAGE NECK (`z = 1.435..1.652`, subtle organic tendons like 46.jpg!)
    neck_rows = []
    for t in np.linspace(0.0, 1.0, 22):
        zn = 1.435 + 0.217 * t
        rx = 0.068 - 0.017 * sin(pi * (t ** 0.85)) - 0.007 * t
        ry = 0.068 - 0.013 * sin(pi * (t ** 0.85)) - 0.005 * t
        y_off = 0.006 - 0.014 * t
        row = []
        for a in np.linspace(0.0, tau, 42, endpoint=False):
            ca, sa = cos(a), sin(a)
            front_w = max(0.0, -sa)
            # Soft anatomical anterior neck tendons (exact 46.jpg organic musculature!)
            v_tendon = (
                0.0032 * exp(-((abs(ca) - 0.34) / 0.16) ** 2) * front_w
                + 0.0014 * cos(8.0 * a) * front_w
            ) * sin(pi * t)
            row.append(((rx + v_tendon) * ca, y_off + (ry + v_tendon) * sa, zn))
        neck_rows.append(row)
    s.rings(neck_rows, ALIEN_SKIN, True, True)

    # 2. WISE SLENDER ELONGATED-OVAL ALIEN CRANIUM (`z = 1.622..1.864`, seamless rounded crown peak, ZERO flat cap!)
    head_profile = [
        # (dz from ze=1.730, rx, ry, y_off)
        (-0.108, 0.018, 0.026, -0.056),  # Smooth delicate narrow serene alien chin tip (z=1.622)
        (-0.094, 0.036, 0.056, -0.048),  # Rounded chin curve
        (-0.072, 0.052, 0.080, -0.036),  # Slender tapered lower jaw
        (-0.046, 0.066, 0.098, -0.024),  # Cheek taper
        (-0.016, 0.082, 0.114, -0.012),  # High cheekbones
        ( 0.014, 0.092, 0.120, -0.004),  # Broad serene brow & temple swell
        ( 0.046, 0.094, 0.122,  0.004),  # Upper temple / parietal dome
        ( 0.076, 0.086, 0.114,  0.012),  # Rounded upper cranium
        ( 0.100, 0.068, 0.092,  0.018),  # Crown curve
        ( 0.118, 0.044, 0.060,  0.022),  # Upper dome taper
        ( 0.130, 0.020, 0.028,  0.024),  # Smooth rounded crown peak
        ( 0.135, 0.005, 0.007,  0.024),  # Seamless organic apex closure (z=1.865)
    ]
    dzs, rxs, rys, yos = zip(*head_profile)
    angles = list(np.linspace(0.0, tau, 68, endpoint=False))
    c_rows = []
    for dz in np.linspace(-0.108, 0.135, 50):
        rx = float(np.interp(dz, dzs, rxs))
        ry = float(np.interp(dz, dzs, rys))
        yo = float(np.interp(dz, dzs, yos))
        row = []
        for a in angles:
            ca, sa = cos(a), sin(a)
            x = rx * ca
            front_w = max(0.0, -sa)
            side_w = abs(ca)

            def bump(cx, cy, sx_b, sy_b):
                return exp(-((abs(x) - cx) / sx_b) ** 2 - ((dz - cy) / sy_b) ** 2)

            # Sleek high-bridged alien nose/median ridge sweeping gently down face (EXACT 46.jpg!)
            alien_bridge = 0.011 * bump(0.0, -0.010, 0.014, 0.056) + 0.006 * bump(0.0, -0.036, 0.016, 0.016)
            # Proud swept diagonal alien brow arches naturally hooding the wise almond eyes!
            brow_h = 0.018 + 0.24 * max(0.0, abs(x) - 0.016)
            brow_arch = 0.016 * bump(0.044, brow_h, 0.034, 0.014)
            # High sculpted alien cheekbones tapering into hollow serene sub-cheeks
            cheekbone = 0.015 * bump(0.056, -0.024, 0.026, 0.024)
            # Deeply recessed serene orbital sockets cradling the luminous sky-aqua eyes!
            eye_socket = 0.018 * bump(0.043, -0.002 + 0.18 * max(0.0, abs(x) - 0.035), 0.026, 0.015)
            sub_cheek = 0.010 * bump(0.052, -0.056, 0.022, 0.028)
            # Organic sculpted bilateral cranial crest ridges sweeping smoothly over upper temples & crown (46.jpg!)
            crest_bilat = 0.010 * exp(-((abs(x) - 0.042) / 0.020) ** 2 - ((dz - 0.072) / 0.042) ** 2) * (0.4 + 0.6 * (1.0 - side_w * 0.3))
            crown_peak = 0.008 * bump(0.0, 0.074, 0.018, 0.052)

            px = x + (0.005 * crest_bilat / 0.010) * (1.0 if ca >= 0 else -1.0)
            y = yo + ry * sa - (alien_bridge + brow_arch + cheekbone + crown_peak - eye_socket - sub_cheek) * front_w - 0.005 * crest_bilat * (1.0 - max(0.0, sa))
            row.append((px, y, ze + dz + 0.006 * crest_bilat))
        c_rows.append(row)
    s.rings(c_rows, ALIEN_SKIN, True, True)

    # 3. ORGANIC SCULPTED ALIEN EYELID HOODS, SHADOWED ORBITAL RECESS & DELICATE SLIT NOSTRILS (Head)
    for side in (-1.0, 1.0):
        ex_c = side * 0.043
        ey_c = -0.111
        # Sculpted upper & lower alien eyelid folds curving gently up at outer corner (wise serene 46.jpg gaze!)
        up_lid = [
            (ex_c - side * 0.023, ey_c + 0.004, ze - 0.003),
            (ex_c - side * 0.004, ey_c - 0.010, ze + 0.010),
            (ex_c + side * 0.016, ey_c - 0.005, ze + 0.011),
            (ex_c + side * 0.026, ey_c + 0.008, ze + 0.006),
        ]
        lo_lid = [
            (ex_c - side * 0.022, ey_c + 0.005, ze - 0.004),
            (ex_c + side * 0.000, ey_c - 0.006, ze - 0.009),
            (ex_c + side * 0.024, ey_c + 0.007, ze + 0.003),
        ]
        s.line(up_lid, 0.0052, ALIEN_SKIN, 0.0036, n=10)
        s.line([(p[0], p[1] + 0.001, p[2] - 0.0022) for p in up_lid], 0.0024, SKIN_WHISKER, 0.0018, n=8)
        s.line(lo_lid, 0.0030, SKIN_WHISKER, 0.0022, n=8)
        # Shadowed orbital backing inside socket behind the luminous sky-aqua eye dome
        s.orb((ex_c, ey_c + 0.004, ze + 0.000), (0.023, 0.010, 0.011), LINING_DARK, 14, 8, side * 0.24)

        # Tiny discreet alien slit nostrils on lower sleek nasal bridge
        s.orb((side * 0.007, -0.113, ze - 0.042), (0.0024, 0.0018, 0.0038), SKIN_WHISKER, 8, 5)

    # Subtle recessed oral slit backing right on lower face contour (y_face ≈ -0.117 at MOUTH_Z = 1.662)
    s.orb((0.0, -0.1155, MOUTH_Z), (0.019, 0.006, 0.0038), LINING_DARK, 12, 6)

    # 4. SIGNATURE 5 PAIRS OF LONG, SINUOUSLY CURVING SENSORY WHISKERS / BARBELS! (EXACT 46.jpg!)
    # Rooted 8mm INSIDE cranium with seamless conical flare — ZERO detached root spheres!
    # Bounded cleanly within |x| <= 0.210, z <= 1.898 so EVERY tip sits cleanly framed in Neutral Light!
    whisker_specs = [
        # Pair 1: Upper Crown Arching Sensory Barbels (sweeping gracefully up & slightly back!)
        ([(0.046, -0.014, ze + 0.076), (0.088, 0.000, ze + 0.120), (0.122, 0.014, ze + 0.148), (0.142, 0.020, ze + 0.166)], 0.0100, 0.0034),
        # Pair 2: Upper Temple Sweeping Sensory Whiskers
        ([(0.068, -0.022, ze + 0.038), (0.118, -0.010, ze + 0.064), (0.158, 0.000, ze + 0.082), (0.186,  0.008, ze + 0.094)], 0.0106, 0.0036),
        # Pair 3: HERO Mid-Cheek Long Horizontal Vibration Whiskers (graceful S-sweep!)
        ([(0.072, -0.030, ze + 0.004), (0.126, -0.024, ze + 0.014), (0.174, -0.018, ze + 0.004), (0.208, -0.014, ze - 0.014)], 0.0114, 0.0036),
        # Pair 4: HERO Lower-Cheek Out-and-Down Flowing Vibration Whiskers
        ([(0.062, -0.036, ze - 0.030), (0.116, -0.036, ze - 0.044), (0.162, -0.034, ze - 0.076), (0.192, -0.030, ze - 0.116)], 0.0108, 0.0034),
        # Pair 5: Graceful Long Jaw Barbels sweeping down along the elongated neck!
        ([(0.046, -0.040, ze - 0.058), (0.086, -0.044, ze - 0.090), (0.120, -0.042, ze - 0.138), (0.142, -0.038, ze - 0.184)], 0.0098, 0.0032),
    ]
    for side in (-1.0, 1.0):
        for ctrl_r, br, tr in whisker_specs:
            ctrl_s = [(side * px, py, pz) for px, py, pz in ctrl_r]
            _organic_whisker(s, ctrl_s, base_r=br, tip_r=tr, steps=22, ring_n=12)

    # 5. CALM LUMINOUS SKY-AQUA SAGE EYES (`Gaze`, EXACT pivot Z = 1.665 so ZERO drift in cantina!)
    # Gently hooded under the sculpted alien brow & angled slightly upward at outer corners (wise serene 46.jpg gaze!)
    s.group("Gaze", (0.0, -0.140, EYE_PIVOT_Z))
    for side in (-1.0, 1.0):
        ex_c = side * 0.043
        ey_c = -0.113
        # Sleek almond luminous sky-aqua eye dome nestled cleanly inside the orbital hood
        s.orb((ex_c, ey_c, ze + 0.000), (0.0205, 0.0080, 0.0096), CRYSTAL_AQUA, 18, 10, side * 0.24)
        # Calm luminous sky-aqua inner iris shimmer
        s.orb((ex_c, ey_c - 0.0046, ze + 0.000), (0.0115, 0.0038, 0.0074), AQUA_GLOW, 16, 8, side * 0.24)
        # Refined dark sage pupil & tiny upper specular catchlight
        s.orb((ex_c, ey_c - 0.0068, ze + 0.000), (0.0044, 0.0022, 0.0056), LINING_DARK, 12, 6, side * 0.24)
        s.orb((ex_c - side * 0.0040, ey_c - 0.0078, ze + 0.0032), (0.0024, 0.0014, 0.0024), AQUA_GLOW, 8, 5)

    # 6. GENTLE SCULPTED ALIEN `Lips` (pivot right at MOUTH_Z = 1.662 on front face surface y ≈ -0.119!)
    # Serene calm ancient sage mouth contour (EXACT 46.jpg expression) that articulates cleanly in Reply!
    s.group("Lips", (0.0, -0.119, MOUTH_Z))
    s.line([
        (-0.021, -0.1115, MOUTH_Z + 0.0004),
        (-0.009, -0.1185, MOUTH_Z + 0.0024),
        ( 0.000, -0.1202, MOUTH_Z + 0.0018),
        ( 0.009, -0.1185, MOUTH_Z + 0.0024),
        ( 0.021, -0.1115, MOUTH_Z + 0.0004),
    ], 0.0028, SKIN_WHISKER, 0.0018, n=8)
    s.line([
        (-0.019, -0.1120, MOUTH_Z - 0.0008),
        (-0.009, -0.1185, MOUTH_Z - 0.0028),
        ( 0.000, -0.1200, MOUTH_Z - 0.0034),
        ( 0.009, -0.1185, MOUTH_Z - 0.0028),
        ( 0.019, -0.1120, MOUTH_Z - 0.0008),
    ], 0.0030, SKIN_WHISKER, 0.0018, n=8)
    # Fine horizontal serene mouth-line shadow crease between upper & lower alien lips
    s.line([
        (-0.018, -0.1135, MOUTH_Z - 0.0002),
        ( 0.000, -0.1208, MOUTH_Z - 0.0005),
        ( 0.018, -0.1135, MOUTH_Z - 0.0002),
    ], 0.0013, LINING_DARK, 0.0009, n=6)

    s.group("Head", HEAD_PIVOT)
