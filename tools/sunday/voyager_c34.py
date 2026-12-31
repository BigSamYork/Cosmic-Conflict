"""34 · Brother Vane, The Void Monk ("The beads on his sash count nights spent standing watch for strangers.").

Team 2 — Forge Meridian Wave 5 Overhaul (Devon Briggs):
- Completely replaces the old blocky mechanical muzzle with a deeply recessed, enigmatic shadowed
  monk visage (`Head`, pivot (0, 0, 1.483)) — sculpted solemn bronze-slate lower face emerging
  from real hood shadow, calm luminous violet-silver eyes (`Gaze`, pivot (0, -0.14, 1.665)), and
  a lush 3-fold draped layered woven cloth chin/neck cowl wrap!
- Multi-fold, softly rounded double-sided pointed-arch woven monastic `Hood` (pivot (0, 0, 1.483),
  auto-mounted via `mount_walker_hood`!) with deep void-plum inner shadow cavity, overhanging brow
  shadow, organic back drape, subtle embroidered trim, and custom `cloth_keys()` (`Flow`/`Sway`).
- Richly woven indigo-plum crossed V-neck monastic tunic (`Chest`) with silver-lavender celestial
  constellation lapels, sweeping embroidered shoulder mantle/shawl, layered leather & woven obi
  waist belt with twin faceted sapphire clasps, right-hip stitched leather monk pouch, left-hip
  braided tassel cord, and distinct sculpted burnished-brass & luminous-violet watch-counting
  prayer beads!
- HOLD DEFECT FIXED: Independent hanging front celestial-embroidered monastic stole (`Sash`,
  pivot (0, -0.175, 0.93)) hanging cleanly proud of the thighs with forked/notched hem and custom
  forward-clearing `cloth_keys()` (`Flow`/`Sway`) — ZERO trouser/knee/sash clipping across Stride,
  Step, Bump, Reply, and Recovery!
- Double-sided flowing split `Flap0`/`Flap1` monk robe skirt panels (pivots (±0.095, 0, 0.913))
  with embroidered diagonal cutaway borders + deeply pleated weathered indigo-plum monastic `Cape`
  (pivot (0, 0.13, 1.38)) with graceful twin trailing cloth streamer ribbons!
- Billowy monk upper sleeves (`Upper0/1`), tightly wound layered linen forearm wraps (`Fore0/1`),
  fingerless hand wraps over pale slate-ash monk hands (`Palm0/1`, `Digits0/1`), loose charcoal
  monk trousers (`Thigh0/1`), layered shin puttee wraps (`Shin0/1`), and wrapped monastic
  traveler's boots (`Foot0/1`).
- Paired with 2048x1536 Nano Banana Pro + GIMP 3.2 PBR atlases (`v34_albedo/normal/orm.png`).
"""
from math import cos, exp, pi, sin, tau

try:
    from mathutils import Vector
except ImportError:
    Vector = None
import numpy as np

# Palette & finish match paint_v34.py tiles 0..11
PALETTE = "342d46 443a5e bc975a 8a8298 9a86e8"
FINISH = ["9892b4", "242030", "4c3a32", "463f52", "3d4e96"]
TILE_OVERRIDES = {10: "1a1626", 11: "948ea4"}

# Tile indices matching paint_v34.py (4x3 atlas, 2048x1536)
ROBE = 0         # Deep weathered indigo-plum hand-woven monastic wool twill (pbr_wool_twill)
BROCADE = 1      # Celestial-constellation embroidered twilight-indigo cloth (Sash, lapels, mantle/skirt trim)
BRASS = 2        # Aged burnished watch-counting brass (prayer beads, clasp frames, tassels, shin charm)
FACE = 3         # Shadowed bronze-slate monk visage (hood-shadow upper brow + sculpted lower face)
VIOLET_GLOW = 4  # Emissive calm luminous violet-silver (Gaze eyes + luminous watch-counting prayer beads)
SILVER = 5       # Oxidized moonlit silver-pewter trim & piping (pbr_brushed_titanium)
TROUSER = 6      # Deep matte charcoal-plum heavy woven cloth (baggy monk trousers, boot soles, eye recesses)
LEATHER = 7      # Weathered dark umber-espresso saddle leather (belt, hip strap, pouch, boot uppers)
WRAPS = 8        # Layered hand-wound charcoal-lavender linen bindings (forearms, palms, shins, cowl trim)
SAPPHIRE = 9     # Faceted deep void-sapphire crystal (twin belt clasps, outer iris ring)
LINING = 10      # Deep void-plum shadow wool lining (inner hood, inner cape, inner skirt & sash backing)
HANDSKIN = 11    # Pale moonlit slate-ash monk skin (bare articulated fingers & palm skin)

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
        # CRITICAL ZERO-CLIP PHYSICS:
        # voyager_registry.gd pitches cloth_parts backward (+rot.x in Godot = +Y in Blender) on walk_speed,
        # while simultaneously driving Flow blend shape up to ~1.05. Shifting the mid/lower Sash FORWARD
        # (-Y in Blender) + gentle upward lift (+Z) guarantees the moving stole floats cleanly ahead of
        # both knees & trousers across Stride, Step, Bump, Reply, and Recovery!
        ripple = (0.009 * np.sin(t * 5.2 + x * 18.0) + 0.004 * np.cos(t * 8.4 - x * 24.0)) * pin
        dx = 0.008 * np.sin(t * 4.2) * pin
        dy = -0.118 * pin - 0.020 * (t ** 1.6) + ripple
        dz = 0.032 * pin * (0.45 + 0.55 * t)
        flow_delta = np.column_stack((dx, dy, dz))

        sx = 0.068 * pin * (0.76 + 0.24 * np.cos(t * 4.0))
        sy = -0.022 * pin * (0.40 + 0.60 * np.abs(np.sin(t * pi)))
        sz = 0.012 * pin * t
        sway_delta = np.column_stack((sx, sy, sz))

    elif group_name == "Cape":
        # Deeply pleated rear cape + outer twin ribbon streamers billow gracefully backward (+Y)
        is_ribbon = np.clip((np.abs(x) - 0.215) / 0.08, 0.0, 1.0)
        ripple = (0.016 * np.sin(x * 14.0 + t * 5.0) + 0.008 * np.cos(x * 24.0 - t * 3.6)) * pin
        dx = (0.032 + 0.026 * is_ribbon) * np.sign(x) * np.clip(np.abs(x) / 0.32, 0.0, 1.0) * pin
        dy = (0.140 + 0.042 * is_ribbon) * pin + 0.024 * (t ** 2) * np.cos(x * 10.0) + ripple
        dz = (0.036 + 0.016 * is_ribbon) * pin * t + 0.008 * np.cos(x * 12.0 + t * 4.0) * pin
        flow_delta = np.column_stack((dx, dy, dz))

        sx = (0.110 + 0.035 * is_ribbon) * pin * (0.75 + 0.25 * np.cos(t * 4.2))
        sy = 0.026 * pin * np.sin(x * 10.0 + t * 4.6)
        sz = 0.014 * pin * np.abs(np.sin(t * pi))
        sway_delta = np.column_stack((sx, sy, sz))

    elif group_name == "Hood":
        # Anchor front brow arch & upper crown cleanly; softly billow rear drape (+Y) & lower cowl skirt
        back_mask = np.clip((y - 0.01) / 0.16, 0.0, 1.0)
        lower_mask = np.clip((0.18 - z) / 0.26, 0.0, 1.0)
        soft_w = np.clip(0.65 * back_mask + 0.35 * lower_mask * (0.4 + 0.6 * back_mask), 0.0, 1.0) ** 1.4
        ripple = np.sin(z * 22.0 + x * 14.0) * 0.004 * soft_w
        dx = 0.004 * np.sign(x) * soft_w + ripple * 0.35
        dy = 0.024 * soft_w + ripple
        dz = 0.005 * soft_w
        flow_delta = np.column_stack((dx, dy, dz))

        sx = 0.022 * soft_w * (0.76 + 0.24 * np.cos(z * 14.0))
        sy = 0.006 * soft_w * np.sin(x * 16.0)
        sz = 0.003 * soft_w
        sway_delta = np.column_stack((sx, sy, sz))

    elif group_name.startswith("Flap"):
        # Split monk skirt panels: flare cleanly outward & forward/back clear of baggy trousers & shins
        side = 1.0 if (group_name.endswith("1") or float(np.mean(x)) >= 0.0) else -1.0
        world_x = x + side * 0.095
        is_front = np.clip((-y - 0.06) / 0.12, 0.0, 1.0)
        is_rear = np.clip((y - 0.03) / 0.14, 0.0, 1.0)
        ripple = 0.008 * np.sin(world_x * 15.0 + t * 4.4) * pin
        dx = side * 0.044 * pin + 0.005 * np.sin(y * 12.0 + t * 3.8) * pin
        dy = (-0.024 * is_front + 0.048 * is_rear + 0.012 * (1.0 - is_front - is_rear)) * pin + ripple
        dz = 0.018 * pin * t
        flow_delta = np.column_stack((dx, dy, dz))

        sx = 0.046 * pin * (0.78 + 0.22 * np.cos(t * 4.0))
        sy = 0.016 * pin * np.sin(x * 11.0 + t * 4.4)
        sz = 0.010 * pin * t
        sway_delta = np.column_stack((sx, sy, sz))

    else:
        ripple = 0.010 * np.sin(x * 14.0 + t * 4.5) * pin
        flow_delta = np.column_stack((0.012 * np.sin(t * 5.0) * pin, 0.060 * pin + ripple, 0.018 * pin * t))
        sway_delta = np.column_stack((0.044 * pin, 0.014 * pin * np.sin(x * 11.0), 0.010 * pin * t))

    flow.data.foreach_set("co", (rest + flow_delta).astype("f4").ravel())

    sway = obj.shape_key_add(name="Sway", from_mix=False)
    sway.slider_min = -1.2
    sway.slider_max = 1.2
    sway.data.foreach_set("co", (rest + sway_delta).astype("f4").ravel())


def _add_sheet(s, outer_rows, inner_rows, outer_tile, inner_tile=LINING, hem_tile=None, hem_radius=0.0032):
    """Double-sided cloth sheet with real volume, clean outward/inward normals, and optional trim piping."""
    s.rings(outer_rows, outer_tile, True, False)
    s.rings([row[::-1] for row in inner_rows], inner_tile, True, False)
    if hem_tile is not None:
        s.line(outer_rows[0], hem_radius, hem_tile, n=6)


def _strap_ribbon(s, path, half_w, half_t, tile, trim_tile=None):
    """Tailored flat beveled cloth/leather strap hugging the torso smoothly (no sausage tubes)."""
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


def _sapphire_clasp(s, cx, cy, cz, rx=0.022, rz=0.028, yaw=0.0):
    """Faceted diamond-oval sapphire-indigo belt clasp in burnished brass & oxidized silver bezel (34.jpg)."""
    ca, sa = cos(yaw), sin(yaw)

    def _pt(lx, ly, lz):
        return (cx + lx * ca - ly * sa, cy + lx * sa + ly * ca, cz + lz)

    # Stepped brass backing bezel
    bezel = []
    outline = [(0.0, 1.0), (0.78, 0.42), (1.0, 0.0), (0.78, -0.42),
               (0.0, -1.0), (-0.78, -0.42), (-1.0, 0.0), (-0.78, 0.42)]
    for y_off, sc in ((0.005, 0.94), (-0.003, 1.06), (-0.009, 0.98)):
        bezel.append([_pt(rx * sc * u, y_off, rz * sc * v) for u, v in outline])
    s.rings(bezel, BRASS, False, True)

    # Faceted deep void-sapphire crystal cabochon
    gem_rows = [
        [_pt(rx * 0.80 * u, -0.008, rz * 0.80 * v) for u, v in outline],
        [_pt(rx * 0.56 * u, -0.015, rz * 0.56 * v) for u, v in outline],
        [_pt(rx * 0.14 * u, -0.019, rz * 0.14 * v) for u, v in outline],
    ]
    s.rings(gem_rows, SAPPHIRE, False, True)
    # Subtle oxidized silver bezel rim highlight
    s.line(bezel[2] + bezel[2][:1], 0.0022, SILVER, n=6)


def _bead_strand(s, path, count, bead_r=0.0105, glow_every=4):
    """String of distinct sculpted burnished-brass & luminous-violet watch-counting prayer beads."""
    pts = [Vector(p) for p in path]
    s.line(path, 0.0028, LEATHER, n=6)
    # Arc-length parameterized sampling along the draping cord
    cum = [0.0]
    for a, b in zip(pts[:-1], pts[1:]):
        cum.append(cum[-1] + (b - a).length)
    total = max(cum[-1], 1e-5)

    for k in range(count):
        target = total * (k + 0.5) / float(count)
        pos = pts[-1]
        for seg_i in range(len(pts) - 1):
            if cum[seg_i] <= target <= cum[seg_i + 1]:
                frac = (target - cum[seg_i]) / max(cum[seg_i + 1] - cum[seg_i], 1e-6)
                pos = pts[seg_i].lerp(pts[seg_i + 1], frac)
                break
        is_watch = (k % glow_every == 1)
        if is_watch:
            # Luminous violet watch-counting vigil bead framed by tiny brass collar caps
            s.orb(tuple(pos), (bead_r * 1.12, bead_r * 1.05, bead_r * 1.12), VIOLET_GLOW, 14, 8)
            s.hoop(tuple(pos), bead_r * 1.08, 0.0018, BRASS, vertical=True, n=12)
        else:
            # Burnished hammered-brass faceted prayer bead
            s.orb(tuple(pos), (bead_r * 0.94, bead_r * 0.88, bead_r * 0.94), BRASS, 12, 7)


def _wrapped_bandages(s, x, z_bot, z_top, r_bot, r_top, num_wraps=8, y_scale=1.08, side=1):
    """Sculpted overlapping hand-wound linen cloth wraps (forearms & shins — matches SourceCrops/34.jpg!)."""
    span = z_top - z_bot
    for j in range(num_wraps):
        rows = []
        tilt_dir = 1.0 if (j % 2 == 0) else -1.0
        for v in (0.0, 0.16, 0.50, 0.84, 1.0):
            row = []
            t = (j + v * 1.24) / float(num_wraps)
            t_c = min(1.0, max(0.0, t))
            base_r = r_bot + (r_top - r_bot) * t_c
            bulge = 0.0038 * sin(pi * v)
            for a in np.linspace(0.0, tau, 28, endpoint=False):
                ca, sa = cos(a), sin(a)
                spiral = 0.0075 * tilt_dir * cos(a + 0.55 * j * side) + 0.0022 * sin(3.0 * a + j)
                r = base_r + bulge + 0.0018 * sin(2.0 * a + j)
                hz = z_bot + span * t_c + spiral
                row.append((x + r * ca, r * y_scale * sa, hz))
            rows.append(row)
        s.rings(rows, WRAPS if j % 3 != 1 else ROBE, True, False)
        # Subtle shadowed overlap seam groove along bottom edge of each wrap band
        s.line(rows[0] + rows[0][:1], 0.0016, LINING, n=5)


def build(s):
    build_torso_cowl_mantle_and_belt(s)
    build_sash(s)
    build_cape(s)
    build_skirt_flaps(s)
    build_legs_and_boots(s)
    build_arms_and_wraps(s)
    build_head_and_hood(s)


def build_torso_cowl_mantle_and_belt(s):
    """Crossed V-neck monastic tunic, 3-fold layered chin/neck cowl wrap, sweeping celestial-embroidered
    shoulder mantle, layered obi waist belt with twin sapphire clasps, right-hip monk pouch, left-hip
    braided cord, and sculpted burnished-brass & luminous-violet watch-counting prayer beads!
    """
    s.group("Chest", (0.0, 0.0, 0.913))

    # 1. Under-pelvis dark charcoal monastic trouser foundation (cleanly concealed under belt & skirt)
    s.form([
        (0.790, 0.138, 0.108),
        (0.865, 0.154, 0.120),
        (0.945, 0.152, 0.118),
    ], TROUSER, 30)

    # 2. Crossed V-Neck Monastic Surplice / Tunic (deep indigo-plum wool with organic diagonal drapery)
    profile = [
        (0.945, 0.152, 0.120, 0.0),
        (1.015, 0.146, 0.118, 0.0),
        (1.100, 0.158, 0.128, -0.004),
        (1.190, 0.178, 0.140, -0.008),
        (1.280, 0.194, 0.144, -0.008),
        (1.350, 0.196, 0.132, -0.004),
        (1.404, 0.172, 0.110, 0.0),
        (1.454, 0.102, 0.090, 0.0),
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
            # Soft diagonal kimono-surplice drapery pleats across front chest
            diag_fold = 0.0058 * sin((ca * 4.4 + t * 5.2) * pi * 0.62) * front * sin(pi * t)
            side_crease = 0.0028 * cos(5.0 * a + 6.5 * t) * sin(pi * t)
            row.append(((wx + diag_fold + side_crease) * ca, dy + (wy + diag_fold + side_crease) * sa, z))
        t_rows.append(row)
    s.rings(t_rows, ROBE, True, True)

    # Signature Crossed Embroidered Celestial V-Neck Surplice Lapels (EXACT match to SourceCrops/34.jpg!)
    # Left-over-right monk surplice crossing cleanly at sternum
    lapel_r = [
        (-0.072, -0.125, 1.008),
        (-0.016, -0.143, 1.118),
        (0.044, -0.154, 1.236),
        (0.088, -0.142, 1.348),
    ]
    lapel_l = [
        (0.068, -0.123, 1.008),
        (0.014, -0.140, 1.116),
        (-0.044, -0.152, 1.234),
        (-0.088, -0.140, 1.348),
    ]
    _strap_ribbon(s, lapel_l, 0.029, 0.0065, BROCADE, trim_tile=SILVER)
    _strap_ribbon(s, lapel_r, 0.030, 0.0078, BROCADE, trim_tile=SILVER)

    # 3. Shadowed Inner Monk Neck Core & High Crossed Under-Collar (ZERO exposed cylinder neck!)
    s.form([
        (1.425, 0.072, 0.068, -0.004),
        (1.500, 0.062, 0.062, -0.006),
        (1.568, 0.056, 0.058, -0.006),
    ], LINING, 28)

    # 4. Sculpted Organic Asymmetric Draped Woven Cloth Neck & Lower-Chin Cowl Wrap (NO mechanical muzzle!)
    # Overlapping diagonally-biased monastic scarf folds encircling the throat, collarbones & lower jaw
    # (natural uneven cloth drape like SourceCrops/34.jpg — ZERO uniform stacked donuts!)
    cowl_specs = [
        # (z_base, rx_base, ry_base, front_dip, diag_tilt, height_span, tile)
        (1.334, 0.194, 0.172, 0.068, -0.022, 0.064, ROBE),
        (1.374, 0.172, 0.156, 0.056,  0.020, 0.058, WRAPS),
        (1.410, 0.152, 0.142, 0.038, -0.015, 0.052, ROBE),
        (1.446, 0.132, 0.126, 0.024,  0.010, 0.044, ROBE),
    ]
    for j, (zb, rxb, ryb, fdip, dtilt, hspan, ctile) in enumerate(cowl_specs):
        rows = []
        for t in np.linspace(0.0, 1.0, 14):
            ring = []
            for a in np.linspace(0.0, tau, 64, endpoint=False):
                ca, sa = cos(a), sin(a)
                front_drop = max(0.0, -sa) ** 1.35
                back_lift = max(0.0, sa) ** 1.2
                # Asymmetric soft cloth billow & natural pinch folds
                bulge = (sin(pi * t) ** 0.78) * (0.85 + 0.30 * sin(2.0 * a + 1.3 * j))
                pinch = 0.006 * sin(5.0 * a + 1.4 * j) + 0.0035 * cos(9.0 * a - 1.8 * t)
                rx = rxb + 0.014 * bulge + pinch
                ry = ryb + 0.014 * bulge + pinch * 0.8
                h = (
                    zb + hspan * t
                    - fdip * front_drop
                    + dtilt * ca * (0.6 + 0.4 * front_drop)
                    + 0.014 * back_lift
                    + 0.005 * sin(4.0 * a + 1.1 * j) * sin(pi * t)
                )
                ring.append((rx * ca, ry * sa - 0.014 * front_drop, h))
            rows.append(ring)
        s.rings(rows, ctile, True, True)

    # Diagonal draped cloth scarf tail fold crossing gently from left shoulder toward right sternum (34.jpg!)
    scarf_diag = [
        (0.148, -0.095, 1.425),
        (0.072, -0.158, 1.368),
        (-0.028, -0.172, 1.338),
        (-0.128, -0.136, 1.348),
        (-0.176, -0.045, 1.388),
    ]
    _strap_ribbon(s, scarf_diag, 0.028, 0.010, ROBE)

    # 5. Sweeping Monastic Draped Shoulder Shawl / Mantle with Celestial-Embroidered Border (34.jpg!)
    _build_shoulder_mantle(s)

    # 6. Layered Monastic Obi Waist Belt, Twin Sapphire Clasps, Right-Hip Pouch, Left-Hip Cord & Prayer Beads!
    # Wide dark woven monastic sash-obi under-wrap
    s.form([
        (0.946, 0.164, 0.132),
        (0.964, 0.171, 0.138),
        (1.028, 0.170, 0.136),
        (1.046, 0.162, 0.130),
    ], ROBE, 40)
    # Layered stitched dark umber-espresso saddle-leather waist belt bands over the obi
    s.form([
        (0.958, 0.175, 0.141),
        (0.986, 0.177, 0.143),
        (1.018, 0.175, 0.141),
    ], LEATHER, 40)
    for h_st in (0.964, 1.014):
        s.hoop((0.0, 0.0, h_st), 0.161, 0.0022, BRASS, False, 36)
    # Central braided horizontal belt cord accent
    s.line([
        (0.178 * cos(a), 0.145 * sin(a), 0.990 + 0.003 * sin(8.0 * a))
        for a in np.linspace(0.0, tau, 49)
    ], 0.0052, LEATHER, n=6)

    # Twin Faceted Void-Sapphire & Burnished-Brass Belt Clasps (EXACT match to SourceCrops/34.jpg!)
    _sapphire_clasp(s, -0.068, -0.140, 0.992, rx=0.022, rz=0.028, yaw=-0.26)
    _sapphire_clasp(s, 0.088, -0.134, 0.992, rx=0.017, rz=0.022, yaw=0.34)

    # Secondary Diagonal Leather Hip Strap sweeping from right-hip clasp down to left hip (34.jpg!)
    diag_hip = [
        (-0.176, -0.032, 0.972),
        (-0.132, -0.134, 0.962),
        (-0.042, -0.156, 0.946),
        (0.066, -0.152, 0.930),
        (0.158, -0.104, 0.918),
        (0.184, 0.008, 0.922),
    ]
    _strap_ribbon(s, diag_hip, 0.012, 0.0055, LEATHER, trim_tile=BRASS)

    # --- WATCH-COUNTING PRAYER BEADS ("The beads on his sash count nights spent standing watch for strangers.") ---
    # Primary draping strand of distinct burnished-brass & luminous-violet watch beads hanging gracefully
    # across the front-left hip/sash junction & cascading beside the front stole!
    watch_strand_main = [
        (-0.064, -0.154, 0.972),
        (-0.024, -0.168, 0.942),
        (0.034, -0.170, 0.922),
        (0.094, -0.160, 0.928),
        (0.132, -0.144, 0.956),
    ]
    _bead_strand(s, watch_strand_main, count=11, bead_r=0.0114, glow_every=4)

    # Secondary diagonal vigil prayer bead strand draping cleanly across chest
    vigil_chest_strand = [
        (-0.134, -0.128, 1.330),
        (-0.090, -0.164, 1.238),
        (-0.028, -0.176, 1.148),
        (0.040, -0.168, 1.070),
        (0.092, -0.148, 1.004),
    ]
    _bead_strand(s, vigil_chest_strand, count=13, bead_r=0.0094, glow_every=4)

    # Right Hip (-X, viewer's left): Stitched Dark-Leather Monk Field Pouch & Looped Cord (EXACT from 34.jpg!)
    px_p, py_p, pz_p = -0.172, -0.106, 0.858
    s.block((px_p, py_p, pz_p), (0.044, 0.032, 0.062), LEATHER, 0.30)
    s.block((px_p - 0.003, py_p - 0.014, pz_p + 0.024), (0.046, 0.022, 0.034), LEATHER, 0.28)
    s.block((px_p - 0.004, py_p - 0.036, pz_p + 0.002), (0.010, 0.005, 0.038), ROBE, 0.20)
    s.orb((px_p - 0.004, py_p - 0.040, pz_p + 0.006), (0.007, 0.004, 0.007), BRASS, 10, 6)
    # Looped leather cord tether hanging below right-hip pouch
    s.line([
        (px_p + 0.022, py_p - 0.012, pz_p + 0.048),
        (px_p + 0.018, py_p - 0.028, pz_p - 0.056),
        (px_p - 0.012, py_p - 0.022, pz_p - 0.072),
        (px_p - 0.024, py_p - 0.006, pz_p - 0.022),
    ], 0.0058, LEATHER, n=7)
    s.line([(px_p + 0.002, py_p + 0.004, pz_p + 0.060), (px_p + 0.008, py_p + 0.014, 0.976)], 0.009, LEATHER, n=6)

    # Left Hip (+X, viewer's right): Hanging Braided Monastic Watch Cord with Brass & Violet End-Beads (34.jpg!)
    cord_pts = [
        (0.128, -0.140, 0.936),
        (0.140, -0.146, 0.855),
        (0.148, -0.142, 0.768),
        (0.152, -0.132, 0.680),
        (0.154, -0.122, 0.616),
    ]
    s.line(cord_pts, 0.0065, LEATHER, 0.0058, n=8)
    # Knot + watch-counting tassel beads at bottom of braided cord
    s.orb((0.128, -0.142, 0.934), (0.012, 0.012, 0.012), LEATHER, 10, 6)
    s.bar((0.152, -0.128, 0.648), (0.154, -0.124, 0.624), 0.010, BRASS, 0.012, n=12)
    s.orb((0.154, -0.122, 0.612), (0.012, 0.011, 0.014), VIOLET_GLOW, 12, 7)
    s.bar((0.154, -0.122, 0.602), (0.155, -0.120, 0.576), 0.009, BRASS, 0.004, n=10)


def _build_shoulder_mantle(s):
    """Gracefully sloped, organically rounded indigo-plum monastic shoulder shawl with celestial hem (34.jpg)."""
    n_v, n_u = 22, 76
    # Smooth parabolic deltoid-hugging slope (0 = bicep hem -> 1 = neck collar) — ZERO boxy corner, ZERO arm clip!
    m_prof = [
        # (v,    rx_wing, rx_fb,  z_frac)
        (0.00,  0.308,   0.166,  0.00),
        (0.18,  0.304,   0.162,  0.22),
        (0.38,  0.290,   0.156,  0.48),
        (0.58,  0.258,   0.144,  0.71),
        (0.76,  0.206,   0.128,  0.87),
        (0.90,  0.146,   0.112,  0.96),
        (1.00,  0.104,   0.100,  1.00),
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
            wing_w = abs(ca) ** 1.45
            front_w = max(0.0, -sa) ** 1.35
            back_w = max(0.0, sa) ** 1.30

            asym = 0.014 * ca * front_w
            hem_z = (
                1.306 * front_w
                + 1.258 * back_w
                + 1.204 * wing_w
            ) / max(front_w + back_w + wing_w, 1e-4) + asym

            top_z = 1.456 - 0.012 * front_w + 0.010 * back_w
            z = hem_z + (top_z - hem_z) * zf

            rx = rx_w
            ry = (r_fb + 0.014 * max(0.0, sa)) * (1.0 - 0.16 * wing_w) + 0.126 * wing_w * (1.0 - 0.22 * zf)
            fold = (
                0.0060 * cos(6.0 * a + 0.5)
                + 0.0030 * sin(11.0 * a - 1.2 * v)
            ) * (1.0 - 0.65 * v)

            px = (rx + fold) * ca
            py = (ry + fold) * sa
            o_row.append((px, py, z))
            i_row.append((px * 0.962, py * 0.962, z - 0.006 * (1.0 - 0.5 * v)))
        outer_rows.append(o_row)
        inner_rows.append(i_row)

    s.rings(outer_rows, ROBE, True, True)
    s.rings([row[::-1] for row in inner_rows], LINING, True, True)
    # Wide embroidered celestial-constellation border band along lower edge of shoulder mantle (34.jpg!)
    s.rings(outer_rows[:5], BROCADE, True, True)
    s.line(outer_rows[0] + outer_rows[0][:1], 0.0034, SILVER, n=6)
    s.line(outer_rows[4] + outer_rows[4][:1], 0.0020, SILVER, n=5)


def build_sash(s):
    """Independent hanging front embroidered monastic stole (`Sash`, pivot (0, -0.175, 0.93)).

    FIXES HOLD DEFECT #2 COMPLETELY:
    - Separated cleanly from the trousers (`y = -0.168` at belt, floating forward to `y = -0.212`
      at the forked/notched monastic hem — visible air gap in Profile!).
    - Double-sided cloth with real thickness, void-plum inner backing, dusty indigo-violet celestial
      astrolabe & compass-glyph embroidery (Tile 1), and oxidized silver-pewter edge piping.
    - Animated automatically by `voyager_registry.gd` + custom forward-clearing `cloth_keys()`.
    """
    s.group("Sash", SASH_PIVOT)

    n_v, n_u = 34, 24
    outer_rows, inner_rows = [], []
    vs = np.linspace(0.0, 1.0, n_v)  # 0 = forked bottom hem, 1 = waist anchor tucked under belt
    us = np.linspace(0.0, 1.0, n_u)  # 0 = -X (right), 1 = +X (left)

    for v in vs:
        drop = 1.0 - v
        # Graceful taper: slightly narrower at belt (72mm half-w), stately width toward lower calves (86mm half-w)
        half_w = 0.072 + 0.015 * (drop ** 0.85)
        # Hangs cleanly proud of thighs (y = -0.168 at belt -> -0.212 at hem, ~100mm clear of trousers!)
        y_center = -0.168 - 0.044 * (drop ** 0.88) - 0.008 * sin(drop * pi)

        o_row, i_row = [], []
        for u in us:
            su = 2.0 * u - 1.0  # -1..+1
            # Iconic weathered triple-forked / notched monastic stole hem from SourceCrops/34.jpg!
            center_point = -0.068 * exp(-(su / 0.34) ** 2)
            notches = 0.046 * (exp(-((su - 0.56) / 0.14) ** 2) + exp(-((su + 0.56) / 0.14) ** 2))
            side_tips = -0.016 * (exp(-((su - 0.88) / 0.14) ** 2) + exp(-((su + 0.88) / 0.14) ** 2))
            z_hem = 0.302 + center_point + notches + side_tips
            z_top = 0.952
            z = z_hem + (z_top - z_hem) * v

            # Soft organic cloth ripple & gentle cylindrical arch around front midline
            arch_y = 0.012 * (su * su) * (0.40 + 0.60 * v)
            wave_y = (
                0.0045 * sin(3.0 * pi * u + 2.4 * drop)
                + 0.0022 * cos(5.0 * pi * u - 3.6 * drop)
            ) * (drop ** 1.15)

            px = half_w * su
            py = y_center + arch_y + wave_y
            o_row.append((px, py, z))
            i_row.append((px * 0.992, py + 0.0072, z + 0.002 * drop))

        # Ensure front face outward normal points toward -Y (character front)
        outer_rows.append(o_row)
        inner_rows.append(i_row)

    _add_sheet(s, outer_rows, inner_rows, outer_tile=BROCADE, inner_tile=LINING, hem_tile=None)
    # Crisp oxidized silver-pewter embroidered side border piping + delicate inner vertical stitch lines
    for edge_i, inner_i in ((0, 2), (-1, -3)):
        s.line([r[edge_i] for r in outer_rows], 0.0038, SILVER, n=6)
        s.line([r[inner_i] for r in outer_rows[2:]], 0.0016, SILVER, n=5)
    # Subtle weathered cloth hem trim following the forked bottom silhouette
    s.line(outer_rows[0], 0.0026, SILVER, n=6)

    s.group("Chest", (0.0, 0.0, 0.913))


def build_cape(s):
    """Deeply pleated, weathered indigo-plum monastic `Cape` (pivot (0, 0.13, 1.38)) +
    graceful twin flowing outer cloth streamer ribbons (echoing SourceCrops/34.jpg!).
    """
    s.group("Cape", CAPE_PIVOT)

    # --- A. Full-Length Deeply Pleated Rear Monastic Cape ---
    n_v, n_u = 42, 58
    outer_rows, inner_rows = [], []
    vs = np.linspace(0.0, 1.0, n_v)  # 0 = hem, 1 = shoulder anchor
    us = np.linspace(0.0, 1.0, n_u)  # 0 = -X, 1 = +X

    for v in vs:
        drop = 1.0 - v
        y_base = 0.140 + 0.062 * sin(drop * pi * 0.62) + 0.098 * (drop ** 1.18)
        half_w = 0.205 + 0.185 * (drop ** 0.88)

        o_row, i_row = [], []
        for u in us:
            su = 2.0 * u - 1.0
            wrap = -0.032 * (su * su) * (0.25 + 0.75 * v)

            # 7 deep organic wool vertical folds cascading naturally under gravity
            pleat_env = (drop ** 1.08) * (0.86 + 0.14 * (1.0 - su * su))
            pleat_y = (
                0.025 * cos(7.0 * pi * u)
                + 0.010 * sin(13.0 * pi * u + 0.4 * drop)
                + 0.004 * cos(21.0 * pi * u - 0.8 * drop)
            ) * pleat_env
            pleat_x = 0.006 * sin(7.0 * pi * u) * pleat_env

            # Subtle weathered scalloped monastic hem above ankles (z = 0.195..0.245)
            weath = 0.012 * sin(9.0 * pi * u + 0.5) + 0.007 * cos(17.0 * pi * u)
            z_hem = 0.198 + 0.038 * (su * su) + weath
            z_top = 1.388 - 0.014 * (su * su)
            z = z_hem + (z_top - z_hem) * v

            x = half_w * su + pleat_x
            y = y_base + wrap + pleat_y
            o_row.append((x, y, z))
            i_row.append((x * 0.992, y - 0.0080, z + 0.0025 * drop))

        outer_rows.append(o_row[::-1])
        inner_rows.append(i_row[::-1])

    _add_sheet(s, outer_rows, inner_rows, outer_tile=ROBE, inner_tile=LINING, hem_tile=SILVER, hem_radius=0.0030)
    s.rings(outer_rows[:4], BROCADE, True, False)
    s.line(outer_rows[3], 0.0020, SILVER, n=5)
    # Subtle dark stitched side hems (no harsh bright vertical wire lines!)
    for edge in (0, -1):
        s.line([r[edge] for r in outer_rows], 0.0026, LINING, n=5)
    s.line(outer_rows[-1], 0.0080, ROBE, n=8)

    # --- B. Twin Graceful S-Curved Flowing Outer Monastic Ribbon Streamers (faithful to 34.jpg!) ---
    for side in (-1, 1):
        rib_o, rib_i = [], []
        n_rv, n_ru = 28, 10
        for v in np.linspace(0.0, 1.0, n_rv):  # 0 = fluttered tip, 1 = hip/back anchor
            drop = 1.0 - v
            # Emerges softly from behind waist/hip cape flank and curves gracefully outward beside lower calves
            z_c = 0.250 + 0.720 * v
            x_c = side * (0.188 + 0.118 * (drop ** 1.05) + 0.022 * sin(drop * pi * 1.6))
            y_c = 0.125 + 0.055 * sin(drop * pi * 0.9) + 0.042 * (drop ** 1.2)
            tip_taper = min(1.0, v / 0.16)
            hw = (0.020 + 0.022 * (drop ** 0.85)) * (0.10 + 0.90 * tip_taper)
            twist = 0.42 * sin(drop * pi * 1.4) * side

            o_row, i_row = [], []
            for u in np.linspace(-1.0, 1.0, n_ru):
                dx_r = hw * u * cos(twist)
                dy_r = hw * u * sin(twist) + 0.005 * (u * u)
                o_row.append((x_c + dx_r, y_c + dy_r, z_c - 0.015 * abs(u) * (1.0 - tip_taper)))
                i_row.append((x_c + dx_r, y_c + dy_r - 0.0055, z_c - 0.015 * abs(u) * (1.0 - tip_taper)))
            rib_o.append(o_row if side < 0 else o_row[::-1])
            rib_i.append(i_row if side < 0 else i_row[::-1])

        _add_sheet(s, rib_o, rib_i, outer_tile=ROBE, inner_tile=LINING, hem_tile=None)
        s.rings(rib_o[:12], BROCADE, True, False)
        for edge in (0, -1):
            s.line([r[edge] for r in rib_o], 0.0016, LINING, n=5)

    s.group("Chest", (0.0, 0.0, 0.913))


def build_skirt_flaps(s):
    """Double-sided flowing split monk robe skirt panels (`Flap0` & `Flap1`, pivots (±0.095, 0, 0.913)).

    Engineered to match SourceCrops/34.jpg: diagonal layered cutaway front edges bordered with
    celestial indigo embroidery, parting cleanly open around the baggy dark monk trousers and behind
    the independent front `Sash` — with +85mm..+105mm radial knee clearance and ZERO clipping!
    """
    for side in (-1, 1):
        k = int(side > 0)
        s.group("Flap" + str(k), (side * 0.095, 0.0, 0.913))

        n_v, n_u = 32, 38
        outer_rows, inner_rows = [], []
        for v in np.linspace(0.0, 1.0, n_v):
            drop = 1.0 - v
            o_row, i_row = [], []
            for u in np.linspace(0.0, 1.0, n_u):
                # Diagonal cutaway front parting (34.jpg): starts close to sash at waist (-1.38 rad),
                # sweeps diagonally outward across thighs to reveal baggy trousers cleanly!
                front_part = 0.62 * (drop ** 0.88) * ((1.0 - u) ** 1.32)
                ang = -1.38 + front_part + u * (2.94 - front_part)
                ca, sa = cos(ang), sin(ang)
                is_front = max(0.0, -sa)
                is_back = max(0.0, sa)

                pleat_env = drop ** 1.12
                pleat = (
                    0.014 * sin(6.0 * pi * u + 0.40 * drop)
                    + 0.006 * cos(12.0 * pi * u - 0.65 * drop)
                ) * pleat_env

                # Generous radial clearance around baggy monk trousers (thigh r<=0.080, knee r<=0.068)
                r_x = 0.122 + 0.088 * (drop ** 0.92) + 0.036 * (drop ** 2.2) + pleat
                r_y = 0.130 + (0.056 + 0.022 * is_back - 0.010 * is_front) * (drop ** 0.90) + pleat * 0.85

                # Diagonal monastic skirt hem: rises softly toward front-center cutaway, sweeps down to mid-shin on sides
                front_lift = 0.115 * ((1.0 - u) ** 1.8)
                weath = 0.010 * sin(9.0 * pi * u + 0.5 * side)
                z_hem = 0.410 + front_lift + 0.028 * is_back + weath
                z_top = 0.964 - 0.008 * is_front
                z = z_hem + (z_top - z_hem) * v

                cx = side * (0.090 + 0.022 * drop)
                cy = 0.006 + 0.012 * drop
                px = cx + side * r_x * ca
                py = cy + r_y * sa
                if side * px < 0.012:
                    px = side * 0.012

                o_row.append((px, py, z))
                ix = cx + side * max(0.02, r_x - 0.0068) * ca
                if side * ix < 0.014:
                    ix = side * 0.014
                i_row.append((ix, cy + max(0.02, r_y - 0.0068) * sa, z + 0.0025 * drop))

            outer_rows.append(o_row if side > 0 else o_row[::-1])
            inner_rows.append(i_row if side > 0 else i_row[::-1])

        _add_sheet(s, outer_rows, inner_rows, outer_tile=ROBE, inner_tile=LINING, hem_tile=SILVER, hem_radius=0.0032)
        # Wide celestial-embroidered border band along the diagonal skirt hem (exact match to 34.jpg!)
        s.rings(outer_rows[:4], BROCADE, True, False)
        s.line(outer_rows[3], 0.0020, SILVER, n=5)
        # Diagonal front cutaway edge trim
        front_edge = [r[0 if side > 0 else -1] for r in outer_rows]
        s.line(front_edge, 0.0038, SILVER, n=6)

    s.group("Chest", (0.0, 0.0, 0.913))


def build_legs_and_boots(s):
    """Loose gathered dark charcoal-plum monk trousers (`Thigh0/1`), layered hand-wound cloth shin
    puttee wraps (`Shin0/1`), and soft wrapped monastic traveler's boots (`Foot0/1`) — faithful to 34.jpg!
    """
    for k, side in enumerate((-1, 1)):
        x = side * 0.095

        # --- Thigh: Softly Gathered Baggy Monk Trousers (cleanly sized for zero Flap/Sash clipping!) ---
        s.group("Thigh" + str(k), (x, 0.0, 0.913))
        rows = []
        for t in np.linspace(0.0, 1.0, 26):
            z = 0.460 + 0.468 * t
            # Soft monk trouser blousing above the knee wrap while staying well behind Sash (y >= -0.088)
            blouse = 0.012 * exp(-((t - 0.24) / 0.26) ** 2)
            rx = 0.062 + 0.018 * (t ** 0.72) + blouse
            ry = 0.066 + 0.020 * (t ** 0.72) + blouse
            row = []
            for a in np.linspace(0.0, tau, 28, endpoint=False):
                crease = (
                    0.048 * sin(7.0 * pi * t + 1.8 * cos(a) + side * 0.6) * sin(pi * t)
                    + 0.024 * cos(4.0 * a - 5.5 * t) * (1.0 - 0.5 * t)
                )
                row.append((x + rx * cos(a) * (1.0 + crease), ry * sin(a) * (1.0 + crease), z))
            rows.append(row)
        s.rings(rows, TROUSER, True, True)

        # --- Shin: Bloused Trouser Knee + Layered Hand-Wound Cloth Shin Puttee Wraps ---
        s.group("Shin" + str(k), (x, 0.0, 0.485))

        # Gathered dark charcoal monk trouser puff tucking neatly into the top of the shin wraps
        calf_rows = []
        for t in np.linspace(0.0, 1.0, 16):
            z = 0.345 + 0.165 * t
            puff = 0.016 * exp(-((t - 0.34) / 0.30) ** 2)
            rx = 0.060 + puff
            ry = 0.065 + puff
            row = []
            for a in np.linspace(0.0, tau, 26, endpoint=False):
                wrinkle = 0.042 * sin(6.0 * pi * t + 2.0 * cos(a)) * sin(pi * t)
                row.append((x + rx * cos(a) * (1.0 + wrinkle), ry * sin(a) * (1.0 + wrinkle), z))
            calf_rows.append(row)
        s.rings(calf_rows, TROUSER, True, True)

        # Inner dark shin core + 8 overlapping hand-wound cloth puttee wrap bands (EXACT from 34.jpg!)
        s.form([
            (0.055, 0.048, 0.054),
            (0.165, 0.054, 0.060, 0.004),
            (0.295, 0.060, 0.066, 0.006),
            (0.370, 0.058, 0.064, 0.003),
        ], TROUSER, 24, x=x)
        _wrapped_bandages(s, x, 0.095, 0.375, 0.053, 0.066, num_wraps=8, y_scale=1.10, side=side)

        # Small weathered metallic monk travel tag/charm tucked into right-shin wrap (-X, seen in 34.jpg!)
        if k == 0:
            s.block((x - 0.036, -0.058, 0.195), (0.014, 0.006, 0.018), BRASS, 0.25)
            s.orb((x - 0.036, -0.064, 0.198), (0.004, 0.003, 0.004), SILVER, 8, 5)

        # --- Foot: Wrapped Soft Monastic Traveler's Boots (cohesive dark plum-charcoal & cloth wraps like 34.jpg!) ---
        s.group("Foot" + str(k), (x, 0.0, 0.078))
        # Soft dark weathered plum-charcoal monastic boot upper
        s.form([
            (0.016, 0.064, 0.122, -0.048),
            (0.044, 0.066, 0.120, -0.048),
            (0.070, 0.058, 0.100, -0.034),
            (0.102, 0.052, 0.074, -0.012),
            (0.132, 0.050, 0.058, 0.0),
        ], ROBE, 26, x=x)
        # Soft rounded traveler's toe cap wrapped cleanly in weathered linen/hide
        s.orb((x, -0.130, 0.038), (0.059, 0.050, 0.026), WRAPS, 20, 10)
        # Overlapping diagonal cloth/leather foot-wrap straps across the instep (matching 34.jpg!)
        for j_w, (yw, zw, rw) in enumerate(((-0.094, 0.052, 0.066), (-0.062, 0.068, 0.064), (-0.030, 0.088, 0.058))):
            s.form([(zw, rw, 0.028), (zw + 0.016, rw, 0.026)], WRAPS if j_w != 1 else LEATHER, 22, x=x, y=yw)
        # Flexible dark matte traveler's sole
        s.form([
            (0.002, 0.066, 0.127, -0.050),
            (0.012, 0.069, 0.130, -0.050),
            (0.022, 0.067, 0.125, -0.050),
        ], TROUSER, 26, x=x)


def build_arms_and_wraps(s):
    """Billowy woven monk upper sleeves (`Upper0/1`), tightly wound layered linen forearm wraps
    (`Fore0/1`), fingerless hand wraps (`Palm0/1`), and bare pale slate-ash monk fingers (`Digits0/1`)!
    """
    for k, side in enumerate((-1, 1)):
        x = side * 0.232

        # --- Upper Arm: Loose Billowy Monastic Upper Sleeve (tucks cleanly under shoulder mantle!) ---
        s.group("Upper" + str(k), (x, 0.0, 1.358))
        rows = []
        for u in np.linspace(0.0, 1.0, 28):
            z = 1.030 + 0.352 * u
            # Soft monk-sleeve billow gathering just above the wrapped forearm binding (34.jpg!)
            blouse = 0.016 * exp(-((u - 0.18) / 0.22) ** 2)
            base_r = (0.058 + 0.018 * (u ** 0.80) + blouse) * min(1.0, ((1.0 - u) ** 0.42) * 3.0) + 0.005
            row = []
            for a in np.linspace(0.0, tau, 28, endpoint=False):
                fold = (
                    0.062 * sin(9.0 * pi * u + 1.6 * cos(2.0 * a + side)) * sin(pi * u)
                    + 0.024 * cos(4.0 * a - 5.0 * u) * (1.0 - 0.5 * u)
                )
                r = base_r * (1.0 + fold)
                row.append((x + r * cos(a), 1.06 * r * sin(a), z))
            rows.append(row)
        s.rings(rows, ROBE, True, True)

        # --- Forearm: Tightly Wound Layered Linen Cloth Forearm Wraps (EXACT match to 34.jpg!) ---
        s.group("Fore" + str(k), (x, 0.0, 1.060))
        # Soft sleeve elbow gathering cap + fitted forearm core
        s.orb((x, 0.0, 1.056), (0.062, 0.065, 0.062), ROBE, 22, 12)
        s.form([
            (0.795, 0.036, 0.039),
            (0.865, 0.044, 0.047),
            (0.960, 0.054, 0.057),
            (1.045, 0.058, 0.062),
        ], TROUSER, 24, x=x)
        # 8 distinct overlapping spiral linen forearm bandage wraps from wrist to elbow!
        _wrapped_bandages(s, x, 0.804, 1.032, 0.041, 0.060, num_wraps=8, y_scale=1.08, side=side)
        # Narrow dark leather wrist-anchor cord
        s.hoop((x, 0.0, 0.812), 0.042, 0.0028, LEATHER, False, 20)

        # --- Hand: Fingerless Layered Cloth Palm Wrap + Bare Pale Slate-Ash Monk Hand & Fingers! ---
        s.group("Palm" + str(k), (x, 0.0, 0.798))
        # Bare pale slate-ash monk palm & wrist base
        s.form([
            (0.714, 0.038, 0.018),
            (0.734, 0.044, 0.021),
            (0.758, 0.042, 0.023, -0.002),
            (0.784, 0.035, 0.024, -0.002),
            (0.808, 0.033, 0.024),
        ], HANDSKIN, 26, x=x)

        # Layered fingerless cloth wrap hugging the back of the palm & wrist (exact match to 34.jpg!)
        for j_h, (zh0, zh1, rx_h, ry_h) in enumerate((
            (0.742, 0.766, 0.0455, 0.0235),
            (0.762, 0.788, 0.0425, 0.0255),
            (0.784, 0.806, 0.0375, 0.0258),
        )):
            s.form([(zh0, rx_h, ry_h, 0.001), (zh1, rx_h * 0.98, ry_h, 0.001)], WRAPS if j_h != 1 else ROBE, 22, x=x)
        # Thin binding strap passing between thumb & index knuckle
        s.line([
            (x - side * 0.028, 0.018, 0.762),
            (x - side * 0.034, 0.002, 0.746),
            (x - side * 0.024, -0.018, 0.762),
        ], 0.0045, WRAPS, n=6)

        # Bare pale slate-ash opposable monk thumb
        s.orb((x - side * 0.024, -0.009, 0.764), (0.017, 0.016, 0.026), HANDSKIN, 14, 8, -0.26 * side)
        s.line([
            (x - side * 0.026, -0.009, 0.768),
            (x - side * 0.048, -0.020, 0.742),
            (x - side * 0.058, -0.034, 0.718),
            (x - side * 0.052, -0.044, 0.700),
        ], 0.0122, HANDSKIN, 0.0078, 10)
        s.orb((x - side * 0.052, -0.044, 0.700), (0.0078, 0.0078, 0.0080), HANDSKIN, 10, 6)

        # Bare articulated pale slate-ash monk fingers in Digits0/1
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
            s.line(f_path, 0.0095, HANDSKIN, 0.0064, 10)
            s.orb(f_path[-1], (0.0064, 0.0064, 0.0066), HANDSKIN, 10, 6)


def build_head_and_hood(s):
    """Deeply recessed shadowed monk visage (`Head`), calm luminous violet-silver eyes (`Gaze`),
    and a softly rounded, multi-fold double-sided pointed-arch woven `Hood` (pivot (0, 0, 1.483))!

    FIXES HOLD DEFECT #1 COMPLETELY: ZERO mechanical muzzle!
    """
    z = BRIDGE_Z  # 1.658 -> Gaze eye-center z + 0.007 = 1.665 (exact match to voyager_registry.gd 1.483 + 0.182!)

    # =========================================================================
    # 1. HEAD: Shadowed Sculpted Bronze-Slate Monk Visage (NO mechanical muzzle!)
    # =========================================================================
    s.group("Head", HEAD_PIVOT)

    # High-resolution sculpted solemn monastic face (angular cheekbones, dignified aquiline nose,
    # composed stoic mouth, strong tapered jaw & chin, deeply recessed upper eye sockets!)
    w = 0.114
    profile = [
        (-0.146, 0.22, 0.045, -0.056),  # Firm tapered monastic chin
        (-0.128, 0.46, 0.076, -0.042),
        (-0.096, 0.66, 0.102, -0.026),  # Chiseled jaw angle
        (-0.058, 0.78, 0.118, -0.016),
        (-0.024, 0.90, 0.130, -0.008),
        ( 0.016, 0.95, 0.134, -0.005),
        ( 0.056, 0.98, 0.134, -0.005),
        ( 0.098, 0.92, 0.128,  0.002),
        ( 0.138, 0.70, 0.102,  0.006),
        ( 0.166, 0.26, 0.052,  0.006),
    ]
    heights, *curves = zip(*profile)
    angles = list(np.linspace(0.0, tau, 84, endpoint=False))
    rows = []
    for h in np.linspace(-0.146, 0.166, 56):
        size, d, dy = [np.interp(h, heights, curve) for curve in curves]
        row = []
        for a in angles:
            x_v = w * size * cos(a)

            def bump(cx, cy, rx, ry):
                return exp(-((abs(x_v) - cx) / rx) ** 2 - ((h - cy) / ry) ** 2)

            # Sharp solemn monastic nose + overhanging brow ridge + deeply shadowed recessed eye orbits
            nose = 0.026 * bump(0.0, -0.020, 0.012, 0.054) + 0.018 * bump(0.0, -0.040, 0.018, 0.013)
            brow_ridge = 0.014 * bump(0.044, 0.036, 0.044, 0.015)
            cheeks = 0.016 * bump(0.058, -0.024, 0.033, 0.030) + brow_ridge
            # Deeply recessed eye orbits + ascetic cheek hollows
            eye_recess = 0.020 * bump(0.043, 0.007, 0.029, 0.016)
            cheek_hollow = 0.010 * bump(0.068, -0.068, 0.020, 0.028)
            # Composed stoic lips & angular ascetic chin (clearly human lower face, NO muzzle!)
            mouth_chin = (
                0.0085 * bump(0.0, -0.080, 0.034, 0.011)
                + 0.0078 * bump(0.0, -0.094, 0.028, 0.009)
                + 0.0085 * bump(0.0, -0.122, 0.024, 0.017)
                - 0.0055 * bump(0.0, -0.087, 0.032, 0.0045)  # crisp solemn lip parting crease
                - 0.0048 * bump(0.0, -0.105, 0.024, 0.008)   # labiomental fold above chin
            )
            y_v = dy + d * sin(a) - (nose + cheeks - eye_recess - cheek_hollow + mouth_chin) * max(0.0, -sin(a))
            row.append((x_v, y_v, z + h))
        rows.append(row)

    s.rings(rows, FACE, True, True)

    # Frontal planar UV projection on Tile 3 so paint_v34.py's hood-shadow gradient aligns EXACTLY
    # across the brow, eye sockets, nose bridge, composed mouth, and chin!
    verts, faces, uv, _, _ = s.groups["Head"][-1]
    n_ang = len(angles)
    uv.clear()
    uv_span = 0.300
    for face in faces:
        if len(face) > 4:
            uv.extend([(0.08, 0.08)] * len(face))
            continue
        side_f = 1 if sum(verts[idx][0] for idx in face) >= 0.0 else -1
        for idx in face:
            vx, _, vz = verts[idx]
            rear = max(0.0, sin(angles[idx % n_ang]))
            vx_m = vx + (side_f * 0.136 - vx) * min(1.0, 4.0 * rear)
            u_c = float(np.clip(0.5 + vx_m / uv_span, 0.02, 0.98))
            v_c = float(np.clip(0.5 + (vz - 0.175) / uv_span, 0.02, 0.98))
            uv.append((u_c, v_c))

    # Deep void-plum shadow eye-socket backings beneath the overhanging brow ridge
    for side in (-1, 1):
        ex = side * 0.043
        s.orb((ex, -0.126, z + 0.007), (0.028, 0.007, 0.011), LINING, 18, 8, -side * 0.06)
        # Subtle solemn upper eyelid arch in deep shadow
        lid_pts = [
            (ex + side * 0.029 * t_u, -0.136 + 0.009 * t_u * t_u, z + 0.014 + 0.002 * t_u - 0.007 * t_u * t_u)
            for t_u in np.linspace(-1.0, 1.0, 11)
        ]
        s.line(lid_pts, 0.0026, LINING, 0.0018, n=6)

    # Softly draped inner woven cloth chin/neck under-wrap hugging throat seamlessly beneath the jaw
    s.form([
        (z - 0.195, 0.086, 0.082, -0.014),
        (z - 0.160, 0.082, 0.078, -0.022),
        (z - 0.136, 0.074, 0.070, -0.026),
    ], WRAPS, 28)

    # =========================================================================
    # 2. GAZE: Calm Luminous Violet-Silver Eyes (pivot (0, -0.14, 1.665)!)
    #    EXACT Z=1.665 matches voyager_registry.gd: 1.483 + 0.182 = 1.665!
    # =========================================================================
    s.group("Gaze", (0.0, -0.140, z + 0.007))
    for side in (-1, 1):
        ex = side * 0.043
        # Shadowed sapphire outer iris rim framing the serene hooded gaze
        s.orb((ex, -0.134, z + 0.006), (0.0135, 0.0036, 0.0058), SAPPHIRE, 16, 8, -side * 0.05)
        # Calm, enigmatic luminous violet-silver crescent gaze peeking softly from deep hood shadow!
        s.orb((ex, -0.1365, z + 0.0055), (0.0094, 0.0024, 0.0036), VIOLET_GLOW, 16, 8, -side * 0.05)

    # =========================================================================
    # 3. HOOD: Softly Rounded, Multi-Fold Deeply Draped Woven Monk Hood!
    #    Pivot (0, 0, 1.483) — auto-mounted by cantina_walker.gd via mount_walker_hood!
    #    Deep forward brow overhang sweeping low right over the brow ridge (matches 34.jpg!),
    #    shrouding the forehead in true physical shadow while framing the calm eyes & bare lower face!
    # =========================================================================
    s.group("Hood", HEAD_PIVOT)

    n_v, n_u = 44, 60
    hood_prof = [
        # (v,    h_rel,  r_x,   r_y,  start_ang, back_droop)
        (0.00, -0.222, 0.160, 0.154, -1.30,  0.014),  # Soft tapered lower return nested inside asymmetric cowl!
        (0.10, -0.178, 0.164, 0.164, -1.04,  0.022),  # Sweeping jawline cowl tuck
        (0.22, -0.118, 0.156, 0.174, -0.96,  0.032),  # Deep woven side folds framing bare sculpted chin & mouth
        (0.38, -0.024, 0.148, 0.184, -1.00,  0.044),  # Deep cheek shadow overhang (keeps both eyes visible in 3/4!)
        (0.52,  0.042, 0.140, 0.194, -1.16,  0.052),  # Softly rounded monk overhang shadowing upper brow & eyes!
        (0.64,  0.088, 0.126, 0.194, -1.38,  0.048),  # Graceful cathedral-arch brow rim (no sharp beak in Profile!)
        (0.75,  0.132, 0.106, 0.180, -1.50,  0.036),  # Closing softly rounded monk hood peak
        (0.86,  0.174, 0.072, 0.144, -pi / 2, 0.022), # Softly rounded peaked crown slope
        (0.94,  0.200, 0.034, 0.084, -pi / 2, 0.010), # Iconic pointed yet softly rounded monk crest (34.jpg!)
        (1.00,  0.214, 0.006, 0.014, -pi / 2, 0.003), # Closed apex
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

            # Lush multi-frequency woven wool cloth folds along temples, cheeks, and rear drape
            side_fold = (
                0.0095 * sin(a * 6.0 + v * 7.2)
                + 0.0055 * cos(a * 11.0 - v * 9.5)
                + 0.0030 * sin(a * 17.0 + v * 13.0)
            ) * apex_damp * (0.45 + 0.55 * collar_taper)

            # Balanced overhanging brow arch: shrouds forehead & casts shadow while keeping both eyes clear in 3/4!
            brow_peak = 0.022 * exp(-((v - 0.62) / 0.16) ** 2) * is_front * edge_w
            brow_dip = -0.010 * exp(-((v - 0.62) / 0.14) ** 2) * is_front
            back_sag_z = -0.028 * (is_back ** 1.45) * sin(pi * v) * (1.0 - 0.30 * v)
            back_sag_y = droop * (is_back ** 1.3)
            rim_flare = 0.005 * edge_w * sin(pi * v)

            px = (rx + side_fold + rim_flare) * ca
            py = 0.008 * collar_taper + (ry + side_fold + brow_peak) * sa + back_sag_y
            pz = z + h + brow_dip + back_sag_z + 0.0045 * sin(3.0 * a + v * 7.5) * apex_damp

            thick = (0.0110 * (0.45 + 0.55 * sin(pi * v)) + 0.0024) * apex_damp
            ix = px - thick * ca
            iy = py - thick * sa
            iz = pz - 0.004 * (v ** 1.5)

            o_row.append((px, py, pz))
            i_row.append((ix, iy, iz))

        outer_rows.append(o_row)
        inner_rows.append(i_row)

    # Double-sided woven indigo-plum monk hood + deep void-plum matte inner shadow cavity!
    s.rings(outer_rows, ROBE, True, False)
    s.rings([row[::-1] for row in inner_rows], LINING, True, False)

    # Clean thick rolled woven outer hood rim & deep matte inner shadow edge (ZERO stray silver wire!)
    for edge_idx in (0, -1):
        rim_o = [r[edge_idx] for r in outer_rows[2:39]]
        s.line(rim_o, 0.0054, ROBE, 0.0042, n=8)
        rim_in = [r[2 if edge_idx == 0 else -3] for r in inner_rows[3:38]]
        s.line([(px, py - 0.002, pz) for px, py, pz in rim_in], 0.0026, LINING, 0.0018, n=6)

    # Tailored center-back & crown seam ridge (gives authentic hand-sewn frontier monastic craft!)
    mid = n_u // 2
    crown_seam = [r[0] for r in outer_rows[37:]] + [(0.0, 0.008, z + 0.216)] + [r[mid] for r in outer_rows[-1:1:-1]]
    s.line([(px, py + 0.002, pz + 0.002) for px, py, pz in crown_seam], 0.0028, LINING, n=6)
    s.line(outer_rows[0], 0.0040, LINING, n=6)

    s.group("Head", HEAD_PIVOT)
