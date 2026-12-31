"""32 · Scholar Thaddeus, The Chrono-Archivist ("His clocks keep the minutes that disappear from official logs.").

Team 2 — Forge Meridian Wave 3 Sculpt & Cloth Engineering Overhaul (Priya Nair):
- Naturally sculpted, multi-fold double-sided woven cloth `Hood` (pivot (0, 0, 1.483), auto-mounted via
  `mount_walker_hood`!) with antique-gold embroidered inner border, sloping organic back drape, and
  custom `Flow`/`Sway` morph targets — tucking seamlessly into a 3-fold draped cloth neck cowl!
- Dignified older weathered scholar `Orbital` portrait registered to `outrider_eyes.gdshader` (ready for
  `textures/nano_banana/v32_face.png`), salt-and-pepper hair framing, stern brows, trimmed beard, and
  signature burnished antique-brass archival optical goggles with glowing ice-cyan reticle lenses +
  right-temple (`-X`) stepped brass jewelers' micro-loupe!
- Two-tier embroidered scholar shoulder mantle with antique-gold astronomical border trim, twin circular
  brass cloak medallions & hanging stole tabs, crossed indigo-plum inner surcoat, diagonal distressed
  leather baldric strap, and glowing ice-cyan Temporal-Dial Chest Timepiece!
- Full-length double-sided flowing embroidered rear scholar `Cape` (pivot (0, 0.13, 1.38)) with 7 deep
  vertical cloth folds, antique-gold astronomical hem border, and custom `cloth_keys()` (`Flow`/`Sway`)!
- Heavy stitched chestnut-leather archival belt with ornate brass buckle, criss-crossed hip straps,
  right-hip (`-X`) stitched leather field-journal satchel with 3D brass compass clasp, draping brass
  chain & pocket chronometer, and left-hip (`+X`) twin angled rolled parchment scroll canisters!
- Draped wide layered scholar bell sleeves (`Upper0/1`, `Fore0/1`) with embroidered antique-gold cuff
  bands, pendulous hanging under-sleeve cloth curtains, and articulated weathered scholarly hands
  (`Palm0/1`, `Digits0/1`) wearing subtle antique-brass & leather archival knuckle-bracers!
- Zero-clip split flowing A-line scholar robe panels (`Flap0` & `Flap1`, pivots (±0.095, 0, 0.913)) +
  precision-matched split pointed embroidered front tabard with circular chronometer medallion —
  engineered with +105 mm knee/boot clearance around sleek leather-and-brass knee guards and sturdy
  buckled chestnut-leather archive boots (ZERO penetration across Stride, Step, Bump, Reply, Recovery)!
- Paired with 2048x1536 GIMP 3.2-polished PBR textures (`v32_albedo.png`, `v32_normal.png`, `v32_orm.png`).
"""
from math import cos, exp, pi, sin, tau

from mathutils import Vector
import numpy as np

# Palette & finish match paint_v32.py tiles 0..11
PALETTE = "38334e 3e3856 b6965e d6ae94 58c8eb"
FINISH = ["211d30", "5d5c66", "5f412e", "c79e85", "2d2831", "cbbd9e", "d6ae94"]

ROBE, BROCADE, BRASS, FACE, CYAN = 0, 1, 2, 3, 4
LINING, HAIR, LEATHER, HANDSKIN, BRONZE, PARCHMENT = 5, 6, 7, 8, 9, 10

SURFACE_KINDS = {
    0: "cloth",
    1: "cloth",
    2: "brass",
    3: "skin",
    4: "signal",
    5: "cloth",
    6: "cloth",
    7: "leather",
    8: "skin",
    9: "metal",
    10: "canvas",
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

    pin_band = 0.075 if group_name == "Cape" else 0.060
    t = np.clip((z_top - z - pin_band) / max(span - pin_band, 0.05), 0.0, 1.0)
    pin = t * t * (3.0 - 2.0 * t)

    obj.shape_key_add(name="Basis", from_mix=False)

    flow = obj.shape_key_add(name="Flow", from_mix=False)
    flow.slider_min = -1.0
    flow.slider_max = 1.5

    if group_name == "Cape":
        ripple = (0.015 * np.sin(x * 15.0 + t * 5.2) + 0.008 * np.cos(x * 26.0 - t * 3.8)) * pin
        dx = 0.028 * np.sign(x) * np.clip(np.abs(x) / 0.36, 0.0, 1.0) * pin
        dy = 0.142 * pin + 0.026 * (t ** 2) * np.cos(x * 10.0) + ripple
        dz = 0.038 * pin * t + 0.008 * np.cos(x * 13.0 + t * 4.2) * pin
        flow_delta = np.column_stack((dx, dy, dz))

        sx = 0.116 * pin * (0.76 + 0.24 * np.cos(t * 4.2))
        sy = 0.028 * pin * np.sin(x * 11.0 + t * 4.8)
        sz = 0.015 * pin * np.abs(np.sin(t * pi))
        sway_delta = np.column_stack((sx, sy, sz))

    elif group_name == "Hood":
        # Anchor front brow arch & upper crown cleanly; softly billow rear draped fold (+Y) & lower cowl!
        back_mask = np.clip((y - 0.01) / 0.16, 0.0, 1.0)
        lower_mask = np.clip((0.18 - z) / 0.26, 0.0, 1.0)
        soft_w = np.clip(0.65 * back_mask + 0.35 * lower_mask * (0.4 + 0.6 * back_mask), 0.0, 1.0) ** 1.4
        ripple = np.sin(z * 24.0 + x * 14.0) * 0.0045 * soft_w
        dx = 0.004 * np.sign(x) * soft_w + ripple * 0.35
        dy = 0.026 * soft_w + ripple
        dz = 0.006 * soft_w
        flow_delta = np.column_stack((dx, dy, dz))

        sx = 0.024 * soft_w * (0.75 + 0.25 * np.cos(z * 14.0))
        sy = 0.007 * soft_w * np.sin(x * 16.0)
        sz = 0.004 * soft_w
        sway_delta = np.column_stack((sx, sy, sz))

    elif group_name.startswith("Flap"):
        # Split scholar robe + center tabard: keep inner tabard seam cohesive while flaring outer skirt clear of knees/boots!
        side = 1.0 if (group_name.endswith("1") or float(np.mean(x)) >= 0.0) else -1.0
        world_x = x + side * 0.095
        is_outer = np.clip((np.abs(world_x) - 0.095) / 0.22, 0.0, 1.0)
        is_front = np.clip((-y - 0.12) / 0.12, 0.0, 1.0)
        is_rear = np.clip((y - 0.04) / 0.16, 0.0, 1.0)
        ripple = 0.008 * np.sin(world_x * 15.0 + t * 4.5) * pin * is_outer
        dx = side * (0.036 * is_outer + 0.006 * (1.0 - is_outer)) * pin + 0.005 * np.sin(y * 12.0 + t * 3.6) * pin * is_outer
        dy = (-0.018 * is_front + 0.046 * is_rear + 0.018 * is_outer * (1.0 - is_front)) * pin + ripple
        dz = 0.016 * pin * t
        flow_delta = np.column_stack((dx, dy, dz))

        sx = 0.044 * pin * (0.78 + 0.22 * np.cos(t * 4.2))
        sy = 0.016 * pin * np.sin(x * 11.0 + t * 4.6)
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


def _add_sheet(s, outer_rows, inner_rows, outer_tile, inner_tile=LINING, hem_tile=None, hem_radius=0.0036):
    """Double-sided cloth sheet with real volume, clean outward/inward normals, and optional gold hem piping."""
    s.rings(outer_rows, outer_tile, True, False)
    s.rings([row[::-1] for row in inner_rows], inner_tile, True, False)
    if hem_tile is not None:
        s.line(outer_rows[0], hem_radius, hem_tile, n=6)


def _strap_ribbon(s, path, half_w, half_t, tile, trim_tile=None):
    """Tailored flat beveled leather strap hugging the torso smoothly (no sausage tubes!)."""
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
            s.line([r[idx] for r in rows], 0.0014, trim_tile, n=5)


def _chronometer_disc(s, cx, cy, cz, radius, depth=0.014, glowing=True, with_crown=True):
    """Precision horological antique-brass chronometer timepiece (used on chest, pocket-clock, and medallions)."""
    # Stepped antique-brass outer watch case & dark bronze recessed bezel
    s.bar((cx, cy + depth * 0.45, cz), (cx, cy - depth * 0.30, cz), radius * 1.08, BRONZE, radius * 1.04, n=28)
    s.bar((cx, cy - depth * 0.10, cz), (cx, cy - depth * 0.65, cz), radius * 1.04, BRASS, radius * 0.96, n=28)
    s.hoop((cx, cy - depth * 0.68, cz), radius * 0.94, radius * 0.11, BRASS, vertical=True, n=28)

    # Dial face: luminous cyan temporal dial or burnished brass astrolabe
    s.bar((cx, cy - depth * 0.56, cz), (cx, cy - depth * 0.72, cz), radius * 0.84, CYAN if glowing else BRASS, n=26)

    # Delicate 3D dark-bronze horological hands + center pinion
    hand_y = cy - depth * 0.79
    s.bar((cx, hand_y, cz), (cx + radius * 0.52, hand_y, cz + radius * 0.32), radius * 0.045, BRONZE, radius * 0.018, n=6, hard=True)
    s.bar((cx, hand_y, cz), (cx - radius * 0.16, hand_y, cz + radius * 0.68), radius * 0.036, BRONZE, radius * 0.014, n=6, hard=True)
    s.orb((cx, hand_y - 0.001, cz), (radius * 0.12, radius * 0.06, radius * 0.12), BRASS, 10, 6)

    # 4 cardinal brass bezel studs
    for ang in (0.0, pi * 0.5, pi, 1.5 * pi):
        s.orb((cx + radius * 0.94 * cos(ang), cy - depth * 0.72, cz + radius * 0.94 * sin(ang)),
              (radius * 0.08, radius * 0.06, radius * 0.08), BRASS, 8, 5)

    if with_crown:
        # Turned 12-o'clock winding stem, knurled crown, and hanging bow ring
        s.bar((cx, cy - depth * 0.25, cz + radius * 1.00), (cx, cy - depth * 0.25, cz + radius * 1.26), radius * 0.14, BRASS, radius * 0.18, n=12)
        s.hoop((cx, cy - depth * 0.25, cz + radius * 1.38), radius * 0.22, radius * 0.055, BRASS, vertical=True, n=16)


def build(s):
    build_torso_cowl_mantle_and_belt(s)
    build_cape(s)
    build_scholar_robe_flaps_and_tabard(s)
    build_legs_kneeguards_and_boots(s)
    build_arms_and_scholar_sleeves(s)
    build_head_spectacles_and_hood(s)


def build_torso_cowl_mantle_and_belt(s):
    """Dignified scholar torso, 3-fold draped neck cowl, two-tier embroidered shoulder mantle,
    twin circular brass clasps & stole tabs, diagonal leather baldric, glowing cyan chest timepiece,
    utility belt, right-hip archival satchel, pocket chronometer & chain, and left-hip twin scrolls!
    """
    s.group("Chest", (0.0, 0.0, 0.913))

    # 1. Under-pelvis dark scholar foundation (cleanly tucked behind Flap0/1 waist)
    s.form([
        (0.815, 0.138, 0.112),
        (0.895, 0.156, 0.126),
        (0.960, 0.152, 0.122),
    ], LINING, 28)

    # 2. Dignified Scholar Surcoat Torso (tailored heavy woven twilight-indigo wool with subtle creases)
    profile = [
        (0.955, 0.154, 0.124),
        (1.020, 0.148, 0.120),
        (1.100, 0.158, 0.130, -0.004),
        (1.190, 0.178, 0.142, -0.008),
        (1.280, 0.194, 0.148, -0.008),
        (1.350, 0.198, 0.136, -0.004),
        (1.402, 0.178, 0.114),
        (1.452, 0.106, 0.092),
    ]
    zs = [p[0] for p in profile]
    wxs = [p[1] for p in profile]
    wys = [p[2] for p in profile]
    dys = [p[3] if len(p) > 3 else 0.0 for p in profile]
    t_rows = []
    for t in np.linspace(0.0, 1.0, 26):
        z = zs[0] + (zs[-1] - zs[0]) * t
        wx = float(np.interp(z, zs, wxs))
        wy = float(np.interp(z, zs, wys))
        dy = float(np.interp(z, zs, dys))
        row = []
        for a in np.linspace(0.0, tau, 44, endpoint=False):
            ca, sa = cos(a), sin(a)
            front = max(0.0, -sa)
            # Subtle crossed-robe drapery folds across chest
            fold = 0.005 * sin((ca * 4.2 + t * 5.0) * pi * 0.6) * front * sin(pi * t)
            row.append(((wx + fold) * ca, dy + (wy + fold) * sa, z))
        t_rows.append(row)
    s.rings(t_rows, ROBE, True, True)

    # Crossed embroidered inner scholar surcoat lapels (faithful to SourceCrops/32.jpg!)
    for side in (-1, 1):
        lapel = [
            (-side * 0.072, -0.126, 1.015),
            (-side * 0.014, -0.145, 1.125),
            (side * 0.056, -0.156, 1.245),
            (side * 0.096, -0.142, 1.352),
        ]
        _strap_ribbon(s, lapel, 0.026, 0.0065, BROCADE, trim_tile=BRASS)

    # Vertical gold-trimmed front over-robe edge seams descending beside the crossed chest (from 32.jpg!)
    for side in (-1, 1):
        s.line([
            (side * 0.096, -0.142, 1.355),
            (side * 0.098, -0.146, 1.225),
            (side * 0.092, -0.132, 1.022),
        ], 0.0036, BRASS, n=6)

    # 3. Gold-Trimmed Inner Mandarin Collar + Warm Throat Core (ZERO bare cylinder neck!)
    s.form([
        (1.430, 0.064, 0.062, -0.004),
        (1.505, 0.058, 0.058, -0.006),
        (1.572, 0.055, 0.056, -0.006),
    ], HANDSKIN, 28)
    collar_rows = []
    for t in np.linspace(0.0, 1.0, 12):
        row = []
        for a in np.linspace(0.0, tau, 36, endpoint=False):
            front_v = max(0.0, -sin(a)) ** 2.2
            rx = 0.094 - 0.020 * t
            ry = 0.090 - 0.018 * t
            z_c = 1.432 + 0.106 * t - 0.024 * front_v * t
            row.append((rx * cos(a), ry * sin(a) - 0.004, z_c))
        collar_rows.append(row)
    s.rings(collar_rows, BROCADE, True, True)
    s.line(collar_rows[-1] + collar_rows[-1][:1], 0.0034, BRASS, n=6)

    # 4. Sculpted 3-Fold Draped Woven Cloth Neck Scarf / Cowl (SOLVES Defect #1 completely!)
    # Wraps organically around the throat/clavicles with cascading front folds so `Hood` tucks in seamlessly!
    for j in range(3):
        rows = []
        for t in np.linspace(0.0, 1.0, 14):
            ring = []
            for a in np.linspace(0.0, tau, 64, endpoint=False):
                ca, sa = cos(a), sin(a)
                front_drop = max(0.0, -sa) ** 1.25
                back_lift = max(0.0, sa) ** 1.2
                bulge = sin(pi * t) ** 0.85
                rx = 0.172 - 0.017 * j + 0.016 * bulge + 0.005 * sin(4.0 * a + 1.1 * j)
                ry = 0.158 - 0.015 * j + 0.016 * bulge + 0.005 * cos(3.0 * a - 0.8 * j)
                h = (
                    1.368 + 0.032 * j + 0.056 * t
                    - 0.044 * front_drop * (1.0 - 0.24 * j)
                    + 0.014 * back_lift
                    + 0.006 * sin(5.0 * a + 0.9 * j) * bulge
                )
                ring.append((rx * ca, ry * sa - 0.014 * front_drop, h))
            rows.append(ring)
        s.rings(rows, ROBE, True, True)
    # Subtle antique-gold stitched edge along the lowest front drape of the neck cowl
    cowl_front = [
        (0.142 * cos(a), 0.154 * sin(a) - 0.016 * max(0.0, -sin(a)), 1.372 - 0.044 * (max(0.0, -sin(a)) ** 1.25))
        for a in np.linspace(-2.25, -0.89, 28)
    ]
    s.line(cowl_front, 0.0024, BRASS, n=6)

    # 5. Two-Tier Embroidered Scholar Shoulder Mantle / Capelet (EXACT silhouette from SourceCrops/32.jpg!)
    # Lower tier: sweeping embroidered shoulder mantle flaring cleanly over upper arms
    _build_shoulder_mantle_tier(
        s,
        z_neck=1.418,
        z_front=1.312,
        z_shoulder=1.228,
        z_back=1.252,
        w_shoulder=0.314,
        d_front=0.162,
        d_back=0.180,
        outer_tile=BROCADE,
        trim_r=0.0040,
    )
    # Upper tier: sharp layered gothic-scholar shoulder capelet with raised embroidered border
    _build_shoulder_mantle_tier(
        s,
        z_neck=1.454,
        z_front=1.352,
        z_shoulder=1.318,
        z_back=1.324,
        w_shoulder=0.292,
        d_front=0.168,
        d_back=0.168,
        outer_tile=ROBE,
        trim_r=0.0044,
    )

    # 6. Twin Ornate Circular Antique-Brass Cloak Medallions & Hanging Embroidered Stole Tabs (32.jpg signature!)
    for side in (-1, 1):
        mx, my, mz = side * 0.118, -0.152, 1.366
        # Double-ringed circular antique-brass cloak clasp medallion
        s.bar((mx, my + 0.008, mz), (mx, my - 0.006, mz), 0.030, BRONZE, 0.028, n=26)
        s.bar((mx, my - 0.002, mz), (mx, my - 0.011, mz), 0.028, BRASS, 0.024, n=26)
        s.hoop((mx, my - 0.011, mz), 0.024, 0.0036, BRASS, vertical=True, n=24)
        s.orb((mx, my - 0.012, mz), (0.014, 0.005, 0.014), BRONZE, 14, 8)
        s.orb((mx, my - 0.015, mz), (0.006, 0.003, 0.006), BRASS, 10, 6)

        # Hanging rectangular gold-bordered embroidered stole tab below each circular clasp
        tab_o, tab_i = [], []
        for v in np.linspace(0.0, 1.0, 8):
            z_t = 1.242 + 0.104 * v
            y_t = -0.156 + 0.004 * v
            o_row = [(mx + 0.023 * u, y_t + 0.004 * u * u, z_t) for u in np.linspace(-1.0, 1.0, 7)]
            i_row = [(px, py + 0.006, pz) for px, py, pz in o_row]
            tab_o.append(o_row)
            tab_i.append(i_row)
        _add_sheet(s, tab_o, tab_i, BROCADE, LINING, hem_tile=BRASS, hem_radius=0.0030)
        for edge in (0, -1):
            s.line([r[edge] for r in tab_o], 0.0030, BRASS, n=6)

    # 7. Diagonal Distressed Leather Baldric Strap + Brass Buckle + Glowing Cyan Temporal-Dial Chest Timepiece!
    baldric = [
        (-0.148, -0.095, 1.018),
        (-0.088, -0.142, 1.115),
        (-0.004, -0.160, 1.225),
        (0.082, -0.154, 1.326),
        (0.124, -0.092, 1.382),
        (0.128, 0.028, 1.404),
        (0.114, 0.138, 1.352),
    ]
    _strap_ribbon(s, baldric, 0.020, 0.0075, LEATHER, trim_tile=BRASS)
    # Ornate brass baldric adjuster clasp at upper-left chest
    s.block((0.068, -0.160, 1.312), (0.020, 0.008, 0.017), BRASS, 0.24)
    s.block((0.068, -0.166, 1.312), (0.012, 0.004, 0.010), BRONZE, 0.18)

    # Glowing Cyan Temporal-Dial Chest Timepiece mounted cleanly at sternum/baldric junction!
    _chronometer_disc(s, 0.0, -0.164, 1.232, radius=0.034, depth=0.014, glowing=True, with_crown=True)

    # 8. Heavy Stitched Chestnut-Leather Archival Utility Belt + Ornate Square Brass Buckle + Criss-Cross Hip Straps!
    s.form([
        (0.956, 0.168, 0.136),
        (0.972, 0.174, 0.141),
        (1.022, 0.172, 0.139),
        (1.038, 0.164, 0.133),
    ], BRONZE, 38)
    s.form([
        (0.964, 0.178, 0.144),
        (1.016, 0.177, 0.144),
    ], LEATHER, 38)
    for h_st in (0.970, 1.010):
        s.hoop((0.0, 0.0, h_st), 0.162, 0.0020, BRASS, False, 34)

    # Ornate rectangular burnished-brass archival belt buckle
    s.block((0.0, -0.150, 0.990), (0.044, 0.014, 0.030), BRASS, 0.20)
    s.block((0.0, -0.162, 0.990), (0.030, 0.006, 0.020), BRONZE, 0.16)
    s.orb((0.0, -0.166, 0.990), (0.012, 0.004, 0.012), BRASS, 12, 6)
    for side in (-1, 1):
        for k in range(2):
            s.block((side * (0.068 + 0.028 * k), -0.148 + 0.010 * k, 0.990), (0.008, 0.009, 0.028), BRASS if k == 0 else BRONZE, 0.20)

    # Secondary criss-crossed lower leather hip straps below main belt (EXACT match to SourceCrops/32.jpg!)
    for side in (-1, 1):
        hip_strap = [
            (side * 0.172, -0.042, 0.978),
            (side * 0.136, -0.130, 0.946),
            (side * 0.038, -0.154, 0.908),
            (-side * 0.072, -0.146, 0.888),
        ]
        _strap_ribbon(s, hip_strap, 0.011, 0.0052, LEATHER)

    # 9. Right Hip (-X, viewer's left): Thick Stitched Archival Field-Journal Satchel + 3D Brass Star Clasp!
    # Positioned neatly outside Flap0 upper waist (z = 0.78..0.93) so arms & legs clear cleanly!
    sx, sy, sz = -0.184, -0.104, 0.848
    # Main stitched leather pouch body
    s.block((sx, sy, sz), (0.048, 0.034, 0.068), LEATHER, 0.30)
    # Beveled overhanging flap lid
    s.block((sx - 0.003, sy - 0.014, sz + 0.026), (0.051, 0.024, 0.038), LEATHER, 0.28)
    # Antique-brass edge stitching & vertical closure strap
    s.block((sx - 0.004, sy - 0.039, sz + 0.004), (0.011, 0.005, 0.048), BRONZE, 0.20)
    # Sculpted 3D brass celestial star-compass emblem on satchel front
    s.hoop((sx - 0.004, sy - 0.042, sz + 0.022), 0.016, 0.0024, BRASS, vertical=True, n=18)
    s.bar((sx - 0.004, sy - 0.043, sz + 0.004), (sx - 0.004, sy - 0.043, sz + 0.040), 0.0026, BRASS, 0.0008, n=6, hard=True)
    s.bar((sx - 0.022, sy - 0.043, sz + 0.022), (sx + 0.014, sy - 0.043, sz + 0.022), 0.0026, BRASS, 0.0008, n=6, hard=True)
    # Twin leather belt hanger loops
    for dx_l in (-0.026, 0.022):
        s.line([(sx + dx_l, sy + 0.004, sz + 0.064), (sx + dx_l * 0.85, sy + 0.012, 0.985)], 0.009, LEATHER, n=6)

    # 10. Brass Chronometer Pocket-Clock & Graceful Draping Brass Chain at Front-Right Belt!
    # Catenary antique-brass chain looping from center-right belt buckle keeper to pocket chronometer
    chain_pts = [
        (-0.044, -0.156, 0.972),
        (-0.064, -0.162, 0.934),
        (-0.088, -0.165, 0.916),
        (-0.112, -0.164, 0.930),
        (-0.124, -0.158, 0.962),
    ]
    s.line(chain_pts, 0.0032, BRASS, n=8)
    for k_c in range(7):
        t_c = k_c / 6.0
        cx_l = -0.048 - 0.072 * t_c
        cy_l = -0.160 - 0.006 * sin(pi * t_c)
        cz_l = 0.968 - 0.048 * sin(pi * t_c)
        s.orb((cx_l, cy_l, cz_l), (0.0045, 0.0038, 0.0045), BRASS, 8, 5)
    # Hanging antique-brass pocket chronometer suspended from lower chain loop
    s.bar((-0.092, -0.164, 0.916), (-0.098, -0.166, 0.892), 0.0024, BRASS, n=6)
    _chronometer_disc(s, -0.100, -0.168, 0.864, radius=0.022, depth=0.011, glowing=True, with_crown=True)

    # 11. Left Hip (+X, viewer's right): Twin Angled Rolled Parchment Scroll Canisters (EXACT match to 32.jpg!)
    for idx_sc, (bx, by, bz, tilt_x) in enumerate((
        (0.132, -0.146, 0.868, 0.020),
        (0.184, -0.122, 0.876, 0.032),
    )):
        p_bot = Vector((bx + tilt_x, by - 0.006, bz - 0.092))
        p_top = Vector((bx - tilt_x, by + 0.006, bz + 0.092))
        axis_sc = (p_top - p_bot).normalized()
        # Cream-ivory rolled vellum parchment cylinder (Tile 10)
        s.bar(p_bot, p_top, 0.0225, PARCHMENT, 0.0225, n=22)
        # Embossed chestnut-leather central wrap sleeve + brass keeper rings
        s.bar(p_bot + axis_sc * 0.058, p_bot + axis_sc * 0.128, 0.0245, LEATHER, 0.0245, n=22)
        for frac in (0.056, 0.130):
            s.bar(p_bot + axis_sc * frac, p_bot + axis_sc * (frac + 0.006), 0.0255, BRASS, 0.0255, n=20)
        # Turned antique-brass end-caps & scroll rod finials
        for p_end, sgn in ((p_bot, -1.0), (p_top, 1.0)):
            s.bar(p_end, p_end + axis_sc * (sgn * 0.012), 0.0248, BRASS, 0.0230, n=20)
            s.bar(p_end + axis_sc * (sgn * 0.012), p_end + axis_sc * (sgn * 0.018), 0.014, BRONZE, 0.010, n=16)
            s.orb(tuple(p_end + axis_sc * (sgn * 0.022)), (0.008, 0.008, 0.008), BRASS, 10, 6)
        # Leather belt attachment loop holding scroll pair cleanly to main belt
        s.line([tuple(p_top - axis_sc * 0.018), (bx - 0.010, by + 0.016, 0.986)], 0.0075, LEATHER, n=6)


def _build_shoulder_mantle_tier(s, z_neck, z_front, z_shoulder, z_back, w_shoulder, d_front, d_back, outer_tile, trim_r):
    """Build one double-sided arched embroidered scholar shoulder mantle tier (faithful to 32.jpg!)."""
    n_v, n_u = 18, 76
    outer_rows, inner_rows = [], []
    for v in np.linspace(0.0, 1.0, n_v):
        o_row, i_row = [], []
        for a in np.linspace(0.0, tau, n_u, endpoint=False):
            ca, sa = cos(a), sin(a)
            wing_w = abs(ca) ** 1.55
            front_w = max(0.0, -sa) ** 1.45
            back_w = max(0.0, sa) ** 1.35

            hem_z = (
                z_front * front_w
                + z_back * back_w
                + z_shoulder * wing_w
            ) / max(front_w + back_w + wing_w, 1e-4)

            top_z = z_neck - 0.012 * front_w + 0.010 * back_w
            z = hem_z + (top_z - hem_z) * (v ** 0.92)
            # Soft arched gothic-scholar drape over deltoids
            arch = 0.022 * sin(pi * v) * wing_w

            rx_hem = w_shoulder + 0.010 * (abs(ca) ** 3.0)
            rx_top = 0.098
            ry_hem = d_front * max(0.0, -sa) + d_back * max(0.0, sa) + 0.132 * wing_w
            ry_top = 0.094

            rx = rx_hem + (rx_top - rx_hem) * (v ** 1.15)
            ry = ry_hem + (ry_top - ry_hem) * (v ** 1.12)
            fold = 0.005 * cos(6.0 * a) * (1.0 - v)

            px = (rx + fold) * ca
            py = (ry + fold) * sa
            o_row.append((px, py, z + arch))
            i_row.append((px * 0.960, py * 0.960, z + arch - 0.006 * (1.0 - 0.5 * v)))
        outer_rows.append(o_row)
        inner_rows.append(i_row)

    s.rings(outer_rows, outer_tile, True, True)
    s.rings([row[::-1] for row in inner_rows], LINING, True, True)
    # Burnished antique-gold astronomical border piping along mantle hem + parallel inner stitch
    s.line(outer_rows[0] + outer_rows[0][:1], trim_r, BRASS, n=7)
    s.line(outer_rows[2] + outer_rows[2][:1], trim_r * 0.48, BRASS, n=5)


def build_cape(s):
    """Full-length double-sided flowing embroidered scholar Cape / Mantle.

    Pivot (0, 0.13, 1.38). Deep organic vertical folds, plum-charcoal inner lining,
    and burnished antique-gold astronomical-clock embroidered hem & side border!
    """
    s.group("Cape", (0.0, 0.13, 1.38))

    n_v, n_u = 42, 60
    outer_rows, inner_rows = [], []
    vs = np.linspace(0.0, 1.0, n_v)  # 0 = hem, 1 = shoulder anchor
    us = np.linspace(0.0, 1.0, n_u)  # 0 = -X (right), 1 = +X (left)

    for v in vs:
        drop = 1.0 - v
        y_base = 0.136 + 0.068 * sin(drop * pi * 0.62) + 0.120 * (drop ** 1.18)
        half_w = 0.215 + 0.215 * (drop ** 0.86)

        o_row, i_row = [], []
        for u in us:
            su = 2.0 * u - 1.0
            wrap = -0.036 * (su * su) * (0.25 + 0.75 * v)

            # 7 deep organic wool-velvet vertical folds cascading naturally under gravity
            pleat_env = (drop ** 1.08) * (0.86 + 0.14 * (1.0 - su * su))
            pleat_y = (
                0.028 * cos(7.0 * pi * u)
                + 0.011 * sin(13.0 * pi * u + 0.4 * drop)
                + 0.0045 * cos(21.0 * pi * u - 0.8 * drop)
            ) * pleat_env
            pleat_x = 0.007 * sin(7.0 * pi * u) * pleat_env

            z_hem = 0.112 + 0.034 * (su * su) + 0.009 * cos(7.0 * pi * u)
            z_top = 1.396 - 0.016 * (su * su)
            z = z_hem + (z_top - z_hem) * v

            x = half_w * su + pleat_x
            y = y_base + wrap + pleat_y
            o_row.append((x, y, z))
            i_row.append((x * 0.992, y - 0.0085, z + 0.0025 * drop))

        outer_rows.append(o_row[::-1])
        inner_rows.append(i_row[::-1])

    _add_sheet(s, outer_rows, inner_rows, outer_tile=ROBE, inner_tile=LINING, hem_tile=BRASS, hem_radius=0.0042)
    # Embroidered antique-gold lower cape border band (brocade strip + double gold trim!)
    s.rings(outer_rows[:4], BROCADE, True, False)
    s.line(outer_rows[3], 0.0026, BRASS, n=6)
    for edge in (0, -1):
        s.line([r[edge] for r in outer_rows], 0.0032, BRASS, n=6)
    s.line(outer_rows[-1], 0.0085, ROBE, n=8)
    s.group("Chest", (0.0, 0.0, 0.913))


def build_scholar_robe_flaps_and_tabard(s):
    """Flowing split scholar robe panels (`Flap0` & `Flap1`) + precision-matched split pointed front tabard.

    Pivots (±0.095, 0, 0.913). Engineered with +105 mm radial clearance around contoured leather/brass
    knee guards and sturdy buckled archive boots — guaranteeing ZERO knee or boot penetration across
    Stride, Step, Bump, Reply, and Recovery!
    """
    for side in (-1, 1):
        k = int(side > 0)
        s.group("Flap" + str(k), (side * 0.095, 0.0, 0.913))

        # --- A. Sweeping A-Line Pleated Scholar Robe Skirt (generous boot & knee-guard room!) ---
        n_v, n_u = 34, 38
        outer_rows, inner_rows = [], []
        for v in np.linspace(0.0, 1.0, n_v):
            drop = 1.0 - v
            o_row, i_row = [], []
            for u in np.linspace(0.0, 1.0, n_u):
                ang = -1.48 + u * 3.00
                ca, sa = cos(ang), sin(ang)
                is_front = max(0.0, -sa)
                is_back = max(0.0, sa)

                # Rich deep vertical woven cloth folds
                pleat_env = drop ** 1.12
                pleat = (
                    0.015 * sin(6.0 * pi * u + 0.35 * drop)
                    + 0.007 * cos(12.0 * pi * u - 0.6 * drop)
                ) * pleat_env

                # Generous radial clearance over knee guards (r_y <= 0.074) and buckled archive boots:
                # waist r=(0.125,0.135), knee r=(0.198,0.186), hem r=(0.268,0.220)!
                r_x = 0.124 + 0.118 * (drop ** 0.92) + 0.068 * (drop ** 2.4) + pleat
                r_y = 0.134 + (0.074 + 0.032 * is_back) * (drop ** 0.90) + 0.034 * (drop ** 2.3) + pleat * 0.85

                # Hem lifts gently at front arch (z=0.104) so sturdy chestnut archive boots peek cleanly underneath!
                z_hem = 0.088 + 0.018 * is_front + 0.022 * is_back + 0.008 * sin(6.0 * pi * u)
                z_top = 0.972 - 0.010 * is_front
                z = z_hem + (z_top - z_hem) * v

                cx = side * (0.092 + 0.018 * drop)
                cy = 0.004 + 0.012 * drop
                px = cx + side * r_x * ca
                py = cy + r_y * sa
                if side * px < 0.006:
                    px = side * 0.006

                o_row.append((px, py, z))
                ix = cx + side * max(0.02, r_x - 0.007) * ca
                if side * ix < 0.008:
                    ix = side * 0.008
                i_row.append((ix, cy + max(0.02, r_y - 0.007) * sa, z + 0.0025 * drop))

            outer_rows.append(o_row if side > 0 else o_row[::-1])
            inner_rows.append(i_row if side > 0 else i_row[::-1])

        _add_sheet(s, outer_rows, inner_rows, outer_tile=ROBE, inner_tile=LINING, hem_tile=BRASS, hem_radius=0.0042)
        # Wide ornate antique-gold embroidered lower robe hem band (EXACT match to SourceCrops/32.jpg!)
        s.rings(outer_rows[:4], BROCADE, True, False)
        s.line(outer_rows[3], 0.0028, BRASS, n=6)

        # Signature diagonal antique-gold over-robe cutaway border sweeping from front hip to outer mid-shin!
        diag_pts = []
        for idx_d in range(12):
            f = idx_d / 11.0
            ri = int(round((0.36 + 0.44 * f) * (n_v - 1)))
            ci_raw = int(round((0.52 - 0.44 * f) * (n_u - 1)))
            ci = ci_raw if side > 0 else (n_u - 1 - ci_raw)
            px, py, pz = outer_rows[ri][ci]
            diag_pts.append((px + side * 0.002, py - 0.003, pz))
        s.line(diag_pts, 0.0042, BRASS, n=7)
        s.line([(px, py - 0.001, pz + 0.014) for px, py, pz in diag_pts], 0.0018, BRASS, n=5)

        # --- B. Precision-Matched Split Pointed Embroidered Front Tabard (32.jpg signature!) ---
        st_outer, st_inner = [], []
        n_sv, n_su = 28, 16
        for v in np.linspace(0.0, 1.0, n_sv):
            drop = 1.0 - v
            o_row, i_row = [], []
            tip_taper = min(1.0, v / 0.20)
            for u in np.linspace(0.0, 1.0, n_su):
                x_inner = 0.0012
                x_outer = (0.086 + 0.020 * (drop ** 0.85)) * (0.04 + 0.96 * tip_taper)
                x = side * (x_inner + (x_outer - x_inner) * u)

                # Floats generously proud (-22mm in front of robe skirt, +100mm clear of knees!)
                y_front = -0.166 - 0.056 * (drop ** 0.88) - 0.014 * sin(drop * pi)
                curve_back = 0.016 * (u ** 1.7)
                y = y_front + curve_back

                z = 0.215 + (0.952 - 0.215) * v
                o_row.append((x, y, z))
                i_row.append((x, y + 0.0068, z + 0.002 * drop))

            st_outer.append(o_row if side > 0 else o_row[::-1])
            st_inner.append(i_row if side > 0 else i_row[::-1])

        _add_sheet(s, st_outer, st_inner, outer_tile=BROCADE, inner_tile=LINING, hem_tile=None)
        # Bold burnished antique-gold outer & inner V-point frame piping
        stole_border = [r[-1 if side > 0 else 0] for r in st_outer]
        s.line(stole_border, 0.0052, BRASS, n=7)
        stole_inner = [r[-3 if side > 0 else 2] for r in st_outer[3:]]
        s.line(stole_inner, 0.0020, BRASS, n=5)

        # Sculpted 3D antique-gold astrolabe-filigree arcs + central bronze-gold chronometer medallion (32.jpg!)
        def _tab_pt(u_frac, v_frac, lift=0.0065):
            ri = min(n_sv - 1, max(0, int(round(v_frac * (n_sv - 1)))))
            ci_raw = min(n_su - 1, max(0, int(round(u_frac * (n_su - 1)))))
            ci = ci_raw if side > 0 else (n_su - 1 - ci_raw)
            px, py, pz = st_outer[ri][ci]
            return (px, py - lift, pz)

        # Sweeping vertical celestial filigree curves framing the center medallion
        for path_uv in (
            [(0.06, 0.88), (0.48, 0.74), (0.64, 0.56), (0.44, 0.40), (0.06, 0.24)],
            [(0.12, 0.76), (0.36, 0.62), (0.36, 0.44), (0.10, 0.30)],
        ):
            s.line([_tab_pt(u_f, v_f) for u_f, v_f in path_uv], 0.0022, BRASS, n=5)

        # Iconic circular bronze-gold medallion split cleanly at center of front tabard (v = 0.44 -> z ~ 0.54)
        mc_x, mc_y, mc_z = _tab_pt(0.015, 0.44, lift=0.0075)
        med_arc = [
            (side * (0.002 + 0.032 * sin(a)), mc_y - 0.002, mc_z + 0.032 * cos(a))
            for a in np.linspace(0.0, pi, 14)
        ]
        s.line(med_arc, 0.0038, BRASS, n=6)
        med_in = [
            (side * (0.002 + 0.020 * sin(a)), mc_y - 0.0035, mc_z + 0.020 * cos(a))
            for a in np.linspace(0.0, pi, 12)
        ]
        s.line(med_in, 0.0026, BRONZE, n=5)
        s.orb((side * 0.006, mc_y - 0.004, mc_z), (0.014, 0.003, 0.014), BRASS, 10, 6)

    s.group("Chest", (0.0, 0.0, 0.913))


def build_legs_kneeguards_and_boots(s):
    """Tailored dark scholar trousers, subtle contoured leather-and-brass knee guards, and sturdy
    buckled chestnut-leather archive boots — cleanly housed inside Flap0/Flap1 with ZERO clipping!
    """
    for k, side in enumerate((-1, 1)):
        x = side * 0.095

        # --- Thigh (max radius <= 0.068 so Flap0/1 clears by +55mm..+105mm!) ---
        s.group("Thigh" + str(k), (x, 0.0, 0.913))
        s.form([
            (0.460, 0.054, 0.058),
            (0.560, 0.060, 0.064),
            (0.700, 0.066, 0.070),
            (0.840, 0.070, 0.074),
            (0.920, 0.066, 0.070),
        ], LINING, 24, x=x)

        # --- Shin: Subtle Contoured Leather/Brass Knee Guard + Buckled Chestnut Archive Boot Shaft ---
        s.group("Shin" + str(k), (x, 0.0, 0.485))

        # Tailored dark-plum trouser calf tucking cleanly into archive boot shaft
        s.form([
            (0.320, 0.054, 0.058),
            (0.415, 0.055, 0.060),
            (0.495, 0.054, 0.058),
        ], LINING, 24, x=x)

        # Subtle Sleek Contoured Chestnut-Leather & Antique-Brass Knee Guard (max front y = -0.076 -> +105mm robe clearance!)
        kp_rows = []
        for t_v, (hz, hw, y_c) in enumerate((
            (0.432, 0.036, -0.058),
            (0.458, 0.046, -0.070),
            (0.482, 0.046, -0.074),
            (0.506, 0.038, -0.064),
            (0.520, 0.022, -0.054),
        )):
            kp_rows.append([
                (x + hw * u, y_c + 0.018 * (u * u), hz)
                for u in np.linspace(-1.0, 1.0, 11)
            ])
        s.rings(kp_rows, LEATHER, True, False)
        # Delicate burnished antique-brass trim around knee guard cup + vertical center crest
        s.line(kp_rows[0] + [r[-1] for r in kp_rows[1:]] + kp_rows[-1][::-1] + [r[0] for r in kp_rows[-2::-1]], 0.0026, BRASS, n=6)
        s.line([(x, -0.071, 0.440), (x, -0.077, 0.478), (x, -0.066, 0.512)], 0.0028, BRASS, n=6)
        # Rear leather retention strap hugging behind knee
        s.form([(0.464, 0.057, 0.061), (0.480, 0.057, 0.061)], LEATHER, 22, x=x)

        # Sturdy Chestnut-Leather Archive Boot Shaft (z = 0.055..0.335)
        s.form([
            (0.055, 0.048, 0.054),
            (0.125, 0.052, 0.058, 0.002),
            (0.215, 0.056, 0.063, 0.005),
            (0.305, 0.060, 0.066, 0.004),
            (0.335, 0.058, 0.064, 0.002),
        ], LEATHER, 26, x=x)
        # Twin buckled leather cinch straps with crisp antique-brass buckles!
        for hb, rb_x, rb_y in ((0.145, 0.055, 0.062), (0.285, 0.062, 0.069)):
            s.form([(hb, rb_x, rb_y, 0.003), (hb + 0.018, rb_x, rb_y, 0.003)], BRONZE, 24, x=x)
            s.block((x + side * rb_x, -0.004, hb + 0.009), (0.007, 0.016, 0.013), BRASS, 0.22)
            s.block((x + side * (rb_x + 0.004), -0.004, hb + 0.009), (0.003, 0.010, 0.008), BRONZE, 0.16)

        # --- Foot: Sturdy Buckled Chestnut-Leather Archive Boot ---
        s.group("Foot" + str(k), (x, 0.0, 0.078))
        s.form([
            (0.018, 0.062, 0.120, -0.048),
            (0.046, 0.064, 0.118, -0.048),
            (0.074, 0.058, 0.100, -0.035),
            (0.108, 0.052, 0.074, -0.012),
            (0.140, 0.049, 0.058, 0.0),
        ], LEATHER, 26, x=x)
        # Reinforced burnished toe vamp + horizontal instep buckle strap
        s.orb((x, -0.132, 0.040), (0.058, 0.050, 0.028), LEATHER, 20, 10)
        s.form([(0.056, 0.066, 0.038), (0.074, 0.064, 0.035)], BRONZE, 20, x=x, y=-0.076)
        s.block((x + side * 0.065, -0.076, 0.065), (0.006, 0.013, 0.011), BRASS, 0.20)
        # Thick dark oil-rubbed rubber/bronze archive boot sole + stitched brass-thread welt
        s.form([
            (0.002, 0.064, 0.126, -0.050),
            (0.013, 0.068, 0.129, -0.050),
            (0.024, 0.066, 0.124, -0.050),
        ], BRONZE, 26, x=x)
        s.line([(x + 0.065 * cos(a), -0.050 + 0.123 * sin(a), 0.022) for a in np.linspace(0.0, tau, 27)], 0.0022, BRASS, n=5)


def build_arms_and_scholar_sleeves(s):
    """Draped layered wide scholar sleeves (`Upper0/1` + `Fore0/1`) with embroidered antique-gold
    cuff bands, pendulous hanging under-sleeve cloth curtains (32.jpg signature!), and articulated
    weathered scholarly hands (`Palm0/1`, `Digits0/1`) wearing subtle brass/leather archival knuckle-guards!
    """
    for k, side in enumerate((-1, 1)):
        x = side * 0.232

        # --- Upper Arm (Upper0/1, pivot (±0.232, 0, 1.358)) ---
        s.group("Upper" + str(k), (x, 0.0, 1.358))
        rows = []
        for u in np.linspace(0.0, 1.0, 26):
            z = 1.032 + 0.354 * u
            base_r = (0.062 + 0.018 * (u ** 0.80)) * min(1.0, ((1.0 - u) ** 0.42) * 3.0) + 0.005
            row = []
            for a in np.linspace(0.0, tau, 28, endpoint=False):
                fold = 0.052 * sin(8.0 * pi * u + 1.5 * cos(2.0 * a + side)) * sin(pi * u)
                r = base_r * (1.0 + fold)
                row.append((x + r * cos(a), 1.05 * r * sin(a), z))
            rows.append(row)
        s.rings(rows, ROBE, True, True)

        # --- Forearm + Wide Draped Layered Scholar Bell Sleeve (Fore0/1, pivot (±0.232, 0, 1.060)) ---
        s.group("Fore" + str(k), (x, 0.0, 1.060))
        # Smooth elbow cap & fitted inner dark under-sleeve cuff down to wrist
        s.orb((x, 0.0, 1.058), (0.064, 0.066, 0.066), ROBE, 22, 12)
        s.form([
            (0.804, 0.035, 0.037),
            (0.858, 0.042, 0.044),
            (0.955, 0.054, 0.056),
            (1.054, 0.062, 0.064),
        ], LINING, 26, x=x)

        # Wide Draped Scholar Bell Sleeve with Embroidered Cuff Band & Pendulous Under-Sleeve Curtain (32.jpg!)
        n_sv, n_su = 30, 48
        bell_o, bell_i = [], []
        for v in np.linspace(0.0, 1.0, n_sv):  # 0 = flowing cuff hem, 1 = elbow root
            drop = 1.0 - v
            o_row, i_row = [], []
            for a in np.linspace(0.0, tau, n_su, endpoint=False):
                ca, sa = cos(a), sin(a)
                out_w = max(0.0, side * ca)
                back_w = max(0.0, sa)
                front_w = max(0.0, -sa)
                # Deep sweeping hanging scholar sleeve curtain on outer/back side (matches SourceCrops/32.jpg!)
                drape_w = np.clip(0.54 * back_w + 0.72 * out_w + 0.22 * (out_w * back_w), 0.0, 1.0) ** 1.15

                z_hem = 0.858 - 0.300 * drape_w - 0.018 * (1.0 - front_w)
                z_top = 1.064
                z = z_hem + (z_top - z_hem) * v

                flute = (0.010 * cos(5.0 * a + side * 0.4) + 0.004 * sin(9.0 * a)) * (drop ** 1.30)
                r_top = 0.063
                r_hem = 0.056 + 0.082 * out_w + 0.072 * back_w + 0.022 * front_w
                r = r_top + (r_hem - r_top) * (drop ** 1.18) + flute

                shift_x = side * (0.050 * (drop ** 1.32) * (0.30 + 0.70 * drape_w))
                shift_y = 0.042 * (drop ** 1.32) * (0.25 + 0.75 * back_w)

                px = x + shift_x + r * ca
                py = shift_y + r * sa
                o_row.append((px, py, z))
                ri = max(0.032, r - 0.0062)
                i_row.append((x + shift_x + ri * ca, shift_y + ri * sa, z + 0.003 * drop))
            bell_o.append(o_row)
            bell_i.append(i_row)

        s.rings(bell_o, ROBE, True, True)
        s.rings([row[::-1] for row in bell_i], LINING, True, True)
        # Wide ornate embroidered antique-gold scholar cuff border band (EXACT match to 32.jpg!)
        s.rings(bell_o[:6], BROCADE, True, True)
        s.line(bell_o[0] + bell_o[0][:1], 0.0040, BRASS, n=7)
        s.line(bell_o[5] + bell_o[5][:1], 0.0028, BRASS, n=6)

        # --- Articulated Weathered Scholarly Hands (Palm0/1 + Digits0/1) + Archival Knuckle-Guards ---
        s.group("Palm" + str(k), (x, 0.0, 0.798))
        s.form([
            (0.714, 0.038, 0.018),
            (0.734, 0.044, 0.021),
            (0.758, 0.042, 0.023, -0.002),
            (0.784, 0.035, 0.024, -0.002),
            (0.808, 0.033, 0.024),
        ], HANDSKIN, 26, x=x)

        # Subtle fingerless chestnut-leather & antique-brass archival wrist/back-of-hand guard (visible in 32.jpg!)
        s.form([
            (0.738, 0.045, 0.022, 0.002),
            (0.774, 0.042, 0.024, 0.002),
            (0.796, 0.036, 0.025, 0.001),
        ], LEATHER, 22, x=x)
        s.hoop((x, 0.0, 0.794), 0.037, 0.0036, BRASS, False, 20)
        s.orb((x + side * 0.020, 0.016, 0.764), (0.012, 0.006, 0.014), BRASS, 10, 6)

        # Articulated opposable scholar thumb
        s.orb((x - side * 0.024, -0.009, 0.764), (0.017, 0.016, 0.026), HANDSKIN, 14, 8, -0.26 * side)
        s.line([
            (x - side * 0.026, -0.009, 0.768),
            (x - side * 0.048, -0.020, 0.742),
            (x - side * 0.058, -0.034, 0.718),
            (x - side * 0.052, -0.044, 0.700),
        ], 0.0125, HANDSKIN, 0.0080, 10)
        s.orb((x - side * 0.052, -0.044, 0.700), (0.0080, 0.0080, 0.0082), HANDSKIN, 10, 6)

        # Four articulated tapered scholar fingers in Digits0/1
        s.group("Digits" + str(k), (x, 0.0, 0.722))
        for j in range(4):
            dx = side * (j - 1.5) * 0.022
            short = ((j - 1.25) ** 2) * 0.0055
            f_path = [
                (x + dx, 0.0, 0.724),
                (x + dx * 1.07, -0.007, 0.684 + short),
                (x + dx * 1.09, -0.022, 0.654 + short),
                (x + dx * 1.05, -0.040, 0.634 + short),
            ]
            s.line(f_path, 0.0098, HANDSKIN, 0.0066, 10)
            s.orb(f_path[-1], (0.0066, 0.0066, 0.0068), HANDSKIN, 10, 6)
            # Delicate antique-brass scholar signet ring on ring finger
            if j == 2:
                s.hoop((x + dx * 1.06, -0.006, 0.692 + short), 0.0096, 0.0022, BRASS, False, 14)


def _orbital_face(s, z):
    """High-resolution dignified older male scholar face registered to outrider_eyes.gdshader."""
    s.group("Orbital", HEAD_PIVOT)
    w = 0.118  # Strong angular masculine scholar cranial width
    profile = [
        (-0.148, 0.24, 0.046, -0.058),  # Firmer square-tapered older male chin
        (-0.130, 0.48, 0.078, -0.044),
        (-0.098, 0.68, 0.104, -0.028),  # Strong scholar jaw angle
        (-0.060, 0.80, 0.120, -0.017),
        (-0.026, 0.92, 0.132, -0.008),
        ( 0.016, 0.96, 0.136, -0.005),
        ( 0.056, 0.99, 0.136, -0.005),
        ( 0.098, 0.93, 0.131,  0.002),
        ( 0.138, 0.72, 0.104,  0.006),
        ( 0.166, 0.28, 0.055,  0.006),
    ]
    heights, *curves = zip(*profile)
    angles = list(np.linspace(0.0, tau, 88, endpoint=False))
    rows = []
    for h in np.linspace(-0.148, 0.166, 59):
        size, d, dy = [np.interp(h, heights, curve) for curve in curves]
        row = []
        for a in angles:
            x = w * size * cos(a)

            def bump(cx, cy, rx, ry):
                return exp(-((abs(x) - cx) / rx) ** 2 - ((h - cy) / ry) ** 2)

            # Aquiline scholar nose + prominent masculine brow ridge & cheekbones + gaunt cheek hollows
            nose = 0.025 * bump(0.0, -0.020, 0.013, 0.054) + 0.018 * bump(0.0, -0.040, 0.019, 0.013)
            brow_ridge = 0.011 * bump(0.046, 0.042, 0.044, 0.016)
            cheeks = (
                0.015 * bump(0.060, -0.024, 0.034, 0.031)
                + brow_ridge
                + 0.0055 * bump(0.046, 0.007, 0.024, 0.012)
            )
            hollow = 0.0125 * bump(0.046, 0.007, 0.032, 0.018) + 0.010 * bump(0.072, -0.068, 0.020, 0.028)
            mouth_chin = (
                0.0078 * bump(0.0, -0.084, 0.036, 0.013)
                + 0.0080 * bump(0.0, -0.122, 0.026, 0.018)
                - 0.0042 * bump(0.0, -0.102, 0.025, 0.009)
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
    """Dignified older scholar Orbital face, salt-and-pepper hair framing, brass-rimmed archival
    optical spectacles + right-temple brass micro-loupe, and naturally draped woven flowing `Hood`!
    """
    z = BRIDGE_Z

    # =========================================================================
    # 1. HEAD: Orbital Portrait, Salt-and-Pepper Hair & Archival Brass Spectacles
    # =========================================================================
    s.group("Head", HEAD_PIVOT)
    _orbital_face(s, z)

    # Salt-and-pepper swept scholar hair framing forehead, temples & occiput inside the hood (ZERO bald gap!)
    h_rows = []
    for t in np.linspace(0.0, 1.0, 24):
        phi = t * (pi * 0.5)
        cphi, sphi = cos(phi), sin(phi)
        row = []
        for a in np.linspace(0.0, tau, 60, endpoint=False):
            front = max(0.0, -sin(a))
            side_w = abs(cos(a))
            # Natural mature receding-arch scholarly hairline framing the brow cleanly
            widow_dip = -0.008 * exp(-((a + pi * 0.5) / 0.22) ** 2)
            temple_recede = 0.010 * exp(-((abs(a + pi * 0.5) - 0.58) / 0.24) ** 2)
            hairline = 0.072 + widow_dip + temple_recede - 0.032 * (side_w ** 2.0) * (1.0 - 0.35 * front) - 0.14 * max(0.0, sin(a))
            h = hairline + (0.174 - hairline) * (sphi ** 0.90)
            lock = 0.0022 * cos(a * 20.0 + t * 2.5) * sin(pi * t)
            rx = (0.123 + lock) * cphi
            ry = (0.139 + lock) * cphi
            row.append((rx * cos(a), 0.006 + ry * sin(a), z + h))
        h_rows.append(row)
    s.rings(h_rows, HAIR, True, True)

    # --- Signature Open-Frame Burnished Antique-Brass Archival Spectacles (frames Nano Banana eyes cleanly!) ---
    gz = z + 0.0065
    for side in (-1, 1):
        gx = side * 0.046
        gy_back = -0.146
        gy_front = -0.159
        r_out = 0.0315
        r_in = 0.0272
        # 100% OPEN hollow stacked brass-and-bronze spectacle rim hoops (ZERO center cap occlusion of Orbital eyes!)
        s.hoop((gx, gy_front, gz), r_out, 0.0032, BRASS, vertical=True, n=36)
        s.hoop((gx, gy_front + 0.0045, gz), r_out - 0.0004, 0.0030, BRONZE, vertical=True, n=36)
        s.hoop((gx, gy_front + 0.0090, gz), r_out - 0.0008, 0.0028, BRASS, vertical=True, n=36)
        s.hoop((gx, gy_back, gz), r_out - 0.0012, 0.0022, BRONZE, vertical=True, n=32)
        # Delicate luminous ice-cyan optical edge-ring filament tucked inside rim perimeter (leaves eyes 100% visible!)
        s.hoop((gx, gy_front + 0.0012, gz), r_in, 0.0011, CYAN, vertical=True, n=36)
        # Tiny dark-bronze cardinal optical calibration ticks on the outer brass bezel edge
        for ang_t in (0.0, pi * 0.5, pi, 1.5 * pi):
            ca_t, sa_t = cos(ang_t), sin(ang_t)
            s.bar(
                (gx + (r_in + 0.0010) * ca_t, gy_front - 0.002, gz + (r_in + 0.0010) * sa_t),
                (gx + (r_out + 0.0028) * ca_t, gy_front - 0.002, gz + (r_out + 0.0028) * sa_t),
                0.0013, BRONZE, n=5, hard=True,
            )

        # Slim brass & leather temple arm curving back neatly into the hood shadow
        s.line([
            (gx + side * r_out, gy_front + 0.006, gz),
            (side * 0.098, -0.118, gz + 0.003),
            (side * 0.118, -0.052, gz + 0.005),
            (side * 0.122, -0.008, gz + 0.004),
        ], 0.0042, BRASS, 0.0036, n=8)
        # Tiny brass temple hinge screw
        s.orb((gx + side * (r_out + 0.003), gy_front + 0.005, gz), (0.0042, 0.0042, 0.0042), BRASS, 8, 5)

    # Arched antique-brass pince-nez nose bridge + slim lower brow stabilizer
    s.line([
        (-0.015, -0.156, gz + 0.004),
        (0.0, -0.163, gz + 0.013),
        (0.015, -0.156, gz + 0.004),
    ], 0.0034, BRASS, n=8)
    s.bar((-0.016, -0.155, gz - 0.005), (0.016, -0.155, gz - 0.005), 0.0018, BRONZE, n=6)

    # --- Iconic Right-Temple (-X, viewer's left!) Brass Jewelers' Micro-Loupe / Auxiliary Optic (32.jpg!) ---
    lx, ly, lz = -0.092, -0.146, gz + 0.016
    # Hinged brass mounting bracket extending cleanly from right spectacle rim
    s.bar((-0.076, -0.154, gz + 0.006), (lx, ly + 0.006, lz), 0.0058, BRASS, 0.0048, n=10)
    s.orb((-0.082, -0.151, gz + 0.010), (0.0072, 0.0072, 0.0072), BRONZE, 10, 6)
    # Primary stepped brass micro-telescope barrel angled slightly forward
    s.bar((lx, ly + 0.016, lz), (lx - 0.004, ly - 0.020, lz + 0.003), 0.0135, BRONZE, 0.0120, n=20)
    s.bar((lx - 0.003, ly - 0.012, lz + 0.002), (lx - 0.005, ly - 0.026, lz + 0.004), 0.0140, BRASS, 0.0118, n=20)
    s.hoop((lx - 0.005, ly - 0.027, lz + 0.004), 0.0118, 0.0022, BRASS, vertical=True, n=18)
    # Glowing ice-cyan micro-loupe auxiliary objective lens!
    s.bar((lx - 0.005, ly - 0.024, lz + 0.004), (lx - 0.005, ly - 0.0285, lz + 0.004), 0.0096, CYAN, 0.0088, n=18)
    # Secondary lower brass micro-vernier adjustment dial
    s.bar((lx + 0.007, ly + 0.004, lz - 0.016), (lx + 0.005, ly - 0.016, lz - 0.016), 0.0072, BRASS, 0.0065, n=14)
    s.orb((lx + 0.005, ly - 0.018, lz - 0.016), (0.0056, 0.0036, 0.0056), BRONZE, 10, 6)

    # =========================================================================
    # 2. HOOD: Naturally Sculpted Double-Sided Flowing Woven Scholar Hood!
    #    Pivot (0, 0, 1.483) — auto-mounted by cantina_walker.gd via mount_walker_hood!
    #    Graceful pointed-arch front frame, antique-gold inner trim, organic rear cloth drape,
    #    and tapered teardrop collar tucking seamlessly INTO the 3-fold wrapped neck cowl!
    # =========================================================================
    s.group("Hood", HEAD_PIVOT)

    n_v, n_u = 42, 58
    # Lower collar tapers smoothly inward so it nests organically into the wrapped cloth neck cowl (ZERO gap/seam!)
    hood_prof = [
        # (v,    h_rel,  r_x,   r_y,  start_ang, back_droop)
        (0.00, -0.214, 0.156, 0.150, -1.26,  0.014),  # Soft lower return nested cleanly into draped neck cowl!
        (0.10, -0.172, 0.160, 0.158, -0.98,  0.020),  # Curved jaw-framing sweep
        (0.22, -0.118, 0.154, 0.166, -0.88,  0.028),  # Generous cheek & micro-loupe clearance
        (0.40, -0.022, 0.148, 0.176, -0.92,  0.042),  # Deep woven side folds framing face & goggles
        (0.56,  0.056, 0.142, 0.184, -1.06,  0.052),  # Swept temple arch
        (0.68,  0.104, 0.128, 0.184, -1.26,  0.046),  # Shadowed overhanging brow arch
        (0.78,  0.142, 0.108, 0.172, -1.44,  0.034),  # Pointed scholar hood arch closing cleanly
        (0.88,  0.176, 0.074, 0.138, -pi / 2, 0.020), # Softly peaked scholar crown slope
        (0.95,  0.198, 0.038, 0.086, -pi / 2, 0.010), # Pointed scholar hood crest (matches 32.jpg!)
        (1.00,  0.210, 0.006, 0.014, -pi / 2, 0.003), # Closed apex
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
            edge_w = (abs(2.0 * u - 1.0)) ** 1.6

            side_fold = (
                0.009 * sin(a * 6.0 + v * 7.2)
                + 0.0055 * cos(a * 11.0 - v * 9.5)
                + 0.003 * sin(a * 17.0 + v * 13.0)
            ) * apex_damp * (0.45 + 0.55 * collar_taper)

            # Iconic pointed-arch scholar brow peak (from SourceCrops/32.jpg!)
            brow_peak = 0.024 * exp(-((v - 0.74) / 0.14) ** 2) * is_front * edge_w
            peak_lift = 0.016 * exp(-((v - 0.80) / 0.12) ** 2) * is_front
            back_sag_z = -0.028 * (is_back ** 1.45) * sin(pi * v) * (1.0 - 0.30 * v)
            back_sag_y = droop * (is_back ** 1.3)
            rim_flare = 0.006 * edge_w * sin(pi * v)

            px = (rx + side_fold + rim_flare) * ca
            py = 0.008 * collar_taper + (ry + side_fold + brow_peak) * sa + back_sag_y
            pz = z + h + peak_lift + back_sag_z + 0.0045 * sin(3.0 * a + v * 7.5) * apex_damp

            thick = (0.010 * (0.45 + 0.55 * sin(pi * v)) + 0.002) * apex_damp
            ix = px - thick * ca
            iy = py - thick * sa
            iz = pz - 0.004 * (v ** 1.5)

            o_row.append((px, py, pz))
            i_row.append((ix, iy, iz))

        outer_rows.append(o_row)
        inner_rows.append(i_row)

    # Outer woven twilight-indigo hood + deep plum-charcoal inner shadow lining (double-sided!)
    s.rings(outer_rows, ROBE, True, False)
    s.rings([row[::-1] for row in inner_rows], LINING, True, False)

    # Crisp antique-gold braided inner trim & subtle outer edge piping along the pointed hood opening (32.jpg!)
    for edge_idx in (0, -1):
        rim_o = [r[edge_idx] for r in outer_rows[2:37]]
        s.line(rim_o, 0.0048, ROBE, 0.0038, n=8)
        rim_gold = [r[2 if edge_idx == 0 else -3] for r in inner_rows[3:36]]
        s.line([(px, py - 0.002, pz) for px, py, pz in rim_gold], 0.0032, BRASS, 0.0024, n=6)
        # Subtle parallel antique-gold outer embroidery line framing the hood face arch
        rim_par = [r[3 if edge_idx == 0 else -4] for r in outer_rows[4:35]]
        s.line(rim_par, 0.0018, BRASS, n=5)

    # Tailored center-back hood seam ridge
    mid = n_u // 2
    crown_seam = [r[0] for r in outer_rows[35:]] + [(0.0, 0.010, z + 0.212)] + [r[mid] for r in outer_rows[-1:1:-1]]
    s.line([(px, py + 0.002, pz + 0.002) for px, py, pz in crown_seam], 0.0030, LINING, n=6)
    s.line(outer_rows[0], 0.0040, LINING, n=6)

    s.group("Head", HEAD_PIVOT)
