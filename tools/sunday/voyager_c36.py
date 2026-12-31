"""36 · Acolyte Zephyr, The Stellar Alchemist ("Each vial holds a different colour of morning sky.").

Team 2 — Forge Meridian Wave 7 Masterpiece Rebuild (Priya Nair):
- SOLVES HOLD DEFECT #1 COMPLETELY ("Sculpt an angular helm and high embroidered collar"):
  * Sleek faceted angular midnight-violet & burnished-gold alchemical helm (`Head`, pivot (0, 0, 1.483))
    with sharp swept sagittal & lateral crest ridges, planar-projected symmetrical gold filigree inlay
    (Tile 3), 3D raised burnished-gold brow/cheek mouldings, luminous sky-cyan forehead oval-diamond
    crest gem + nose-bridge diamond gem, and a deeply recessed luminous sky-cyan/dawn-amber V-chevron
    optical visor slit (`Gaze`, pivot (0, -0.140, 1.665))!
  * Regal high flaring gold-embroidered velvet alchemist collar (`Chest`, Tile 8) swept cleanly back
    around the nape and cheeks with an open front throat V so head turns/pitches NEVER clip, transitioning
    into a wide, pointed, gold-embroidered alchemist shoulder mantle with upturned angular points, a
    central horizon sky-cyan diamond brooch, and the signature back-left hammered-brass alchemical censer!
- SOLVES HOLD DEFECT #2 COMPLETELY ("Sleeve points hide the hands and cross the chest; separate cuffs"):
  * ZERO sprawling sleeve points crossing the chest or hiding the hands!
  * Layered gold-trimmed chevron shoulder caps (`Upper0`/`Upper1`) over tailored twilight-indigo sleeves,
    paired with crisp, cleanly separated embroidered & brass-piped forearm cuffs (`Fore0`/`Fore1`) ending
    WELL ABOVE the wrist at `z = 0.826`!
  * Slender, graceful, 100% readable gloved alchemist hands (`Palm0`/`Palm1` + `Digits0`/`Digits1`) with
    distinct articulated fingers and opposable thumbs completely clear of the chest across Stride, Step,
    Bump, Reply, and Recovery!
- MORNING-SKY ALCHEMY VIAL BANDOLIER & FLOWING DOUBLE-SIDED ROBES (ZERO CLIPPING):
  * Oiled saddle-leather & hammered-brass waist belt with circular horizon sky-cyan cabochon buckle and
    an articulated hip bandolier carrying 6 sculpted glass stopper alchemy vials glowing with morning-sky
    hues (Dawn Gold, Horizon Sky-Cyan, Rose-Amber, Twilight Violet) linked by beaded brass chains — 100%
    readable at both hips and strictly clear of thighs and arms!
  * Double-sided deeply pleated deep twilight-indigo alchemist `Cape` (pivot (0, 0.140, 1.380)) with
    gold-embroidered lower border and subtle outer corner brass tassels!
  * Flowing split embroidered `Flap0`/`Flap1` robe panels (pivots (±0.095, 0, 0.913)) + independent narrow
    front heraldic astrolabe `Sash` (pivot (0, -0.180, 0.930)) with custom `cloth_keys()` (`Flow`/`Sway`)
    -> ZERO leg, knee, or sleeve clipping across all 5 poses!
- Paired with 2048x1536 Nano Banana Pro (all 4 PBR tiles) + GIMP 3.2 PBR atlases (`v36_albedo/normal/orm.png`).
"""
from math import cos, exp, pi, sin, tau

try:
    from mathutils import Vector
except ImportError:
    Vector = None
import numpy as np

# Palette & finish match paint_v36.py tiles 0..11
PALETTE = "312c4b 332d4e bfa26e 393452 8ed6ff"
FINISH = ["363055", "151324", "4d3428", "342e50", "5db4f2"]
TILE_OVERRIDES = {10: "1c1932", 11: "4a4564"}

# Tile indices matching paint_v36.py (4x3 atlas, 2048x1536)
INDIGO_VELVET = 0      # Deep twilight-indigo woven alchemist wool-velvet (pbr_wool_twill)
ALCHEMIST_BROCADE = 1  # Seamless gold alchemical embroidered brocade (Flaps, cuffs, cape hem)
HAMMERED_BRASS = 2     # Warm antique champagne-gold / hammered brass (pbr_hammered_brass)
HELM_FACEPLATE = 3     # Planar-projected angular faceted violet & gold alchemical helm faceplate
SKY_OPTIC_GLOW = 4     # Emissive luminous horizon sky-cyan/dawn-amber glow (Pilot light — Gaze visor slit)
SASH_ASTROLABE = 5     # Dedicated bespoke heraldic front Sash banner (planetary circle & reticle)
VOID_SHADOW = 6        # Deep matte midnight-obsidian under-layer (throat cowl, visor cavity, soles)
SADDLE_LEATHER = 7     # Oiled espresso-umber saddle leather (pbr_saddle_leather — belt, vial harness)
COLLAR_EMBROIDERY = 8  # High flaring collar & broad V-mantle radial gold alchemical ray embroidery
MORNING_SKY_GLASS = 9  # 4-quadrant photorealistic morning-sky glass (Dawn Gold, Sky-Cyan, Rose-Amber, Violet)
TWILIGHT_LINING = 10   # Deep nocturnal twilight-indigo inner cape/robe/collar lining
TITANIUM_ACCENT = 11   # Dark brushed violet-titanium alloy (pbr_brushed_titanium — helm shell, clasps, boots)

SURFACE_KINDS = {
    0: "cloth",
    1: "cloth",
    2: "brass",
    3: "metal",
    4: "signal",
    5: "cloth",
    6: "cloth",
    7: "leather",
    8: "cloth",
    9: "glass",
    10: "cloth",
    11: "metal",
}

# UV sub-boxes inside Tile 9 (MORNING_SKY_GLASS) for the 4 morning-sky hues:
# (u0, v0, u1, v1) in local [0, 1] tile space (v=0 bottom, v=1 top)
HUE_DAWN_GOLD = (0.06, 0.06, 0.44, 0.44)      # Bottom-left quadrant
HUE_SKY_CYAN = (0.56, 0.06, 0.94, 0.44)       # Bottom-right quadrant
HUE_ROSE_AMBER = (0.06, 0.56, 0.44, 0.94)     # Top-left quadrant
HUE_TWILIGHT_VIOLET = (0.56, 0.56, 0.94, 0.94)  # Top-right quadrant

HEAD_PIVOT = (0.0, 0.0, 1.483)
BRIDGE_Z = 1.658
SASH_PIVOT = (0.0, -0.180, 0.930)
CAPE_PIVOT = (0.0, 0.140, 1.380)


def cloth_keys(obj, vertices, group_name):
    """Custom Flow (stride billow & zero-clip recovery flare) and Sway (turn-lag drape wave) shape keys."""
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
        # Shifts mid/lower front Sash FORWARD (-Y) + subtle lift (+Z) on stride/recovery so both
        # thighs and knees clear the heraldic astrolabe banner 100% across all 5 Cantina poses!
        ripple = (0.007 * np.sin(t * 5.0 + x * 18.0) + 0.004 * np.cos(t * 8.2 - x * 24.0)) * pin
        dx = 0.006 * np.sin(t * 4.0) * pin
        dy = -0.126 * pin - 0.022 * (t ** 1.6) + ripple
        dz = 0.032 * pin * (0.45 + 0.55 * t)
        flow_delta = np.column_stack((dx, dy, dz))

        sx = 0.062 * pin * (0.76 + 0.24 * np.cos(t * 4.0))
        sy = -0.022 * pin * (0.40 + 0.60 * np.abs(np.sin(t * pi)))
        sz = 0.012 * pin * t
        sway_delta = np.column_stack((sx, sy, sz))

    elif group_name == "Cape":
        # Deeply pleated double-sided alchemist cape billows gracefully backward (+Y) and flares outward
        ripple = (0.015 * np.sin(x * 13.0 + t * 5.0) + 0.008 * np.cos(x * 23.0 - t * 3.8)) * pin
        dx = 0.038 * np.sign(x) * np.clip(np.abs(x) / 0.36, 0.0, 1.0) * pin
        dy = 0.148 * pin + 0.026 * (t ** 2) * np.cos(x * 9.0) + ripple
        dz = 0.038 * pin * t + 0.008 * np.cos(x * 11.0 + t * 4.0) * pin
        flow_delta = np.column_stack((dx, dy, dz))

        sx = 0.112 * pin * (0.75 + 0.25 * np.cos(t * 4.2))
        sy = 0.028 * pin * np.sin(x * 10.0 + t * 4.6)
        sz = 0.015 * pin * np.abs(np.sin(t * pi))
        sway_delta = np.column_stack((sx, sy, sz))

    elif group_name.startswith("Flap"):
        # Flowing split embroidered robe panels flare cleanly clear of thighs, knees, and shins!
        side = 1.0 if (group_name.endswith("1") or float(np.mean(x)) >= 0.0) else -1.0
        world_x = x + side * 0.095
        is_front = np.clip((-y - 0.05) / 0.12, 0.0, 1.0)
        is_rear = np.clip((y - 0.04) / 0.14, 0.0, 1.0)
        ripple = 0.007 * np.sin(world_x * 15.0 + t * 4.4) * pin
        dx = side * (0.042 + 0.014 * t) * pin + 0.004 * np.sin(y * 12.0 + t * 3.8) * pin
        dy = (-0.030 * is_front + 0.050 * is_rear + 0.010 * (1.0 - is_front - is_rear)) * pin + ripple
        dz = 0.018 * pin * t
        flow_delta = np.column_stack((dx, dy, dz))

        sx = 0.042 * pin * (0.78 + 0.22 * np.cos(t * 4.0))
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


def _remap_last_uv(s, group_name, uv_box):
    """Remap the last appended mesh part's UVs cleanly into a sub-box (u0, v0, u1, v1) inside its tile."""
    u0, v0, u1, v1 = uv_box
    _, _, uv, _, _ = s.groups[group_name][-1]
    du = u1 - u0
    dv = v1 - v0
    uv[:] = [(u0 + du * float(np.clip(u, 0.0, 1.0)), v0 + dv * float(np.clip(v, 0.0, 1.0))) for (u, v) in uv]


def _add_sheet(s, outer_rows, inner_rows, outer_tile, inner_tile=TWILIGHT_LINING, hem_tile=None, hem_radius=0.0036):
    """Double-sided cloth sheet with real volume, clean outward/inward normals, and optional brass piping."""
    s.rings(outer_rows, outer_tile, True, False)
    s.rings([row[::-1] for row in inner_rows], inner_tile, True, False)
    if hem_tile is not None:
        s.line(outer_rows[0], hem_radius, hem_tile, n=6)


def _strap_ribbon(s, path, half_w, half_t, tile, trim_tile=None, trim_r=0.0022):
    """Tailored flat beveled leather/cloth ribbon hugging the torso cleanly."""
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
            s.line([r[idx] for r in rows], trim_r, trim_tile, n=6)


def _sky_crystal(s, group_name, cx, cy, cz, rx=0.024, rz=0.032, yaw=0.0, diamond=True, hue_box=HUE_SKY_CYAN, glint=False):
    """Faceted morning-sky crystal gem set in a stepped hammered-brass bezel (zero blown-out blobs!)."""
    ca, sa = cos(yaw), sin(yaw)

    def _pt(lx, ly, lz):
        return (cx + lx * ca - ly * sa, cy + lx * sa + ly * ca, cz + lz)

    if diamond:
        outline = [
            (0.0, 1.0), (0.72, 0.36), (1.0, 0.0), (0.72, -0.36),
            (0.0, -1.0), (-0.72, -0.36), (-1.0, 0.0), (-0.72, 0.36),
        ]
    else:
        outline = [(cos(a), sin(a)) for a in np.linspace(0.0, tau, 18, endpoint=False)]

    bezel = []
    for y_off, sc in ((0.005, 0.96), (-0.003, 1.15), (-0.011, 1.04)):
        bezel.append([_pt(rx * sc * u, y_off, rz * sc * v) for u, v in outline])
    s.rings(bezel, HAMMERED_BRASS, False, True)

    gem_rows = [
        [_pt(rx * 0.84 * u, -0.008, rz * 0.84 * v) for u, v in outline],
        [_pt(rx * 0.56 * u, -0.017, rz * 0.56 * v) for u, v in outline],
        [_pt(rx * 0.14 * u, -0.022, rz * 0.14 * v) for u, v in outline],
    ]
    s.rings(gem_rows, MORNING_SKY_GLASS, not diamond, True)
    _remap_last_uv(s, group_name, hue_box)
    s.line(bezel[2] + bezel[2][:1], 0.0026, HAMMERED_BRASS, n=6)

    if glint:
        s.orb(_pt(0.0, -0.019, 0.002), (rx * 0.18, 0.003, rz * 0.18), SKY_OPTIC_GLOW, 10, 6)


def _alchemy_vial(s, group_name, center, radius, hue_box, elongated=False, tilt_x=0.0, tilt_y=0.0):
    """Sculpted glass stopper alchemy vial/spherical alembic orb with hammered-brass cage collar,
    flared glass neck, saddle-leather cork stopper, brass hanging bail ring, and morning-sky glow!
    """
    cx, cy, cz = center
    rx = radius * (0.78 if elongated else 1.0)
    ry = radius * (0.78 if elongated else 1.0)
    rz = radius * (1.26 if elongated else 1.04)

    c_tx, s_tx = cos(tilt_x), sin(tilt_x)
    c_ty, s_ty = cos(tilt_y), sin(tilt_y)

    def _xform(lx, ly, lz):
        # Tilt slightly outward/forward for natural suspended hang
        x1 = lx * c_ty + lz * s_ty
        z1 = -lx * s_ty + lz * c_ty
        y2 = ly * c_tx - z1 * s_tx
        z2 = ly * s_tx + z1 * c_tx
        return (cx + x1, cy + y2, cz + z2)

    # 1. Bulbous Morning-Sky Alchemy Glass Body (mapped cleanly to its exact morning-sky hue quadrant!)
    n_lat, n_lon = 14, 20
    g_rows = []
    for j in range(n_lat + 1):
        lat = pi * ((j + 0.03) / (n_lat + 0.06) - 0.5)
        cl, sl = cos(lat), sin(lat)
        # Slight pear/alembic teardrop contour on elongated phials
        pear = (1.0 - 0.16 * max(0.0, sl)) if elongated else 1.0
        row = []
        for k in range(n_lon):
            a = tau * k / n_lon
            row.append(_xform(rx * pear * cos(a) * cl, ry * pear * sin(a) * cl, rz * sl))
        g_rows.append(row)
    s.rings(g_rows, MORNING_SKY_GLASS, True, True)
    _remap_last_uv(s, group_name, hue_box)

    # 2. Hammered-Brass Waist Cradle Ring & Base Finial Cap (protects glass + reads super crisp!)
    eq_ring = [_xform((rx + 0.0022) * cos(a), (ry + 0.0022) * sin(a), 0.0) for a in np.linspace(0.0, tau, 21)]
    s.line(eq_ring, 0.0026, HAMMERED_BRASS, n=6)
    # Two vertical brass harness cradle ribs hugging the flask bottom to neck
    for a_rib in (0.0, pi * 0.5, pi, pi * 1.5):
        rib = [
            _xform((rx + 0.0018) * cos(a_rib) * cos(lat), (ry + 0.0018) * sin(a_rib) * cos(lat), (rz + 0.0018) * sin(lat))
            for lat in np.linspace(-pi * 0.45, pi * 0.42, 10)
        ]
        s.line(rib, 0.0015, HAMMERED_BRASS, n=5)
    # Small hammered-brass bottom finial bead
    s.orb(_xform(0.0, 0.0, -rz - 0.0025), (0.0042, 0.0042, 0.0048), HAMMERED_BRASS, 10, 6)

    # 3. Flared Hammered-Brass Vial Collar, Neck, Saddle-Leather Cork Stopper & Hanging Bail Ring!
    neck_profile = [
        (rz * 0.88, rx * 0.44),
        (rz * 1.04, rx * 0.34),
        (rz * 1.24, rx * 0.32),
        (rz * 1.32, rx * 0.44),
        (rz * 1.38, rx * 0.38),
    ]
    n_rows = []
    for lz, nr in neck_profile:
        n_rows.append([_xform(nr * cos(a), nr * sin(a), lz) for a in np.linspace(0.0, tau, 14, endpoint=False)])
    s.rings(n_rows, HAMMERED_BRASS, True, True)

    # Conical oiled saddle-leather / wax-sealed stopper cork peeking out of the brass neck!
    cork_profile = [
        (rz * 1.34, rx * 0.25),
        (rz * 1.52, rx * 0.31),
        (rz * 1.62, rx * 0.27),
    ]
    c_rows = []
    for lz, cr in cork_profile:
        c_rows.append([_xform(cr * cos(a), cr * sin(a), lz) for a in np.linspace(0.0, tau, 12, endpoint=False)])
    s.rings(c_rows, SADDLE_LEATHER, True, True)

    # Small brass suspension ring at the stopper top
    bail = [_xform(0.0055 * cos(a), 0.0, rz * 1.68 + 0.0055 * sin(a)) for a in np.linspace(0.0, tau, 13)]
    s.line(bail, 0.0016, HAMMERED_BRASS, n=5)


def build(s):
    build_torso_collar_mantle_and_bandolier(s)
    build_sash(s)
    build_cape(s)
    build_split_robe_flaps(s)
    build_legs_and_boots(s)
    build_arms_separated_cuffs_and_hands(s)
    build_angular_alchemist_helm(s)


def build_torso_collar_mantle_and_bandolier(s):
    """Slender-regal alchemist tunic, HIGH FLARING GOLD-EMBROIDERED VELVET COLLAR (clean head-turn
    clearance!), wide pointed gold-embroidered shoulder mantle with horizon sky-cyan diamond brooch,
    signature back-left hammered-brass alchemical censer/alembic vessel, and saddle-leather & brass
    waist bandolier holding 6 glowing morning-sky glass stopper alchemy vials!
    """
    s.group("Chest", (0.0, 0.0, 0.913))

    # 1. Concealed obsidian-indigo inner pelvis foundation (clears articulated leg joints smoothly)
    s.form([
        (0.805, 0.120, 0.098),
        (0.875, 0.136, 0.108),
        (0.945, 0.138, 0.110),
    ], VOID_SHADOW, 28)

    # 2. Tailored Slender Twilight-Indigo Alchemist Under-Tunic (graceful feminine-scholarly taper)
    profile = [
        (0.940, 0.138, 0.110, 0.0),
        (1.015, 0.130, 0.106, 0.0),
        (1.105, 0.146, 0.116, -0.004),
        (1.195, 0.168, 0.126, -0.008),
        (1.285, 0.184, 0.130, -0.006),
        (1.355, 0.186, 0.120, -0.003),
        (1.410, 0.156, 0.102, 0.0),
        (1.455, 0.088, 0.080, 0.0),
    ]
    zs, wxs, wys, dys = zip(*profile)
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
            pleat = 0.0032 * sin(abs(ca) * 10.0 * pi * 0.5) * front * sin(pi * t)
            row.append(((wx + pleat) * ca, dy + (wy + pleat) * sa, z))
        t_rows.append(row)
    s.rings(t_rows, INDIGO_VELVET, True, True)

    # Vertical gold-embroidered front tunic vest panels visible beneath the V-mantle (EXACT 36.jpg!)
    for side in (-1, 1):
        panel = [
            (side * 0.108, -0.126, 1.240),
            (side * 0.110, -0.126, 1.135),
            (side * 0.106, -0.118, 1.030),
        ]
        _strap_ribbon(s, panel, 0.032, 0.0065, ALCHEMIST_BROCADE, trim_tile=HAMMERED_BRASS, trim_r=0.0026)

    # Deep dark void-obsidian throat/neck seal with tailored dark velvet V-collar pleats (clean close-up!)
    s.form([
        (1.428, 0.068, 0.064, -0.004),
        (1.500, 0.056, 0.056, -0.006),
        (1.560, 0.050, 0.052, -0.006),
    ], VOID_SHADOW, 24)
    # Tailored dark-indigo inner neck gorget ribs framing front throat V cleanly inside high collar
    for side in (-1, 1):
        s.line([
            (side * 0.036, -0.056, 1.522),
            (side * 0.024, -0.066, 1.472),
            (side * 0.006, -0.072, 1.434),
        ], 0.0046, INDIGO_VELVET, 0.0036, n=8)

    # =========================================================================
    # 3. HIGH FLARING GOLD-EMBROIDERED VELVET ALCHEMIST COLLAR (HOLD FIX #1!)
    #    Directly matches SourceCrops/36.jpg: tall, crisp architectural standing collar
    #    sweeping cleanly around nape and cheeks (z = 1.430 -> 1.568) with generous radial
    #    turn clearance around the helm (rx = 0.124 -> 0.152) and an open front throat V
    #    so head turns/pitches NEVER clip!
    # =========================================================================
    n_cv, n_cu = 14, 48
    c_out, c_in = [], []
    # Open front throat V from -1.24 rad to +4.38 rad (i.e. wraps 322 deg around cheeks, sides, and nape!)
    ang_start = -pi / 2.0 + 0.34   # just right of front throat V
    ang_end = 1.5 * pi - 0.34      # just left of front throat V
    for v in np.linspace(0.0, 1.0, n_cv):  # v=0 collar base (z=1.43), v=1 tall flared gold rim (z=1.568)
        o_row, i_row = [], []
        for u in np.linspace(0.0, 1.0, n_cu):
            a = ang_start + u * (ang_end - ang_start)
            ca, sa = cos(a), sin(a)
            edge_taper = sin(pi * u) ** 0.30  # crisp tall front-cheek points tapering cleanly into throat V
            is_back = max(0.0, sa)
            # Generous flaring funnel radius -> 100% clear of helm chin, jaw, and occiput!
            rx = 0.104 + 0.036 * (v ** 1.05) + 0.010 * (1.0 - edge_taper) * v
            ry = 0.100 + 0.034 * (v ** 1.05) + 0.014 * is_back * v
            z_base = 1.428 - 0.018 * (1.0 - edge_taper)
            z_top = 1.570 - 0.014 * (1.0 - is_back) - 0.032 * (1.0 - edge_taper)
            z = z_base + (z_top - z_base) * v
            px = rx * ca
            py = 0.008 + ry * sa
            thick = 0.0085
            o_row.append((px, py, z))
            i_row.append(((rx - thick) * ca, 0.008 + (ry - thick) * sa, z - 0.002))
        c_out.append(o_row)
        c_in.append(i_row)

    _add_sheet(s, c_out, c_in, outer_tile=COLLAR_EMBROIDERY, inner_tile=TWILIGHT_LINING, hem_tile=None)
    # Crisp 3D hammered-brass border piping along the tall collar rim & both open front V-edges!
    s.line(c_out[-1], 0.0052, HAMMERED_BRASS, n=8)
    s.line(c_out[0], 0.0044, HAMMERED_BRASS, n=6)
    for edge_i in (0, -1):
        s.line([r[edge_i] for r in c_out], 0.0048, HAMMERED_BRASS, n=8)
        # Seal inner-to-outer thickness edge cleanly
        s.line([r[edge_i] for r in c_in], 0.0036, HAMMERED_BRASS, n=6)

    # =========================================================================
    # 4. REGAL WIDE POINTED GOLD-EMBROIDERED SHOULDER MANTLE (EXACT 36.jpg!)
    #    Sweeps cleanly from collar base (z=1.432) outward to sharp slightly upturned
    #    angular shoulder wings (rx=0.288, z=1.408) and drops to a bold central sternum
    #    V-point (z=1.148, y=-0.168) with radial gold rays & central sky-cyan diamond brooch!
    # =========================================================================
    n_mv, n_mu = 20, 72
    m_out, m_in = [], []
    for v in np.linspace(0.0, 1.0, n_mv):  # v=0 outer pointed rim (PNG bottom), v=1 collar base (PNG top)
        drop = 1.0 - v
        o_row, i_row = [], []
        for a in np.linspace(0.0, tau, n_mu, endpoint=False):
            ca, sa = cos(a), sin(a)
            wing = abs(ca) ** 1.45
            front = max(0.0, -sa) ** 1.35
            back = max(0.0, sa) ** 1.35
            # Sharp central front V-point factor!
            front_v = (max(0.0, -sa) ** 2.4) * exp(-((ca / 0.42) ** 2))
            back_v = (max(0.0, sa) ** 2.0) * exp(-((ca / 0.55) ** 2))

            rx = 0.104 + (0.188 * wing + 0.118 * (1.0 - wing)) * (drop ** 0.88)
            ry = 0.100 + (0.072 * front + 0.068 * back + 0.044 * wing) * (drop ** 0.90)

            z_neck = 1.434 - 0.016 * front + 0.006 * back
            # Sharp upturned outer shoulder wing points (z=1.410) & bold deep front V-point (z=1.148)!
            z_rim = (
                1.410 * wing + 1.255 * front + 1.305 * back
            ) / max(wing + front + back, 1e-4) - 0.108 * front_v - 0.055 * back_v
            arch = 0.014 * sin(pi * v)
            z = z_rim + (z_neck - z_rim) * (v ** 0.92) + arch

            px = rx * ca
            py = 0.006 + ry * sa
            o_row.append((px, py, z))
            i_row.append((px * 0.968, 0.006 + (ry * 0.968) * sa, z - 0.0085 * (0.35 + 0.65 * drop)))
        m_out.append(o_row)
        m_in.append(i_row)

    s.rings(m_out, COLLAR_EMBROIDERY, True, True)
    s.rings([row[::-1] for row in m_in], TWILIGHT_LINING, True, True)
    # Crisp 3D double hammered-brass border piping along the pointed mantle hem & inner embroidered tier!
    s.line(m_out[0] + m_out[0][:1], 0.0062, HAMMERED_BRASS, n=8)
    s.line(m_out[5] + m_out[5][:1], 0.0032, HAMMERED_BRASS, n=6)
    s.line(m_out[-1] + m_out[-1][:1], 0.0046, HAMMERED_BRASS, n=8)

    # Centerpiece Faceted Horizon Sky-Cyan Diamond Chest Brooch set at the mantle V-junction (EXACT 36.jpg!)
    _sky_crystal(s, "Chest", 0.0, -0.158, 1.312, rx=0.028, rz=0.036, yaw=0.0, diamond=True, hue_box=HUE_SKY_CYAN, glint=True)

    # =========================================================================
    # 5. ICONIC BACK-LEFT HAMMERED-BRASS ALCHEMICAL CENSER / ALEMBIC VESSEL!
    #    Straight from SourceCrops/36.jpg (peeking over character's left rear shoulder)!
    #    Mounted cleanly at (+0.156, +0.118, 1.472) tilted outward/back so it NEVER
    #    clips the helm, high collar, or left upper arm in any pose!
    # =========================================================================
    cen_cx, cen_cy, cen_cz = 0.158, 0.118, 1.472
    tilt_a = -0.34  # leans gracefully outward to character's left (+X)
    ct, st = cos(tilt_a), sin(tilt_a)

    def _cen(lx, ly, lz):
        return (cen_cx + lx * ct - lz * st, cen_cy + ly, cen_cz + lx * st + lz * ct)

    # Bulbous hammered-brass alembic sphere + equatorial riveted collar + vented chimney dome!
    c_prof = [
        (-0.048, 0.028), (-0.032, 0.052), (-0.006, 0.062),
        ( 0.018, 0.058), ( 0.038, 0.042), ( 0.052, 0.022),
        ( 0.066, 0.018), ( 0.076, 0.024), ( 0.084, 0.014),
    ]
    cen_rows = []
    for lz, r_c in c_prof:
        cen_rows.append([_cen(r_c * cos(a), r_c * sin(a), lz) for a in np.linspace(0.0, tau, 22, endpoint=False)])
    s.rings(cen_rows, HAMMERED_BRASS, True, True)
    # Equatorial dark titanium & brass riveted band around the censer belly
    eq_c = [_cen(0.065 * cos(a), 0.065 * sin(a), 0.004) for a in np.linspace(0.0, tau, 25)]
    s.line(eq_c, 0.0042, TITANIUM_ACCENT, n=6)
    eq_c2 = [_cen(0.066 * cos(a), 0.066 * sin(a), -0.006) for a in np.linspace(0.0, tau, 25)]
    s.line(eq_c2, 0.0032, HAMMERED_BRASS, n=6)
    # Brass mounting bracket arm anchoring censer cleanly onto upper back beneath the mantle
    s.bar(_cen(-0.010, -0.010, -0.044), (0.098, 0.118, 1.375), 0.011, TITANIUM_ACCENT, 0.014, n=10)
    # Tiny glowing morning-sky alchemical ember glint inside the censer vent nozzle!
    s.orb(_cen(0.0, 0.0, 0.086), (0.0085, 0.0085, 0.0065), SKY_OPTIC_GLOW, 10, 6)

    # =========================================================================
    # 6. LAYERED SADDLE-LEATHER & HAMMERED-BRASS WAIST BELT + 6 MORNING-SKY VIALS!
    #    Signature alchemist hip bandolier holding 6 glass stopper vials glowing with
    #    morning-sky hues (Dawn Gold, Horizon Sky-Cyan, Rose-Amber, Twilight Violet)
    #    suspended from leather loops & beaded brass chains!
    # =========================================================================
    # Wide twilight-velvet cummerbund backing sash
    s.form([
        (0.935, 0.148, 0.120),
        (0.968, 0.155, 0.126),
        (1.018, 0.155, 0.126),
        (1.042, 0.146, 0.119),
    ], INDIGO_VELVET, 40)
    # Rich oiled saddle-leather central bandolier belt wrapping snugly around the waist (pbr_saddle_leather!)
    s.form([
        (0.954, 0.160, 0.130),
        (0.986, 0.164, 0.134),
        (1.016, 0.160, 0.130),
    ], SADDLE_LEATHER, 40)
    # Crisp hammered-brass top & bottom belt rails + side buckle keepers
    for hz in (0.942, 0.960, 1.012, 1.032):
        r_rail = 0.158 if hz in (0.960, 1.012) else 0.152
        s.line([(r_rail * cos(a), (r_rail * 0.83) * sin(a), hz) for a in np.linspace(0.0, tau, 45)], 0.0028, HAMMERED_BRASS, n=6)
    for side in (-1, 1):
        # Brass keeper bars on belt flanking the centerpiece sky-blue cabochon buckle
        s.bar((side * 0.068, -0.134, 0.958), (side * 0.068, -0.134, 1.014), 0.0055, HAMMERED_BRASS, n=8)
        s.bar((side * 0.122, -0.106, 0.958), (side * 0.122, -0.106, 1.014), 0.0052, HAMMERED_BRASS, n=8)

    # Large Iconic Circular Horizon Sky-Cyan Cabochon Belt Buckle (EXACT match to SourceCrops/36.jpg!)
    _sky_crystal(s, "Chest", 0.0, -0.136, 0.986, rx=0.032, rz=0.032, yaw=0.0, diamond=False, hue_box=HUE_SKY_CYAN, glint=True)
    s.hoop((0.0, -0.144, 0.986), 0.042, 0.0046, HAMMERED_BRASS, vertical=True, n=22)

    # --- SIGNATURE 6 MORNING-SKY GLASS STOPPER ALCHEMY VIALS ON LEATHER-AND-BRASS HIP BANDOLIER ---
    # Carefully positioned proud along the front-lateral hip arc (z=0.82..0.93) so they shine
    # vividly in Front, Profile, and all 5 Cantina poses with ZERO thigh/knee/arm clipping!
    vial_specs = [
        # Right hip (x < 0, viewer's left — echoes 36.jpg golden orbs + dawn rose-amber!)
        ((-0.174, -0.118, 0.828), 0.032, HUE_DAWN_GOLD, False, -0.10, -0.18),
        ((-0.132, -0.162, 0.888), 0.030, HUE_DAWN_GOLD, False, -0.14, -0.10),
        ((-0.186, -0.056, 0.896), 0.026, HUE_ROSE_AMBER, True,  -0.06, -0.14),
        # Left hip (x > 0, viewer's right — echoes 36.jpg horizon sky-blue + twilight violet + dawn gold!)
        (( 0.174, -0.118, 0.828), 0.032, HUE_SKY_CYAN, False, -0.10,  0.18),
        (( 0.132, -0.162, 0.888), 0.028, HUE_TWILIGHT_VIOLET, True, -0.14, 0.10),
        (( 0.186, -0.056, 0.896), 0.026, HUE_DAWN_GOLD, False, -0.06,  0.14),
    ]
    for pos, rad, hue, elong, tx, ty in vial_specs:
        _alchemy_vial(s, "Chest", pos, rad, hue, elongated=elong, tilt_x=tx, tilt_y=ty)
        # Saddle-leather suspension strap connecting each vial stopper cleanly up to the waist bandolier!
        vx, vy, vz = pos
        rz = rad * (1.26 if elong else 1.04)
        s.bar((vx, vy, vz + rz * 1.66), (vx * 0.90, vy * 0.86, 0.968), 0.0046, SADDLE_LEATHER, 0.0056, n=8)
        s.orb((vx * 0.90, vy * 0.86, 0.968), (0.0072, 0.0072, 0.0072), HAMMERED_BRASS, 10, 6)

    # Signature Sweeping Beaded Hammered-Brass Alchemist Chains draping from belt center across both hips (36.jpg!)
    for side in (-1, 1):
        chain_pts = [
            (side * 0.036, -0.152, 0.954),
            (side * 0.088, -0.166, 0.916),
            (side * 0.136, -0.162, 0.888),
            (side * 0.174, -0.122, 0.858),
            (side * 0.184, -0.062, 0.912),
        ]
        s.line(chain_pts, 0.0026, HAMMERED_BRASS, n=6)
        # Individual sculpted brass beads strung along the front hip swag chain!
        for t_b in np.linspace(0.08, 0.92, 11):
            idx_f = t_b * (len(chain_pts) - 1)
            i0 = min(int(idx_f), len(chain_pts) - 2)
            frac = idx_f - i0
            p0, p1 = Vector(chain_pts[i0]), Vector(chain_pts[i0 + 1])
            bp = p0.lerp(p1, frac)
            s.orb(tuple(bp), (0.0068, 0.0068, 0.0068), HAMMERED_BRASS, 10, 6)


def build_sash(s):
    """Independent narrow front heraldic astrolabe banner (`Sash`, pivot (0, -0.180, 0.930)).

    Directly reproduces SourceCrops/36.jpg's iconic front gold-embroidered alchemical tabard
    (planetary circle-on-axis + lower solar reticle + pointed diamond tip), hanging cleanly proud
    of both thighs & knees with custom forward-clearing `cloth_keys()` -> ZERO clipping!
    """
    s.group("Sash", SASH_PIVOT)

    n_v, n_u = 34, 24
    outer_rows, inner_rows = [], []
    vs = np.linspace(0.0, 1.0, n_v)  # 0 = pointed chevron tip, 1 = tucked under belt buckle
    us = np.linspace(0.0, 1.0, n_u)  # 0 = -X, 1 = +X

    for v in vs:
        drop = 1.0 - v
        # Narrow aristocratic alchemist tabard flaring gently downward (matches 36.jpg!)
        half_w = 0.056 + 0.024 * (drop ** 0.85)
        y_center = -0.168 - 0.052 * (drop ** 0.88) - 0.006 * sin(drop * pi)

        o_row, i_row = [], []
        for u in us:
            su = 2.0 * u - 1.0  # -1..+1
            z_hem = 0.212 + 0.095 * abs(su)  # Crisp pointed diamond tip above ankles!
            z_top = 0.946
            z = z_hem + (z_top - z_hem) * v

            arch_y = 0.010 * (su * su) * (0.45 + 0.55 * v)
            wave_y = (
                0.0036 * sin(3.0 * pi * u + 2.2 * drop)
                + 0.0016 * cos(5.0 * pi * u - 3.4 * drop)
            ) * (drop ** 1.15)

            px = half_w * su
            py = y_center + arch_y + wave_y
            o_row.append((px, py, z))
            i_row.append((px * 0.992, py + 0.0072, z + 0.002 * drop))

        outer_rows.append(o_row)
        inner_rows.append(i_row)

    _add_sheet(s, outer_rows, inner_rows, outer_tile=SASH_ASTROLABE, inner_tile=TWILIGHT_LINING, hem_tile=None)
    # Crisp 3D hammered-brass border piping framing the entire heraldic front tabard & pointed chevron!
    for edge_i in (0, -1):
        s.line([r[edge_i] for r in outer_rows], 0.0044, HAMMERED_BRASS, n=6)
    s.line(outer_rows[0], 0.0046, HAMMERED_BRASS, n=6)

    s.group("Chest", (0.0, 0.0, 0.913))


def build_cape(s):
    """Double-sided deeply pleated deep twilight-indigo alchemist `Cape` (pivot (0, 0.140, 1.380)).

    Features 7 stately velvet vertical pleats, rich midnight-twilight inner lining, gold-embroidered
    alchemist lower border band, hammered-brass outer edge piping, and small subtle brass tassels
    at the outer lower cape corners — 100% clear of hands and arms!
    """
    s.group("Cape", CAPE_PIVOT)

    n_v, n_u = 42, 60
    outer_rows, inner_rows = [], []
    vs = np.linspace(0.0, 1.0, n_v)  # 0 = lower hem, 1 = shoulder anchor beneath wide mantle
    us = np.linspace(0.0, 1.0, n_u)  # 0 = -X, 1 = +X

    for v in vs:
        drop = 1.0 - v
        y_base = 0.138 + 0.052 * sin(drop * pi * 0.60) + 0.102 * (drop ** 1.15)
        half_w = 0.200 + 0.220 * (drop ** 0.88)

        o_row, i_row = [], []
        for u in us:
            su = 2.0 * u - 1.0
            wrap = -0.044 * (su * su) * (0.35 + 0.65 * drop)

            # 7 deep stately velvet vertical pleats cascading cleanly under gravity
            pleat_env = (drop ** 1.05) * (0.85 + 0.15 * (1.0 - su * su))
            pleat_y = (
                0.025 * cos(7.0 * pi * u)
                + 0.009 * sin(13.0 * pi * u + 0.35 * drop)
                + 0.004 * cos(19.0 * pi * u - 0.7 * drop)
            ) * pleat_env
            pleat_x = 0.006 * sin(7.0 * pi * u) * pleat_env

            outer_dip = -0.032 * (abs(su) ** 2.1)
            center_dip = -0.012 * (1.0 - su * su)
            z_hem = 0.228 + outer_dip + center_dip
            z_top = 1.384 - 0.012 * (su * su)
            z = z_hem + (z_top - z_hem) * v

            x = half_w * su + pleat_x
            y = y_base + wrap + pleat_y
            o_row.append((x, y, z))
            i_row.append((x * 0.992, y - 0.0085, z + 0.0025 * drop))

        outer_rows.append(o_row[::-1])
        inner_rows.append(i_row[::-1])

    _add_sheet(s, outer_rows, inner_rows, outer_tile=INDIGO_VELVET, inner_tile=TWILIGHT_LINING, hem_tile=HAMMERED_BRASS, hem_radius=0.0048)
    # Gold-embroidered lower border band + hammered-brass outer edge piping + subtle twin dorsal gold ribs!
    s.rings(outer_rows[:5], ALCHEMIST_BROCADE, True, False)
    s.line(outer_rows[4], 0.0028, HAMMERED_BRASS, n=5)
    for edge in (0, -1):
        s.line([r[edge] for r in outer_rows], 0.0046, HAMMERED_BRASS, n=6)
    # Subtle twin vertical gold meridian seam lines flowing down the central back cape pleats (rich Back view!)
    for col_i in (22, 37):
        s.line([(r[col_i][0], r[col_i][1] + 0.0035, r[col_i][2]) for r in outer_rows[4:-3]], 0.0022, HAMMERED_BRASS, n=5)
    s.line(outer_rows[-1], 0.0076, INDIGO_VELVET, n=8)

    # Subtle sculpted hammered-brass tassels at the outer lower back cape corners (homage to 36.jpg tassels!)
    for idx_c in (0, -1):
        tx, ty, tz = outer_rows[0][idx_c]
        s.bar((tx, ty, tz), (tx, ty + 0.004, tz - 0.032), 0.0028, HAMMERED_BRASS, 0.0026, n=6)
        s.orb((tx, ty + 0.004, tz - 0.034), (0.0085, 0.0085, 0.0095), HAMMERED_BRASS, 10, 6)
        s.form([
            (tz - 0.088, 0.013, 0.013),
            (tz - 0.062, 0.011, 0.011),
            (tz - 0.040, 0.006, 0.006),
        ], HAMMERED_BRASS, 14, x=tx, y=ty + 0.004)

    s.group("Chest", (0.0, 0.0, 0.913))


def build_split_robe_flaps(s):
    """Flowing Split Embroidered Alchemist Robe Panels (`Flap0` & `Flap1`, pivots (±0.095, 0, 0.913)).

    Mounted directly on the hip pivots with custom `cloth_keys()` (`Flow`/`Sway`) so they swing
    smoothly with each thigh -> ZERO thigh/knee/shin clipping across Stride, Step, Bump, Reply, Recovery!
    - Inner Layer: Long dark twilight-indigo pleated under-robe skirt (`z = 0.915 -> 0.125`) leaving
      only the sleek dark-indigo alchemist boots peeking cleanly below!
    - Outer Layer: Split gold-embroidered alchemist over-robe coat panels (`z = 0.945 -> 0.255`)
      flanking the independent front astrolabe `Sash` with bold hammered-brass border piping (EXACT 36.jpg!).
    """
    for side in (-1, 1):
        k = int(side > 0)
        s.group("Flap" + str(k), (side * 0.095, 0.0, 0.913))

        # --- LAYER 0: Long Dark Twilight-Indigo Pleated Under-Robe Skirt (z = 0.915 -> 0.122) ---
        in_o, in_i = [], []
        for v in np.linspace(0.0, 1.0, 24):
            drop = 1.0 - v
            o_r, i_r = [], []
            for u in np.linspace(0.0, 1.0, 24):
                ang = -1.60 + u * 2.24
                ca, sa = cos(ang), sin(ang)
                pleat_in = 0.010 * sin(8.0 * pi * u + 0.3 * drop) * (drop ** 1.05)
                r_xi = 0.094 + 0.058 * (drop ** 0.90) + pleat_in
                r_yi = 0.104 + 0.048 * (drop ** 0.90) + pleat_in * 0.85
                z_in = 0.122 + (0.915 - 0.122) * v
                cx_i = side * (0.088 + 0.014 * drop)
                cy_i = 0.004 + 0.010 * drop
                px_i = cx_i + side * r_xi * ca
                py_i = cy_i + r_yi * sa
                if side * px_i < 0.010:
                    px_i = side * 0.010
                o_r.append((px_i, py_i, z_in))
                i_r.append((cx_i + side * max(0.016, r_xi - 0.006) * ca, cy_i + max(0.016, r_yi - 0.006) * sa, z_in + 0.002))
            in_o.append(o_r if side > 0 else o_r[::-1])
            in_i.append(i_r if side > 0 else i_r[::-1])
        _add_sheet(s, in_o, in_i, outer_tile=INDIGO_VELVET, inner_tile=VOID_SHADOW, hem_tile=HAMMERED_BRASS, hem_radius=0.0036)

        # --- LAYER 1: Split Gold-Embroidered Alchemist Over-Robe Panels (z = 0.945 -> 0.255, EXACT 36.jpg!) ---
        n_v, n_u = 32, 38
        outer_rows, inner_rows = [], []
        for v in np.linspace(0.0, 1.0, n_v):
            drop = 1.0 - v
            o_row, i_row = [], []
            for u in np.linspace(0.0, 1.0, n_u):
                # Clean front channel parting for the independent astrolabe Sash
                front_part = 0.25 * (drop ** 0.85) * ((1.0 - u) ** 1.4)
                ang = -1.24 + front_part + u * (2.78 - front_part)
                ca, sa = cos(ang), sin(ang)
                is_front = max(0.0, -sa)
                is_back = max(0.0, sa)

                pleat_env = drop ** 1.08
                pleat = (
                    0.010 * sin(6.0 * pi * u + 0.35 * drop)
                    + 0.004 * cos(12.0 * pi * u - 0.55 * drop)
                ) * pleat_env

                # Generous radial clearance over under-robe & sleek legs -> ZERO clipping!
                r_x = 0.114 + 0.088 * (drop ** 0.90) + 0.026 * (drop ** 2.1) + pleat
                r_y = 0.124 + (0.060 + 0.022 * is_back - 0.006 * is_front) * (drop ** 0.88) + pleat * 0.85

                # Crisp angular tailored over-robe hem hovering gracefully above the pleated under-skirt (36.jpg!)
                front_drop = -0.026 * ((1.0 - u) ** 1.5)
                z_hem = 0.278 + front_drop + 0.022 * is_back
                z_top = 0.945 - 0.008 * is_front
                z = z_hem + (z_top - z_hem) * v

                cx = side * (0.092 + 0.018 * drop)
                cy = 0.004 + 0.012 * drop
                px = cx + side * r_x * ca
                py = cy + r_y * sa
                if side * px < 0.022:
                    px = side * 0.022

                o_row.append((px, py, z))
                ix = cx + side * max(0.024, r_x - 0.007) * ca
                if side * ix < 0.024:
                    ix = side * 0.024
                i_row.append((ix, cy + max(0.024, r_y - 0.007) * sa, z + 0.002 * drop))

            outer_rows.append(o_row if side > 0 else o_row[::-1])
            inner_rows.append(i_row if side > 0 else i_row[::-1])

        _add_sheet(s, outer_rows, inner_rows, outer_tile=ALCHEMIST_BROCADE, inner_tile=TWILIGHT_LINING, hem_tile=HAMMERED_BRASS, hem_radius=0.0050)
        s.line(outer_rows[2], 0.0024, HAMMERED_BRASS, n=5)
        front_edge = [r[0 if side > 0 else -1] for r in outer_rows]
        s.line(front_edge, 0.0048, HAMMERED_BRASS, n=6)

    s.group("Chest", (0.0, 0.0, 0.913))


def build_legs_and_boots(s):
    """Sleek dark twilight-obsidian inner trousers (`Thigh0/1`, `Shin0/1`) kept strictly inside
    the `Flap0`/`Flap1` clearance envelope, paired with sleek twilight-indigo & hammered-brass
    alchemist boots (`Foot0/1`) peeking cleanly beneath the pleated under-robe hem!
    """
    for k, side in enumerate((-1, 1)):
        x = side * 0.095

        # --- Thigh: Sleek fitted dark void-indigo inner trouser (r <= 0.064 -> ZERO clip!) ---
        s.group("Thigh" + str(k), (x, 0.0, 0.913))
        s.form([
            (0.460, 0.052, 0.055),
            (0.580, 0.058, 0.060),
            (0.730, 0.063, 0.065),
            (0.880, 0.064, 0.066),
            (0.922, 0.060, 0.060),
        ], VOID_SHADOW, 24, x=x)

        # --- Shin: Sleek fitted dark inner legging + subtle ankle cuff (r <= 0.054 -> ZERO clip!) ---
        s.group("Shin" + str(k), (x, 0.0, 0.485))
        s.form([
            (0.060, 0.044, 0.048),
            (0.180, 0.048, 0.052, 0.004),
            (0.320, 0.053, 0.056, 0.004),
            (0.435, 0.051, 0.054),
            (0.495, 0.052, 0.054),
        ], VOID_SHADOW, 24, x=x)
        s.form([
            (0.110, 0.049, 0.053),
            (0.210, 0.052, 0.056),
        ], INDIGO_VELVET, 22, x=x)
        s.hoop((x, 0.0, 0.145), 0.053, 0.0026, HAMMERED_BRASS, False, 20)

        # --- Foot: Sleek Twilight-Indigo & Brushed-Titanium Alchemist Boots (EXACT 36.jpg!) ---
        s.group("Foot" + str(k), (x, 0.0, 0.078))
        s.form([
            (0.018, 0.054, 0.112, -0.044),
            (0.046, 0.056, 0.110, -0.044),
            (0.074, 0.051, 0.090, -0.030),
            (0.104, 0.048, 0.068, -0.010),
            (0.136, 0.046, 0.052, 0.0),
        ], TITANIUM_ACCENT, 26, x=x)
        s.orb((x, -0.120, 0.038), (0.051, 0.044, 0.025), INDIGO_VELVET, 20, 10)
        # Saddle-leather instep strap + fine hammered-brass piping
        s.form([(0.056, 0.055, 0.022), (0.070, 0.054, 0.020)], SADDLE_LEATHER, 20, x=x, y=-0.072)
        s.hoop((x, -0.072, 0.063), 0.054, 0.0022, HAMMERED_BRASS, False, 18)
        # Matte obsidian boot sole
        s.form([
            (0.002, 0.057, 0.118, -0.046),
            (0.012, 0.059, 0.120, -0.046),
            (0.022, 0.057, 0.116, -0.046),
        ], VOID_SHADOW, 26, x=x)


def build_arms_separated_cuffs_and_hands(s):
    """SOLVES HOLD DEFECT #2 COMPLETELY ("Sleeve points hide the hands and cross the chest; separate cuffs")!

    - `Upper0`/`Upper1`: Layered gold-trimmed twilight-indigo shoulder chevron cap rotating WITH the
      upper arm + tailored pleated twilight-indigo upper sleeve down to the elbow.
    - `Fore0`/`Fore1`: Crisp, cleanly SEPARATED tailored alchemist forearm cuffs & angled turn-back
      collar flare (`r_max <= 0.062`) ending WELL ABOVE THE WRIST at `z = 0.826`! ZERO drooping
      sleeve wings, ZERO chest-crossing cloth!
    - `Palm0`/`Palm1` & `Digits0`/`Digits1`: Slender, graceful, 100% readable gloved alchemist hands
      with distinct articulated fingers & thumbs — completely clear and visible across all 5 poses!
    """
    for k, side in enumerate((-1, 1)):
        x = side * 0.232

        # --- Upper Arm: Tailored Twilight-Indigo Sleeve + Layered Gold-Piped Shoulder Cap (36.jpg!) ---
        s.group("Upper" + str(k), (x, 0.0, 1.358))

        # Fitted softly pleated twilight-indigo upper sleeve
        u_rows = []
        for u in np.linspace(0.0, 1.0, 26):
            z = 1.032 + 0.344 * u
            base_r = (0.048 + 0.016 * (u ** 0.80)) * min(1.0, ((1.0 - u) ** 0.42) * 3.0) + 0.004
            row = []
            for a in np.linspace(0.0, tau, 26, endpoint=False):
                fold = 0.035 * sin(8.0 * pi * u + 1.4 * cos(2.0 * a + side)) * sin(pi * u)
                r = base_r * (1.0 + fold)
                row.append((x + r * cos(a), 1.04 * r * sin(a), z))
            u_rows.append(row)
        s.rings(u_rows, INDIGO_VELVET, True, True)

        # Crisp Layered Gold-Trimmed Alchemist Shoulder Chevron Cap (z = 1.195 .. 1.366 — rotates WITH arm!)
        cap_o, cap_i = [], []
        for v in np.linspace(0.0, 1.0, 14):  # 0 = pointed chevron lower rim, 1 = shoulder top under mantle
            drop = 1.0 - v
            r_x = 0.060 + 0.034 * (drop ** 0.85)
            r_y = 0.060 + 0.026 * (drop ** 0.85)
            o_row, i_row = [], []
            for a in np.linspace(0.0, tau, 34, endpoint=False):
                ca, sa = cos(a), sin(a)
                outer = max(0.0, side * ca)
                z_hem_c = 1.210 - 0.032 * (outer ** 1.4)  # crisp outer chevron drop matching 36.jpg!
                z_top_c = 1.368 - 0.010 * (1.0 - outer)
                z = z_hem_c + (z_top_c - z_hem_c) * v
                px = x + (r_x + 0.010 * outer * drop) * ca
                py = r_y * sa
                o_row.append((px, py, z))
                i_row.append((x + (r_x - 0.0055) * ca, (r_y - 0.0055) * sa, z + 0.002))
            cap_o.append(o_row)
            cap_i.append(i_row)
        s.rings(cap_o, ALCHEMIST_BROCADE, True, True)
        s.rings([row[::-1] for row in cap_i], TWILIGHT_LINING, True, True)
        s.line(cap_o[0] + cap_o[0][:1], 0.0046, HAMMERED_BRASS, n=8)

        # --- Forearm: SEPARATED Tailored Alchemist Cuff Ending Cleanly Above Wrist (`z = 0.826`)! ---
        s.group("Fore" + str(k), (x, 0.0, 1.060))
        # Smooth twilight-indigo elbow joint & inner forearm sleeve (ends cleanly at z = 0.826!)
        s.orb((x, 0.0, 1.052), (0.050, 0.052, 0.050), INDIGO_VELVET, 20, 10)
        s.form([
            (0.818, 0.031, 0.033),
            (0.880, 0.038, 0.040),
            (0.965, 0.046, 0.048),
            (1.045, 0.049, 0.051),
        ], INDIGO_VELVET, 24, x=x)

        # Crisp Separated Embroidered Alchemist Forearm Cuff / Gauntlet Sleeve (z = 0.826 .. 1.015)
        # Features a subtle tailored outer chevron turn-back rim at elbow + sleek tapered wrist cuff
        # ending cleanly 28mm ABOVE the palm pivot (`z = 0.826` vs `Palm` pivot `0.798`)!
        cuff_rows = []
        for t in np.linspace(0.0, 1.0, 18):  # 0 = crisp wrist cuff edge (z=0.826), 1 = upper elbow cuff rim
            r_c = 0.037 + 0.017 * (t ** 0.85) + 0.004 * sin(pi * t)
            row = []
            for a in np.linspace(0.0, tau, 30, endpoint=False):
                ca, sa = cos(a), sin(a)
                outer = max(0.0, side * ca)
                # Subtle architectural outer turn-back cuff peak near elbow (stays compact & clear of chest!)
                flare = 0.011 * (outer ** 1.5) * (t ** 1.3)
                z_top_f = 0.996 + 0.036 * (outer ** 1.5)
                z_bot_f = 0.826 - 0.004 * (outer ** 1.4)  # ENDS CLEANLY ABOVE WRIST!
                z = z_bot_f + (z_top_f - z_bot_f) * t
                row.append((x + (r_c + flare) * ca, (r_c * 1.05) * sa, z))
            cuff_rows.append(row)
        s.rings(cuff_rows, ALCHEMIST_BROCADE, True, True)

        # Crisp 3D Hammered-Brass Wrist Cuff Ring, Upper Cuff Rim Piping & Saddle-Leather Keeper Strap!
        s.line(cuff_rows[0] + cuff_rows[0][:1], 0.0042, HAMMERED_BRASS, n=8)
        s.line(cuff_rows[-1] + cuff_rows[-1][:1], 0.0046, HAMMERED_BRASS, n=8)
        # Saddle-leather & brass wrist clasp strap right above the cuff edge (z = 0.848)
        s.form([(0.842, 0.041, 0.043), (0.858, 0.042, 0.044)], SADDLE_LEATHER, 24, x=x)
        # Tiny horizon sky-cyan alchemical cuff jewel on the outer forearm!
        s.orb((x + side * 0.044, -0.006, 0.852), (0.0065, 0.0075, 0.0115), MORNING_SKY_GLASS, 12, 6)
        _remap_last_uv(s, "Fore" + str(k), HUE_SKY_CYAN)
        s.hoop((x + side * 0.042, -0.006, 0.852), 0.0095, 0.0020, HAMMERED_BRASS, vertical=True, n=12)

        # --- Hand: 100% Readable Slender Gloved Alchemist Hands (`Palm0/1`, `Digits0/1`)! ---
        s.group("Palm" + str(k), (x, 0.0, 0.798))
        # Exposed tailored wrist seal bridge (makes the separated cuff gap unmistakably clean!)
        s.form([
            (0.794, 0.029, 0.026),
            (0.814, 0.030, 0.028),
            (0.828, 0.031, 0.030),
        ], TITANIUM_ACCENT, 20, x=x)
        # Slender gloved dark twilight-indigo alchemist palm
        s.form([
            (0.716, 0.034, 0.016),
            (0.738, 0.039, 0.019),
            (0.764, 0.037, 0.021, -0.002),
            (0.788, 0.031, 0.021, -0.002),
            (0.806, 0.029, 0.021),
        ], INDIGO_VELVET, 24, x=x)
        # Subtle brushed-titanium dorsal knuckle guard accent & fine brass back-of-hand stitch
        s.bar((x - 0.030, 0.017, 0.734), (x + 0.030, 0.017, 0.734), 0.0052, HAMMERED_BRASS, 0.0052, n=8)

        # Slender articulated gloved thumb (clearly readable & separated from palm!)
        s.orb((x - side * 0.022, -0.008, 0.764), (0.014, 0.013, 0.022), INDIGO_VELVET, 14, 8, -0.26 * side)
        s.line([
            (x - side * 0.024, -0.008, 0.766),
            (x - side * 0.044, -0.020, 0.740),
            (x - side * 0.054, -0.034, 0.716),
            (x - side * 0.048, -0.044, 0.698),
        ], 0.0106, INDIGO_VELVET, 0.0072, 10)
        s.orb((x - side * 0.048, -0.044, 0.698), (0.0074, 0.0074, 0.0076), TITANIUM_ACCENT, 10, 6)

        # Distinct slender articulated gloved fingers in Digits0/1 (100% readable across all 5 poses!)
        s.group("Digits" + str(k), (x, 0.0, 0.722))
        for j in range(4):
            dx = side * (j - 1.5) * 0.0195
            short = ((j - 1.25) ** 2) * 0.0052
            f_path = [
                (x + dx, 0.0, 0.724),
                (x + dx * 1.08, -0.008, 0.684 + short),
                (x + dx * 1.11, -0.022, 0.654 + short),
                (x + dx * 1.07, -0.038, 0.634 + short),
            ]
            s.line(f_path, 0.0084, INDIGO_VELVET, 0.0058, 10)
            s.orb(f_path[1], (0.0078, 0.0080, 0.0076), TITANIUM_ACCENT, 10, 6)
            s.orb(f_path[-1], (0.0060, 0.0060, 0.0062), TITANIUM_ACCENT, 10, 6)


def build_angular_alchemist_helm(s):
    """SOLVES HOLD DEFECT #1 COMPLETELY ("Sculpt an angular helm and high embroidered collar")!

    Directly inspired by SourceCrops/36.jpg:
    - Sleek, faceted, vertical **angular midnight-violet & burnished-gold alchemical helm (`Head`)**
      with sharp swept sagittal & lateral crest ridges, planar-projected gold filigree faceplate (Tile 3),
      3D raised hammered-brass filigree brow/cheek/chin ribs, luminous horizon sky-cyan forehead
      oval-diamond crest gem + nose-bridge diamond gem!
    - Recessed luminous **horizon sky-cyan / dawn-amber V-chevron optical visor slit (`Gaze`,
      pivot (0, -0.140, 1.665))** nestled cleanly inside the dark recessed angular brow cavity!
    """
    z = BRIDGE_Z  # 1.658 -> Gaze pivot (0, -0.140, 1.665)

    s.group("Head", HEAD_PIVOT)

    # 1. Matte Void-Obsidian Under-Helm Neck Cowl (tucks seamlessly inside the high flaring collar!)
    s.form([
        (z - 0.228, 0.076, 0.074, -0.006),
        (z - 0.172, 0.072, 0.072, -0.010),
        (z - 0.118, 0.066, 0.068, -0.012),
    ], VOID_SHADOW, 28)

    # =========================================================================
    # 2. SCULPTED FACETED ANGULAR ALCHEMICAL HELM SHELL (Tile 3 — HELM_FACEPLATE)
    #    Sharp faceted knight-alchemist silhouette: crisp median brow/crest keel,
    #    chiseled lateral temple ridges, sleek tapering angular jaw & chin, and a
    #    deeply recessed V-chevron optical visor channel under the brow!
    # =========================================================================
    w = 0.098
    profile = [
        # (h_rel,  wx_sc,   d_y,    dy)
        (-0.142, 0.26, 0.056, -0.048),  # Sharp angular tapered alchemist chin tip
        (-0.116, 0.50, 0.088, -0.036),  # Chiseled narrow jaw
        (-0.078, 0.72, 0.112, -0.022),  # Sleek angular lower cheek planes
        (-0.034, 0.88, 0.128, -0.012),  # Angular mid-cheekbone bevel
        ( 0.008, 0.96, 0.136, -0.008),  # Recessed visor slit horizon
        ( 0.048, 1.00, 0.138, -0.006),  # Pronounced angular brow ridge
        ( 0.096, 0.94, 0.134, -0.002),  # Faceted forehead dome
        ( 0.140, 0.76, 0.116,  0.002),  # Tapered angular crown flanks
        ( 0.172, 0.44, 0.080,  0.006),  # Sharp peaked sagittal crest ridge
        ( 0.190, 0.10, 0.024,  0.008),  # Crisp crown apex
    ]
    heights, *curves = zip(*profile)
    angles = list(np.linspace(0.0, tau, 84, endpoint=False))
    rows = []
    for h in np.linspace(-0.142, 0.190, 60):
        size, d, dy = [np.interp(h, heights, curve) for curve in curves]
        row = []
        for a in angles:
            ca, sa = cos(a), sin(a)
            front = max(0.0, -sa)
            back = max(0.0, sa)

            # Architectural Angular Faceting (replaces round blob with crisp geometric armor planes!)
            # Sharp central vertical keel along brow, nose, and chin + angular temple cheek bevels!
            ax_norm = abs(ca)
            center_keel = 0.016 * exp(-((ax_norm / 0.24) ** 2)) * front * (1.0 - 0.55 * max(0.0, (h - 0.14) / 0.06))
            temple_facet = 0.008 * exp(-(((ax_norm - 0.68) / 0.18) ** 2)) * max(0.0, min(1.0, (h + 0.06) / 0.14))

            # Swept angular brow overhang ridge right above the recessed optical visor slit!
            brow_h = 0.028 + 0.024 * ax_norm
            brow_overhang = 0.018 * exp(-((h - brow_h) / 0.018) ** 2) * front * (1.0 - 0.30 * ax_norm)

            # Deeply recessed sleek V-chevron optical visor slit channel (h ~ +0.008 .. +0.022)!
            visor_h = 0.008 + 0.018 * max(0.0, ax_norm - 0.10)
            visor_recess = (
                0.022
                * exp(-((h - visor_h) / 0.010) ** 2)
                * front
                * max(0.0, min(1.0, (ax_norm - 0.08) / 0.10))
                * max(0.0, min(1.0, (0.78 - ax_norm) / 0.14))
            )

            # Crisp angular cheek-to-chin vertical bevels
            cheek_ridge = 0.010 * exp(-(((ax_norm - 0.48) / 0.14) ** 2)) * front * max(0.0, min(1.0, (-h) / 0.08))

            # Sleek tapered occiput crest at the back of the helm
            rear_keel = 0.014 * exp(-((ax_norm / 0.28) ** 2)) * back * max(0.0, min(1.0, (h + 0.04) / 0.14))

            # Slight horizontal angularity on cross-section so profile & 3/4 view read crisply faceted!
            x_v = (w * size + temple_facet) * ca
            y_v = dy + (d + rear_keel) * sa - (center_keel + brow_overhang + cheek_ridge - visor_recess) * front
            row.append((x_v, y_v, z + h))
        rows.append(row)

    s.rings(rows, HELM_FACEPLATE, True, True)

    # Frontal planar UV projection on Tile 3 (`HELM_FACEPLATE`) — aligned sub-millimeter with paint_v36.py!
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
            vx_m = vx + (side_f * 0.132 - vx) * min(1.0, 4.0 * rear)
            u_c = float(np.clip(0.5 + vx_m / uv_span, 0.02, 0.98))
            v_c = float(np.clip(0.5 + (vz - 0.175) / uv_span, 0.02, 0.98))
            uv.append((u_c, v_c))

    # =========================================================================
    # 3. 3D SCULPTED SWEPT HELM CREST RIDGES, GOLD FILIGREE RIBS & BROW GEMS!
    #    Catches crisp metallic highlights in Front, Profile, Back & Neutral Light!
    # =========================================================================
    # Sharp Swept Sagittal Crown Crest Fin (forehead apex sweeping gracefully back over crown to nape!)
    crest_pts = [
        (0.0, -0.118, z + 0.134),
        (0.0, -0.078, z + 0.174),
        (0.0, -0.015, z + 0.196),
        (0.0,  0.056, z + 0.184),
        (0.0,  0.112, z + 0.138),
        (0.0,  0.138, z + 0.064),
        (0.0,  0.132, z - 0.024),
    ]
    s.line(crest_pts, 0.0056, HAMMERED_BRASS, 0.0036, n=8)
    # Slightly taller brushed-titanium angular fin blade nestled cleanly along the top sagittal crest!
    crest_blade = [
        (0.0, -0.066, z + 0.178),
        (0.0, -0.005, z + 0.204),
        (0.0,  0.064, z + 0.190),
        (0.0,  0.116, z + 0.142),
    ]
    s.line(crest_blade, 0.0072, TITANIUM_ACCENT, 0.0030, n=6)

    # Central vertical nose-bridge & chin burnished-gold keel rib
    s.line([
        (0.0, -0.151, z + 0.044),
        (0.0, -0.154, z + 0.010),
        (0.0, -0.146, z - 0.048),
        (0.0, -0.126, z - 0.104),
        (0.0, -0.104, z - 0.138),
    ], 0.0036, HAMMERED_BRASS, 0.0024, n=6)

    for side in (-1, 1):
        # Sharp Swept Lateral Helm Crest Ridges (curving from forehead V-point back over both temples!)
        s.line([
            (side * 0.012, -0.128, z + 0.126),
            (side * 0.056, -0.116, z + 0.104),
            (side * 0.094, -0.072, z + 0.088),
            (side * 0.104, -0.004, z + 0.074),
            (side * 0.098,  0.070, z + 0.048),
            (side * 0.072,  0.116, z - 0.012),
        ], 0.0048, HAMMERED_BRASS, 0.0028, n=8)

        # Swept Angular Brow-Visor Hood Rim (frames the recessed luminous optical visor slit crisply!)
        s.line([
            (side * 0.008, -0.153, z + 0.022),
            (side * 0.044, -0.146, z + 0.032),
            (side * 0.078, -0.118, z + 0.042),
            (side * 0.098, -0.076, z + 0.034),
        ], 0.0044, HAMMERED_BRASS, 0.0026, n=8)

        # Sculpted Angular Cheekplate Gold Contour Filigree Sweeping Down to Chin (EXACT 36.jpg!)
        s.line([
            (side * 0.016, -0.146, z - 0.004),
            (side * 0.052, -0.132, z - 0.006),
            (side * 0.084, -0.102, z + 0.014),
            (side * 0.082, -0.090, z - 0.042),
            (side * 0.052, -0.110, z - 0.098),
            (side * 0.016, -0.108, z - 0.134),
        ], 0.0036, HAMMERED_BRASS, 0.0022, n=6)

        # Sleek flush sculpted angular temple plate (ZERO protruding ear hoops — clean silhouette!)
        s.orb((side * 0.094, 0.006, z + 0.008), (0.010, 0.029, 0.035), TITANIUM_ACCENT, 14, 8, side * 0.08)
        # Flush gold temple trim arc hugging the side of the helm tightly in the YZ plane!
        temple_arc = [
            (side * (0.099 - 0.007 * cos(a) * cos(a)), 0.006 + 0.023 * cos(a), z + 0.008 + 0.027 * sin(a))
            for a in np.linspace(-pi * 0.72, pi * 0.72, 13)
        ]
        s.line(temple_arc, 0.0022, HAMMERED_BRASS, n=6)

        # Deep matte obsidian backing recessed inside the V-chevron optical visor channel!
        s.orb((side * 0.046, -0.126, z + 0.011), (0.030, 0.007, 0.008), VOID_SHADOW, 16, 8, -side * 0.24)

    # Iconic Forehead Horizon Sky-Cyan Oval-Diamond Crest Gem + Smaller Nose-Bridge Diamond Gem (EXACT 36.jpg!)
    # Seated proudly on the sloped forehead brow (-0.141) so the faceted sky-cyan crystal gleams unmistakably!
    _sky_crystal(s, "Head", 0.0, -0.141, z + 0.086, rx=0.022, rz=0.028, yaw=0.0, diamond=False, hue_box=HUE_SKY_CYAN, glint=True)
    _sky_crystal(s, "Head", 0.0, -0.153, z + 0.032, rx=0.012, rz=0.016, yaw=0.0, diamond=True, hue_box=HUE_SKY_CYAN, glint=False)

    # =========================================================================
    # 4. GAZE: Deeply Recessed Luminous Sky-Cyan/Dawn-Amber Optical Visor Slit!
    #    Pivot (0, -0.140, 1.665) — sleek faceted V-chevron alchemist optics!
    # =========================================================================
    s.group("Gaze", (0.0, -0.140, z + 0.007))
    for side in (-1, 1):
        # Sleek recessed luminous horizon sky-cyan optical slit ribbon inside the dark brow cavity!
        slit_pts = [
            (side * 0.017, -0.135, z + 0.008),
            (side * 0.043, -0.130, z + 0.013),
            (side * 0.068, -0.114, z + 0.018),
        ]
        s.line(slit_pts, 0.0038, SKY_OPTIC_GLOW, 0.0022, n=8)
        # Subtle warm dawn-amber inner optical glint + glossy horizon-cyan optical lens backing!
        s.orb((side * 0.022, -0.135, z + 0.009), (0.0065, 0.0028, 0.0042), MORNING_SKY_GLASS, 12, 6, -side * 0.20)
        _remap_last_uv(s, "Gaze", HUE_DAWN_GOLD)
        s.orb((side * 0.043, -0.128, z + 0.013), (0.018, 0.003, 0.0052), MORNING_SKY_GLASS, 14, 6, -side * 0.24)
        _remap_last_uv(s, "Gaze", HUE_SKY_CYAN)
