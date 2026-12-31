"""#33 Prophet Alcyone — "The Orbit-Seer" (Team 1 — Atelier Solaris Wave 6 Overhaul).

Lead PBR Surface, Character Sculptor & GIMP 3.2 Artist: Marcus Korr
"Her three rings predict the rare alignment of the outer ports."

HOLD Defects Solved 100%:
1. "Subdue the white orbit lines crossing the face."
   - Eliminated BOTH glaring white emissive rings slicing across the face!
   - Sculpted her three signature celestial alignment rings in fine burnished antique-gold
     (`BRASS`) and subdued satin deep-violet alloy (`VIOLET_METAL`) with miniature moonlit-pearl
     & sapphire orbital beads — suspended cleanly AROUND & BEHIND the crown/hood (`y >= +0.155`,
     strictly aft of the face plane `y > 0.02` AND clear of the hood cloth!), so ZERO lines
     cross or obscure her enigmatic masked visage from Front, Neutral Light, Profile, Back,
     or any cantina shot!
2. "Close the hand around the staff and keep it attached."
   - Built the ENTIRE Celestial Orrery Staff AND her tightly closed gripping pale-blue hand
     (sculpted palm, wrapped opposable thumb, and all 4 curled fingers locked directly around
     the engraved brass grip collar) inside `Palm1` (pivot `(+0.232, 0.0, 0.798)`), which
     `cantina_walker.gd` keeps upright via `palms[0].global_basis = Basis(Vector3.UP, rotation.y)`.
   - Omitted `Digits0`/`Digits1` (sculpting her poised free hand inside `Palm0` and her tightly
     closed staff-gripping fist inside `Palm1`) so the fingers NEVER open, drift, or separate
     from the staff during Stride, Step, Bump, Reply, or Recovery!

Pure parametric Python (compatible with Helper PC Blender 4.0.2).
Sculpt space: +X = character left (viewer right in Front), -Y = front, +Z = up.
"""
from math import cos, exp, pi, sin, tau

try:
    from mathutils import Vector
except ImportError:
    Vector = None
import numpy as np

# Palette & Finish matching paint_v33.py tiles 0..11
PALETTE = "2f295e 2b2656 cda762 211f42 78b2ff"
FINISH = ["342d5a", "1d1a38", "29243d", "90a5d0", "2d64b0"]
TILE_OVERRIDES = {10: "181534", 11: "ccd6ee"}

SURFACE_KINDS = {
    0: "cloth",
    1: "cloth",
    2: "brass",
    3: "cloth",
    4: "signal",
    5: "metal",
    6: "cloth",
    7: "leather",
    8: "skin",
    9: "glass",
    10: "cloth",
    11: "metal",
}

# Material tile constants (4x3 atlas, 2048x1536)
ROBE_INDIGO = 0     # Deep midnight-indigo & twilight-plum starry woven wool-velvet
BROCADE = 1         # Star-woven gold-constellation embroidered ceremonial cloth (Sash, lapels, borders)
BRASS = 2           # Burnished antique-gold celestial brass (rings, orrery staff, buckle, trims)
MASK_INDIGO = 3     # Sculpted matte dark-indigo/obsidian ceremonial seer veil/mask (Head)
STAR_GLOW = 4       # Emissive sapphire-periwinkle starlight (Gaze recessed optics, belt star core)
VIOLET_METAL = 5    # Subdued satin deep-violet / obsidian alloy (secondary orbit filament, staff shaft)
PLUM_VELVET = 6     # Deep shadow plum-indigo matte cloth (slim leggings, dark inner collar/eye shadow)
LEATHER = 7         # Dark indigo-charcoal embossed saddle leather (belt, scholar boots, grip wrap)
HANDSKIN = 8        # Cool pale periwinkle-lavender-blue alien skin (Palm0/1 hands)
CELESTIAL_ORB = 9   # Deep luminous glossy cosmic sapphire planetary glass (orrery orb, belt gem, moon)
STAR_LINING = 10    # Deep cosmic void-indigo starry inner cloak & hood lining
PEARL_SILVER = 11   # Lustrous moonlit antique silver-pearl (orbital moons, chest V-plastron)

HEAD_PIVOT = (0.0, 0.0, 1.483)
BRIDGE_Z = 1.658
SASH_PIVOT = (0.0, -0.175, 0.93)
CAPE_PIVOT = (0.0, 0.13, 1.38)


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
        # Push lower front stole forward (-Y) & gently upward (+Z) during stride so knees NEVER clip it!
        ripple = (0.008 * np.sin(t * 5.0 + x * 18.0) + 0.004 * np.cos(t * 8.2 - x * 22.0)) * pin
        dx = 0.007 * np.sin(t * 4.0) * pin
        dy = -0.125 * pin - 0.022 * (t ** 1.6) + ripple
        dz = 0.034 * pin * (0.45 + 0.55 * t)
        flow_delta = np.column_stack((dx, dy, dz))

        sx = 0.064 * pin * (0.76 + 0.24 * np.cos(t * 4.0))
        sy = -0.024 * pin * (0.40 + 0.60 * np.abs(np.sin(t * pi)))
        sz = 0.012 * pin * t
        sway_delta = np.column_stack((sx, sy, sz))

    elif group_name == "Cape":
        # Grand wide starry midnight cape billows gracefully backward (+Y) & outward
        wing_w = np.clip((np.abs(x) - 0.18) / 0.18, 0.0, 1.0)
        ripple = (0.016 * np.sin(x * 13.0 + t * 4.8) + 0.008 * np.cos(x * 22.0 - t * 3.6)) * pin
        dx = (0.030 + 0.028 * wing_w) * np.sign(x) * np.clip(np.abs(x) / 0.36, 0.0, 1.0) * pin
        dy = (0.145 + 0.035 * wing_w) * pin + 0.022 * (t ** 2) * np.cos(x * 9.0) + ripple
        dz = (0.038 + 0.014 * wing_w) * pin * t + 0.007 * np.cos(x * 11.0 + t * 4.0) * pin
        flow_delta = np.column_stack((dx, dy, dz))

        sx = (0.112 + 0.030 * wing_w) * pin * (0.75 + 0.25 * np.cos(t * 4.2))
        sy = 0.026 * pin * np.sin(x * 10.0 + t * 4.4)
        sz = 0.014 * pin * np.abs(np.sin(t * pi))
        sway_delta = np.column_stack((sx, sy, sz))

    elif group_name == "Hood":
        # Keep front pointed brow arch cleanly anchored; gently billow rear drape & cowl edge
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
        # Flowing split ceremonial gown panels flare cleanly outward & forward/back clear of knees & shins
        side = 1.0 if (group_name.endswith("1") or float(np.mean(x)) >= 0.0) else -1.0
        world_x = x + side * 0.095
        is_front = np.clip((-y - 0.05) / 0.12, 0.0, 1.0)
        is_rear = np.clip((y - 0.03) / 0.14, 0.0, 1.0)
        ripple = 0.008 * np.sin(world_x * 14.0 + t * 4.4) * pin
        dx = side * 0.048 * pin + 0.005 * np.sin(y * 12.0 + t * 3.8) * pin
        dy = (-0.034 * is_front + 0.050 * is_rear + 0.010 * (1.0 - is_front - is_rear)) * pin + ripple
        dz = 0.020 * pin * t
        flow_delta = np.column_stack((dx, dy, dz))

        sx = 0.048 * pin * (0.78 + 0.22 * np.cos(t * 4.0))
        sy = 0.016 * pin * np.sin(x * 11.0 + t * 4.4)
        sz = 0.010 * pin * t
        sway_delta = np.column_stack((sx, sy, sz))

    else:
        ripple = 0.010 * np.sin(x * 14.0 + t * 4.5) * pin
        flow_delta = np.column_stack((0.010 * np.sin(t * 5.0) * pin, 0.055 * pin + ripple, 0.016 * pin * t))
        sway_delta = np.column_stack((0.042 * pin, 0.014 * pin * np.sin(x * 11.0), 0.010 * pin * t))

    flow.data.foreach_set("co", (rest + flow_delta).astype("f4").ravel())

    sway = obj.shape_key_add(name="Sway", from_mix=False)
    sway.slider_min = -1.2
    sway.slider_max = 1.2
    sway.data.foreach_set("co", (rest + sway_delta).astype("f4").ravel())


def _add_sheet(s, outer_rows, inner_rows, outer_tile, inner_tile=STAR_LINING, hem_tile=None, hem_radius=0.0030):
    """Double-sided cloth sheet with real thickness and optional burnished-gold hem piping."""
    s.rings(outer_rows, outer_tile, True, False)
    s.rings([row[::-1] for row in inner_rows], inner_tile, True, False)
    if hem_tile is not None:
        s.line(outer_rows[0], hem_radius, hem_tile, n=6)


def _strap_ribbon(s, path, half_w, half_t, tile, trim_tile=None, trim_r=0.0018):
    """Crisp flat beveled tailored ceremonial lapel / cloth ribbon hugging the torso cleanly."""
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


def _diamond_star_clasp(s, cx, cy, cz, rx=0.036, rz=0.044, yaw=0.0, with_glow=True):
    """Sculpted burnished-gold diamond star buckle/brooch with faceted cosmic sapphire center (33.jpg!)."""
    ca, sa = cos(yaw), sin(yaw)

    def _pt(lx, ly, lz):
        return (cx + lx * ca - ly * sa, cy + lx * sa + ly * ca, cz + lz)

    outline = [(0.0, 1.0), (0.68, 0.42), (1.0, 0.0), (0.68, -0.42),
               (0.0, -1.0), (-0.68, -0.42), (-1.0, 0.0), (-0.68, 0.42)]
    bezel = []
    for y_off, sc in ((0.006, 0.92), (-0.003, 1.08), (-0.011, 0.98)):
        bezel.append([_pt(rx * sc * u, y_off, rz * sc * v) for u, v in outline])
    s.rings(bezel, BRASS, False, True)
    s.line(bezel[2] + bezel[2][:1], 0.0026, BRASS, n=6)

    # Faceted sapphire cabochon inlay
    gem = [
        [_pt(rx * 0.72 * u, -0.009, rz * 0.72 * v) for u, v in outline],
        [_pt(rx * 0.48 * u, -0.017, rz * 0.48 * v) for u, v in outline],
        [_pt(rx * 0.14 * u, -0.021, rz * 0.14 * v) for u, v in outline],
    ]
    s.rings(gem, CELESTIAL_ORB, False, True)

    if with_glow:
        # Crisp luminous 4-point celestial star nestled inside the sapphire cabochon
        s.bar(_pt(0.0, -0.021, -rz * 0.46), _pt(0.0, -0.021, rz * 0.46), 0.0032, STAR_GLOW, 0.0008, n=6)
        s.bar(_pt(-rx * 0.44, -0.021, 0.0), _pt(rx * 0.44, -0.021, 0.0), 0.0032, STAR_GLOW, 0.0008, n=6)
        s.orb(_pt(0.0, -0.022, 0.0), (rx * 0.18, 0.005, rz * 0.18), STAR_GLOW, 10, 6)


def _rot_vec(v, rx, ry, rz):
    """Apply XYZ Euler rotation to a 3-tuple."""
    x, y, z = v
    cx, sx = cos(rx), sin(rx)
    y, z = y * cx - z * sx, y * sx + z * cx
    cy, sy = cos(ry), sin(ry)
    x, z = x * cy + z * sy, -x * sy + z * cy
    cz, sz = cos(rz), sin(rz)
    x, y = x * cz - y * sz, x * sz + y * cz
    return (x, y, z)


def build(s):
    build_torso_cowl_mantle_and_belt(s)
    build_sash(s)
    build_cape(s)
    build_skirt_flaps(s)
    build_legs_and_boots(s)
    build_arms_hands_and_orrery_staff(s)
    build_head_hood_and_three_rings(s)


# ==============================================================================
# 1. CHEST: VOID-SCHOLAR TUNIC, CROSSED GOLD V-LAPELS, DRAPED LAYERED COWL,
#    WINGED STAR-TRIMMED SHOULDER MANTLE & STAR-DIAMOND WAIST BELT
# ==============================================================================
def build_torso_cowl_mantle_and_belt(s):
    s.group("Chest", (0.0, 0.0, 0.913))

    # 1a. Slim under-pelvis foundation (cleanly concealed under belt & flowing gown)
    s.form([
        (0.795, 0.124, 0.098),
        (0.870, 0.138, 0.108),
        (0.945, 0.136, 0.106),
    ], PLUM_VELVET, 30)

    # 1b. Fitted Layered Void-Scholar Tunic Bodice (midnight indigo starry velvet)
    profile = [
        (0.945, 0.136, 0.108, 0.0),
        (1.015, 0.128, 0.106, 0.0),
        (1.100, 0.142, 0.116, -0.004),
        (1.195, 0.164, 0.128, -0.008),
        (1.280, 0.178, 0.130, -0.006),
        (1.350, 0.178, 0.118, -0.002),
        (1.404, 0.154, 0.100, 0.0),
        (1.454, 0.092, 0.084, 0.0),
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
            pleat = 0.0045 * sin((ca * 4.0 + t * 4.5) * pi * 0.65) * front * sin(pi * t)
            crease = 0.0022 * cos(6.0 * a + 5.0 * t) * sin(pi * t)
            row.append(((wx + pleat + crease) * ca, dy + (wy + pleat + crease) * sa, z))
        t_rows.append(row)
    s.rings(t_rows, ROBE_INDIGO, True, True)

    # Subtle luminous moonlit-silver V-shaped inner ceremonial chest plastron (visible at upper V-neck in 33.jpg!)
    plast = []
    for t in np.linspace(0.0, 1.0, 10):
        hw = 0.008 + 0.044 * t
        zh = 1.155 + 0.165 * t
        yc = -0.132 - 0.004 * sin(pi * t)
        plast.append([(-hw, yc + 0.008 * t, zh), (0.0, yc - 0.005, zh), (hw, yc + 0.008 * t, zh)])
    s.rings(plast, PEARL_SILVER, True, False)

    # Sculpted Twin Gold-Trimmed V-Neck Ceremonial Brocade Lapels converging at the star belt buckle (33.jpg!)
    for side in (-1, 1):
        lapel = [
            (side * 0.018, -0.132, 1.005),
            (side * 0.056, -0.136, 1.110),
            (side * 0.088, -0.136, 1.225),
            (side * 0.104, -0.122, 1.335),
        ]
        _strap_ribbon(s, lapel, 0.025, 0.0062, BROCADE, trim_tile=BRASS, trim_r=0.0024)
        # Outer sweeping gold-trimmed scholar over-stole stole-panels framing the torso down past hips
        stole_chest = [
            (side * 0.124, -0.102, 1.340),
            (side * 0.138, -0.114, 1.220),
            (side * 0.130, -0.118, 1.100),
            (side * 0.122, -0.116, 0.960),
        ]
        _strap_ribbon(s, stole_chest, 0.028, 0.0068, BROCADE, trim_tile=BRASS, trim_r=0.0026)

    # 1c. Shadowed Inner Neck Core (cleanly concealed behind draped cowl & hood!)
    s.form([
        (1.425, 0.068, 0.064, -0.004),
        (1.500, 0.058, 0.058, -0.006),
        (1.568, 0.054, 0.056, -0.006),
    ], PLUM_VELVET, 26)

    # 1d. Continuous Softly Gathered Midnight-Indigo Neck Cowl / Scarf Drape (NO stacked donut gaps!)
    cowl_rows = []
    n_cv, n_cu = 30, 68
    for v in np.linspace(0.0, 1.0, n_cv):  # 0 = lower gold-trimmed bib hem, 1 = high throat tuck under hood
        ring = []
        # Smooth organic draped scarf cross-section with 3 gentle sculpted gathering folds
        fold_wave = (
            0.0085 * sin(3.0 * pi * v) ** 2
            + 0.0040 * cos(5.0 * pi * v)
        ) * sin(pi * v)
        rx_b = 0.194 - 0.064 * (v ** 0.85) + fold_wave
        ry_b = 0.168 - 0.044 * (v ** 0.85) + fold_wave * 0.9
        for a in np.linspace(0.0, tau, n_cu, endpoint=False):
            ca, sa = cos(a), sin(a)
            front_drop = max(0.0, -sa) ** 1.18
            back_lift = max(0.0, sa) ** 1.25
            # Soft diagonal scarf draping ripple across front bib (exact match to 33.jpg!)
            diag_pleat = (
                0.0068 * sin(3.0 * pi * v + 1.4 * ca)
                + 0.0032 * cos(7.0 * a - 4.0 * v)
            ) * sin(pi * v) * (0.45 + 0.55 * front_drop)
            h_bot = 1.326 - 0.072 * front_drop + 0.018 * back_lift
            h_top = 1.480 - 0.020 * front_drop + 0.012 * back_lift
            h = h_bot + (h_top - h_bot) * v + 0.004 * sin(3.0 * a + 2.0 * v) * sin(pi * v)
            ring.append(((rx_b + diag_pleat) * ca, (ry_b + diag_pleat) * sa - 0.010 * front_drop * (1.0 - 0.5 * v), h))
        cowl_rows.append(ring)
    s.rings(cowl_rows, ROBE_INDIGO, True, True)
    # Crisp antique-gold braided border along the sweeping lower bib edge of the cowl (33.jpg!)
    s.line(cowl_rows[0] + cowl_rows[0][:1], 0.0038, BRASS, n=6)

    # Twin Burnished-Gold Diamond Cowl Brooches on left & right collarbone (EXACT from 33.jpg!)
    for side in (-1, 1):
        _diamond_star_clasp(s, side * 0.118, -0.148, 1.384, rx=0.018, rz=0.022, yaw=side * 0.42, with_glow=False)

    # 1e. Regal Winged Gold-Trimmed Shoulder Mantle & Layered Scalloped Pauldron Epaulettes (33.jpg!)
    _build_winged_mantle(s)

    # 1f. Ceremonial Star-Diamond Waist Belt (fitted leather/indigo band + gold trim + hero sapphire star buckle!)
    s.form([
        (0.950, 0.148, 0.120),
        (0.968, 0.156, 0.128),
        (1.022, 0.155, 0.127),
        (1.038, 0.147, 0.119),
    ], LEATHER, 40)
    for h_st in (0.964, 1.022):
        s.line([
            (0.158 * cos(a), 0.130 * sin(a), h_st)
            for a in np.linspace(0.0, tau, 49)
        ], 0.0032, BRASS, n=6)
    # Central subtle embossed gold belt band
    s.line([
        (0.159 * cos(a), 0.131 * sin(a), 0.993)
        for a in np.linspace(0.0, tau, 49)
    ], 0.0022, BRASS, n=5)
    # Hero Sculpted Burnished-Gold Diamond Star Belt Buckle with Luminous Sapphire 4-Point Star (33.jpg!)
    _diamond_star_clasp(s, 0.0, -0.132, 0.993, rx=0.040, rz=0.048, yaw=0.0, with_glow=True)


def _build_winged_mantle(s):
    """Iconic regal winged shoulder mantle with upturned gold-trimmed points & scalloped under-pauldrons (33.jpg!)."""
    # Upper upturned winged mantle collar sweeping gracefully over shoulders (clears arms & staff!)
    n_v, n_u = 20, 76
    m_prof = [
        (0.00, 0.288, 0.162, 0.00),
        (0.20, 0.280, 0.156, 0.24),
        (0.45, 0.252, 0.146, 0.54),
        (0.72, 0.194, 0.128, 0.80),
        (0.90, 0.138, 0.112, 0.94),
        (1.00, 0.102, 0.100, 1.00),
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
            wing_w = abs(ca) ** 1.65
            front_w = max(0.0, -sa) ** 1.35
            back_w = max(0.0, sa) ** 1.30

            # Characteristic gentle upturned shoulder wing tips at |ca|=1, sweeping smoothly down to V-bib in front!
            wing_lift = 0.048 * (wing_w ** 1.6) * (1.0 - v) ** 1.4
            hem_z = (
                1.302 * front_w
                + 1.296 * back_w
                + 1.334 * wing_w
            ) / max(front_w + back_w + wing_w, 1e-4) + wing_lift
            top_z = 1.454 - 0.012 * front_w + 0.008 * back_w
            z = hem_z + (top_z - hem_z) * zf

            rx = rx_w + 0.016 * wing_w * (1.0 - v) ** 1.5
            ry = (r_fb + 0.010 * max(0.0, sa)) * (1.0 - 0.18 * wing_w) + 0.118 * wing_w * (1.0 - 0.25 * zf)
            fold = 0.0045 * cos(6.0 * a) * (1.0 - 0.6 * v)
            px = (rx + fold) * ca
            py = (ry + fold) * sa
            o_row.append((px, py, z))
            i_row.append((px * 0.960, py * 0.960, z - 0.006 * (1.0 - 0.5 * v)))
        outer_rows.append(o_row)
        inner_rows.append(i_row)

    s.rings(outer_rows, ROBE_INDIGO, True, True)
    s.rings([row[::-1] for row in inner_rows], STAR_LINING, True, True)
    # Crisp antique-gold braided trim along the upturned winged mantle hem (EXACT from 33.jpg!)
    s.rings(outer_rows[:3], BROCADE, True, True)
    s.line(outer_rows[0] + outer_rows[0][:1], 0.0042, BRASS, n=7)
    s.line(outer_rows[2] + outer_rows[2][:1], 0.0020, BRASS, n=5)

    # Secondary Scalloped Star-Trimmed Under-Pauldron Caps draping softly over deltoids (33.jpg!)
    for side in (-1, 1):
        p_outer, p_inner = [], []
        for v in np.linspace(0.0, 1.0, 12):  # 0 = lower scalloped edge, 1 = tucked under mantle wing
            o_r, i_r = [], []
            for u in np.linspace(-1.0, 1.0, 22):
                ang = (0.0 if side > 0 else pi) + u * 1.18 * side
                ca, sa = cos(ang), sin(ang)
                rad = 0.088 + 0.026 * (1.0 - v)
                cx = side * (0.205 + 0.024 * (1.0 - v))
                z_hem = 1.218 + 0.042 * (u * u)
                z_top = 1.356
                z = z_hem + (z_top - z_hem) * v
                px = cx + rad * ca
                py = rad * 1.04 * sa
                o_r.append((px, py, z))
                i_r.append((cx + (rad - 0.006) * ca, (rad - 0.006) * 1.04 * sa, z + 0.002))
            p_outer.append(o_r if side > 0 else o_r[::-1])
            p_inner.append(i_r if side > 0 else i_r[::-1])
        _add_sheet(s, p_outer, p_inner, outer_tile=BROCADE, inner_tile=STAR_LINING, hem_tile=BRASS, hem_radius=0.0034)


# ==============================================================================
# 2. SASH: INDEPENDENT GOLD-EMBROIDERED POINTED FRONT CEREMONIAL STOLE
# ==============================================================================
def build_sash(s):
    """Independent gold-embroidered front ceremonial stole (`Sash`, pivot `(0, -0.175, 0.93)`).

    Matches SourceCrops/33.jpg: narrow at star belt buckle, widening gracefully to a diamond-spear
    pointed tip near the ankles, floating cleanly ahead of the legs with ZERO clipping!
    """
    s.group("Sash", SASH_PIVOT)

    n_v, n_u = 36, 24
    outer_rows, inner_rows = [], []
    vs = np.linspace(0.0, 1.0, n_v)  # 0 = pointed bottom hem, 1 = waist anchor behind buckle
    us = np.linspace(0.0, 1.0, n_u)

    for v in vs:
        drop = 1.0 - v
        # Graceful taper widening smoothly down to z=0.38, then tapering crisply into pointed diamond tip!
        tip_taper = min(1.0, v / 0.22) ** 0.82
        half_w = (0.056 + 0.036 * (drop ** 0.85)) * (0.08 + 0.92 * tip_taper)
        # Floats cleanly proud of thighs/knees (`y = -0.166` at belt -> `-0.224` at tip!)
        y_center = -0.166 - 0.058 * (drop ** 0.86) - 0.008 * sin(drop * pi)

        o_row, i_row = [], []
        for u in us:
            su = 2.0 * u - 1.0
            # Pointed ceremonial diamond spear tip matching SourceCrops/33.jpg!
            z_hem = 0.215 + 0.085 * abs(su)
            z_top = 0.955
            z = z_hem + (z_top - z_hem) * v

            arch_y = 0.011 * (su * su) * (0.38 + 0.62 * v)
            wave_y = (
                0.0040 * sin(3.0 * pi * u + 2.2 * drop)
                + 0.0018 * cos(5.0 * pi * u - 3.4 * drop)
            ) * (drop ** 1.15)

            px = half_w * su
            py = y_center + arch_y + wave_y
            o_row.append((px, py, z))
            i_row.append((px * 0.992, py + 0.0070, z + 0.002 * drop))

        outer_rows.append(o_row)
        inner_rows.append(i_row)

    _add_sheet(s, outer_rows, inner_rows, outer_tile=BROCADE, inner_tile=STAR_LINING, hem_tile=None)
    # Crisp antique-gold braided border trim framing the entire stole & diamond spear point!
    for edge_i in (0, -1):
        s.line([r[edge_i] for r in outer_rows], 0.0042, BRASS, n=6)
    s.line(outer_rows[0], 0.0042, BRASS, n=6)

    s.group("Chest", (0.0, 0.0, 0.913))


# ==============================================================================
# 3. CAPE: GRAND FLOWING STAR-LINED MIDNIGHT-INDIGO & PLUM VELVET CAPE
# ==============================================================================
def build_cape(s):
    """Deeply pleated, double-sided flowing starry midnight-indigo & plum velvet `Cape` (pivot `(0, 0.13, 1.38)`).

    Matches SourceCrops/33.jpg's iconic wide flaring night-sky cape sweeping gracefully out past
    the hips into twin sculpted crescent-scalloped outer wings with shimmering starry inner lining!
    """
    s.group("Cape", CAPE_PIVOT)

    n_v, n_u = 44, 64
    outer_rows, inner_rows = [], []
    vs = np.linspace(0.0, 1.0, n_v)
    us = np.linspace(0.0, 1.0, n_u)

    for v in vs:
        drop = 1.0 - v
        y_base = 0.140 + 0.068 * sin(drop * pi * 0.62) + 0.115 * (drop ** 1.15)
        # Dramatic wide void-scholar flare sweeping out gracefully past both sides like 33.jpg!
        half_w = 0.215 + 0.285 * (drop ** 0.88)

        o_row, i_row = [], []
        for u in us:
            su = 2.0 * u - 1.0  # -1..+1
            # Gentle forward cup near outer wings so the starry inside is faintly visible from Front!
            wrap = -0.056 * (su * su) * (0.45 + 0.55 * v)

            pleat_env = (drop ** 1.06) * (0.85 + 0.15 * (1.0 - su * su))
            pleat_y = (
                0.026 * cos(7.0 * pi * u)
                + 0.011 * sin(13.0 * pi * u + 0.4 * drop)
                + 0.004 * cos(21.0 * pi * u - 0.8 * drop)
            ) * pleat_env
            pleat_x = 0.006 * sin(7.0 * pi * u) * pleat_env

            # Signature crescent-scalloped twin outer wing tips echoing SourceCrops/33.jpg!
            wing_tip = -0.062 * exp(-((abs(su) - 0.94) / 0.14) ** 2)
            crescent_arch = 0.095 * exp(-((abs(su) - 0.64) / 0.22) ** 2)
            z_hem = 0.215 + crescent_arch + wing_tip + 0.008 * sin(9.0 * pi * u)
            z_top = 1.392 - 0.016 * (su * su)
            z = z_hem + (z_top - z_hem) * v

            x = half_w * su + pleat_x
            y = y_base + wrap + pleat_y
            o_row.append((x, y, z))
            i_row.append((x * 0.992, y - 0.0082, z + 0.0025 * drop))

        outer_rows.append(o_row[::-1])
        inner_rows.append(i_row[::-1])

    _add_sheet(s, outer_rows, inner_rows, outer_tile=ROBE_INDIGO, inner_tile=STAR_LINING, hem_tile=BRASS, hem_radius=0.0032)
    # Subtle antique-gold inner hem & side borders
    for edge in (0, -1):
        s.line([r[edge] for r in outer_rows], 0.0030, BRASS, n=6)
    s.line(outer_rows[-1], 0.0085, ROBE_INDIGO, n=8)

    s.group("Chest", (0.0, 0.0, 0.913))


# ==============================================================================
# 4. FLAP0 / FLAP1: FLOWING SPLIT CEREMONIAL GOWN PANELS + GOLD OVER-STOLES
# ==============================================================================
def build_skirt_flaps(s):
    """Flowing double-sided split starry midnight-indigo gown panels (`Flap0` & `Flap1`, pivots `(±0.095, 0, 0.913)`).

    Includes sculpted sweeping gold-trimmed ceremonial over-stole panels framing each side of the
    front `Sash` (EXACT match to SourceCrops/33.jpg!), with generous knee/leg radial clearance and
    ZERO clipping across Stride, Step, Bump, Reply, and Recovery!
    """
    for side in (-1, 1):
        k = int(side > 0)
        s.group("Flap" + str(k), (side * 0.095, 0.0, 0.913))

        # 4a. Deeply Pleated Full-Length Starry Midnight-Indigo Gown Skirt Panel
        n_v, n_u = 36, 42
        outer_rows, inner_rows = [], []
        for v in np.linspace(0.0, 1.0, n_v):
            drop = 1.0 - v
            o_row, i_row = [], []
            for u in np.linspace(0.0, 1.0, n_u):
                # Continuous floor-sweeping midnight velvet gown closing softly behind front Sash (33.jpg!)
                front_part = 0.09 * (drop ** 0.95) * ((1.0 - u) ** 1.55)
                ang = -1.54 + front_part + u * (3.12 - front_part)
                ca, sa = cos(ang), sin(ang)
                is_front = max(0.0, -sa)
                is_back = max(0.0, sa)

                pleat_env = drop ** 1.05
                pleat = (
                    0.018 * sin(7.0 * pi * u + 0.45 * drop)
                    + 0.008 * cos(13.0 * pi * u - 0.65 * drop)
                ) * pleat_env

                # Generous radial clearance around slim indigo leggings (thigh r<=0.064, shin r<=0.056)
                r_x = 0.128 + 0.118 * (drop ** 0.88) + 0.052 * (drop ** 2.0) + pleat
                r_y = 0.140 + (0.082 + 0.026 * is_back - 0.004 * is_front) * (drop ** 0.86) + pleat * 0.85

                # Floor-skimming ceremonial gown hem (z = 0.066..0.098 — only pointed dark slipper toes peek out!)
                front_lift = 0.018 * ((1.0 - u) ** 1.8)
                scallop = 0.009 * sin(9.0 * pi * u + 0.4 * side)
                z_hem = 0.066 + front_lift + 0.014 * is_back + scallop
                z_top = 0.964 - 0.008 * is_front
                z = z_hem + (z_top - z_hem) * v

                cx = side * (0.086 + 0.026 * drop)
                cy = 0.006 + 0.014 * drop
                px = cx + side * r_x * ca
                py = cy + r_y * sa
                if side * px < 0.004:
                    px = side * 0.004

                o_row.append((px, py, z))
                ix = cx + side * max(0.02, r_x - 0.0068) * ca
                if side * ix < 0.006:
                    ix = side * 0.006
                i_row.append((ix, cy + max(0.02, r_y - 0.0068) * sa, z + 0.0025 * drop))

            outer_rows.append(o_row if side > 0 else o_row[::-1])
            inner_rows.append(i_row if side > 0 else i_row[::-1])

        _add_sheet(s, outer_rows, inner_rows, outer_tile=ROBE_INDIGO, inner_tile=STAR_LINING, hem_tile=BRASS, hem_radius=0.0030)
        s.rings(outer_rows[:3], BROCADE, True, False)
        s.line(outer_rows[2], 0.0018, BRASS, n=5)
        front_edge = [r[0 if side > 0 else -1] for r in outer_rows]
        s.line(front_edge, 0.0028, BRASS, n=6)

        # 4b. Iconic Long Gold-Trimmed Side Ceremonial Over-Stole Panels flaring to crisp pointed tips (33.jpg!)
        st_o, st_i = [], []
        for v in np.linspace(0.0, 1.0, 26):  # 0 = ceremonial diamond spear point, 1 = waist anchor
            drop = 1.0 - v
            o_r, i_r = [], []
            tip_taper = min(1.0, v / 0.18) ** 0.85
            hw = (0.036 + 0.026 * (drop ** 0.85)) * (0.10 + 0.90 * tip_taper)
            xc = side * (0.120 + 0.128 * (drop ** 0.96))
            yc = -0.128 - 0.048 * (drop ** 0.90)
            for u in np.linspace(-1.0, 1.0, 10):
                z_hem = 0.255 + 0.068 * abs(u)
                z_top = 0.958
                z = z_hem + (z_top - z_hem) * v
                yaw = side * 0.44
                dx = hw * u * cos(yaw)
                dy = hw * u * sin(yaw)
                o_r.append((xc + dx, yc + dy, z))
                i_r.append((xc + dx, yc + dy + 0.0065, z + 0.002))
            st_o.append(o_r)
            st_i.append(i_r)
        _add_sheet(s, st_o, st_i, outer_tile=BROCADE, inner_tile=STAR_LINING, hem_tile=BRASS, hem_radius=0.0034)
        for edge in (0, -1):
            s.line([r[edge] for r in st_o], 0.0038, BRASS, n=6)

    s.group("Chest", (0.0, 0.0, 0.913))


# ==============================================================================
# 5. LEGS & BOOTS: SLIM MIDNIGHT-INDIGO LEGGINGS & POINTED SCHOLAR SLIPPERS
# ==============================================================================
def build_legs_and_boots(s):
    """Slim dark-indigo under-gown leggings (`Thigh0/1`, `Shin0/1`) & pointed scholar boots (`Foot0/1`)."""
    for k, side in enumerate((-1, 1)):
        x = side * 0.095

        # Slim Thigh (r <= 0.064 -> guarantees ZERO clipping through flowing gown panels or front Sash!)
        s.group("Thigh" + str(k), (x, 0.0, 0.913))
        s.form([
            (0.460, 0.052, 0.055),
            (0.580, 0.056, 0.060),
            (0.740, 0.062, 0.066),
            (0.915, 0.064, 0.068),
        ], PLUM_VELVET, 24, x=x)

        # Slim Shin
        s.group("Shin" + str(k), (x, 0.0, 0.485))
        s.form([
            (0.060, 0.042, 0.046),
            (0.180, 0.048, 0.052, 0.003),
            (0.320, 0.054, 0.058, 0.005),
            (0.485, 0.052, 0.056),
        ], PLUM_VELVET, 24, x=x)

        # Sleek Pointed Void-Scholar Traveler's Slippers/Boots peeking cleanly beneath the gown hem (33.jpg!)
        s.group("Foot" + str(k), (x, 0.0, 0.078))
        s.form([
            (0.014, 0.054, 0.116, -0.046),
            (0.042, 0.055, 0.112, -0.044),
            (0.068, 0.048, 0.092, -0.030),
            (0.102, 0.044, 0.068, -0.010),
            (0.132, 0.042, 0.052, 0.0),
        ], LEATHER, 26, x=x)
        # Sleek tapered pointed toe cap with subtle antique-gold instep piping
        s.orb((x, -0.128, 0.032), (0.046, 0.046, 0.022), LEATHER, 18, 10)
        s.line([
            (x - 0.038, -0.092, 0.048),
            (x, -0.146, 0.036),
            (x + 0.038, -0.092, 0.048),
        ], 0.0024, BRASS, n=6)
        s.form([
            (0.002, 0.056, 0.120, -0.048),
            (0.012, 0.058, 0.122, -0.048),
            (0.020, 0.056, 0.118, -0.048),
        ], PLUM_VELVET, 24, x=x)


# ==============================================================================
# 6. ARMS, FLOWING DRAPED SCHOLAR SLEEVES, POISED FREE HAND (`Palm0`),
#    AND CLOSED-GRIP CELESTIAL ORRERY STAFF (`Palm1`) — FIXES HOLD DEFECT #2!
# ==============================================================================
def build_arms_hands_and_orrery_staff(s):
    """Wide flowing scholar sleeves (`Upper0/1`, `Fore0/1`), poised free hand (`Palm0`), and
    100% closed-grip Celestial Orrery Staff (`Palm1`) — ZERO `Digits0/1` separation!
    """
    for k, side in enumerate((-1, 1)):
        x = side * 0.232

        # --- Upper Arm: Softly Pleated Midnight-Indigo Upper Scholar Sleeve ---
        s.group("Upper" + str(k), (x, 0.0, 1.358))
        rows = []
        for u in np.linspace(0.0, 1.0, 26):
            z = 1.032 + 0.348 * u
            base_r = (0.056 + 0.016 * (u ** 0.85)) * min(1.0, ((1.0 - u) ** 0.40) * 3.0) + 0.005
            row = []
            for a in np.linspace(0.0, tau, 28, endpoint=False):
                fold = 0.048 * sin(8.0 * pi * u + 1.5 * cos(2.0 * a + side)) * sin(pi * u)
                r = base_r * (1.0 + fold)
                row.append((x + r * cos(a), 1.05 * r * sin(a), z))
            rows.append(row)
        s.rings(rows, ROBE_INDIGO, True, True)
        # Subtle gold bicep accent band
        s.hoop((x, 0.0, 1.185), 0.064, 0.0028, BRASS, False, 24)

        # --- Forearm: Fitted Starry Under-Sleeve + Gold Pointed Wrist Cuff + Hanging Bell Drape ---
        s.group("Fore" + str(k), (x, 0.0, 1.060))
        s.orb((x, 0.0, 1.058), (0.058, 0.060, 0.058), ROBE_INDIGO, 22, 12)
        # Fitted starry midnight-indigo inner forearm sleeve tapering crisply to wrist (33.jpg!)
        s.form([
            (0.794, 0.032, 0.034),
            (0.840, 0.038, 0.040),
            (0.930, 0.048, 0.050),
            (1.045, 0.056, 0.058),
        ], ROBE_INDIGO, 26, x=x)
        # Sculpted burnished-gold pointed wrist cuff framing the pale-blue hand (EXACT match to 33.jpg!)
        cuff_rows = []
        for t in (0.0, 0.35, 0.70, 1.0):
            row = []
            r_c = 0.035 + 0.004 * t
            for a in np.linspace(0.0, tau, 28, endpoint=False):
                ca, sa = cos(a), sin(a)
                # Gentle V-point dipping over the back of the wrist (`sa > 0` or lateral `side*ca > 0`)
                point = -0.014 * max(0.0, side * ca * 0.75 + sa * 0.65) * (1.0 - t)
                row.append((x + r_c * ca, r_c * 1.04 * sa, 0.802 + 0.034 * t + point))
            cuff_rows.append(row)
        s.rings(cuff_rows, BRASS, True, True)

        # Graceful Hanging Wide Bell-Draped Scholar Over-Sleeve (sweeps behind & clear of wrists/staff!)
        # Positioned strictly on rear/lateral aspect (`y >= +0.010`) so front wrist & staff grip are 100% readable!
        sl_o, sl_i = [], []
        n_sv, n_su = 24, 28
        for v in np.linspace(0.0, 1.0, n_sv):  # 0 = hanging pointed bell tip, 1 = elbow collar
            drop = 1.0 - v
            o_r, i_r = [], []
            for u in np.linspace(0.0, 1.0, n_su):
                # Wraps around outer/back/underside of elbow & cascades down behind the forearm
                ang_start = -0.45 if side > 0 else pi - 2.35
                ang = ang_start + u * 2.80
                ca, sa = cos(ang), sin(ang)
                r_bell = 0.056 + 0.044 * (drop ** 0.88) + 0.006 * sin(5.0 * pi * u) * drop
                # Drops down to z = 0.62..0.78 on the rear side, sweeping higher on the front wrist side
                back_drop = 0.165 * max(0.0, sa * 0.85 + side * ca * 0.45)
                z_hem = 0.855 - back_drop
                z_top = 1.062
                z = z_hem + (z_top - z_hem) * v
                px = x + r_bell * ca + side * 0.014 * drop
                py = r_bell * sa + 0.042 * (drop ** 1.15)
                o_r.append((px, py, z))
                i_r.append((x + (r_bell - 0.0055) * ca + side * 0.014 * drop, (r_bell - 0.0055) * sa + 0.042 * (drop ** 1.15), z + 0.002))
            sl_o.append(o_r)
            sl_i.append(i_r)
        _add_sheet(s, sl_o, sl_i, outer_tile=ROBE_INDIGO, inner_tile=STAR_LINING, hem_tile=BRASS, hem_radius=0.0028)
        s.rings(sl_o[:3], BROCADE, True, False)

    # ==========================================================================
    # FREE GESTURING HAND (`Palm0`, pivot `(-0.232, 0.0, 0.798)`, viewer's left in Front!)
    # Sculpted poised pale periwinkle-lavender-blue alien hand (matches SourceCrops/33.jpg!)
    # ==========================================================================
    x0 = -0.232
    s.group("Palm0", (x0, 0.0, 0.798))
    # Wrist seal & slender sculpted palm
    s.form([
        (0.716, 0.033, 0.016),
        (0.738, 0.039, 0.019),
        (0.764, 0.036, 0.021, -0.002),
        (0.790, 0.030, 0.022, -0.001),
        (0.812, 0.031, 0.024),
    ], HANDSKIN, 24, x=x0)
    # Subtle gold wrist joint collar to keep wrist transition seamless during gestures
    s.hoop((x0, 0.0, 0.804), 0.034, 0.0045, BRASS, False, 20)
    # Opposable slender thumb
    s.orb((x0 + 0.022, -0.008, 0.764), (0.015, 0.014, 0.024), HANDSKIN, 12, 8, 0.28)
    s.line([
        (x0 + 0.024, -0.008, 0.766),
        (x0 + 0.044, -0.018, 0.740),
        (x0 + 0.052, -0.030, 0.716),
        (x0 + 0.046, -0.038, 0.698),
    ], 0.0105, HANDSKIN, 0.0068, 10)
    s.orb((x0 + 0.046, -0.038, 0.698), (0.0068, 0.0068, 0.0072), HANDSKIN, 10, 6)
    # 4 graceful, slightly-curved poised alien fingers built directly inside Palm0 (ZERO Digits0/1 mismatch!)
    for j in range(4):
        dx = -(j - 1.5) * 0.020
        short = ((j - 1.25) ** 2) * 0.0052
        f_path = [
            (x0 + dx, -0.002, 0.722),
            (x0 + dx * 1.06, -0.009, 0.684 + short),
            (x0 + dx * 1.08, -0.024, 0.654 + short),
            (x0 + dx * 1.02, -0.042, 0.634 + short),
        ]
        s.line(f_path, 0.0086, HANDSKIN, 0.0056, 10)
        s.orb(f_path[-1], (0.0056, 0.0056, 0.0062), HANDSKIN, 10, 6)

    # ==========================================================================
    # CLOSED-GRIP HAND + CELESTIAL ORRERY STAFF (`Palm1`, pivot `(+0.232, 0.0, 0.798)`)
    # FIXES HOLD DEFECT #2 100%:
    # - Staff shaft passes DEAD CENTER through her closed gripping fist!
    # - Palm, thumb & all 4 fingers wrap tightly 270 deg around the engraved brass grip!
    # - Built ENTIRELY inside `Palm1` so `cantina_walker.gd`'s upright lock keeps
    #   hand & staff 100% united through Stride, Step, Bump, Reply, and Recovery!
    # ==========================================================================
    x1 = 0.232
    s.group("Palm1", (x1, 0.0, 0.798))

    # Staff axis: subtle regal outward cant matching SourceCrops/33.jpg, clearing shoulder & hood cleanly
    # and keeping the ENTIRE Celestial Orrery Crown + top arrow 100% framed in Bump!
    p_bot = Vector((0.244, -0.024, 0.045))
    p_grip = Vector((0.270, -0.046, 0.736))
    p_top = Vector((0.300, -0.066, 1.445))  # Center of Celestial Orrery Crown

    def _staff_pt(z_val):
        """Exact point on the continuous staff centerline at height z_val."""
        if z_val <= p_grip.z:
            frac = (z_val - p_bot.z) / max(p_grip.z - p_bot.z, 1e-5)
            return p_bot.lerp(p_grip, frac)
        frac = (z_val - p_grip.z) / max(p_top.z - p_grip.z, 1e-5)
        return p_grip.lerp(p_top, frac)

    # --- A. CLOSED GRIPPING PALE-BLUE HAND WRAPPED TIGHTLY AROUND THE STAFF SHAFT ---
    # Seamless wrist-to-grip metacarpal palm curving smoothly from wrist pivot (0.232, 0, 0.798) to shaft!
    s.hoop((x1, 0.0, 0.804), 0.034, 0.0045, BRASS, False, 20)
    palm_path = [
        (x1, 0.0, 0.806),
        (x1 + 0.014, -0.010, 0.784),
        (x1 + 0.028, -0.023, 0.760),
        (x1 + 0.040, -0.036, 0.736),
    ]
    s.line(palm_path, 0.025, HANDSKIN, 0.021, n=16)
    # Sculpted rounded back-of-hand & outer knuckle ridge pressing firmly against the outside of the staff
    s.orb((p_grip.x + 0.013, p_grip.y + 0.016, p_grip.z + 0.008), (0.020, 0.022, 0.038), HANDSKIN, 16, 10, -0.18)

    # All 4 sculpted fingers stacked snugly & curled TIGHTLY 270 deg around the staff shaft!
    for j, (fz, r_f) in enumerate(((0.765, 0.0082), (0.748, 0.0080), (0.731, 0.0076), (0.715, 0.0068))):
        c = _staff_pt(fz)
        r_wrap = 0.0188  # Shaft grip radius is 0.0148 -> finger hugs shaft tightly with ZERO gap & sleek proportions!
        f_pts = []
        for ang in np.linspace(0.70, -3.55, 11):
            f_pts.append((
                c.x + r_wrap * cos(ang),
                c.y + r_wrap * sin(ang),
                fz - 0.0025 * sin(ang),
            ))
        s.line(f_pts, r_f, HANDSKIN, r_f * 0.82, n=10)
        s.orb((c.x + r_wrap * 0.86, c.y - r_wrap * 0.52, fz), (r_f * 1.02, r_f * 1.02, r_f * 1.02), HANDSKIN, 10, 6)

    # Opposable thumb emerging from inner wrist and locking tightly across the TOP-FRONT of the shaft & index finger!
    c_th = _staff_pt(0.779)
    thumb_pts = [
        (x1 + 0.004, -0.015, 0.786),
        (c_th.x - 0.019, c_th.y - 0.005, 0.784),
        (c_th.x - 0.010, c_th.y - 0.020, 0.780),
        (c_th.x + 0.007, c_th.y - 0.021, 0.776),
        (c_th.x + 0.017, c_th.y - 0.014, 0.773),
    ]
    s.line(thumb_pts, 0.0096, HANDSKIN, 0.0072, n=10)
    s.orb(thumb_pts[-1], (0.0074, 0.0074, 0.0074), HANDSKIN, 10, 6)

    # --- B. BURNISHED-BRASS & OBSIDIAN CELESTIAL ORRERY STAFF (EXACT match to SourceCrops/33.jpg!) ---
    # 1. Bottom faceted antique-brass spear-plumb finial (z = 0.045..0.165)
    s.bar(_staff_pt(0.045), _staff_pt(0.112), 0.0018, BRASS, 0.022, n=8, hard=True)
    s.bar(_staff_pt(0.112), _staff_pt(0.148), 0.022, BRASS, 0.015, n=8, hard=True)
    s.orb(_staff_pt(0.156), (0.019, 0.019, 0.014), BRASS, 12, 6)

    # 2. Sleek tapered dark void-obsidian lower shaft (z = 0.156..0.640)
    s.bar(_staff_pt(0.156), _staff_pt(0.640), 0.0130, VIOLET_METAL, 0.0142, n=14)
    for z_ring in (0.28, 0.46, 0.62):
        s.orb(_staff_pt(z_ring), (0.0172, 0.0172, 0.008), BRASS, 14, 6)

    # 3. Engraved Burnished-Brass Hand-Grip Sleeve (z = 0.640..1.135, locked inside closed fist at z=0.71..0.78!)
    s.bar(_staff_pt(0.640), _staff_pt(1.135), 0.0148, BRASS, 0.0160, n=16)
    for z_col, r_col in ((0.645, 0.020), (0.688, 0.019), (0.805, 0.020), (0.890, 0.018), (1.005, 0.019), (1.130, 0.023)):
        s.orb(_staff_pt(z_col), (r_col, r_col, 0.010), BRASS, 16, 8)
    for z_gr in (0.665, 0.842, 0.950):
        s.bar(_staff_pt(z_gr), _staff_pt(z_gr + 0.028), 0.0156, LEATHER, 0.0156, n=14)

    # 4. Sculpted Diamond Sapphire Reliquary Neck below the Orrery (z = 1.135..1.350, straight from 33.jpg!)
    p_rel = _staff_pt(1.240)
    s.bar(_staff_pt(1.135), _staff_pt(1.195), 0.023, BRASS, 0.017, n=14)
    _diamond_star_clasp(s, p_rel.x, p_rel.y, p_rel.z, rx=0.034, rz=0.042, yaw=0.0, with_glow=False)
    s.orb((p_rel.x, p_rel.y + 0.008, p_rel.z), (0.030, 0.015, 0.036), BRASS, 8, 6, faceted=True)
    s.bar(_staff_pt(1.280), _staff_pt(1.352), 0.024, BRASS, 0.018, n=14)
    s.orb(_staff_pt(1.355), (0.026, 0.022, 0.013), BRASS, 16, 8)

    # 5. HERO CELESTIAL ORRERY CROWN (`center = p_top = (0.300, -0.066, 1.445)`, matches SourceCrops/33.jpg!)
    ox, oy, oz = p_top.x, p_top.y, p_top.z

    s.orb((ox, oy, oz), (0.054, 0.054, 0.054), CELESTIAL_ORB, 26, 16)
    s.orb((ox - 0.017, oy - 0.046, oz + 0.020), (0.0075, 0.0055, 0.0075), STAR_GLOW, 10, 6)

    s.hoop((ox, oy, oz), 0.094, 0.0090, BRASS, vertical=True, n=36)
    s.hoop((ox, oy, oz), 0.084, 0.0036, VIOLET_METAL, vertical=True, n=32)
    for j in range(8):
        ang = j * (tau / 8.0) + pi / 2.0
        if j == 4:
            continue
        r_in = 0.091
        r_out = 0.155 if j == 0 else (0.132 if j in (2, 6) else 0.125)
        p0 = (ox + r_in * cos(ang), oy, oz + r_in * sin(ang))
        p1 = (ox + r_out * cos(ang), oy, oz + r_out * sin(ang))
        s.bar(p0, p1, 0.0080 if j == 0 else 0.0056, BRASS, 0.0012, n=6, hard=True)
    s.bar((ox, oy, oz - 0.096), (ox, oy, oz + 0.096), 0.0040, BRASS, 0.0040, n=8)

    # Three miniature interlocking tilted burnished-gold orrery rings orbiting the sapphire sphere!
    orrery_rings = [
        # (rx, ry, rz, rx_eul, ry_eul, rz_eul, thick, tile)
        (0.126, 0.064, 0.000, 0.16, 0.36, 0.0, 0.0052, BRASS),
        (0.118, 0.060, 0.000, -0.18, -0.44, 0.0, 0.0046, BRASS),
        (0.080, 0.074, 0.000, 1.38, 0.25, 0.0, 0.0038, BRASS),
    ]
    for rx_o, ry_o, _, erx, ery, erz, th, rtile in orrery_rings:
        pts = []
        for a in np.linspace(0.0, tau, 40):
            v_loc = (rx_o * cos(a), ry_o * sin(a), 0.0)
            vx, vy, vz = _rot_vec(v_loc, erx, ery, erz)
            pts.append((ox + vx, oy + vy, oz + vz))
        s.line(pts, th, rtile, n=7)
    # Tiny glowing starlight moon bead riding on the outer tilted staff ring
    vx, vy, vz = _rot_vec((0.126 * cos(0.65), 0.064 * sin(0.65), 0.0), 0.16, 0.36, 0.0)
    s.orb((ox + vx, oy + vy, oz + vz), (0.011, 0.011, 0.011), PEARL_SILVER, 12, 8)


# ==============================================================================
# 7. HEAD, ENIGMATIC MASKED SEER VISAGE, GAZE, POINTED CELESTIAL HOOD, AND
#    THREE SUBDUED BURNISHED-GOLD CELESTIAL ALIGNMENT RINGS (FIXES HOLD #1!)
# ==============================================================================
def build_head_hood_and_three_rings(s):
    """Enigmatic shadowed masked seer visage (`Head`), serene sapphire-violet recessed optics (`Gaze`),
    softly rounded peaked star-woven `Hood` (`mount_walker_hood`), and THREE subdued burnished-gold &
    deep-violet celestial alignment rings positioned cleanly AROUND & BEHIND the crown/hood
    (`y >= +0.155`, ZERO bright white lines crossing the face!).
    """
    z = BRIDGE_Z  # 1.658 -> Gaze eye center z + 0.007 = 1.665 (matches voyager_registry.gd 1.483 + 0.182!)

    # =========================================================================
    # 7a. HEAD: Sculpted Matte Dark-Indigo/Obsidian Ceremonial Seer Mask & Veil
    # =========================================================================
    s.group("Head", HEAD_PIVOT)

    # Sculpted dignified humanoid cranium & contoured lower ceremonial seer mask/veil (matches 33.jpg!)
    w = 0.110
    profile = [
        (-0.150, 0.20, 0.044, -0.058),  # Crisp graceful tapered ceremonial mask chin V-point
        (-0.128, 0.44, 0.074, -0.044),
        (-0.094, 0.65, 0.100, -0.028),
        (-0.056, 0.78, 0.116, -0.016),
        (-0.020, 0.90, 0.128, -0.008),
        ( 0.018, 0.95, 0.132, -0.005),
        ( 0.056, 0.96, 0.130, -0.004),
        ( 0.098, 0.90, 0.124,  0.002),
        ( 0.136, 0.68, 0.098,  0.006),
        ( 0.164, 0.25, 0.048,  0.006),
    ]
    heights, *curves = zip(*profile)
    angles = list(np.linspace(0.0, tau, 76, endpoint=False))
    rows = []
    for h in np.linspace(-0.150, 0.164, 48):
        size, d, dy = [np.interp(h, heights, curve) for curve in curves]
        row = []
        for a in angles:
            x_v = w * size * cos(a)

            def bump(cx, cy, rx, ry):
                return exp(-((abs(x_v) - cx) / rx) ** 2 - ((h - cy) / ry) ** 2)

            # Sleek contoured ceremonial mask ridge down the nose/chin + deep upper eye-recess shadow!
            veil_ridge = 0.022 * bump(0.0, -0.036, 0.016, 0.068) + 0.014 * bump(0.0, -0.108, 0.022, 0.034)
            cheek_planes = 0.014 * bump(0.056, -0.032, 0.034, 0.032) + 0.012 * bump(0.042, 0.034, 0.044, 0.014)
            eye_recess = 0.022 * bump(0.042, 0.007, 0.030, 0.016)
            y_v = dy + d * sin(a) - (veil_ridge + cheek_planes - eye_recess) * max(0.0, -sin(a))
            row.append((x_v, y_v, z + h))
        rows.append(row)
    s.rings(rows, MASK_INDIGO, True, True)

    # Frontal planar UV projection on Tile 3 so paint_v33.py's upper-brow obsidian shadow & lower indigo
    # ceremonial mask chevron align cleanly across the face!
    verts, faces, uv, _, _ = s.groups["Head"][-1]
    n_ang = len(angles)
    uv.clear()
    uv_span = 0.295
    for face in faces:
        if len(face) > 4:
            uv.extend([(0.08, 0.08)] * len(face))
            continue
        side_f = 1 if sum(verts[idx][0] for idx in face) >= 0.0 else -1
        for idx in face:
            vx, _, vz = verts[idx]
            rear = max(0.0, sin(angles[idx % n_ang]))
            vx_m = vx + (side_f * 0.132 - vx) * min(1.0, 4.0 * rear)
            u_c = float(np.clip(0.5 + vx_m / uv_span, 0.02, 0.98))
            v_c = float(np.clip(0.5 + (vz - 0.175) / uv_span, 0.02, 0.98))
            uv.append((u_c, v_c))

    # Crisp Sculpted Burnished-Gold V-Veil Mask Seam Piping & Cheek Contour (EXACT match to SourceCrops/33.jpg!)
    # Upper V-edge of the ceremonial indigo lower-face veil curving across nose bridge & cheeks
    veil_top = [
        (-0.086, -0.094, z - 0.024),
        (-0.048, -0.128, z - 0.014),
        (0.0, -0.146, z - 0.004),
        (0.048, -0.128, z - 0.014),
        (0.086, -0.094, z - 0.024),
    ]
    s.line(veil_top, 0.0026, BRASS, n=6)
    # Lower golden V-chevron tapering cleanly down the jawline to the pointed chin emblem (33.jpg!)
    for side in (-1, 1):
        jaw_gold = [
            (side * 0.072, -0.096, z - 0.056),
            (side * 0.046, -0.122, z - 0.098),
            (side * 0.020, -0.128, z - 0.134),
            (0.0, -0.122, z - 0.150),
        ]
        s.line(jaw_gold, 0.0028, BRASS, 0.0020, n=6)
    # Subtle dark-indigo throat under-gorget with fine antique-gold chevron trim beneath the chin
    s.line([
        (-0.044, -0.106, z - 0.136),
        (0.0, -0.116, z - 0.166),
        (0.044, -0.106, z - 0.136),
    ], 0.0018, BRASS, n=6)

    # Subtle Sculpted Burnished-Gold Brow Crescent Circlet nestled high beneath the hood rim!
    brow_circlet = [
        (-0.072, -0.104, z + 0.052),
        (-0.036, -0.126, z + 0.044),
        (0.0, -0.134, z + 0.036),
        (0.036, -0.126, z + 0.044),
        (0.072, -0.104, z + 0.052),
    ]
    s.line(brow_circlet, 0.0026, BRASS, n=6)
    s.line([
        (-0.020, -0.133, z + 0.054),
        (0.0, -0.137, z + 0.038),
        (0.020, -0.133, z + 0.054),
    ], 0.0020, BRASS, n=6)
    s.orb((0.0, -0.137, z + 0.046), (0.0065, 0.004, 0.0095), CELESTIAL_ORB, 10, 6)

    # Deep void-obsidian eye-socket shadow backings beneath the overhanging brow
    for side in (-1, 1):
        ex = side * 0.040
        s.orb((ex, -0.122, z + 0.007), (0.028, 0.008, 0.012), PLUM_VELVET, 16, 8, -side * 0.10)

    # =========================================================================
    # 7b. THREE SUBDUED CURVED ELLIPTICAL CELESTIAL ALIGNMENT RINGS (IN `Head`, AFT OF FACE!)
    #     FIXES HOLD DEFECT #1 100%:
    #     - True open 3D curved elliptical orbital loops (NOT flat sticks!) framing the pointed
    #       hood crown & shoulders in fine burnished antique-gold (`BRASS`) + subtle deep-violet
    #       alloy (`VIOLET_METAL`) — ZERO bright white lines crossing the face!
    #     - Every single point stays strictly aft of the face plane (`y >= +0.155 > +0.02`) AND
    #       gracefully clears the rounded rear hood cloth!
    # =========================================================================
    ring_specs = [
        # (cy, cz, r_maj, r_min_z, r_min_y, tilt_xz, yaw_y, thick, main_tile, moon_ang, moon_tile, moon_r)
        # Ring 1: Wide outer tilted elliptical orbit (+24 deg, left-low to right-high — iconic 33.jpg silhouette!)
        (0.205, z + 0.015, 0.285, 0.095, 0.048,  0.42,  0.10, 0.0052, BRASS,        0.28, PEARL_SILVER,  0.0160),
        # Ring 2: Counter-tilted middle elliptical orbit (-22 deg, left-high to right-low)
        (0.214, z + 0.022, 0.260, 0.088, 0.044, -0.38, -0.10, 0.0046, BRASS,        2.78, CELESTIAL_ORB, 0.0145),
        # Ring 3: Upright elevated celestial crown halo arching cleanly around & above the hood peak!
        (0.218, z + 0.068, 0.212, 0.182, 0.036,  0.03,  0.04, 0.0040, BRASS,        1.38, PEARL_SILVER,  0.0115),
    ]
    for cy_r, cz_r, rmaj, rmin_z, rmin_y, tilt, yaw_y, th, rtile, m_ang, m_tile, m_r in ring_specs:
        ct, st = cos(tilt), sin(tilt)

        def _orbit_pt(a, scale=1.0, y_off=0.0):
            u_x = rmaj * scale * cos(a)
            u_z = rmin_z * scale * sin(a)
            px = u_x * ct - u_z * st
            pz = cz_r + u_x * st + u_z * ct
            # Gently arched aft of the rounded rear hood (`y >= 0.165`) so ZERO hood or face intersection!
            py = cy_r + y_off + rmin_y * scale * sin(a) + yaw_y * u_x
            return (px, max(0.162, py), pz)

        pts = [_orbit_pt(a) for a in np.linspace(0.0, tau, 64)]
        pts_accent = [_orbit_pt(a, scale=0.955, y_off=0.007) for a in np.linspace(0.0, tau, 64)]
        s.line(pts, th, rtile, n=8)
        s.line(pts_accent, th * 0.42, VIOLET_METAL if rtile == BRASS else BRASS, n=6)

        # Orbiting planetary moon bead + delicate equatorial burnished-gold ring collar!
        mpos = _orbit_pt(m_ang)
        s.orb(mpos, (m_r, m_r, m_r), m_tile, 16, 10)
        s.hoop(mpos, m_r * 1.48, 0.0020, BRASS, vertical=False, n=18)

    # =========================================================================
    # 7c. GAZE: Refined, Narrow Enigmatic Luminous Sapphire-Violet Recessed Seer Optics
    #     Pivot `(0, -0.140, 1.665)` — EXACT match to voyager_registry.gd!
    # =========================================================================
    s.group("Gaze", (0.0, -0.140, z + 0.007))
    for side in (-1, 1):
        ex = side * 0.040
        s.orb((ex, -0.129, z + 0.006), (0.013, 0.0032, 0.0044), CELESTIAL_ORB, 16, 8, -side * 0.14)
        s.orb((ex, -0.132, z + 0.0058), (0.0085, 0.0022, 0.0026), STAR_GLOW, 16, 8, -side * 0.14)

    # =========================================================================
    # 7d. HOOD: Softly Rounded Peaked Star-Woven Void-Scholar Hood!
    #     Pivot `(0, 0, 1.483)` — auto-mounted by cantina_walker.gd via mount_walker_hood!
    #     NO flat boxy back! Smooth, softly pleated pointed cathedral arch framing the masked face!
    # =========================================================================
    s.group("Hood", HEAD_PIVOT)

    n_v, n_u = 44, 60
    hood_prof = [
        # (v,    h_rel,  r_x,   r_y,  start_ang, back_droop)
        (0.00, -0.215, 0.156, 0.146, -1.28,  0.006),  # Clean lower tuck inside draped neck cowl
        (0.10, -0.172, 0.160, 0.154, -1.04,  0.010),  # Jawline drape
        (0.24, -0.108, 0.154, 0.162, -0.96,  0.014),  # Softly pleated side folds framing indigo face veil
        (0.40, -0.018, 0.146, 0.168, -1.00,  0.016),  # Deep cheek overhang (eyes remain clear in 16 deg 3/4!)
        (0.55,  0.048, 0.136, 0.170, -1.16,  0.016),  # Pointed cathedral-arch brow overhang
        (0.68,  0.098, 0.118, 0.162, -1.36,  0.012),  # Graceful curving Gothic hood point (33.jpg!)
        (0.80,  0.148, 0.092, 0.144, -1.50,  0.008),  # Softly rounded tapering back curve (NO boxy slab!)
        (0.90,  0.190, 0.056, 0.106, -pi / 2, 0.004), # Iconic softly-peaked celestial seer hood tip
        (0.96,  0.214, 0.026, 0.058, -pi / 2, 0.002),
        (1.00,  0.228, 0.005, 0.012, -pi / 2, 0.000), # Closed apex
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
                0.0080 * sin(a * 6.0 + v * 7.0)
                + 0.0045 * cos(a * 11.0 - v * 9.0)
                + 0.0022 * sin(a * 17.0 + v * 12.0)
            ) * apex_damp * (0.45 + 0.55 * collar_taper)

            # Iconic subtle forward brow arch peak (matches SourceCrops/33.jpg!)
            brow_peak = 0.022 * exp(-((v - 0.64) / 0.16) ** 2) * is_front * edge_w
            brow_dip = -0.008 * exp(-((v - 0.64) / 0.14) ** 2) * is_front
            back_sag_z = -0.024 * (is_back ** 1.45) * sin(pi * v) * (1.0 - 0.35 * v)
            back_sag_y = droop * (is_back ** 1.3)
            rim_flare = 0.005 * edge_w * sin(pi * v)

            px = (rx + side_fold + rim_flare) * ca
            py = 0.004 * collar_taper + (ry + side_fold + brow_peak) * sa + back_sag_y
            pz = z + h + brow_dip + back_sag_z + 0.004 * sin(3.0 * a + v * 7.0) * apex_damp

            thick = (0.0105 * (0.45 + 0.55 * sin(pi * v)) + 0.0024) * apex_damp
            ix = px - thick * ca
            iy = py - thick * sa
            iz = pz - 0.004 * (v ** 1.5)

            o_row.append((px, py, pz))
            i_row.append((ix, iy, iz))

        outer_rows.append(o_row)
        inner_rows.append(i_row)

    # Double-sided starry midnight-indigo hood + deep void-starry shadow inner cavity!
    s.rings(outer_rows, ROBE_INDIGO, True, False)
    s.rings([row[::-1] for row in inner_rows], STAR_LINING, True, False)

    # Crisp antique-gold braided trim framing the pointed celestial hood opening (EXACT match to 33.jpg!)
    for edge_idx in (0, -1):
        rim_o = [r[edge_idx] for r in outer_rows[2:40]]
        s.line(rim_o, 0.0052, ROBE_INDIGO, 0.0042, n=8)
        s.line([(px, py - 0.003, pz) for px, py, pz in rim_o], 0.0026, BRASS, 0.0020, n=6)
        rim_in = [r[2 if edge_idx == 0 else -3] for r in inner_rows[3:39]]
        s.line([(px, py - 0.002, pz) for px, py, pz in rim_in], 0.0022, STAR_LINING, 0.0016, n=6)

    # Subtle golden forehead peak crest diamond & stitched center-back hood seam (33.jpg!)
    s.line([
        (-0.022, -0.156, z + 0.128),
        (0.0, -0.166, z + 0.154),
        (0.022, -0.156, z + 0.128),
    ], 0.0026, BRASS, n=6)
    mid = n_u // 2
    crown_seam = [r[0] for r in outer_rows[38:]] + [(0.0, 0.006, z + 0.230)] + [r[mid] for r in outer_rows[-1:1:-1]]
    s.line([(px, py + 0.002, pz + 0.002) for px, py, pz in crown_seam], 0.0024, STAR_LINING, n=6)

    s.group("Head", HEAD_PIVOT)
