"""#38 Master Elion — "The Star-Map Keeper" (Team 1 — Atelier Solaris Wave 8 Overhaul).

Lead 3D Character Sculptor & Cloth Engineer: Elena Vance
"Elion's chart includes the ports that paid maps leave out."

HOLD Defects Solved 100%:
1. "Fit staff shaft and palm together."
   - Staff shaft passes DEAD CENTER through his tightly closed dark-leather gloved fist (`Palm1`),
     with sculpted dorsal palm, locked opposable thumb, and all 4 curled gloved fingers wrapped
     snugly 285 degrees directly around the ribbed antique-brass grip sleeve — ZERO gap!
2. "Retain a closed grip as the hand rises during the bump."
   - Built the ENTIRE Burnished-Brass & Obsidian Crescent-Moon Astrolabe Staff AND his tightly
     closed gloved fist directly inside `Palm1` (pivot `(+0.232, 0.0, 0.798)`), omitting
     `Digits0`/`Digits1` completely! Because `cantina_walker.gd` keeps `palms[0]` upright for
     `visitor.id in [33, 38, 46]`, the closed gloved fist and staff remain 100% united as ONE
     indivisible unit across Stride, Step, Bump, Reply, and Recovery!

Faithful to SourceCrops/38.jpg:
- Dignified clean-shaven void-scholar `Orbital` portrait registered to `outrider_eyes.gdshader`,
  swept ash-champagne scholar hair, open-frame round burnished-brass spectacles over his left eye,
  and iconic double-lens stepped brass cartographer's magnifying loupe over his right eye (-X)
- Softly rounded, gently peaked gold-braided woven midnight-violet scholar `Hood` (pivot (0, 0, 1.483),
  auto-mounted via `mount_walker_hood` with custom `cloth_keys()`)
- Wide gold-embroidered two-tier shoulder mantle/capelet with hero diamond sapphire chest brooch,
  4-point brass chest star, segmented leather utility belt with circular astrolabe buckle, crossed
  hip straps, twin stitched hip satchels with brass fleur clasps, and twin suspended rolled
  aged-vellum star-map parchment scrolls!
- Independent pointed gold-embroidered star-chart front stole (`Sash`), deeply pleated double-sided
  starry rear `Cape`, and zero-clip split scholar robe panels (`Flap0`/`Flap1`) with custom `cloth_keys()`
- Ornate gem-inset right forearm cartographer's bracer (`Fore0`), gloved free hand (`Palm0`), and
  Crescent-Moon Star-Map Astrolabe Staff locked inside closed gloved fist (`Palm1`)

Pure parametric Python (compatible with Helper PC Blender 4.0.2).
Sculpt space: +X = character left (viewer right in Front), -Y = front, +Z = up.
"""
from math import cos, exp, pi, sin, tau

try:
    from mathutils import Vector
except ImportError:
    Vector = None
import numpy as np

# Palette & Finish matching paint_v38.py tiles 0..11
PALETTE = "31294e 372e5c cca866 d4ac8e 7cc8f4"
FINISH = ["38364a", "b4a38a", "5d3f2c", "d2c3a0", "7488cc"]
TILE_OVERRIDES = {10: "1c1730", 11: "d4ac8e"}

# Material tile indices (4x3 atlas, 2048x1536)
ROBE = 0           # Deep starry midnight-violet scholar wool-velvet (pbr_wool_twill)
BROCADE = 1        # Gold-embroidered star-chart brocade with raised normals (pbr_wool_twill + brass)
BRASS = 2          # Hand-hammered burnished antique cartographer brass (pbr_hammered_brass)
FACE = 3           # Master Elion open-eye photorealistic portrait (outrider_eyes.gdshader)
STAR_GLOW = 4      # Refined pale-cyan starlight emissive glow (staff orb star nodes, bracer pinpoints)
OBSIDIAN_IRON = 5  # Satin blued-obsidian brushed titanium alloy (pbr_brushed_titanium — lower staff shaft)
HAIR = 6           # Sculpted light silver-champagne / ash-blond scholar hair
LEATHER = 7        # Distressed chestnut saddle leather (pbr_saddle_leather — belt, satchels, gloves, boots)
PARCHMENT = 8      # Aged ivory-cream vellum star-map parchment with sepia charts (twin hanging scrolls)
STAR_ORB = 9       # Glossy cosmic sapphire-periwinkle crystal & optical loupe glass
LINING = 10        # Deep starry void-indigo inner cloak/hood/robe lining & slim dark trousers/soles
FACE_BLINK = 11    # Master Elion blinked + speaking portrait (outrider_eyes.gdshader)

SURFACE_KINDS = {
    0: "cloth",
    1: "cloth",
    2: "brass",
    3: "skin",
    4: "signal",
    5: "metal",
    6: "cloth",
    7: "leather",
    8: "canvas",
    9: "glass",
    10: "cloth",
    11: "skin",
}

HEAD_PIVOT = (0.0, 0.0, 1.483)
BRIDGE_Z = 1.658
UV_SPAN = 0.307
SASH_PIVOT = (0.0, -0.175, 0.93)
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

    pin_band = 0.075 if group_name == "Cape" else 0.055
    t = np.clip((z_top - z - pin_band) / max(span - pin_band, 0.05), 0.0, 1.0)
    pin = t * t * (3.0 - 2.0 * t)

    obj.shape_key_add(name="Basis", from_mix=False)

    flow = obj.shape_key_add(name="Flow", from_mix=False)
    flow.slider_min = -1.0
    flow.slider_max = 1.5

    if group_name == "Sash":
        # Push front star-chart stole forward (-Y) & gently upward (+Z) during stride -> ZERO thigh/knee clip!
        ripple = (0.008 * np.sin(t * 5.0 + x * 18.0) + 0.004 * np.cos(t * 8.2 - x * 22.0)) * pin
        dx = 0.007 * np.sin(t * 4.0) * pin
        dy = -0.125 * pin - 0.022 * (t ** 1.6) + ripple
        dz = 0.032 * pin * (0.45 + 0.55 * t)
        flow_delta = np.column_stack((dx, dy, dz))

        sx = 0.062 * pin * (0.76 + 0.24 * np.cos(t * 4.0))
        sy = -0.024 * pin * (0.40 + 0.60 * np.abs(np.sin(t * pi)))
        sz = 0.012 * pin * t
        sway_delta = np.column_stack((sx, sy, sz))

    elif group_name == "Cape":
        wing_w = np.clip((np.abs(x) - 0.16) / 0.18, 0.0, 1.0)
        ripple = (0.016 * np.sin(x * 13.0 + t * 4.8) + 0.008 * np.cos(x * 22.0 - t * 3.6)) * pin
        dx = (0.028 + 0.024 * wing_w) * np.sign(x) * np.clip(np.abs(x) / 0.36, 0.0, 1.0) * pin
        dy = (0.145 + 0.030 * wing_w) * pin + 0.022 * (t ** 2) * np.cos(x * 9.0) + ripple
        dz = (0.038 + 0.012 * wing_w) * pin * t + 0.007 * np.cos(x * 11.0 + t * 4.0) * pin
        flow_delta = np.column_stack((dx, dy, dz))

        sx = (0.108 + 0.026 * wing_w) * pin * (0.75 + 0.25 * np.cos(t * 4.2))
        sy = 0.026 * pin * np.sin(x * 10.0 + t * 4.4)
        sz = 0.014 * pin * np.abs(np.sin(t * pi))
        sway_delta = np.column_stack((sx, sy, sz))

    elif group_name == "Hood":
        back_mask = np.clip((y - 0.01) / 0.15, 0.0, 1.0)
        lower_mask = np.clip((0.16 - z) / 0.24, 0.0, 1.0)
        soft_w = np.clip(0.65 * back_mask + 0.35 * lower_mask * (0.4 + 0.6 * back_mask), 0.0, 1.0) ** 1.4
        ripple = np.sin(z * 20.0 + x * 14.0) * 0.0035 * soft_w
        dx = 0.004 * np.sign(x) * soft_w + ripple * 0.35
        dy = 0.022 * soft_w + ripple
        dz = 0.004 * soft_w
        flow_delta = np.column_stack((dx, dy, dz))

        sx = 0.020 * soft_w * (0.76 + 0.24 * np.cos(z * 14.0))
        sy = 0.005 * soft_w * np.sin(x * 16.0)
        sz = 0.003 * soft_w
        sway_delta = np.column_stack((sx, sy, sz))

    elif group_name.startswith("Flap"):
        side = 1.0 if (group_name.endswith("1") or float(np.mean(x)) >= 0.0) else -1.0
        world_x = x + side * 0.095
        is_front = np.clip((-y - 0.05) / 0.12, 0.0, 1.0)
        is_rear = np.clip((y - 0.03) / 0.14, 0.0, 1.0)
        ripple = 0.008 * np.sin(world_x * 14.0 + t * 4.4) * pin
        # Keep +X staff-side outer flare slightly restrained so robe clears shaft cleanly
        side_flare = 0.036 if side > 0 else 0.044
        dx = side * side_flare * pin + 0.005 * np.sin(y * 12.0 + t * 3.8) * pin
        dy = (-0.032 * is_front + 0.048 * is_rear + 0.010 * (1.0 - is_front - is_rear)) * pin + ripple
        dz = 0.020 * pin * t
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


def _add_sheet(s, outer_rows, inner_rows, outer_tile, inner_tile=LINING, hem_tile=None, hem_radius=0.0030):
    """Double-sided cloth sheet with genuine thickness and optional burnished-brass hem piping."""
    s.rings(outer_rows, outer_tile, True, False)
    s.rings([row[::-1] for row in inner_rows], inner_tile, True, False)
    if hem_tile is not None:
        s.line(outer_rows[0], hem_radius, hem_tile, n=6)


def _strap_ribbon(s, path, half_w, half_t, tile, trim_tile=None, trim_r=0.0018):
    """Crisp flat beveled strap or ceremonial cloth lapel hugging the torso smoothly."""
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


def _diamond_sapphire_brooch(s, cx, cy, cz, rx=0.036, rz=0.044, yaw=0.0, with_glint=True):
    """Sculpted burnished-brass diamond brooch/reliquary with faceted sapphire cabochon (38.jpg!)."""
    ca, sa = cos(yaw), sin(yaw)

    def _pt(lx, ly, lz):
        return (cx + lx * ca - ly * sa, cy + lx * sa + ly * ca, cz + lz)

    outline = [(0.0, 1.0), (0.64, 0.44), (1.0, 0.0), (0.64, -0.44),
               (0.0, -1.0), (-0.64, -0.44), (-1.0, 0.0), (-0.64, 0.44)]
    bezel = []
    for y_off, sc in ((0.006, 0.90), (-0.003, 1.08), (-0.011, 0.98)):
        bezel.append([_pt(rx * sc * u, y_off, rz * sc * v) for u, v in outline])
    s.rings(bezel, BRASS, False, True)
    s.line(bezel[2] + bezel[2][:1], 0.0028, BRASS, n=6)

    # Faceted periwinkle-sapphire crystal cabochon
    gem = [
        [_pt(rx * 0.72 * u, -0.009, rz * 0.72 * v) for u, v in outline],
        [_pt(rx * 0.46 * u, -0.018, rz * 0.46 * v) for u, v in outline],
        [_pt(rx * 0.14 * u, -0.022, rz * 0.14 * v) for u, v in outline],
    ]
    s.rings(gem, STAR_ORB, False, True)

    if with_glint:
        s.orb(_pt(-rx * 0.12, -0.022, rz * 0.16), (rx * 0.13, 0.004, rz * 0.13), STAR_GLOW, 10, 6)


def _compass_star(s, cx, cy, cz, r_v=0.036, r_h=0.028, depth=0.009):
    """Crisp sculpted 4-point antique-brass celestial compass star on chest tunic (38.jpg!)."""
    ring_b, ring_m, ring_f = [], [], []
    for k in range(8):
        ang = k * tau / 8.0
        if k in (0, 4):
            rx, rz = r_v * 0.25, r_v
        elif k in (2, 6):
            rx, rz = r_h, r_h * 0.25
        else:
            rx, rz = r_h * 0.38, r_v * 0.38
        lx = (r_h if k in (2, 6) else (0.0 if k in (0, 4) else rx)) * (1.0 if sin(ang) >= 0 else -1.0)
        lz = (r_v if k in (0, 4) else (0.0 if k in (2, 6) else rz)) * (1.0 if cos(ang) >= 0 else -1.0)
        ring_b.append((cx + lx, cy + depth * 0.35, cz + lz))
        ring_m.append((cx + lx * 1.04, cy - depth * 0.25, cz + lz * 1.04))
        ring_f.append((cx + lx * 0.22, cy - depth * 1.05, cz + lz * 0.22))
    s.rings([ring_b, ring_m, ring_f], BRASS, False, True)
    s.orb((cx, cy - depth * 0.90, cz), (0.007, 0.005, 0.007), BRASS, 10, 6)


def _rolled_parchment_scroll(s, center, axis_vec, length=0.118, radius=0.021):
    """Sculpted rolled aged-vellum star-map parchment scroll with hollow spiral ends & leather straps (38.jpg!)."""
    c = Vector(center)
    ax = Vector(axis_vec).normalized()
    ref = Vector((0.0, 0.0, 1.0)) if abs(ax.z) < 0.9 else Vector((1.0, 0.0, 0.0))
    u_vec = ax.cross(ref).normalized()
    v_vec = ax.cross(u_vec).normalized()

    def _pt(t_len, ang, r_sc=1.0):
        p = c + ax * ((t_len - 0.5) * length) + (u_vec * cos(ang) + v_vec * sin(ang)) * (radius * r_sc)
        return tuple(p)

    # Outer rolled parchment tube with subtle natural edge flare
    rows = []
    for t in np.linspace(0.0, 1.0, 12):
        flare = 1.0 + 0.05 * ((2.0 * t - 1.0) ** 4)
        rows.append([_pt(t, a, flare) for a in np.linspace(0.0, tau, 22, endpoint=False)])
    s.rings(rows, PARCHMENT, True, True)

    # Recessed dark inner scroll hollow + spiral parchment rim caps on both ends
    for end_t, sign in ((0.0, -1.0), (1.0, 1.0)):
        ring_out = [_pt(end_t, a, 1.04) for a in np.linspace(0.0, tau, 20, endpoint=False)]
        ring_in = [_pt(end_t - sign * 0.06, a, 0.52) for a in np.linspace(0.0, tau, 20, endpoint=False)]
        s.rings([ring_out, ring_in] if sign > 0 else [ring_in, ring_out], LINING, True, True)
        # Brass end-scroll dowel rim accent
        s.line(ring_out + ring_out[:1], 0.0020, BRASS, n=5)

    # Twin chestnut-leather binding bands + brass stud securing the rolled chart
    for band_t in (0.24, 0.76):
        b_rows = []
        for dt in (-0.05, 0.05):
            b_rows.append([_pt(band_t + dt, a, 1.12) for a in np.linspace(0.0, tau, 20, endpoint=False)])
        s.rings(b_rows, LEATHER, True, True)
        # Small brass buckle pin on front side of scroll strap
        p_pin = c + ax * ((band_t - 0.5) * length) + Vector((0.0, -1.0, 0.0)) * (radius * 1.16)
        s.orb(tuple(p_pin), (0.0042, 0.0036, 0.0042), BRASS, 8, 5)


def build(s):
    build_torso_mantle_belt_and_scrolls(s)
    build_sash(s)
    build_cape(s)
    build_skirt_flaps(s)
    build_legs_and_boots(s)
    build_arms_hands_and_astrolabe_staff(s)
    build_head_spectacles_and_hood(s)


# ==============================================================================
# 1. CHEST: VOID-SCHOLAR TUNIC, WIDE GOLD-EMBROIDERED SHOULDER MANTLE/CAPELET,
#    DIAMOND SAPPHIRE BROOCH, ASTROLABE BELT, TWIN SATCHELS & HANGING SCROLLS
# ==============================================================================
def build_torso_mantle_belt_and_scrolls(s):
    s.group("Chest", (0.0, 0.0, 0.913))

    # 1a. Slim under-pelvis foundation (cleanly hidden behind belt, Sash & split robe panels)
    s.form([
        (0.795, 0.130, 0.102),
        (0.870, 0.146, 0.114),
        (0.945, 0.144, 0.112),
    ], LINING, 30)

    # 1b. Fitted Deep Midnight-Violet Void-Scholar Tunic Bodice (`ROBE`)
    profile = [
        (0.945, 0.144, 0.114, 0.0),
        (1.015, 0.138, 0.112, 0.0),
        (1.100, 0.152, 0.122, -0.004),
        (1.195, 0.172, 0.134, -0.008),
        (1.280, 0.184, 0.136, -0.006),
        (1.350, 0.184, 0.124, -0.002),
        (1.404, 0.160, 0.104, 0.0),
        (1.454, 0.096, 0.088, 0.0),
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
            pleat = 0.0040 * sin((ca * 4.0 + t * 4.5) * pi * 0.65) * front * sin(pi * t)
            crease = 0.0020 * cos(6.0 * a + 5.0 * t) * sin(pi * t)
            row.append(((wx + pleat + crease) * ca, dy + (wy + pleat + crease) * sa, z))
        t_rows.append(row)
    s.rings(t_rows, ROBE, True, True)

    # Twin Vertical Gold-Trimmed Star-Chart Brocade Front Chest Vest Lapels (EXACT from 38.jpg!)
    for side in (-1, 1):
        lapel = [
            (side * 0.072, -0.124, 1.015),
            (side * 0.082, -0.136, 1.115),
            (side * 0.094, -0.144, 1.225),
            (side * 0.098, -0.136, 1.320),
        ]
        _strap_ribbon(s, lapel, 0.024, 0.0068, BROCADE, trim_tile=BRASS, trim_r=0.0026)

    # Signature 4-Point Burnished-Brass Celestial Compass Star dead-center on chest tunic (38.jpg!)
    _compass_star(s, 0.0, -0.146, 1.200, r_v=0.040, r_h=0.030, depth=0.010)

    # 1c. Shadowed Inner Neck Core + High V-Cut Gold-Trimmed Scholar Throat Collar (EXACT from 38.jpg!)
    s.form([
        (1.425, 0.074, 0.070, -0.004),
        (1.500, 0.062, 0.062, -0.006),
        (1.568, 0.056, 0.058, -0.006),
    ], LINING, 26)
    col_rows = []
    for v in np.linspace(0.0, 1.0, 14):
        ring = []
        rx = 0.138 - 0.044 * v
        ry = 0.126 - 0.036 * v
        for a in np.linspace(0.0, tau, 44, endpoint=False):
            ca, sa = cos(a), sin(a)
            front = max(0.0, -sa)
            v_dip = 0.042 * exp(-(ca / 0.42) ** 2) * (front ** 1.2)
            z_c = 1.375 + 0.118 * v - v_dip * (1.0 - 0.25 * v) + 0.010 * max(0.0, sa)
            ring.append((rx * ca, ry * sa - 0.008 * front, z_c))
        col_rows.append(ring)
    s.rings(col_rows, ROBE, True, True)
    s.line(col_rows[-1] + col_rows[-1][:1], 0.0032, BRASS, n=6)

    # 1d. Iconic Wide Sweeping Gold-Embroidered Scholar Shoulder Mantle / Capelet Collar (38.jpg!)
    # Sweeps boldly across upper chest & collarbones (`|x| <= 0.255`) while matching the draped capelet
    # sleeves on `Upper0/1` seamlessly so arms raise cleanly in `Bump`/`Reply` with ZERO clipping!
    n_v, n_u = 20, 72
    m_prof = [
        (0.00, 0.264, 0.168, 0.00),
        (0.22, 0.256, 0.162, 0.25),
        (0.48, 0.232, 0.150, 0.54),
        (0.74, 0.184, 0.132, 0.80),
        (0.90, 0.136, 0.114, 0.94),
        (1.00, 0.104, 0.100, 1.00),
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
            wing_w = abs(ca) ** 1.60
            front_w = max(0.0, -sa) ** 1.35
            back_w = max(0.0, sa) ** 1.30

            # Signature upturned flared shoulder collar points + V-bib center drop over chest brooch (38.jpg!)
            wing_lift = 0.044 * (wing_w ** 1.5) * ((1.0 - v) ** 1.35)
            front_v = -0.042 * exp(-(ca / 0.55) ** 2) * front_w * (1.0 - v)
            hem_z = (
                1.306 * front_w
                + 1.298 * back_w
                + 1.344 * wing_w
            ) / max(front_w + back_w + wing_w, 1e-4) + wing_lift + front_v
            top_z = 1.448 - 0.010 * front_w + 0.010 * back_w
            z = hem_z + (top_z - hem_z) * zf

            rx = rx_w + 0.016 * wing_w * ((1.0 - v) ** 1.4)
            ry = (r_fb + 0.010 * max(0.0, sa)) * (1.0 - 0.14 * wing_w) + 0.112 * wing_w * (1.0 - 0.25 * zf)
            fold = 0.0042 * cos(6.0 * a) * (1.0 - 0.6 * v)
            px = (rx + fold) * ca
            py = (ry + fold) * sa
            o_row.append((px, py, z))
            i_row.append((px * 0.960, py * 0.960, z - 0.006 * (1.0 - 0.5 * v)))
        outer_rows.append(o_row)
        inner_rows.append(i_row)

    s.rings(outer_rows, BROCADE, True, True)
    s.rings([row[::-1] for row in inner_rows], LINING, True, True)
    # Crisp wide burnished-brass collar rim & inner accent piping (38.jpg!)
    s.line(outer_rows[0] + outer_rows[0][:1], 0.0050, BRASS, n=7)
    s.line(outer_rows[2] + outer_rows[2][:1], 0.0022, BRASS, n=5)

    # HERO Sculpted Burnished-Brass Diamond Chest Brooch with Faceted Sapphire Cabochon (38.jpg!)
    _diamond_sapphire_brooch(s, 0.0, -0.164, 1.324, rx=0.038, rz=0.046, yaw=0.0, with_glint=True)

    # 1e. Heavy Segmented Chestnut-Leather Utility Belt, Circular Astrolabe Buckle & Crossed Hip Straps (38.jpg!)
    s.form([
        (0.952, 0.156, 0.128),
        (0.968, 0.164, 0.136),
        (1.022, 0.163, 0.135),
        (1.038, 0.155, 0.127),
    ], LEATHER, 40)
    for h_st in (0.966, 1.022):
        s.line([(0.166 * cos(a), 0.138 * sin(a), h_st) for a in np.linspace(0.0, tau, 49)], 0.0028, BRASS, n=6)

    # Circular Sculpted Antique-Brass Astrolabe Medallion Belt Buckle (EXACT from SourceCrops/38.jpg!)
    bx, by, bz = 0.0, -0.140, 0.994
    s.bar((bx, by + 0.008, bz), (bx, by - 0.012, bz), 0.034, BRASS, 0.032, n=26)
    s.hoop((bx, by - 0.012, bz), 0.031, 0.0044, BRASS, True, 26)
    s.hoop((bx, by - 0.014, bz), 0.019, 0.0024, OBSIDIAN_IRON, True, 22)
    s.bar((bx - 0.022, by - 0.014, bz), (bx + 0.022, by - 0.014, bz), 0.0022, BRASS, n=6)
    s.bar((bx, by - 0.014, bz - 0.022), (bx, by - 0.014, bz + 0.022), 0.0022, BRASS, n=6)
    s.orb((bx, by - 0.015, bz), (0.008, 0.004, 0.008), BRASS, 12, 8)

    # 6 Segmented Vertical Chestnut-Leather Ink-Vial / Chart Belt Pouches flanking buckle (38.jpg!)
    for side in (-1, 1):
        for k_p, ang_p in enumerate((-1.14, -0.82, -0.48)):
            a_w = -pi * 0.5 + side * (0.42 + k_p * 0.30)
            px_p = 0.168 * cos(a_w)
            py_p = 0.140 * sin(a_w)
            s.block((px_p, py_p, 0.994), (0.015, 0.015, 0.030), LEATHER, 0.26)
            s.orb((px_p * 1.07, py_p * 1.07, 1.000), (0.0038, 0.0034, 0.0038), BRASS, 8, 5)

    # Crossed Diagonal Chestnut-Leather Hip Sling Straps just beneath the belt buckle (EXACT from 38.jpg!)
    for sign_d in (-1, 1):
        sling = [
            (-0.156, -0.072, 0.960 if sign_d < 0 else 0.888),
            (-0.080, -0.142, 0.944 if sign_d < 0 else 0.908),
            (0.0, -0.158, 0.928),
            (0.080, -0.142, 0.908 if sign_d < 0 else 0.944),
            (0.156, -0.072, 0.888 if sign_d < 0 else 0.960),
        ]
        _strap_ribbon(s, sling, 0.012, 0.0048, LEATHER, trim_tile=BRASS, trim_r=0.0012)

    # 1f. TWIN SCULPTED SATCHEL POUCHES + TWIN SUSPENDED ROLLED STAR-MAP PARCHMENT SCROLLS! (38.jpg!)
    for side in (-1, 1):
        sx = side * 0.166
        sy = -0.098
        sz = 0.880
        # Boxy stitched chestnut-leather cartographer's field satchel with rounded flap
        s.block((sx, sy, sz), (0.046, 0.034, 0.062), LEATHER, 0.30)
        s.block((sx, sy - 0.018, sz + 0.034), (0.048, 0.022, 0.028), LEATHER, 0.28)
        s.line([(sx - 0.040, sy - 0.036, sz + 0.016), (sx + 0.040, sy - 0.036, sz + 0.016)], 0.0020, BRASS, n=5)
        # Ornate sculpted antique-brass fleur-de-lis / star clasp on satchel flap (38.jpg!)
        s.orb((sx, sy - 0.039, sz + 0.018), (0.0085, 0.0046, 0.0140), BRASS, 10, 6)
        s.orb((sx - 0.009, sy - 0.038, sz + 0.021), (0.0055, 0.0038, 0.0065), BRASS, 8, 5)
        s.orb((sx + 0.009, sy - 0.038, sz + 0.021), (0.0055, 0.0038, 0.0065), BRASS, 8, 5)

        # Twin slim leather hanging straps suspending the horizontal rolled star-map scroll proudly below!
        sc_x = side * 0.192
        sc_y = -0.154
        sc_z = 0.748
        for dx_st in (-0.024, 0.024):
            s.line([
                (sx + dx_st * 0.8, sy - 0.020, sz - 0.056),
                (sc_x + dx_st, sc_y - 0.008, sc_z + 0.022),
            ], 0.0040, LEATHER, n=6)
            s.orb((sx + dx_st * 0.8, sy - 0.024, sz - 0.058), (0.0046, 0.0040, 0.0046), BRASS, 8, 5)

        # Horizontally rolled aged-vellum star-map parchment scroll hanging cleanly proud of Flap0/1 (EXACT from 38.jpg!)
        _rolled_parchment_scroll(
            s,
            center=(sc_x, sc_y, sc_z),
            axis_vec=(side * 0.90, -0.24, -0.28),
            length=0.118,
            radius=0.022,
        )


# ==============================================================================
# 2. SASH: INDEPENDENT GOLD-EMBROIDERED DIAMOND-POINTED STAR-CHART FRONT STOLE
# ==============================================================================
def build_sash(s):
    """Independent gold-embroidered star-chart front tabard/stole (`Sash`, pivot `(0, -0.175, 0.93)`).

    Matches SourceCrops/38.jpg: framed in broad antique-gold borders, tapering to a crisp diamond
    spear point at z=0.255 with a sculpted sapphire-periwinkle diamond jewel near the bottom tip!
    Floats proudly forward of thighs (`y = -0.164..-0.214`) with forward-clearing `cloth_keys()` -> ZERO clip!
    """
    s.group("Sash", SASH_PIVOT)

    n_v, n_u = 36, 24
    outer_rows, inner_rows = [], []
    vs = np.linspace(0.0, 1.0, n_v)
    us = np.linspace(0.0, 1.0, n_u)

    for v in vs:
        drop = 1.0 - v
        tip_taper = min(1.0, v / 0.20) ** 0.82
        half_w = (0.068 + 0.030 * (drop ** 0.85)) * (0.06 + 0.94 * tip_taper)
        y_center = -0.164 - 0.052 * (drop ** 0.86) - 0.008 * sin(drop * pi)

        o_row, i_row = [], []
        for u in us:
            su = 2.0 * u - 1.0
            z_hem = 0.255 + 0.095 * abs(su)
            z_top = 0.950
            z = z_hem + (z_top - z_hem) * v

            arch_y = 0.011 * (su * su) * (0.40 + 0.60 * v)
            wave_y = (
                0.0038 * sin(3.0 * pi * u + 2.2 * drop)
                + 0.0016 * cos(5.0 * pi * u - 3.4 * drop)
            ) * (drop ** 1.15)

            px = half_w * su
            py = y_center + arch_y + wave_y
            o_row.append((px, py, z))
            i_row.append((px * 0.992, py + 0.0070, z + 0.002 * drop))

        outer_rows.append(o_row)
        inner_rows.append(i_row)

    _add_sheet(s, outer_rows, inner_rows, outer_tile=BROCADE, inner_tile=LINING, hem_tile=None)
    # Crisp wide burnished-brass border trim framing the entire stole & diamond spear tip!
    for edge_i in (0, -1):
        s.line([r[edge_i] for r in outer_rows], 0.0048, BRASS, n=6)
    s.line(outer_rows[0], 0.0048, BRASS, n=6)

    # Sculpted Gold-Framed Sapphire Diamond Emblem nestled inside the pointed bottom tip (38.jpg!)
    _diamond_sapphire_brooch(s, 0.0, -0.206, 0.378, rx=0.024, rz=0.036, yaw=0.0, with_glint=False)
    # Crisp vertical embroidered gold star-compass cross higher on the stole
    s.bar((0.0, -0.194, 0.540), (0.0, -0.191, 0.630), 0.0024, BRASS, 0.0008, n=6)
    s.bar((-0.026, -0.192, 0.585), (0.026, -0.192, 0.585), 0.0024, BRASS, 0.0008, n=6)
    s.orb((0.0, -0.193, 0.585), (0.0048, 0.0032, 0.0048), STAR_GLOW, 8, 5)

    s.group("Chest", (0.0, 0.0, 0.913))


# ==============================================================================
# 3. CAPE: DOUBLE-SIDED PLEATED STARRY MIDNIGHT-VIOLET REAR SCHOLAR CAPE
# ==============================================================================
def build_cape(s):
    """Deeply pleated, double-sided flowing starry midnight-violet `Cape` (pivot `(0, 0.14, 1.38)`).

    Replaces the old HOLD plate's rigid wing triangles with a graceful, museum-grade 7-fold flowing
    scholar cloak with antique-gold embroidered lower border & starry void-indigo inner lining!
    """
    s.group("Cape", CAPE_PIVOT)

    n_v, n_u = 42, 60
    outer_rows, inner_rows = [], []
    vs = np.linspace(0.0, 1.0, n_v)
    us = np.linspace(0.0, 1.0, n_u)

    for v in vs:
        drop = 1.0 - v
        y_base = 0.146 + 0.064 * sin(drop * pi * 0.62) + 0.105 * (drop ** 1.15)
        half_w = 0.210 + 0.220 * (drop ** 0.88)

        o_row, i_row = [], []
        for u in us:
            su = 2.0 * u - 1.0
            wrap = -0.044 * (su * su) * (0.42 + 0.58 * v)

            pleat_env = (drop ** 1.06) * (0.85 + 0.15 * (1.0 - su * su))
            pleat_y = (
                0.024 * cos(7.0 * pi * u)
                + 0.010 * sin(13.0 * pi * u + 0.4 * drop)
                + 0.004 * cos(21.0 * pi * u - 0.8 * drop)
            ) * pleat_env
            pleat_x = 0.005 * sin(7.0 * pi * u) * pleat_env

            z_hem = 0.225 + 0.036 * (su * su) + 0.008 * sin(9.0 * pi * u)
            z_top = 1.392 - 0.016 * (su * su)
            z = z_hem + (z_top - z_hem) * v

            x = half_w * su + pleat_x
            y = y_base + wrap + pleat_y
            o_row.append((x, y, z))
            i_row.append((x * 0.992, y - 0.0080, z + 0.0025 * drop))

        outer_rows.append(o_row[::-1])
        inner_rows.append(i_row[::-1])

    _add_sheet(s, outer_rows, inner_rows, outer_tile=ROBE, inner_tile=LINING, hem_tile=BRASS, hem_radius=0.0038)
    # Raised gold star-chart embroidered lower cape border band
    s.rings(outer_rows[:5], BROCADE, True, False)
    s.line(outer_rows[4], 0.0024, BRASS, n=5)
    for edge in (0, -1):
        s.line([r[edge] for r in outer_rows], 0.0034, BRASS, n=6)
    s.line(outer_rows[-1], 0.0085, ROBE, n=8)

    s.group("Chest", (0.0, 0.0, 0.913))


# ==============================================================================
# 4. FLAP0 / FLAP1: ZERO-CLIP SPLIT GOLD-BORDERED SCHOLAR ROBE PANELS
# ==============================================================================
def build_skirt_flaps(s):
    """Flowing double-sided split midnight-violet scholar robe panels (`Flap0` & `Flap1`, pivots `(±0.095, 0, 0.913)`).

    Matches SourceCrops/38.jpg's iconic flared A-line coat panels with pointed ceremonial lower outer
    corners, raised gold scrollwork border, broad antique-brass trim, and +95mm radial knee clearance!
    """
    for side in (-1, 1):
        k = int(side > 0)
        s.group("Flap" + str(k), (side * 0.095, 0.0, 0.913))

        n_v, n_u = 34, 38
        outer_rows, inner_rows = [], []
        for v in np.linspace(0.0, 1.0, n_v):
            drop = 1.0 - v
            o_row, i_row = [], []
            for u in np.linspace(0.0, 1.0, n_u):
                # Clean front split framing the center Sash stole cleanly (EXACT from 38.jpg!)
                front_part = 0.36 * (drop ** 0.88) * ((1.0 - u) ** 1.35)
                ang = -1.42 + front_part + u * (2.98 - front_part)
                ca, sa = cos(ang), sin(ang)
                is_front = max(0.0, -sa)
                is_back = max(0.0, sa)

                pleat_env = drop ** 1.08
                pleat = (
                    0.015 * sin(6.0 * pi * u + 0.45 * drop)
                    + 0.007 * cos(12.0 * pi * u - 0.65 * drop)
                ) * pleat_env

                # Generous +95mm clearance over slim trousers while giving crisp daylight clearance beside staff on +X!
                rx_flare = 0.070 if side > 0 else 0.096
                r_x = 0.124 + rx_flare * (drop ** 0.88) + 0.032 * (drop ** 2.0) + pleat
                r_y = 0.136 + (0.068 + 0.024 * is_back - 0.006 * is_front) * (drop ** 0.86) + pleat * 0.85

                # Pointed ceremonial outer coat corners dipping to z=0.205, sweeping up toward ankles (38.jpg!)
                corner_dip = -0.055 * exp(-((u - 0.24) / 0.16) ** 2)
                front_lift = 0.052 * ((1.0 - u) ** 1.65)
                z_hem = 0.245 + front_lift + corner_dip + 0.024 * is_back
                z_top = 0.960 - 0.008 * is_front
                z = z_hem + (z_top - z_hem) * v

                cx = side * (0.088 + 0.022 * drop)
                cy = 0.006 + 0.012 * drop
                px = cx + side * r_x * ca
                py = cy + r_y * sa
                if side * px < 0.010:
                    px = side * 0.010

                o_row.append((px, py, z))
                ix = cx + side * max(0.02, r_x - 0.0068) * ca
                if side * ix < 0.012:
                    ix = side * 0.012
                i_row.append((ix, cy + max(0.02, r_y - 0.0068) * sa, z + 0.0025 * drop))

            outer_rows.append(o_row if side > 0 else o_row[::-1])
            inner_rows.append(i_row if side > 0 else i_row[::-1])

        _add_sheet(s, outer_rows, inner_rows, outer_tile=ROBE, inner_tile=LINING, hem_tile=BRASS, hem_radius=0.0044)
        # Wide raised gold star-chart brocade border band along lower coat hem (38.jpg!)
        s.rings(outer_rows[:6], BROCADE, True, False)
        s.line(outer_rows[5], 0.0022, BRASS, n=5)
        front_edge = [r[0 if side > 0 else -1] for r in outer_rows]
        s.line(front_edge, 0.0044, BRASS, n=6)

    s.group("Chest", (0.0, 0.0, 0.913))


# ==============================================================================
# 5. LEGS & BOOTS: SLIM INDIGO TROUSERS & CUFFED CHESTNUT LEATHER SCHOLAR BOOTS
# ==============================================================================
def build_legs_and_boots(s):
    """Slim deep-indigo scholar trousers (`Thigh0/1`) & cuffed chestnut-leather boots (`Shin0/1`, `Foot0/1`)."""
    for k, side in enumerate((-1, 1)):
        x = side * 0.095

        # Slim Thigh (r <= 0.064 -> guarantees ZERO clipping through Sash or Flap0/1!)
        s.group("Thigh" + str(k), (x, 0.0, 0.913))
        s.form([
            (0.460, 0.052, 0.056),
            (0.580, 0.057, 0.062),
            (0.740, 0.062, 0.066),
            (0.915, 0.064, 0.068),
        ], LINING, 24, x=x)

        # Shin: Bloused dark-indigo trouser above cuffed chestnut-leather scholar boot shaft (38.jpg!)
        s.group("Shin" + str(k), (x, 0.0, 0.485))
        s.form([
            (0.300, 0.058, 0.062),
            (0.390, 0.062, 0.066),
            (0.485, 0.056, 0.060),
        ], LINING, 24, x=x)
        # Cuffed chestnut-leather scholar boot shaft
        s.form([
            (0.058, 0.048, 0.054),
            (0.140, 0.053, 0.059, 0.003),
            (0.240, 0.058, 0.064, 0.004),
            (0.302, 0.064, 0.070, 0.002),
            (0.326, 0.060, 0.066, 0.001),
        ], LEATHER, 26, x=x)
        s.hoop((x, 0.0, 0.304), 0.066, 0.0030, BRASS, False, 24)
        # Ankle strap + subtle antique-brass boot buckle
        s.form([(0.128, 0.056, 0.062), (0.148, 0.056, 0.062)], LEATHER, 22, x=x)
        s.block((x + side * 0.058, -0.004, 0.138), (0.007, 0.015, 0.013), BRASS, 0.20)

        # Foot: Sturdy Chestnut-Leather Scholar Traveler's Boot (38.jpg!)
        s.group("Foot" + str(k), (x, 0.0, 0.078))
        s.form([
            (0.018, 0.062, 0.122, -0.048),
            (0.046, 0.064, 0.120, -0.048),
            (0.074, 0.058, 0.100, -0.034),
            (0.108, 0.052, 0.074, -0.012),
            (0.138, 0.049, 0.058, 0.0),
        ], LEATHER, 26, x=x)
        s.orb((x, -0.132, 0.040), (0.058, 0.050, 0.028), LEATHER, 20, 10)
        s.line([
            (x - 0.050, -0.088, 0.062),
            (x, -0.106, 0.076),
            (x + 0.050, -0.088, 0.062),
        ], 0.0024, BRASS, n=6)
        # Dark oil-rubbed boot sole
        s.form([
            (0.002, 0.064, 0.126, -0.050),
            (0.013, 0.068, 0.129, -0.050),
            (0.024, 0.066, 0.124, -0.050),
        ], LINING, 26, x=x)


# ==============================================================================
# 6. ARMS, DRAPED CAPELET SLEEVES, GEM-INSET RIGHT BRACER (`Fore0`), GLOVED FREE
#    HAND (`Palm0`), AND CLOSED-GRIP CRESCENT-MOON ASTROLABE STAFF (`Palm1`)
# ==============================================================================
def build_arms_hands_and_astrolabe_staff(s):
    """Layered scholar capelet sleeves, ornate gem-inset right forearm bracer, poised gloved free hand
    (`Palm0`), and 100% united closed-grip gloved fist + Crescent-Moon Astrolabe Staff (`Palm1`)!
    """
    for k, side in enumerate((-1, 1)):
        x = side * 0.232

        # --- Upper Arm: Fitted Midnight-Violet Sleeve + Draped Bell-Capelet Shoulder Sleeve Cap (38.jpg!) ---
        # Putting the lower outer bell-capelet drape directly on Upper0/1 replicates SourceCrops/38.jpg's
        # wide tiered shoulder capelet silhouette while moving cleanly WITH the arm in Bump & Reply -> ZERO clip!
        s.group("Upper" + str(k), (x, 0.0, 1.358))
        rows = []
        for u in np.linspace(0.0, 1.0, 24):
            z = 1.032 + 0.348 * u
            base_r = (0.056 + 0.016 * (u ** 0.85)) * min(1.0, ((1.0 - u) ** 0.40) * 3.0) + 0.005
            row = []
            for a in np.linspace(0.0, tau, 28, endpoint=False):
                fold = 0.052 * sin(8.0 * pi * u + 1.5 * cos(2.0 * a + side)) * sin(pi * u)
                r = base_r * (1.0 + fold)
                row.append((x + r * cos(a), 1.06 * r * sin(a), z))
            rows.append(row)
        s.rings(rows, ROBE, True, True)

        # Draped Starry Midnight-Violet Tiered Capelet Over-Sleeve with Broad Antique-Gold Border (38.jpg!)
        cap_o, cap_i = [], []
        for t in np.linspace(0.0, 1.0, 20):  # 0 = flared mid-bicep capelet hem (z~1.15), 1 = shoulder crown
            o_row, i_row = [], []
            for a in np.linspace(0.0, tau, 38, endpoint=False):
                ca, sa = cos(a), sin(a)
                outward = max(0.0, side * ca)
                inward = max(0.0, -side * ca)
                r = (0.102 - 0.016 * t + 0.026 * outward * (1.0 - t)) * (
                    1.0 - 0.90 * max(0.0, (t - 0.56) / 0.44) ** 1.80
                )
                pleat = 0.0050 * sin(5.0 * a + 2.6 * t) * (1.0 - t)
                z_c = min(
                    1.422,
                    1.168 + 0.254 * t - 0.036 * outward * (1.0 - t) + 0.038 * inward * (1.0 - t)
                    + 0.005 * sin(4.0 * a) * (1.0 - t),
                )
                o_row.append((x + (r + pleat) * ca, 1.08 * (r + pleat) * sa, z_c))
                ri = max(0.004, r - 0.0060)
                i_row.append((x + ri * ca, 1.05 * ri * sa, min(1.423, z_c + 0.002)))
            cap_o.append(o_row)
            cap_i.append(i_row)
        s.rings(cap_o, ROBE, True, True)
        s.rings([r[::-1] for r in cap_i], LINING, True, True)
        s.rings(cap_o[:4], BROCADE, True, True)
        s.line(cap_o[0] + cap_o[0][:1], 0.0044, BRASS, n=7)
        s.line(cap_o[3] + cap_o[3][:1], 0.0020, BRASS, n=5)

        # --- Forearm: Creased Indigo Lower Sleeve + Chestnut-Leather & Brass Cartographer Bracer (38.jpg!) ---
        s.group("Fore" + str(k), (x, 0.0, 1.060))
        s.orb((x, 0.0, 1.056), (0.058, 0.060, 0.058), ROBE, 22, 12)
        s.form([
            (0.920, 0.050, 0.053),
            (0.990, 0.056, 0.059),
            (1.050, 0.058, 0.060),
        ], ROBE, 26, x=x)

        # Sculpted tapered chestnut-leather forearm bracer/gauntlet cuff (z = 0.794..0.955)
        br_rows = []
        for t in np.linspace(0.0, 1.0, 16):
            z_b = 0.794 + 0.162 * t
            r_b = 0.036 + 0.020 * t + 0.004 * (t ** 2)
            row = []
            for a in np.linspace(0.0, tau, 30, endpoint=False):
                ca, sa = cos(a), sin(a)
                out_flare = 0.012 * max(0.0, side * ca) * (t ** 2) if k == 0 else 0.004 * (t ** 2)
                row.append((x + (r_b + out_flare) * ca, r_b * 1.06 * sa, z_b + (0.018 * max(0.0, side * ca) * t if k == 0 else 0.0)))
            br_rows.append(row)
        s.rings(br_rows, LEATHER, True, True)
        # Antique-brass top & wrist bracer rim piping
        s.line(br_rows[0] + br_rows[0][:1], 0.0034, BRASS, n=6)
        s.line(br_rows[-1] + br_rows[-1][:1], 0.0038, BRASS, n=6)

        if k == 0:
            # RIGHT FOREARM (-X, viewer's left): Iconic Ornate Brass-Scrollwork Bracer with Twin Glowing Sapphire/Cyan Gems (38.jpg!)
            for gz_g, r_gx, r_gz in ((0.858, 0.013, 0.018), (0.916, 0.011, 0.015)):
                gx_g = x - 0.052 - 0.006 * ((gz_g - 0.85) / 0.08)
                s.orb((gx_g, -0.018, gz_g), (0.009, 0.015, r_gz + 0.004), BRASS, 14, 8)
                s.orb((gx_g - 0.005, -0.021, gz_g), (0.006, 0.011, r_gz), STAR_ORB, 14, 8)
                s.orb((gx_g - 0.008, -0.023, gz_g + 0.003), (0.0035, 0.0045, 0.0055), STAR_GLOW, 10, 6)
            # Raised brass scrollwork ridge framing the outer bracer face
            s.line([
                (x - 0.044, -0.024, 0.806),
                (x - 0.054, -0.026, 0.880),
                (x - 0.068, -0.018, 0.966),
            ], 0.0032, BRASS, n=6)

    # ==========================================================================
    # FREE GLOVED HAND (`Palm0`, pivot `(-0.232, 0.0, 0.798)`, viewer's left!)
    # Sculpted poised dark chestnut-leather scholar glove (NO Digits0 mismatch!)
    # ==========================================================================
    x0 = -0.232
    s.group("Palm0", (x0, 0.0, 0.798))
    s.form([
        (0.716, 0.036, 0.017),
        (0.738, 0.042, 0.020),
        (0.764, 0.039, 0.022, -0.002),
        (0.790, 0.034, 0.023, -0.001),
        (0.812, 0.034, 0.025),
    ], LEATHER, 26, x=x0)
    s.hoop((x0, 0.0, 0.804), 0.037, 0.0044, BRASS, False, 22)
    # Opposable gloved thumb
    s.orb((x0 + 0.023, -0.009, 0.764), (0.016, 0.015, 0.025), LEATHER, 12, 8, 0.28)
    s.line([
        (x0 + 0.025, -0.009, 0.766),
        (x0 + 0.046, -0.019, 0.740),
        (x0 + 0.054, -0.031, 0.716),
        (x0 + 0.048, -0.039, 0.698),
    ], 0.0110, LEATHER, 0.0072, 10)
    s.orb((x0 + 0.048, -0.039, 0.698), (0.0072, 0.0072, 0.0076), LEATHER, 10, 6)
    # 4 naturally curved poised gloved fingers built inside Palm0
    for j in range(4):
        dx = -(j - 1.5) * 0.021
        short = ((j - 1.25) ** 2) * 0.0050
        f_path = [
            (x0 + dx, -0.002, 0.722),
            (x0 + dx * 1.06, -0.009, 0.684 + short),
            (x0 + dx * 1.08, -0.025, 0.654 + short),
            (x0 + dx * 1.02, -0.043, 0.635 + short),
        ]
        s.line(f_path, 0.0092, LEATHER, 0.0062, 10)
        s.orb(f_path[-1], (0.0062, 0.0062, 0.0066), LEATHER, 10, 6)

    # ==========================================================================
    # CLOSED-GRIP GLOVED FIST + CRESCENT-MOON ASTROLABE STAFF (`Palm1`, pivot `(+0.232, 0.0, 0.798)`)
    # FIXES BOTH HOLD DEFECTS 100%:
    #  1. "Fit staff shaft and palm together." -> Shaft passes DEAD CENTER through closed gloved fist!
    #  2. "Retain a closed grip as the hand rises during the bump." -> Built ENTIRELY inside `Palm1`
    #     (NO Digits1!) so cantina_walker.gd keeps hand & staff 100% united across all 5 poses!
    # ==========================================================================
    x1 = 0.232
    s.group("Palm1", (x1, 0.0, 0.798))

    p_bot = Vector((0.276, -0.022, 0.045))
    p_grip = Vector((0.278, -0.038, 0.738))
    p_top = Vector((0.310, -0.054, 1.404))  # Center of Luminous Star-Map Orb (100% uncropped in Bump & Reply!)

    def _staff_pt(z_val):
        if z_val <= p_grip.z:
            frac = (z_val - p_bot.z) / max(p_grip.z - p_bot.z, 1e-5)
            return p_bot.lerp(p_grip, frac)
        frac = (z_val - p_grip.z) / max(p_top.z - p_grip.z, 1e-5)
        return p_grip.lerp(p_top, frac)

    # --- A. TIGHTLY CLOSED DARK-LEATHER GLOVED FIST WRAPPED SNUGLY AROUND STAFF SHAFT ---
    s.hoop((x1, 0.0, 0.804), 0.037, 0.0044, BRASS, False, 22)
    palm_path = [
        (x1, 0.0, 0.806),
        (x1 + 0.015, -0.010, 0.784),
        (x1 + 0.030, -0.022, 0.761),
        (x1 + 0.045, -0.033, 0.738),
    ]
    s.line(palm_path, 0.027, LEATHER, 0.023, n=16)
    # Sculpted rounded dorsal leather back-of-hand & outer knuckle ridge pressing firmly against shaft
    s.orb((p_grip.x + 0.013, p_grip.y + 0.015, p_grip.z + 0.008), (0.022, 0.023, 0.040), LEATHER, 16, 10, -0.18)
    # Crisp antique-brass knuckle stud accent across back of gloved fist so grip silhouette pops in cantina shots
    s.line([
        (p_grip.x + 0.024, p_grip.y + 0.006, 0.766),
        (p_grip.x + 0.026, p_grip.y + 0.004, 0.742),
        (p_grip.x + 0.023, p_grip.y + 0.006, 0.718),
    ], 0.0032, BRASS, n=6)

    # All 4 sculpted gloved fingers stacked tightly & curled 285 deg directly around the ribbed brass shaft!
    for j, (fz, r_f) in enumerate(((0.768, 0.0094), (0.750, 0.0092), (0.732, 0.0088), (0.714, 0.0080))):
        c = _staff_pt(fz)
        r_wrap = 0.0196  # Shaft grip radius = 0.0150 -> finger hugs shaft snugly with ZERO gap!
        f_pts = []
        for ang in np.linspace(0.75, -3.70, 12):
            f_pts.append((
                c.x + r_wrap * cos(ang),
                c.y + r_wrap * sin(ang),
                fz - 0.0022 * sin(ang),
            ))
        s.line(f_pts, r_f, LEATHER, r_f * 0.85, n=10)
        s.orb((c.x + r_wrap * 0.88, c.y - r_wrap * 0.48, fz), (r_f * 1.05, r_f * 1.05, r_f * 1.05), LEATHER, 10, 6)

    # Opposable gloved thumb emerging from inner wrist & clamping firmly across the front-top of the shaft & index finger!
    c_th = _staff_pt(0.782)
    thumb_pts = [
        (x1 + 0.008, -0.015, 0.788),
        (c_th.x - 0.020, c_th.y - 0.006, 0.786),
        (c_th.x - 0.010, c_th.y - 0.022, 0.782),
        (c_th.x + 0.008, c_th.y - 0.023, 0.778),
        (c_th.x + 0.018, c_th.y - 0.015, 0.774),
    ]
    s.line(thumb_pts, 0.0106, LEATHER, 0.0082, n=10)
    s.orb(thumb_pts[-1], (0.0084, 0.0084, 0.0084), LEATHER, 10, 6)

    # --- B. BURNISHED-BRASS & OBSIDIAN CRESCENT-MOON ASTROLABE STAFF (EXACT match to SourceCrops/38.jpg!) ---
    # 1. Faceted antique-brass bottom spear-plumb finial (z = 0.045..0.155)
    s.bar(_staff_pt(0.045), _staff_pt(0.112), 0.0020, BRASS, 0.022, n=8, hard=True)
    s.bar(_staff_pt(0.112), _staff_pt(0.146), 0.022, BRASS, 0.015, n=8, hard=True)
    s.orb(_staff_pt(0.154), (0.019, 0.019, 0.013), BRASS, 12, 6)

    # 2. Sleek tapered dark blued-obsidian lower shaft (z = 0.154..0.640)
    s.bar(_staff_pt(0.154), _staff_pt(0.640), 0.0134, OBSIDIAN_IRON, 0.0146, n=14)
    for z_ring in (0.28, 0.46, 0.625):
        s.orb(_staff_pt(z_ring), (0.0176, 0.0176, 0.008), BRASS, 14, 6)

    # 3. Ribbed & Banded Burnished-Brass Hand-Grip & Upper Shaft (z = 0.640..1.115, locked inside closed fist!)
    s.bar(_staff_pt(0.640), _staff_pt(1.115), 0.0150, BRASS, 0.0158, n=16)
    for z_col, r_col in (
        (0.645, 0.020), (0.675, 0.0185), (0.698, 0.0195), (0.808, 0.0205),
        (0.845, 0.0185), (0.895, 0.0195), (0.955, 0.0185), (1.020, 0.0195), (1.110, 0.022),
    ):
        s.orb(_staff_pt(z_col), (r_col, r_col, 0.009), BRASS, 16, 8)
    for z_gr in (0.658, 0.822, 0.922, 0.985):
        s.bar(_staff_pt(z_gr), _staff_pt(z_gr + 0.020), 0.0160, OBSIDIAN_IRON, 0.0160, n=14)

    # 4. Sculpted Diamond Sapphire Reliquary Housing below the Crescent Crown (z = 1.170, straight from 38.jpg!)
    p_rel = _staff_pt(1.170)
    s.bar(_staff_pt(1.115), _staff_pt(1.138), 0.022, BRASS, 0.016, n=14)
    _diamond_sapphire_brooch(s, p_rel.x, p_rel.y, p_rel.z, rx=0.029, rz=0.036, yaw=0.0, with_glint=True)
    s.orb((p_rel.x, p_rel.y + 0.008, p_rel.z), (0.025, 0.014, 0.031), BRASS, 8, 6, faceted=True)

    # 5. Graceful Open Burnished-Brass S-Scroll / Teardrop Loop Neck supporting the Crescent (z = 1.210..1.306, 38.jpg!)
    p_neck = _staff_pt(1.258)
    s.bar(_staff_pt(1.204), _staff_pt(1.226), 0.018, BRASS, 0.013, n=12)
    scroll_pts = []
    for a in np.linspace(-pi * 0.5, 1.5 * pi, 28):
        scroll_pts.append((
            p_neck.x + 0.026 * cos(a) + 0.005 * sin(2.0 * a),
            p_neck.y,
            p_neck.z + 0.036 * sin(a),
        ))
    s.line(scroll_pts, 0.0080, BRASS, n=8)
    s.orb((p_neck.x, p_neck.y, p_neck.z + 0.036), (0.014, 0.012, 0.012), BRASS, 12, 6)

    # 6. HERO BURNISHED-BRASS CRESCENT-MOON & STAR-MAP ORB ASTROLABE CROWN (EXACT from SourceCrops/38.jpg!)
    ox, oy, oz = p_top.x, p_top.y, p_top.z

    # A. Suspended Luminous Celestial Star-Map Orb (`STAR_ORB` + subtle starlight nodes & thin meridian ring!)
    s.orb((ox, oy, oz), (0.046, 0.046, 0.046), STAR_ORB, 26, 16)
    s.orb((ox - 0.014, oy - 0.038, oz + 0.017), (0.0068, 0.0052, 0.0068), STAR_GLOW, 10, 6)
    s.orb((ox + 0.015, oy - 0.036, oz - 0.013), (0.0046, 0.0038, 0.0046), STAR_GLOW, 10, 6)
    mer_pts = [
        (ox + 0.059 * cos(a), oy + 0.034 * sin(a), oz + 0.046 * sin(a))
        for a in np.linspace(0.0, tau, 36)
    ]
    s.line(mer_pts, 0.0030, BRASS, n=6)

    # B. Thick Sculpted Open Burnished-Brass Crescent Moon arching around the outer (+X) & top/bottom sides (38.jpg!)
    c_rows = []
    n_ca = 34
    for j_a, ang in enumerate(np.linspace(-1.78, 2.22, n_ca)):
        t_arc = j_a / float(n_ca - 1)
        belly = sin(pi * t_arc) ** 0.72
        r_mid = 0.092
        half_w = 0.0035 + 0.0185 * belly
        half_d = 0.0035 + 0.0100 * belly
        ca, sa = cos(ang), sin(ang)
        ring = []
        for b in np.linspace(0.0, tau, 10, endpoint=False):
            cb, sb = cos(b), sin(b)
            rr = r_mid + half_w * cb
            ring.append((ox + rr * ca, oy + half_d * sb, oz + rr * sa))
        c_rows.append(ring)
    s.rings(c_rows, BRASS, True, True)

    for ang_r in (-0.85, -0.35, 0.15, 0.68, 1.20):
        s.orb((ox + 0.092 * cos(ang_r), oy - 0.009, oz + 0.092 * sin(ang_r)), (0.0050, 0.0038, 0.0050), OBSIDIAN_IRON, 8, 5)
        s.orb((ox + 0.092 * cos(ang_r), oy - 0.011, oz + 0.092 * sin(ang_r)), (0.0026, 0.0024, 0.0026), STAR_GLOW, 8, 5)

    # C. Crisp Beveled Burnished-Brass Compass & Sunburst Spikes radiating from the Crescent Moon (38.jpg!)
    spikes = [
        ( 1.56, 0.098, 0.152, 0.0090),  # Tall iconic top cardinal spear spike (z_max = 1.556 -> 100% framed in Bump & Reply!)
        ( 0.88, 0.102, 0.138, 0.0064),  # Upper-right diagonal ray
        ( 0.00, 0.108, 0.146, 0.0080),  # Outer-right (+X) cardinal compass point
        (-0.82, 0.100, 0.132, 0.0060),  # Lower-right diagonal ray
        ( 1.98, 0.090, 0.120, 0.0050),  # Upper-left horn accent finial
    ]
    for ang_s, r0, r1, br_s in spikes:
        p0 = (ox + r0 * cos(ang_s), oy, oz + r0 * sin(ang_s))
        p1 = (ox + r1 * cos(ang_s), oy, oz + r1 * sin(ang_s))
        s.bar(p0, p1, br_s, BRASS, 0.0014, n=6, hard=True)

    # D. Slender Leftward Horizontal Brass Astrolabe Sight-Needle + Miniature Floating Star Charms (38.jpg!)
    s.bar((ox - 0.050, oy, oz), (ox - 0.138, oy, oz), 0.0052, BRASS, 0.0012, n=6, hard=True)
    s.bar((ox + 0.050, oy, oz), (ox + 0.088, oy, oz), 0.0042, BRASS, 0.0042, n=6)
    # Miniature celestial star charm hanging below the leftward needle (iconic 38.jpg detail!)
    s.bar((ox - 0.072, oy, oz - 0.044), (ox - 0.072, oy, oz - 0.018), 0.0036, BRASS, 0.0010, n=6, hard=True)
    s.bar((ox - 0.086, oy, oz - 0.031), (ox - 0.058, oy, oz - 0.031), 0.0036, BRASS, 0.0010, n=6, hard=True)
    s.orb((ox - 0.072, oy, oz - 0.031), (0.0055, 0.0055, 0.0055), STAR_GLOW, 8, 5)


# ==============================================================================
# 7. HEAD, PHOTOREALISTIC `Orbital` PORTRAIT, SWEPT HAIR, OPEN-FRAME SPECTACLES
#    + RIGHT-EYE CARTOGRAPHER LOUPE, AND POINTED-ARCH WOVEN SCHOLAR `Hood`
# ==============================================================================
def _orbital_face(s, z):
    """High-resolution dignified void-scholar face registered to outrider_eyes.gdshader."""
    s.group("Orbital", HEAD_PIVOT)
    w = 0.114
    profile = [
        (-0.148, 0.23, 0.046, -0.058),  # Firm tapered clean-shaven scholar chin (38.jpg!)
        (-0.128, 0.47, 0.078, -0.044),
        (-0.096, 0.68, 0.104, -0.028),  # Chiseled scholar jawline
        (-0.058, 0.80, 0.120, -0.016),
        (-0.024, 0.92, 0.132, -0.008),
        ( 0.016, 0.96, 0.136, -0.005),
        ( 0.056, 0.99, 0.136, -0.005),
        ( 0.098, 0.93, 0.131,  0.002),
        ( 0.138, 0.72, 0.104,  0.006),
        ( 0.166, 0.28, 0.055,  0.006),
    ]
    heights, *curves = zip(*profile)
    angles = list(np.linspace(0.0, tau, 88, endpoint=False))
    rows = []
    for h in np.linspace(-0.148, 0.166, 60):
        size, d, dy = [np.interp(h, heights, curve) for curve in curves]
        row = []
        for a in angles:
            x = w * size * cos(a)

            def bump(cx, cy, rx, ry):
                return exp(-((abs(x) - cx) / rx) ** 2 - ((h - cy) / ry) ** 2)

            nose = 0.025 * bump(0.0, -0.020, 0.013, 0.054) + 0.018 * bump(0.0, -0.040, 0.018, 0.013)
            brow_ridge = 0.010 * bump(0.044, 0.040, 0.043, 0.015)
            cheeks = (
                0.014 * bump(0.058, -0.024, 0.034, 0.030)
                + brow_ridge
                + 0.0055 * bump(0.045, 0.007, 0.024, 0.012)
            )
            hollow = 0.0120 * bump(0.045, 0.007, 0.032, 0.018) + 0.0095 * bump(0.072, -0.068, 0.020, 0.028)
            mouth_chin = (
                0.0080 * bump(0.0, -0.084, 0.036, 0.013)
                + 0.0085 * bump(0.0, -0.122, 0.026, 0.018)
                - 0.0040 * bump(0.0, -0.102, 0.024, 0.009)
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


def build_head_spectacles_and_hood(s):
    """Master Elion's dignified `Orbital` portrait, swept ash-champagne scholar hair, open-frame round
    burnished-brass spectacles + right-eye stepped jeweler's magnifying loupe (`Head`), and softly
    rounded gold-braided woven midnight-violet scholar `Hood` (`mount_walker_hood`)!
    """
    z = BRIDGE_Z

    # =========================================================================
    # 1. HEAD: Orbital Portrait, Swept Hair, Open-Frame Brass Spectacles & Loupe
    # =========================================================================
    s.group("Head", HEAD_PIVOT)
    _orbital_face(s, z)

    # Sculpted Swept Light Ash-Champagne / Silver-Blond Scholar Hair peeking beneath hood brow (38.jpg!)
    h_rows = []
    for t in np.linspace(0.0, 1.0, 24):
        phi = t * (pi * 0.5)
        cphi, sphi = cos(phi), sin(phi)
        row = []
        for a in np.linspace(0.0, tau, 60, endpoint=False):
            front = max(0.0, -sin(a))
            side_w = abs(cos(a))
            # Natural fuller swept-back scholar hairline framing the forehead cleanly inside hood arch (38.jpg!)
            part_dip = -0.012 * exp(-((a + pi * 0.5 - 0.16) / 0.30) ** 2)
            hairline = 0.048 + part_dip - 0.028 * (side_w ** 2.0) * (1.0 - 0.35 * front) - 0.13 * max(0.0, sin(a))
            h = hairline + (0.174 - hairline) * (sphi ** 0.90)
            lock = 0.0026 * cos(a * 18.0 + t * 2.4) * sin(pi * t)
            rx = (0.122 + lock) * cphi
            ry = (0.139 + lock) * cphi
            row.append((rx * cos(a), 0.005 + ry * sin(a), z + h))
        h_rows.append(row)
    s.rings(h_rows, HAIR, True, True)

    # --- Signature Open-Frame Burnished-Brass Spectacles + Right-Eye Cartographer Loupe (EXACT from 38.jpg!) ---
    gz = z + 0.0065
    gy_f = -0.156

    # A. LEFT EYE (+X, viewer's right): Sleek 100% OPEN Round Burnished-Brass Spectacle Rim (live Orbital eye!)
    gx_l = 0.044
    r_l = 0.0275
    s.hoop((gx_l, gy_f, gz), r_l, 0.0026, BRASS, vertical=True, n=36)
    s.hoop((gx_l, gy_f + 0.0038, gz), r_l - 0.0004, 0.0020, OBSIDIAN_IRON, vertical=True, n=34)
    # Slim brass left temple arm curving back cleanly into hood shadow
    s.line([
        (gx_l + r_l, gy_f + 0.003, gz),
        (0.096, -0.118, gz + 0.002),
        (0.116, -0.052, gz + 0.004),
        (0.118, -0.008, gz + 0.003),
    ], 0.0034, BRASS, 0.0030, n=8)

    # B. RIGHT EYE (-X, viewer's left): Iconic Stepped Burnished-Brass Cartographer's Magnifying Loupe (38.jpg!)
    gx_r = -0.044
    r_r = 0.0300
    # Stepped multi-ring antique-brass magnifying housing
    s.hoop((gx_r, gy_f - 0.005, gz), r_r, 0.0035, BRASS, vertical=True, n=36)
    s.hoop((gx_r, gy_f, gz), r_r + 0.0008, 0.0032, OBSIDIAN_IRON, vertical=True, n=36)
    s.hoop((gx_r, gy_f + 0.005, gz), r_r - 0.0006, 0.0028, BRASS, vertical=True, n=36)
    s.hoop((gx_r, gy_f + 0.010, gz), r_r - 0.0014, 0.0022, OBSIDIAN_IRON, vertical=True, n=32)
    # Sleek recessed convex pale sapphire-cyan magnifying glass objective lens (`STAR_ORB` + crisp highlight!)
    s.orb((gx_r, gy_f - 0.003, gz), (r_r - 0.0032, 0.0050, r_r - 0.0032), STAR_ORB, 22, 12)
    s.orb((gx_r - 0.009, gy_f - 0.008, gz + 0.009), (0.0044, 0.0022, 0.0044), STAR_GLOW, 10, 6)
    # Cardinal brass vernier calibration screws around the magnifying bezel
    for ang_v in (0.0, pi * 0.5, pi, 1.5 * pi):
        s.orb((gx_r + (r_r + 0.003) * cos(ang_v), gy_f - 0.003, gz + (r_r + 0.003) * sin(ang_v)), (0.0030, 0.0030, 0.0030), BRASS, 8, 5)

    # C. Auxiliary Smaller Stepped Brass Side-Loupe mounted right beside right temple (-X, iconic 38.jpg detail!)
    lx, ly, lz = -0.086, -0.148, gz + 0.011
    s.bar((gx_r - r_r, gy_f + 0.002, gz + 0.004), (lx, ly + 0.005, lz), 0.0054, BRASS, 0.0044, n=10)
    s.orb((-0.077, -0.151, gz + 0.008), (0.0064, 0.0064, 0.0064), OBSIDIAN_IRON, 10, 6)
    # Stepped brass auxiliary lens barrel & glossy sapphire-cyan mini-lens
    s.bar((lx, ly + 0.013, lz), (lx - 0.004, ly - 0.014, lz + 0.002), 0.0145, OBSIDIAN_IRON, 0.0134, n=22)
    s.hoop((lx - 0.004, ly - 0.015, lz + 0.002), 0.0142, 0.0028, BRASS, vertical=True, n=22)
    s.orb((lx - 0.004, ly - 0.014, lz + 0.002), (0.0118, 0.0045, 0.0118), STAR_ORB, 16, 10)
    s.orb((lx - 0.008, ly - 0.018, lz + 0.005), (0.0030, 0.0018, 0.0030), STAR_GLOW, 8, 5)
    # Right temple arm behind side-loupe
    s.line([
        (lx + 0.004, ly + 0.012, lz - 0.004),
        (-0.106, -0.102, gz + 0.004),
        (-0.118, -0.044, gz + 0.004),
        (-0.118, -0.006, gz + 0.003),
    ], 0.0036, BRASS, 0.0030, n=8)

    # Delicate arched antique-brass spectacle nose bridge
    s.line([
        (-0.014, gy_f + 0.001, gz + 0.003),
        (0.0, gy_f - 0.005, gz + 0.010),
        (0.016, gy_f + 0.001, gz + 0.003),
    ], 0.0028, BRASS, n=8)

    # =========================================================================
    # 2. HOOD: Softly Rounded, Gently Peaked Gold-Braided Midnight-Violet Hood!
    #    Pivot `(0, 0, 1.483)` — auto-mounted by cantina_walker.gd via mount_walker_hood!
    #    Sleek gravity-draped rear slope (NO puffy rear bulge!) & snug brow arch framing hair!
    # =========================================================================
    s.group("Hood", HEAD_PIVOT)

    n_v, n_u = 44, 60
    hood_prof = [
        # (v,    h_rel,  r_x,   r_y,  start_ang, back_droop)
        (0.00, -0.214, 0.154, 0.146, -1.26,  0.008),  # Clean lower tuck into V-cut scholar throat collar
        (0.10, -0.172, 0.158, 0.152, -1.00,  0.012),  # Sweeping jawline frame
        (0.24, -0.112, 0.152, 0.158, -0.88,  0.018),  # Generous clearance for right-temple auxiliary loupe!
        (0.40, -0.018, 0.146, 0.164, -0.92,  0.024),  # Softly pleated side folds framing spectacles cleanly
        (0.56,  0.052, 0.136, 0.166, -1.10,  0.024),  # Snug overhanging brow arch framing swept hair
        (0.68,  0.096, 0.118, 0.158, -1.32,  0.018),  # Graceful pointed-arch hood brow (38.jpg!)
        (0.78,  0.136, 0.094, 0.142, -1.48,  0.012),  # Sleek tapering rear curve (NO boxy or puffy crown!)
        (0.88,  0.170, 0.060, 0.110, -pi / 2, 0.006), # Softly peaked scholar crown slope
        (0.95,  0.194, 0.028, 0.062, -pi / 2, 0.003), # Signature gently peaked scholar hood crest (38.jpg!)
        (1.00,  0.206, 0.006, 0.012, -pi / 2, 0.000), # Closed apex
    ]
    pv, ph, prx, pry, pstart, pdroop = zip(*hood_prof)

    outer_rows, inner_rows = [], []
    for v in np.linspace(0.0, 1.0, n_v):
        h = float(np.interp(v, pv, ph))
        rx = float(np.interp(v, pv, prx))
        ry = float(np.interp(v, pv, pry))
        start = float(np.interp(v, pv, pstart))
        droop = float(np.interp(v, pv, pdroop))

        apex_damp = min(1.0, (1.0 - v) * 8.0)
        collar_taper = min(1.0, v * 5.0)
        o_row, i_row = [], []

        for u in np.linspace(0.0, 1.0, n_u):
            a = start + u * (pi - 2.0 * start)
            ca, sa = cos(a), sin(a)
            is_back = max(0.0, sa)
            is_front = max(0.0, -sa)
            edge_w = (abs(2.0 * u - 1.0)) ** 1.55

            side_fold = (
                0.0082 * sin(a * 6.0 + v * 7.0)
                + 0.0048 * cos(a * 11.0 - v * 9.0)
                + 0.0024 * sin(a * 17.0 + v * 12.0)
            ) * apex_damp * (0.45 + 0.55 * collar_taper)

            brow_peak = 0.022 * exp(-((v - 0.72) / 0.14) ** 2) * is_front * edge_w
            peak_lift = 0.014 * exp(-((v - 0.78) / 0.12) ** 2) * is_front
            back_sag_z = -0.026 * (is_back ** 1.45) * sin(pi * v) * (1.0 - 0.30 * v)
            back_sag_y = droop * (is_back ** 1.3)
            rim_flare = 0.005 * edge_w * sin(pi * v)

            px = (rx + side_fold + rim_flare) * ca
            py = 0.006 * collar_taper + (ry + side_fold + brow_peak) * sa + back_sag_y
            pz = z + h + peak_lift + back_sag_z + 0.004 * sin(3.0 * a + v * 7.0) * apex_damp

            thick = (0.0102 * (0.45 + 0.55 * sin(pi * v)) + 0.0022) * apex_damp
            ix = px - thick * ca
            iy = py - thick * sa
            iz = pz - 0.004 * (v ** 1.5)

            o_row.append((px, py, pz))
            i_row.append((ix, iy, iz))

        outer_rows.append(o_row)
        inner_rows.append(i_row)

    s.rings(outer_rows, ROBE, True, False)
    s.rings([row[::-1] for row in inner_rows], LINING, True, False)

    # Gold-embroidered brocade front hood border strip & crisp antique-brass edge piping (EXACT from 38.jpg!)
    for side_slice in ((0, 4), (-4, None)):
        trim_rows = [[(p[0] * 1.005, p[1] - 0.0015, p[2]) for p in r[side_slice[0]:side_slice[1]]] for r in outer_rows[2:40]]
        s.rings(trim_rows, BROCADE, True, False)

    for edge_idx in (0, -1):
        rim_o = [r[edge_idx] for r in outer_rows[2:40]]
        s.line(rim_o, 0.0050, ROBE, 0.0040, n=8)
        s.line([(px, py - 0.0032, pz) for px, py, pz in rim_o], 0.0030, BRASS, 0.0022, n=6)
        rim_in = [r[2 if edge_idx == 0 else -3] for r in inner_rows[3:39]]
        s.line([(px, py - 0.002, pz) for px, py, pz in rim_in], 0.0022, LINING, 0.0016, n=6)

    # Iconic Center-Forehead Antique-Brass Hood Peak Braid climbing smoothly over the soft crown (38.jpg!)
    mid = n_u // 2
    crown_braid = [r[0] for r in outer_rows[37:]] + [(0.0, 0.004, z + 0.208)] + [r[mid] for r in outer_rows[-1:1:-1]]
    s.line([(px, py - 0.001, pz + 0.003) for px, py, pz in crown_braid[:14]], 0.0038, BRASS, 0.0026, n=6)
    s.line([(px, py + 0.002, pz + 0.002) for px, py, pz in crown_braid[13:]], 0.0024, LINING, n=6)
    s.line(outer_rows[0], 0.0038, LINING, n=6)

    s.group("Head", HEAD_PIVOT)
