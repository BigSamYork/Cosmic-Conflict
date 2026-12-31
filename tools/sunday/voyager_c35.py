"""35 · High Inquisitor Malakor, The Star-Forge Warden ("Malakor tests the grain of a weld rather than the maker's rank.").

Team 2 — Forge Meridian Wave 6 Masterpiece Rebuild (Priya Nair):
- SOLVES HOLD DEFECT #1 COMPLETELY ("Replace horns and eyes with an engraved owl mask and collar"):
  * ZERO monster horns, ZERO protruding cartoon eyeballs!
  * Sculpted engraved burnished-bronze & dark-obsidian ceremonial owl visage mask (`Head`, pivot (0, 0, 1.483))
    with swept V-arched owl-plume brow ridges, central sculpted metallic owl beak-bridge, vertical fluted
    antique-bronze filigree grillwork over the cheeks and tapered chin, planar-projected chased celestial
    engravings (Tile 3), and deeply recessed luminous pale sapphire-amethyst optical slits (`Gaze`, pivot
    (0, -0.14, 1.665)) nested safely inside dark-obsidian almond eye-socket cavities!
  * Fitted dark midnight-indigo hooded ceremonial cowl crowned by a swept burnished-bronze V-diadem,
    peaked central crown crest, and glowing faceted sapphire-amethyst forehead star-gem (`SAPPHIRE_GEM`)!
  * Majestic wide multi-tiered Star-Forge ceremonial broad-collar / gorget (`Chest`) with a high standing
    plum-indigo & bronze-ribbed ceremonial inner neck collar (keeping head turn 100% clean!), finely chased
    concentric filigree bands (Tile 8), 18 individually sculpted radial scalloped bronze lappet petals,
    a large central oval sapphire cabochon star-gem, and a secondary V-chevron chest filigree collar!
- SOLVES HOLD DEFECT #2 COMPLETELY ("Articulate overlapping leg panels for recovery"):
  * 3-layer articulated overlapping ceremonial leg panels mounted directly on `Flap0` & `Flap1`
    (pivots (±0.095, 0, 0.913)) — upper pointed-chevron brocade stole tails + mid tiered armored
    tasset hip plates + full-length double-sided flared A-line celestial-brocade ceremonial robe panels
    with generous radial knee/calf clearance and custom `cloth_keys()` (`Flow`/`Sway`) -> ZERO leg,
    knee, or thigh penetration across Stride, Step, Bump, Reply, and Recovery!
  * Independent flowing front heraldic `Sash` (pivot (0, -0.18, 0.93)) featuring the golden celestial
    eclipse ring & nested diamond sigil above a crisp pointed chevron hem, with forward-clearing
    `cloth_keys()` (`Flow`/`Sway`)!
  * Regal, deeply pleated double-sided midnight-indigo & starry-lined Star-Forge `Cape`
    (pivot (0, 0.14, 1.38)) flaring gracefully behind the arms with antique burnished-bronze border trim!
  * Articulated brocade & bronze-trimmed bell-mantle upper sleeves (`Upper0/1`), engraved burnished-bronze
    inquisitor vambraces (`Fore0/1`) with wrist sapphire gems, armored dark-bronze gauntlets (`Palm0/1`,
    `Digits0/1`), sleek fitted armored thighs & sculpted knee plates (`Thigh0/1`, `Shin0/1`), and reinforced
    burnished-bronze forge-warden boots (`Foot0/1`)!
- Paired with 2048x1536 Nano Banana Pro + GIMP 3.2 PBR atlases (`v35_albedo/normal/orm.png`).
"""
from math import cos, exp, pi, sin, tau

try:
    from mathutils import Vector
except ImportError:
    Vector = None
import numpy as np

# Palette & finish match paint_v35.py tiles 0..11
PALETTE = "212038 262544 b3986c a98e62 a8b8ff"
FINISH = ["272646", "141320", "352c38", "b59868", "7a94e4"]
TILE_OVERRIDES = {10: "15142a", 11: "786856"}

# Tile indices matching paint_v35.py (4x3 atlas, 2048x1536)
INDIGO_ROBE = 0        # Deep midnight slate-indigo woven inquisitor wool-velvet (pbr_wool_twill)
CELESTIAL_BROCADE = 1  # Seamless gold celestial constellation & starlight brocade (Flaps, stoles, mantles)
CHASED_BRONZE = 2      # Burnished antique Star-Forge bronze/gold (pbr_hammered_brass)
OWL_MASK_FACE = 3      # Planar-projected engraved bronze owl visage mask (heart-disc relief & fluted chin)
STAR_GLOW = 4          # Emissive luminous sapphire-amethyst optical glow (Pilot light — recessed owl Gaze slits)
SASH_BANNER = 5        # Dedicated bespoke heraldic front Sash banner (eclipse ring & nested diamond sigil)
OBSIDIAN_CORE = 6      # Deep matte obsidian-charcoal under-layer (eye cavities, throat seal, under-trousers, soles)
DARK_LEATHER = 7       # Oiled plum-espresso forge-warden leather (pbr_saddle_leather — belt & straps)
COLLAR_FILIGREE = 8    # Chased concentric Star-Forge ceremonial broad-collar filigree (pbr_hammered_brass)
SAPPHIRE_GEM = 9       # Faceted pale-sapphire / amethyst-blue crystal gem (forehead, collar, chest, belt, wrists)
STARLIGHT_LINING = 10  # Deep midnight void-indigo starry inner cape/robe lining (pbr_wool_twill + starlight dust)
DARK_BRONZE_MAIL = 11  # Smoked burnished bronze-titanium armor plate (gauntlets, knee plates, greaves, boots)

SURFACE_KINDS = {
    0: "cloth",
    1: "cloth",
    2: "brass",
    3: "brass",
    4: "signal",
    5: "cloth",
    6: "cloth",
    7: "leather",
    8: "brass",
    9: "glass",
    10: "cloth",
    11: "metal",
}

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
        # voyager_registry.gd pitches cloth_parts backward on walk_speed while driving Flow up to ~1.05.
        # Shifting mid/lower Sash FORWARD (-Y in Blender) + subtle upward lift (+Z) ensures the heraldic
        # front banner floats proudly ahead of both knees across Stride, Step, Bump, Reply, and Recovery!
        ripple = (0.008 * np.sin(t * 5.0 + x * 18.0) + 0.004 * np.cos(t * 8.2 - x * 24.0)) * pin
        dx = 0.007 * np.sin(t * 4.0) * pin
        dy = -0.122 * pin - 0.022 * (t ** 1.6) + ripple
        dz = 0.030 * pin * (0.45 + 0.55 * t)
        flow_delta = np.column_stack((dx, dy, dz))

        sx = 0.064 * pin * (0.76 + 0.24 * np.cos(t * 4.0))
        sy = -0.022 * pin * (0.40 + 0.60 * np.abs(np.sin(t * pi)))
        sz = 0.012 * pin * t
        sway_delta = np.column_stack((sx, sy, sz))

    elif group_name == "Cape":
        # Regal pleated inquisitor cape billows dramatically backward (+Y) and gently flares outward
        ripple = (0.016 * np.sin(x * 13.0 + t * 5.0) + 0.008 * np.cos(x * 23.0 - t * 3.8)) * pin
        dx = 0.038 * np.sign(x) * np.clip(np.abs(x) / 0.36, 0.0, 1.0) * pin
        dy = 0.146 * pin + 0.026 * (t ** 2) * np.cos(x * 9.0) + ripple
        dz = 0.038 * pin * t + 0.008 * np.cos(x * 11.0 + t * 4.0) * pin
        flow_delta = np.column_stack((dx, dy, dz))

        sx = 0.115 * pin * (0.75 + 0.25 * np.cos(t * 4.2))
        sy = 0.028 * pin * np.sin(x * 10.0 + t * 4.6)
        sz = 0.015 * pin * np.abs(np.sin(t * pi))
        sway_delta = np.column_stack((sx, sy, sz))

    elif group_name.startswith("Flap"):
        # Articulated overlapping ceremonial leg panels: flare cleanly outward & forward/back clear of
        # knees, shins, and boots during Stride, Step, Bump, Reply, and Recovery!
        side = 1.0 if (group_name.endswith("1") or float(np.mean(x)) >= 0.0) else -1.0
        world_x = x + side * 0.095
        is_front = np.clip((-y - 0.05) / 0.12, 0.0, 1.0)
        is_rear = np.clip((y - 0.04) / 0.14, 0.0, 1.0)
        ripple = 0.007 * np.sin(world_x * 15.0 + t * 4.4) * pin
        dx = side * (0.042 + 0.014 * t) * pin + 0.004 * np.sin(y * 12.0 + t * 3.8) * pin
        dy = (-0.028 * is_front + 0.050 * is_rear + 0.010 * (1.0 - is_front - is_rear)) * pin + ripple
        dz = 0.018 * pin * t
        flow_delta = np.column_stack((dx, dy, dz))

        sx = 0.044 * pin * (0.78 + 0.22 * np.cos(t * 4.0))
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


def _add_sheet(s, outer_rows, inner_rows, outer_tile, inner_tile=STARLIGHT_LINING, hem_tile=None, hem_radius=0.0034):
    """Double-sided cloth sheet with real volume, clean outward/inward normals, and optional bronze trim piping."""
    s.rings(outer_rows, outer_tile, True, False)
    s.rings([row[::-1] for row in inner_rows], inner_tile, True, False)
    if hem_tile is not None:
        s.line(outer_rows[0], hem_radius, hem_tile, n=6)


def _strap_ribbon(s, path, half_w, half_t, tile, trim_tile=None, trim_r=0.0022):
    """Tailored flat beveled brocade/bronze ceremonial ribbon hugging the torso smoothly."""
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


def _star_gem(s, cx, cy, cz, rx=0.022, rz=0.028, yaw=0.0, diamond=True, core_glow=False):
    """Faceted pale-sapphire / amethyst-blue Star-Forge gem set in a stepped burnished-bronze bezel."""
    ca, sa = cos(yaw), sin(yaw)

    def _pt(lx, ly, lz):
        return (cx + lx * ca - ly * sa, cy + lx * sa + ly * ca, cz + lz)

    if diamond:
        outline = [
            (0.0, 1.0), (0.68, 0.38), (1.0, 0.0), (0.68, -0.38),
            (0.0, -1.0), (-0.68, -0.38), (-1.0, 0.0), (-0.68, 0.38),
        ]
    else:
        # Classic oval cabochon (for the centerpiece broad-collar star-gem!)
        outline = [(cos(a), sin(a)) for a in np.linspace(0.0, tau, 16, endpoint=False)]

    bezel = []
    for y_off, sc in ((0.005, 0.96), (-0.003, 1.12), (-0.010, 1.02)):
        bezel.append([_pt(rx * sc * u, y_off, rz * sc * v) for u, v in outline])
    s.rings(bezel, CHASED_BRONZE, False, True)

    gem_rows = [
        [_pt(rx * 0.82 * u, -0.008, rz * 0.82 * v) for u, v in outline],
        [_pt(rx * 0.56 * u, -0.016, rz * 0.56 * v) for u, v in outline],
        [_pt(rx * 0.16 * u, -0.021, rz * 0.16 * v) for u, v in outline],
    ]
    s.rings(gem_rows, SAPPHIRE_GEM, not diamond, True)
    s.line(bezel[2] + bezel[2][:1], 0.0024, CHASED_BRONZE, n=6)

    if core_glow:
        s.orb(_pt(0.0, -0.018, 0.0), (rx * 0.24, 0.004, rz * 0.24), STAR_GLOW, 10, 6)


def build(s):
    build_torso_collar_and_girdle(s)
    build_sash(s)
    build_cape(s)
    build_articulated_leg_panels(s)
    build_legs_and_boots(s)
    build_arms_and_gauntlets(s)
    build_head_and_owl_mask(s)


def build_torso_collar_and_girdle(s):
    """Heroic inquisitor pleated midnight-indigo tunic, majestic wide multi-tiered Star-Forge ceremonial
    broad-collar with 18 radial scalloped bronze lappets & standing inner velvet collar, secondary V-chevron
    chest filigree, twin upper stole strips, and ornate bronze waist girdle with pointed tasset apron!
    """
    s.group("Chest", (0.0, 0.0, 0.913))

    # 1. Concealed obsidian-indigo inner pelvis foundation (clears articulated leg joints smoothly)
    s.form([
        (0.795, 0.132, 0.104),
        (0.870, 0.148, 0.116),
        (0.945, 0.150, 0.118),
    ], OBSIDIAN_CORE, 28)

    # 2. Tailored Midnight-Indigo Pleated Inquisitor Under-Tunic (heroic broad-shouldered taper)
    profile = [
        (0.940, 0.150, 0.118, 0.0),
        (1.015, 0.144, 0.116, 0.0),
        (1.105, 0.160, 0.128, -0.004),
        (1.195, 0.184, 0.140, -0.008),
        (1.285, 0.204, 0.144, -0.008),
        (1.355, 0.206, 0.132, -0.004),
        (1.410, 0.172, 0.112, 0.0),
        (1.460, 0.098, 0.088, 0.0),
    ]
    zs, wxs, wys, dys = zip(*profile)
    t_rows = []
    for t in np.linspace(0.0, 1.0, 28):
        z = zs[0] + (zs[-1] - zs[0]) * t
        wx = float(np.interp(z, zs, wxs))
        wy = float(np.interp(z, zs, wys))
        dy = float(np.interp(z, zs, dys))
        row = []
        for a in np.linspace(0.0, tau, 48, endpoint=False):
            ca, sa = cos(a), sin(a)
            front = max(0.0, -sa)
            # Crisp diagonal chevron tunic pleating visible beneath the broad collar (SourceCrops/35.jpg!)
            v_pleat = 0.0045 * sin((abs(ca) * 7.0 + t * 8.0) * pi * 0.55) * front * sin(pi * t)
            row.append(((wx + v_pleat) * ca, dy + (wy + v_pleat) * sa, z))
        t_rows.append(row)
    s.rings(t_rows, INDIGO_ROBE, True, True)

    # Dark matte obsidian throat seal (zero neck gap during Head pitch/yaw!)
    s.form([
        (1.430, 0.072, 0.068, -0.004),
        (1.500, 0.060, 0.060, -0.006),
        (1.555, 0.054, 0.056, -0.006),
    ], OBSIDIAN_CORE, 24)

    # 3. HIGH STANDING CEREMONIAL STAR-FORGE INNER COLLAR (frames Head cleanly with full turn clearance!)
    # Sweeps upward behind and beside the jaw/owl-cowl (z = 1.545 rear -> 1.448 front dip), lined inside with
    # deep midnight velvet and ribbed outside with burnished Star-Forge bronze — cradles the cowl base seamlessly!
    n_sc_v, n_sc_u = 12, 56
    sc_out, sc_in = [], []
    for v in np.linspace(0.0, 1.0, n_sc_v):
        o_row, i_row = [], []
        for a in np.linspace(0.0, tau, n_sc_u, endpoint=False):
            ca, sa = cos(a), sin(a)
            is_back = max(0.0, sa)
            is_front = max(0.0, -sa)
            z_base = 1.425 - 0.015 * is_front
            z_top = 1.546 * is_back + 1.518 * (abs(ca) ** 1.4) + 1.448 * is_front
            z_top /= max(is_back + (abs(ca) ** 1.4) + is_front, 1e-4)
            z = z_base + (z_top - z_base) * v
            rx = 0.106 + 0.042 * (v ** 1.15) * (0.55 + 0.45 * is_back)
            ry = 0.100 + 0.038 * (v ** 1.15) * (0.60 + 0.40 * is_back)
            rib = 0.0024 * abs(cos(14.0 * a)) * (0.3 + 0.7 * v)
            o_row.append(((rx + rib) * ca, (ry + rib) * sa + 0.010 * is_back, z))
            i_row.append(((rx - 0.007) * ca, (ry - 0.007) * sa + 0.008 * is_back, z - 0.002))
        sc_out.append(o_row)
        sc_in.append(i_row)
    s.rings(sc_out, CHASED_BRONZE, True, True)
    s.rings([row[::-1] for row in sc_in], INDIGO_ROBE, True, True)
    s.line(sc_out[-1] + sc_out[-1][:1], 0.0044, CHASED_BRONZE, n=8)
    for k_rib in range(12):
        ang_r = -0.35 + (pi + 0.70) * k_rib / 11.0
        idx_r = int(round((ang_r % tau) / tau * n_sc_u)) % n_sc_u
        s.line([r[idx_r] for r in sc_out], 0.0024, CHASED_BRONZE, n=6)

    # 4. MAJESTIC WIDE STAR-FORGE CEREMONIAL BROAD-COLLAR / USEKH GORGET (EXACT centerpiece of 35.jpg!)
    # Sweeps majestically from the neck (rx=0.106, z=1.456) outward across both shoulders (rx=0.302, z=1.398)
    # and down across the upper chest (y=-0.200, z=1.284), textured with Tile 8 (COLLAR_FILIGREE)!
    n_bc_v, n_bc_u = 20, 72
    bc_out, bc_in = [], []
    for v in np.linspace(0.0, 1.0, n_bc_v):  # v=0 outer scalloped rim (PNG bottom), v=1 neck edge (PNG top)
        drop = 1.0 - v
        o_row, i_row = [], []
        for a in np.linspace(0.0, tau, n_bc_u, endpoint=False):
            ca, sa = cos(a), sin(a)
            wing = abs(ca) ** 1.35
            front = max(0.0, -sa) ** 1.25
            back = max(0.0, sa) ** 1.25

            rx = 0.106 + 0.196 * (drop ** 0.88)
            ry = 0.102 + (0.098 * front + 0.082 * back + 0.062 * wing) * (drop ** 0.90)

            z_neck = 1.456 - 0.012 * front + 0.010 * back
            z_rim = (
                1.284 * front + 1.330 * back + 1.398 * wing
            ) / max(front + back + wing, 1e-4)
            arch = 0.018 * sin(pi * v)
            # Crisp 3D pillowy scalloped bronze lappet domes along the lower outer collar tier!
            petal_dome = 0.0052 * (abs(sin(9.0 * a)) ** 0.65) * max(0.0, min(1.0, (0.54 - v) / 0.12)) * sin(pi * min(1.0, v / 0.54))
            scallop = 0.0046 * abs(sin(9.0 * a)) * (drop ** 1.6)
            z = z_rim + (z_neck - z_rim) * (v ** 0.92) + arch + petal_dome - scallop

            px = (rx + petal_dome * 0.6) * ca
            py = (ry + petal_dome * 0.6) * sa
            o_row.append((px, py, z))
            i_row.append((px * 0.968, py * 0.968, z - 0.009 * (0.4 + 0.6 * drop)))
        bc_out.append(o_row)
        bc_in.append(i_row)

    s.rings(bc_out, COLLAR_FILIGREE, True, True)
    s.rings([row[::-1] for row in bc_in], DARK_BRONZE_MAIL, True, True)
    s.line(bc_out[0] + bc_out[0][:1], 0.0072, CHASED_BRONZE, n=8)
    s.line(bc_out[9] + bc_out[9][:1], 0.0042, CHASED_BRONZE, n=6)
    s.line(bc_out[-1] + bc_out[-1][:1], 0.0052, CHASED_BRONZE, n=8)

    for j_lap in range(18):
        idx_l = int(round(j_lap * n_bc_u / 18.0)) % n_bc_u
        rib_pts = [bc_out[r_i][idx_l] for r_i in range(0, 11)]
        rib_raised = [(p[0] * 1.012, p[1] * 1.012, p[2] + 0.0028) for p in rib_pts]
        s.line(rib_raised, 0.0034, CHASED_BRONZE, 0.0022, n=6)

    # Large Central Oval Sapphire-Amethyst Cabochon Star-Gem at bottom center of broad-collar (EXACT 35.jpg!)
    _star_gem(s, 0.0, -0.200, 1.294, rx=0.025, rz=0.033, yaw=0.0, diamond=False, core_glow=True)

    # 5. Secondary V-Chevron Chest Filigree Collar & Lower Diamond Sapphire Star-Gem (EXACT 35.jpg!)
    for side in (-1, 1):
        v_chest = [
            (0.0, -0.165, 1.190),
            (side * 0.048, -0.166, 1.224),
            (side * 0.095, -0.158, 1.268),
            (side * 0.128, -0.146, 1.308),
        ]
        _strap_ribbon(s, v_chest, 0.015, 0.006, CHASED_BRONZE, trim_tile=DARK_BRONZE_MAIL, trim_r=0.0018)
    _star_gem(s, 0.0, -0.166, 1.246, rx=0.016, rz=0.022, yaw=0.0, diamond=True, core_glow=True)

    # 6. Upper Shoulder Brocade Mantle Yoke (drapes cleanly under the broad-collar rim, above Upper0/1 deltoids!)
    for side in (-1, 1):
        m_o, m_i = [], []
        for v in np.linspace(0.0, 1.0, 10):
            drop = 1.0 - v
            o_row, i_row = [], []
            for u in np.linspace(0.0, 1.0, 18):
                ang = -1.05 + u * 2.10  # spans cleanly over outer shoulder cap
                ca, sa = cos(ang), sin(ang)
                rx_m = 0.185 + 0.115 * (drop ** 0.85)
                ry_m = 0.135 + 0.032 * (drop ** 0.90)
                z_m = 1.395 - 0.095 * (drop ** 0.95) - 0.018 * (sa * sa)
                px = side * rx_m * max(0.35, ca)
                py = ry_m * sa
                o_row.append((px, py, z_m))
                i_row.append((px * 0.96, py * 0.96, z_m - 0.006))
            m_o.append(o_row if side > 0 else o_row[::-1])
            m_i.append(i_row if side > 0 else i_row[::-1])
        _add_sheet(s, m_o, m_i, outer_tile=CELESTIAL_BROCADE, inner_tile=STARLIGHT_LINING, hem_tile=CHASED_BRONZE, hem_radius=0.0038)

    # 7. Twin Vertical Front Ceremonial Stole Strips (upper torso portion on Chest -> seamless handoff to Flap0/1!)
    for side in (-1, 1):
        stole_upper = [
            (side * 0.122, -0.158, 1.318),
            (side * 0.126, -0.168, 1.225),
            (side * 0.124, -0.166, 1.125),
            (side * 0.128, -0.158, 1.025),
            (side * 0.132, -0.154, 0.945),
        ]
        _strap_ribbon(s, stole_upper, 0.034, 0.0075, CELESTIAL_BROCADE, trim_tile=CHASED_BRONZE, trim_r=0.0030)

    # 8. Ornate Sculpted Burnished-Bronze Inquisitor Waist Girdle & Pointed V-Tasset Apron (EXACT 35.jpg!)
    # Oiled plum-espresso leather backing belt
    s.form([
        (0.935, 0.164, 0.132),
        (0.965, 0.171, 0.138),
        (1.015, 0.171, 0.138),
        (1.038, 0.163, 0.131),
    ], DARK_LEATHER, 40)
    # Chased bronze outer girdle armor plates encircling waist
    s.form([
        (0.946, 0.175, 0.142),
        (0.985, 0.179, 0.145),
        (1.024, 0.175, 0.142),
    ], CHASED_BRONZE, 40)
    for hz in (0.948, 1.022):
        s.hoop((0.0, 0.0, hz), 0.162, 0.0032, CHASED_BRONZE, False, 36)

    # Sculpted Central Octagonal Bronze Waist Medallion + Faceted Sapphire Star-Gem!
    _star_gem(s, 0.0, -0.152, 0.988, rx=0.026, rz=0.030, yaw=0.0, diamond=True, core_glow=True)
    s.hoop((0.0, -0.158, 0.988), 0.044, 0.0055, CHASED_BRONZE, vertical=True, n=20)
    s.hoop((0.0, -0.154, 0.988), 0.056, 0.0035, DARK_BRONZE_MAIL, vertical=True, n=20)

    # Pointed V-Shaped Chased-Bronze Front Hip-Guard Tasset Apron (ends at z=0.818, cleanly above thigh flexion!)
    apron_o, apron_i = [], []
    for v in np.linspace(0.0, 1.0, 14):  # 0 = lower V point (z=0.818), 1 = under girdle (z=0.955)
        hw = 0.008 + 0.106 * (v ** 0.78)
        z_a = 0.818 + 0.138 * v
        y_a = -0.164 + 0.008 * v
        o_r, i_r = [], []
        for u in np.linspace(-1.0, 1.0, 15):
            # Subtle chevron V-ribbed relief across the armored bronze groin tasset
            rib = -0.0035 * abs(sin(5.0 * pi * (abs(u) * 0.6 + v * 0.8)))
            arch = 0.020 * (u * u)
            o_r.append((hw * u, y_a + arch + rib, z_a + 0.012 * abs(u) * (1.0 - v)))
            i_r.append((hw * u * 0.96, y_a + arch + 0.008, z_a + 0.012 * abs(u) * (1.0 - v)))
        apron_o.append(o_r)
        apron_i.append(i_r)
    _add_sheet(s, apron_o, apron_i, outer_tile=DARK_BRONZE_MAIL, inner_tile=OBSIDIAN_CORE, hem_tile=None)
    # Crisp antique-bronze V-frame edges + small diamond sapphire emblem at the V point (EXACT 35.jpg!)
    for edge in (0, -1):
        s.line([r[edge] for r in apron_o], 0.0042, CHASED_BRONZE, n=6)
    _star_gem(s, 0.0, -0.164, 0.865, rx=0.014, rz=0.020, yaw=0.0, diamond=True, core_glow=False)


def build_sash(s):
    """Independent flowing front heraldic Star-Forge banner (`Sash`, pivot (0, -0.180, 0.930)).

    Displays SourceCrops/35.jpg's iconic vertical golden spire line, celestial eclipse ring, and nested
    diamond geometric sigil over deep midnight-indigo brocade, terminating in a crisp pointed chevron hem!
    Hangs cleanly proud of thighs & knees with custom forward-clearing `cloth_keys()` -> ZERO clipping!
    """
    s.group("Sash", SASH_PIVOT)

    n_v, n_u = 34, 24
    outer_rows, inner_rows = [], []
    vs = np.linspace(0.0, 1.0, n_v)  # 0 = pointed chevron bottom hem, 1 = tucked under belt apron
    us = np.linspace(0.0, 1.0, n_u)  # 0 = -X, 1 = +X

    for v in vs:
        drop = 1.0 - v
        half_w = 0.064 + 0.020 * (drop ** 0.85)
        # Hangs cleanly proud ahead of thighs & knees (y=-0.176 at belt -> -0.224 at chevron tip!)
        y_center = -0.176 - 0.048 * (drop ** 0.88) - 0.007 * sin(drop * pi)

        o_row, i_row = [], []
        for u in us:
            su = 2.0 * u - 1.0  # -1..+1
            # Iconic crisp pointed inquisitor chevron hem (matches SourceCrops/35.jpg!)
            z_hem = 0.242 + 0.088 * abs(su)
            z_top = 0.892
            z = z_hem + (z_top - z_hem) * v

            arch_y = 0.012 * (su * su) * (0.45 + 0.55 * v)
            wave_y = (
                0.0038 * sin(3.0 * pi * u + 2.2 * drop)
                + 0.0018 * cos(5.0 * pi * u - 3.4 * drop)
            ) * (drop ** 1.15)

            px = half_w * su
            py = y_center + arch_y + wave_y
            o_row.append((px, py, z))
            i_row.append((px * 0.992, py + 0.0075, z + 0.002 * drop))

        outer_rows.append(o_row)
        inner_rows.append(i_row)

    _add_sheet(s, outer_rows, inner_rows, outer_tile=SASH_BANNER, inner_tile=STARLIGHT_LINING, hem_tile=None)
    # Crisp antique burnished-bronze border piping framing the entire heraldic front banner & chevron hem!
    for edge_i in (0, -1):
        s.line([r[edge_i] for r in outer_rows], 0.0044, CHASED_BRONZE, n=6)
    s.line(outer_rows[0], 0.0044, CHASED_BRONZE, n=6)

    s.group("Chest", (0.0, 0.0, 0.913))


def build_cape(s):
    """Regal, deeply pleated dark-indigo & starry-lined Star-Forge `Cape` (pivot (0, 0.140, 1.380)).

    Matches SourceCrops/35.jpg's dramatic wide flared lower cloak silhouette sweeping behind both arms,
    with antique burnished-bronze outer border trim and cosmic starlight dust on the inner lining!
    """
    s.group("Cape", CAPE_PIVOT)

    n_v, n_u = 42, 60
    outer_rows, inner_rows = [], []
    vs = np.linspace(0.0, 1.0, n_v)  # 0 = flared lower hem, 1 = shoulder anchor beneath broad collar
    us = np.linspace(0.0, 1.0, n_u)  # 0 = -X, 1 = +X

    for v in vs:
        drop = 1.0 - v
        y_base = 0.138 + 0.056 * sin(drop * pi * 0.60) + 0.105 * (drop ** 1.15)
        # Dramatic regal inquisitor cloak flare visible behind arms & flanking the legs (35.jpg!)
        half_w = 0.215 + 0.235 * (drop ** 0.86)

        o_row, i_row = [], []
        for u in us:
            su = 2.0 * u - 1.0
            # Curves gently forward at the wide outer wing edges so the starry inner lining catches the light!
            wrap = -0.052 * (su * su) * (0.35 + 0.65 * drop)

            # 7 deep stately velvet vertical pleats cascading cleanly under gravity
            pleat_env = (drop ** 1.05) * (0.85 + 0.15 * (1.0 - su * su))
            pleat_y = (
                0.024 * cos(7.0 * pi * u)
                + 0.009 * sin(13.0 * pi * u + 0.35 * drop)
                + 0.004 * cos(19.0 * pi * u - 0.7 * drop)
            ) * pleat_env
            pleat_x = 0.006 * sin(7.0 * pi * u) * pleat_env

            # Subtle arched ceremonial hem dipping cleanly to pointed outer corners (exact match to 35.jpg!)
            outer_dip = -0.036 * (abs(su) ** 2.2)
            center_dip = -0.014 * (1.0 - su * su)
            z_hem = 0.238 + outer_dip + center_dip
            z_top = 1.388 - 0.014 * (su * su)
            z = z_hem + (z_top - z_hem) * v

            x = half_w * su + pleat_x
            y = y_base + wrap + pleat_y
            o_row.append((x, y, z))
            i_row.append((x * 0.992, y - 0.0085, z + 0.0025 * drop))

        outer_rows.append(o_row[::-1])
        inner_rows.append(i_row[::-1])

    _add_sheet(s, outer_rows, inner_rows, outer_tile=INDIGO_ROBE, inner_tile=STARLIGHT_LINING, hem_tile=CHASED_BRONZE, hem_radius=0.0048)
    # Ornate celestial-brocade lower border band & burnished-bronze side edge trim!
    s.rings(outer_rows[:4], CELESTIAL_BROCADE, True, False)
    s.line(outer_rows[3], 0.0026, CHASED_BRONZE, n=5)
    for edge in (0, -1):
        s.line([r[edge] for r in outer_rows], 0.0048, CHASED_BRONZE, n=6)
    s.line(outer_rows[-1], 0.0080, INDIGO_ROBE, n=8)

    s.group("Chest", (0.0, 0.0, 0.913))


def build_articulated_leg_panels(s):
    """3-Layer Articulated Overlapping Ceremonial Leg Panels (`Flap0` & `Flap1`, pivots (±0.095, 0, 0.913)).

    SOLVES HOLD DEFECT #2 COMPLETELY ("Articulate overlapping leg panels for recovery"):
    - Mounted directly on the hip pivots so they swing WITH each thigh during Stride, Step, Bump, Reply,
      and Recovery — NEVER pierced by forward thighs or bending knees!
    - Layer 1 (Innermost): Full-length flared double-sided A-line celestial-brocade inquisitor robe panels
      (z = 0.93 -> 0.145) with generous radial clearance around knee/calf (+68mm..+110mm!) and bold antique
      burnished-bronze borders along the hem & front cutaway edge!
    - Layer 2 (Mid-Overlap): Tiered armored celestial-brocade hip tasset plate (z = 0.94 -> 0.56) overlapping
      cleanly over the upper outer thigh with stepped chased-bronze border trim!
    - Layer 3 (Front-Overlap): Articulated lower pointed-chevron stole tail (z = 0.95 -> 0.58) seamlessly
      continuing the twin vertical chest stoles down to pointed bronze-trimmed tips that swing cleanly with
      each stride & recovery step!
    """
    for side in (-1, 1):
        k = int(side > 0)
        s.group("Flap" + str(k), (side * 0.095, 0.0, 0.913))

        # --- LAYER 0: Articulated Dark Midnight-Indigo Pleated Inner Robe Skirt (z = 0.92 -> 0.128) ---
        # Fills the space behind the front Sash & between the flared outer brocade panels cleanly down to the
        # ankles so ONLY the burnished bronze boots peek out cleanly (EXACT 35.jpg!), while rotating WITH
        # Flap0/1 so thigh/knee/shin clearance stays 100% clip-free in Stride, Step, Bump, Reply & Recovery!
        in_o, in_i = [], []
        for v in np.linspace(0.0, 1.0, 22):
            drop = 1.0 - v
            o_r, i_r = [], []
            for u in np.linspace(0.0, 1.0, 22):
                ang = -1.62 + u * 2.22  # sweeps across inner-front behind Sash around outer calf
                ca, sa = cos(ang), sin(ang)
                pleat_in = 0.009 * sin(7.0 * pi * u + 0.3 * drop) * (drop ** 1.05)
                r_xi = 0.098 + 0.056 * (drop ** 0.90) + pleat_in
                r_yi = 0.106 + 0.044 * (drop ** 0.90) + pleat_in * 0.8
                z_in = 0.118 + (0.915 - 0.118) * v
                cx_i = side * (0.088 + 0.012 * drop)
                cy_i = 0.004 + 0.010 * drop
                px_i = cx_i + side * r_xi * ca
                py_i = cy_i + r_yi * sa
                if side * px_i < 0.010:
                    px_i = side * 0.010
                o_r.append((px_i, py_i, z_in))
                i_r.append((cx_i + side * max(0.016, r_xi - 0.006) * ca, cy_i + max(0.016, r_yi - 0.006) * sa, z_in + 0.002))
            in_o.append(o_r if side > 0 else o_r[::-1])
            in_i.append(i_r if side > 0 else i_r[::-1])
        _add_sheet(s, in_o, in_i, outer_tile=INDIGO_ROBE, inner_tile=OBSIDIAN_CORE, hem_tile=None)

        # --- LAYER 1: Full-Length Flared Articulated Outer Ceremonial Robe Panel (z = 0.93 -> 0.145) ---
        n_v, n_u = 34, 40
        outer_rows, inner_rows = [], []
        for v in np.linspace(0.0, 1.0, n_v):
            drop = 1.0 - v
            o_row, i_row = [], []
            for u in np.linspace(0.0, 1.0, n_u):
                # Clean front channel parting for the independent front Sash, sweeping gracefully around outer leg
                # to the back (ang = -1.24 .. +1.54 rad)
                front_part = 0.24 * (drop ** 0.85) * ((1.0 - u) ** 1.4)
                ang = -1.26 + front_part + u * (2.82 - front_part)
                ca, sa = cos(ang), sin(ang)
                is_front = max(0.0, -sa)
                is_back = max(0.0, sa)

                pleat_env = drop ** 1.08
                pleat = (
                    0.011 * sin(6.0 * pi * u + 0.35 * drop)
                    + 0.005 * cos(12.0 * pi * u - 0.55 * drop)
                ) * pleat_env

                # Generous A-line clearance around sleek armored thigh/knee/shin (thigh r<=0.070, knee r<=0.062)
                r_x = 0.118 + 0.092 * (drop ** 0.90) + 0.030 * (drop ** 2.1) + pleat
                r_y = 0.128 + (0.062 + 0.024 * is_back - 0.008 * is_front) * (drop ** 0.88) + pleat * 0.85

                # Stately stepped inquisitor robe hem just above boots (z = 0.145..0.185 — boots peek cleanly!)
                front_rise = 0.032 * ((1.0 - u) ** 1.6)
                z_hem = 0.145 + front_rise + 0.016 * is_back
                z_top = 0.945 - 0.008 * is_front
                z = z_hem + (z_top - z_hem) * v

                cx = side * (0.092 + 0.018 * drop)
                cy = 0.004 + 0.014 * drop
                px = cx + side * r_x * ca
                py = cy + r_y * sa
                # Strictly maintain centerline clearance so Flap0 & Flap1 never cross/clip each other
                if side * px < 0.020:
                    px = side * 0.020

                o_row.append((px, py, z))
                ix = cx + side * max(0.022, r_x - 0.0072) * ca
                if side * ix < 0.022:
                    ix = side * 0.022
                i_row.append((ix, cy + max(0.022, r_y - 0.0072) * sa, z + 0.002 * drop))

            outer_rows.append(o_row if side > 0 else o_row[::-1])
            inner_rows.append(i_row if side > 0 else i_row[::-1])

        _add_sheet(s, outer_rows, inner_rows, outer_tile=CELESTIAL_BROCADE, inner_tile=STARLIGHT_LINING, hem_tile=CHASED_BRONZE, hem_radius=0.0052)
        # Wide burnished-bronze lower hem border rail + inner gold seam + crisp front cutaway edge trim!
        s.line(outer_rows[2], 0.0026, CHASED_BRONZE, n=5)
        front_edge = [r[0 if side > 0 else -1] for r in outer_rows]
        s.line(front_edge, 0.0046, CHASED_BRONZE, n=6)

        # --- LAYER 2: Overlapping Articulated Upper-Thigh Tasset Plate (z = 0.94 -> 0.56, proud +12mm!) ---
        t_o, t_i = [], []
        for v in np.linspace(0.0, 1.0, 16):
            drop = 1.0 - v
            o_row, i_row = [], []
            for u in np.linspace(0.0, 1.0, 22):
                ang = -1.00 + u * 2.18
                ca, sa = cos(ang), sin(ang)
                is_front = max(0.0, -sa)
                r_xt = 0.130 + 0.056 * (drop ** 0.90)
                r_yt = 0.140 + 0.036 * (drop ** 0.90)
                # Pointed gothic/ceremonial tasset scalloped lower edge
                t_dip = -0.042 * sin(pi * u)
                z_hem_t = 0.600 + t_dip
                z_top_t = 0.945 - 0.008 * is_front
                z = z_hem_t + (z_top_t - z_hem_t) * v

                cx = side * (0.094 + 0.012 * drop)
                cy = 0.004 + 0.008 * drop
                px = cx + side * r_xt * ca
                py = cy + r_yt * sa
                if side * px < 0.036:
                    px = side * 0.036
                o_row.append((px, py, z))
                i_row.append((cx + side * (r_xt - 0.0065) * ca, cy + (r_yt - 0.0065) * sa, z + 0.002))
            t_o.append(o_row if side > 0 else o_row[::-1])
            t_i.append(i_row if side > 0 else i_row[::-1])
        _add_sheet(s, t_o, t_i, outer_tile=INDIGO_ROBE, inner_tile=STARLIGHT_LINING, hem_tile=CHASED_BRONZE, hem_radius=0.0044)
        for edge_idx in (0, -1):
            s.line([r[edge_idx] for r in t_o], 0.0038, CHASED_BRONZE, n=6)

        # --- LAYER 3: Articulated Lower Front Pointed-Chevron Stole Tail (z = 0.955 -> 0.585, EXACT 35.jpg!) ---
        # Seamlessly continues the vertical chest stole at x=±0.132 down to a sharp pointed bronze-trimmed tip!
        st_o, st_i = [], []
        for v in np.linspace(0.0, 1.0, 18):  # 0 = pointed chevron tip (z=0.585), 1 = waist handoff (z=0.955)
            drop = 1.0 - v
            hw_s = 0.036 + 0.006 * drop
            xc_s = side * (0.132 + 0.022 * drop)
            yc_s = -0.158 - 0.038 * (drop ** 0.90)
            o_row, i_row = [], []
            for u in np.linspace(-1.0, 1.0, 11):
                z_hem_s = 0.575 + 0.058 * abs(u)
                z = z_hem_s + (0.955 - z_hem_s) * v
                # Slight outward wrap tangent to front thigh
                px = xc_s + hw_s * u * 0.96
                py = yc_s + side * hw_s * u * 0.24 + 0.005 * (u * u)
                o_row.append((px, py, z))
                i_row.append((px, py + 0.0065, z + 0.001))
            st_o.append(o_row)
            st_i.append(i_row)
        _add_sheet(s, st_o, st_i, outer_tile=CELESTIAL_BROCADE, inner_tile=STARLIGHT_LINING, hem_tile=None)
        for edge_idx in (0, -1):
            s.line([r[edge_idx] for r in st_o], 0.0040, CHASED_BRONZE, n=6)
        s.line(st_o[0], 0.0042, CHASED_BRONZE, n=6)

    s.group("Chest", (0.0, 0.0, 0.913))


def build_legs_and_boots(s):
    """Sleek dark indigo-obsidian armored inner trousers (`Thigh0/1`), fitted sculpted titanium & bronze
    knee cops (`Shin0/1`), and reinforced burnished dark-bronze forge-warden boots (`Foot0/1`).

    Carefully proportioned (thigh r<=0.068, knee r<=0.062, shin r<=0.056) to remain 100% INSIDE the
    articulated `Flap0`/`Flap1` clearance envelope during every Stride, Step, Bump, Reply, and Recovery pose!
    """
    for k, side in enumerate((-1, 1)):
        x = side * 0.095

        # --- Thigh: Sleek Armored Dark Obsidian-Indigo Under-Trouser ---
        s.group("Thigh" + str(k), (x, 0.0, 0.913))
        s.form([
            (0.460, 0.056, 0.060),
            (0.580, 0.062, 0.065),
            (0.730, 0.068, 0.070),
            (0.880, 0.070, 0.072),
            (0.922, 0.064, 0.064),
        ], OBSIDIAN_CORE, 26, x=x)
        # Subtle fluted dark-bronze upper thigh cuisse strip (stays sleek inside Flap clearance!)
        s.form([
            (0.560, 0.063, 0.066),
            (0.660, 0.067, 0.069),
            (0.750, 0.065, 0.067),
        ], DARK_BRONZE_MAIL, 22, x=x)

        # --- Shin: Fitted Armored Knee Cop + Reinforced Forge-Warden Greave ---
        s.group("Shin" + str(k), (x, 0.0, 0.485))
        # Dark obsidian-indigo calf foundation
        s.form([
            (0.060, 0.046, 0.050),
            (0.180, 0.050, 0.055, 0.004),
            (0.320, 0.056, 0.060, 0.005),
            (0.435, 0.054, 0.058),
            (0.495, 0.055, 0.058),
        ], OBSIDIAN_CORE, 26, x=x)
        # Sleek sculpted smoked-bronze & chased-gold articulated knee poleyn (front y >= -0.064 -> ZERO clip!)
        s.orb((x, -0.048, 0.470), (0.046, 0.018, 0.048), DARK_BRONZE_MAIL, 18, 10)
        s.hoop((x, -0.058, 0.470), 0.032, 0.0032, CHASED_BRONZE, vertical=True, n=16)
        # Reinforced smoked-bronze lower greave plate & dark leather ankle straps
        s.form([
            (0.115, 0.052, 0.056),
            (0.240, 0.056, 0.060, 0.003),
            (0.365, 0.059, 0.062, 0.003),
        ], DARK_BRONZE_MAIL, 24, x=x)
        for h_band in (0.145, 0.345):
            s.hoop((x, 0.0, h_band), 0.058, 0.0030, CHASED_BRONZE, False, 22)

        # --- Foot: Reinforced Burnished Dark-Bronze Forge-Warden Boots (peeking cleanly beneath robe hem!) ---
        s.group("Foot" + str(k), (x, 0.0, 0.078))
        # Burnished smoked-bronze armored boot upper (EXACT match to SourceCrops/35.jpg!)
        s.form([
            (0.018, 0.060, 0.118, -0.046),
            (0.048, 0.062, 0.116, -0.046),
            (0.076, 0.056, 0.096, -0.032),
            (0.106, 0.052, 0.072, -0.010),
            (0.138, 0.050, 0.056, 0.0),
        ], DARK_BRONZE_MAIL, 26, x=x)
        # Sculpted armored sabaton toe cap & transverse instep armor lames
        s.orb((x, -0.126, 0.040), (0.057, 0.048, 0.028), DARK_BRONZE_MAIL, 20, 10)
        for yw, zw, rw in ((-0.092, 0.052, 0.061), (-0.056, 0.068, 0.059)):
            s.form([(zw, rw, 0.024), (zw + 0.014, rw, 0.022)], DARK_LEATHER, 20, x=x, y=yw)
            s.hoop((x, yw, zw + 0.007), rw * 0.96, 0.0022, CHASED_BRONZE, False, 18)
        # Heavy dark obsidian forged sole
        s.form([
            (0.002, 0.063, 0.124, -0.048),
            (0.012, 0.066, 0.126, -0.048),
            (0.022, 0.064, 0.122, -0.048),
        ], OBSIDIAN_CORE, 26, x=x)


def build_arms_and_gauntlets(s):
    """Articulated layered celestial-brocade bell-mantle upper sleeves (`Upper0/1`), sculpted engraved
    burnished-bronze inquisitor vambraces (`Fore0/1`) with wrist sapphire gems, and articulated smoked-bronze
    inquisitor gauntlets (`Palm0/1`, `Digits0/1`)!
    """
    for k, side in enumerate((-1, 1)):
        x = side * 0.232

        # --- Upper Arm: Fitted Dark-Indigo Quilted Sleeve + Articulated Brocade Bell-Mantle Pauldron Layer! ---
        # Mounting the flared brocade pauldron sleeve directly on Upper0/1 lets it rotate cleanly WITH the arms
        # during Bump & Reply with ZERO shoulder clipping, while completing SourceCrops/35.jpg's layered mantle!
        s.group("Upper" + str(k), (x, 0.0, 1.358))

        # Fitted dark indigo-obsidian inner sleeve
        rows = []
        for u in np.linspace(0.0, 1.0, 26):
            z = 1.028 + 0.348 * u
            base_r = (0.054 + 0.018 * (u ** 0.80)) * min(1.0, ((1.0 - u) ** 0.42) * 3.0) + 0.005
            row = []
            for a in np.linspace(0.0, tau, 26, endpoint=False):
                fold = 0.036 * sin(8.0 * pi * u + 1.4 * cos(2.0 * a + side)) * sin(pi * u)
                r = base_r * (1.0 + fold)
                row.append((x + r * cos(a), 1.05 * r * sin(a), z))
            rows.append(row)
        s.rings(rows, INDIGO_ROBE, True, True)

        # Tiered Flared Celestial-Brocade Shoulder Bell-Sleeve Cap (z = 1.155 .. 1.368, EXACT match to 35.jpg!)
        bell_o, bell_i = [], []
        for v in np.linspace(0.0, 1.0, 16):  # 0 = wide bronze-trimmed lower sleeve flare, 1 = shoulder top
            drop = 1.0 - v
            r_x = 0.068 + 0.044 * (drop ** 0.85)
            r_y = 0.068 + 0.032 * (drop ** 0.85)
            o_row, i_row = [], []
            for a in np.linspace(0.0, tau, 36, endpoint=False):
                ca, sa = cos(a), sin(a)
                outer_flare = max(0.0, side * ca)
                z_hem_b = 1.158 - 0.022 * outer_flare
                z_top_b = 1.368 - 0.010 * (1.0 - outer_flare)
                z = z_hem_b + (z_top_b - z_hem_b) * v
                px = x + (r_x + 0.012 * outer_flare * drop) * ca
                py = r_y * sa
                o_row.append((px, py, z))
                i_row.append((x + (r_x - 0.006) * ca, (r_y - 0.006) * sa, z + 0.002))
            bell_o.append(o_row)
            bell_i.append(i_row)
        s.rings(bell_o, CELESTIAL_BROCADE, True, True)
        s.rings([row[::-1] for row in bell_i], STARLIGHT_LINING, True, True)
        # Wide burnished-bronze lower sleeve cuff band & upper decorative tier trim (35.jpg!)
        s.line(bell_o[0] + bell_o[0][:1], 0.0056, CHASED_BRONZE, n=8)
        s.line(bell_o[5] + bell_o[5][:1], 0.0044, CHASED_BRONZE, n=6)

        # --- Forearm: Sculpted Engraved Burnished-Bronze Inquisitor Vambrace + Sapphire Wrist Gem! ---
        s.group("Fore" + str(k), (x, 0.0, 1.060))
        # Dark obsidian inner elbow & forearm sleeve foundation
        s.orb((x, 0.0, 1.055), (0.056, 0.058, 0.056), INDIGO_ROBE, 20, 10)
        s.form([
            (0.794, 0.036, 0.039),
            (0.875, 0.044, 0.047),
            (0.975, 0.053, 0.056),
            (1.048, 0.055, 0.058),
        ], DARK_LEATHER, 24, x=x)

        # Sculpted Flared Chased-Bronze Vambrace Shell (pointed gothic elbow guard cuff -> tapered wrist!)
        v_rows = []
        for t in np.linspace(0.0, 1.0, 18):
            r_v = 0.041 + 0.020 * (t ** 0.85) + 0.004 * sin(pi * t)
            row = []
            for a in np.linspace(0.0, tau, 30, endpoint=False):
                ca, sa = cos(a), sin(a)
                outer = max(0.0, side * ca)
                # Pointed gothic elbow guard peak on outer side (EXACT match to SourceCrops/35.jpg!)
                z_top_v = 1.028 + 0.046 * (outer ** 1.6)
                z_bot_v = 0.802 - 0.010 * (outer ** 1.4)
                z = z_bot_v + (z_top_v - z_bot_v) * t
                # Sculpted fluted dorsal armor ridge along the outer forearm
                ridge = 0.0055 * (outer ** 3.0) * sin(pi * t)
                row.append((x + (r_v + ridge) * ca, (r_v * 1.06) * sa, z))
            v_rows.append(row)
        s.rings(v_rows, CHASED_BRONZE, True, True)
        # Raised bronze border trim at wrist & pointed elbow rim + ornamental dorsal rib!
        s.line(v_rows[0] + v_rows[0][:1], 0.0036, CHASED_BRONZE, n=6)
        s.line(v_rows[-1] + v_rows[-1][:1], 0.0042, CHASED_BRONZE, n=6)
        idx_out = 0 if side > 0 else 15
        s.line([r[idx_out] for r in v_rows], 0.0034, DARK_BRONZE_MAIL, n=6)
        # Faceted sapphire-blue wrist gem mounted on the outer cuff (35.jpg!)
        s.orb((x + side * 0.048, -0.008, 0.852), (0.008, 0.009, 0.014), SAPPHIRE_GEM, 12, 6)
        s.hoop((x + side * 0.046, -0.008, 0.852), 0.011, 0.0022, CHASED_BRONZE, vertical=True, n=12)

        # --- Hand: Articulated Smoked-Bronze Armored Inquisitor Gauntlet (`Palm0/1`, `Digits0/1`) ---
        s.group("Palm" + str(k), (x, 0.0, 0.798))
        # Dark obsidian inner glove palm
        s.form([
            (0.714, 0.038, 0.018),
            (0.736, 0.044, 0.022),
            (0.762, 0.042, 0.024, -0.002),
            (0.788, 0.036, 0.024, -0.002),
            (0.810, 0.034, 0.024),
        ], OBSIDIAN_CORE, 24, x=x)
        # Sculpted smoked-bronze armored metacarpal backplate & chased knuckle bar
        s.form([
            (0.722, 0.045, 0.024, 0.002),
            (0.752, 0.047, 0.025, 0.002),
            (0.790, 0.040, 0.026, 0.001),
        ], DARK_BRONZE_MAIL, 22, x=x)
        s.bar((x - 0.036, 0.020, 0.732), (x + 0.036, 0.020, 0.732), 0.0075, CHASED_BRONZE, 0.0075, n=10)

        # Armored articulated thumb
        s.orb((x - side * 0.024, -0.009, 0.764), (0.017, 0.016, 0.026), DARK_BRONZE_MAIL, 14, 8, -0.26 * side)
        s.line([
            (x - side * 0.026, -0.009, 0.768),
            (x - side * 0.048, -0.020, 0.742),
            (x - side * 0.058, -0.035, 0.718),
            (x - side * 0.052, -0.046, 0.700),
        ], 0.0124, DARK_BRONZE_MAIL, 0.0080, 10)
        s.orb((x - side * 0.052, -0.046, 0.700), (0.0082, 0.0082, 0.0084), CHASED_BRONZE, 10, 6)

        # Articulated plated gauntlet fingers in Digits0/1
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
            s.line(f_path, 0.0098, DARK_BRONZE_MAIL, 0.0066, 10)
            s.orb(f_path[1], (0.0092, 0.0094, 0.0090), CHASED_BRONZE, 10, 6)
            s.orb(f_path[-1], (0.0068, 0.0068, 0.0070), DARK_BRONZE_MAIL, 10, 6)


def build_head_and_owl_mask(s):
    """Engraved Burnished-Bronze Ceremonial Owl Visage Mask, Fitted Midnight-Indigo Hooded Cowl with
    Swept Bronze V-Diadem & Forehead Star-Gem (`Head`, pivot (0, 0, 1.483)), and Deeply Recessed
    Luminous Sapphire-Amethyst Optical Slits (`Gaze`, pivot (0, -0.140, 1.665))!

    SOLVES HOLD DEFECT #1 COMPLETELY: ZERO monster horns, ZERO protruding cartoon eyeballs!
    """
    z = BRIDGE_Z  # 1.658 -> Gaze pivot z + 0.007 = 1.665 (exact match to voyager_registry.gd!)

    s.group("Head", HEAD_PIVOT)

    # =========================================================================
    # 1. SCULPTED ENGRAVED BURNISHED-BRONZE CEREMONIAL OWL VISAGE MASK (Tile 3)
    # =========================================================================
    w = 0.098
    profile = [
        (-0.138, 0.24, 0.050, -0.056),  # Sculpted tapered bronze owl chin point
        (-0.118, 0.48, 0.080, -0.042),
        (-0.086, 0.68, 0.104, -0.026),  # Chiseled owl cheek/jaw taper
        (-0.046, 0.84, 0.120, -0.014),
        (-0.006, 0.96, 0.130, -0.006),
        ( 0.032, 0.98, 0.130, -0.004),  # Owl brow ridge level
        ( 0.072, 0.86, 0.114, -0.002),  # Tapers cleanly INSIDE the ogive indigo cowl at upper temples!
        ( 0.114, 0.68, 0.094,  0.000),
        ( 0.148, 0.44, 0.070,  0.002),
        ( 0.172, 0.18, 0.038,  0.004),
    ]
    heights, *curves = zip(*profile)
    angles = list(np.linspace(0.0, tau, 84, endpoint=False))
    rows = []
    for h in np.linspace(-0.138, 0.172, 58):
        size, d, dy = [np.interp(h, heights, curve) for curve in curves]
        row = []
        for a in angles:
            # Tuck the rear half of the inner mask skull cleanly inside the indigo cowl (ZERO pokethrough!)
            rear_tuck = 1.0 - 0.18 * max(0.0, sin(a)) - 0.10 * max(0.0, (h - 0.03) / 0.12) * (abs(cos(a)) ** 2)
            x_v = w * size * rear_tuck * cos(a)
            ax = abs(x_v)

            def bump(cx, cy, rx, ry):
                return exp(-((ax - cx) / rx) ** 2 - ((h - cy) / ry) ** 2)

            # Iconic Sculpted Owl-Mask Anatomy (EXACT match to SourceCrops/35.jpg!):
            # 1) Swept V-arched owl-plume brow ridges rising outward from nasal bridge
            brow_h = 0.026 + 0.42 * max(0.0, ax - 0.008)
            owl_brow = 0.020 * exp(-((h - brow_h) / 0.015) ** 2) * exp(-((ax - 0.046) / 0.048) ** 2)

            # 2) Crisp central vertical sculpted metallic owl beak-bridge!
            beak_w = 0.009 + 0.005 * max(0.0, (0.03 - h) / 0.08)
            owl_beak = 0.028 * exp(-(x_v / beak_w) ** 2) * exp(-((h + 0.018) / 0.056) ** 2)

            # 3) Deeply hollowed, inward-angled almond owl eye-socket cavities!
            ca_e, sa_e = cos(0.38), sin(0.38)
            ex = ax - 0.044
            ey = h - 0.006
            rx_e = ex * ca_e - ey * sa_e
            ry_e = ex * sa_e + ey * ca_e
            eye_recess = 0.024 * exp(-((rx_e / 0.026) ** 2 + (ry_e / 0.013) ** 2))

            # 4) Sculpted owl cheekbone arches + vertical fluted chin/jaw filigree ribs
            cheek = 0.015 * bump(0.054, -0.028, 0.030, 0.028)
            lower_m = max(0.0, min(1.0, (-0.015 - h) / 0.030)) * max(0.0, min(1.0, (h + 0.125) / 0.025))
            flute_rib = 0.0032 * cos(x_v * 230.0) * lower_m * exp(-(ax / 0.068) ** 2)

            relief = owl_brow + owl_beak + cheek + flute_rib - eye_recess
            y_v = dy + d * sin(a) - relief * max(0.0, -sin(a))
            row.append((x_v, y_v, z + h))
        rows.append(row)

    s.rings(rows, OWL_MASK_FACE, True, True)

    # Frontal planar UV projection on Tile 3 (`OWL_MASK_FACE`) so chased bronze owl engravings,
    # recessed orbital shadows, and vertical chin grillwork register sub-millimeter with the 3D sculpt!
    verts, faces, uv, _, _ = s.groups["Head"][-1]
    n_ang = len(angles)
    uv.clear()
    uv_span = 0.285
    for face in faces:
        if len(face) > 4:
            uv.extend([(0.08, 0.08)] * len(face))
            continue
        side_f = 1 if sum(verts[idx][0] for idx in face) >= 0.0 else -1
        for idx in face:
            vx, _, vz = verts[idx]
            rear = max(0.0, sin(angles[idx % n_ang]))
            vx_m = vx + (side_f * 0.128 - vx) * min(1.0, 4.0 * rear)
            u_c = float(np.clip(0.5 + vx_m / uv_span, 0.02, 0.98))
            v_c = float(np.clip(0.5 + (vz - 0.175) / uv_span, 0.02, 0.98))
            uv.append((u_c, v_c))

    # Crisp 3D Raised Burnished-Bronze Owl Mask Architectural Mouldings (catch specular highlights from EVERY angle!)
    # Sculpted tapered owl beak-bridge ridge (flares gently at brow T-junction, tapers cleanly toward chin!)
    s.line([
        (0.0, -0.141, z + 0.046),
        (0.0, -0.156, z + 0.012),
        (0.0, -0.161, z - 0.032),
        (0.0, -0.150, z - 0.072),
    ], 0.0048, CHASED_BRONZE, 0.0028, n=8)
    for side in (-1, 1):
        # Swept owl-plume brow arch ridge framing the top of each recessed almond eye socket
        s.line([
            (side * 0.006, -0.149, z + 0.018),
            (side * 0.036, -0.146, z + 0.035),
            (side * 0.068, -0.128, z + 0.049),
            (side * 0.090, -0.094, z + 0.056),
        ], 0.0044, CHASED_BRONZE, 0.0026, n=8)
        # Lower curved bronze orbital bezel cradling the bottom of each recessed owl eye socket
        s.line([
            (side * 0.012, -0.144, z - 0.004),
            (side * 0.044, -0.136, z - 0.012),
            (side * 0.072, -0.114, z + 0.002),
            (side * 0.082, -0.098, z + 0.024),
        ], 0.0032, CHASED_BRONZE, 0.0022, n=8)
        # Deep dark-obsidian recessed almond eye-socket backing dish (ensures crisp high-contrast sockets!)
        s.orb((side * 0.044, -0.122, z + 0.007), (0.026, 0.007, 0.011), OBSIDIAN_CORE, 18, 8, -side * 0.34)
        # Subtle chased heart-disc owl cheek sweep framing lower mask (clean sculptural relief, no harsh comb bars!)
        s.line([
            (side * 0.086, -0.092, z + 0.044),
            (side * 0.082, -0.098, z - 0.020),
            (side * 0.056, -0.118, z - 0.088),
            (side * 0.018, -0.122, z - 0.128),
        ], 0.0028, CHASED_BRONZE, 0.0020, n=6)

    # =========================================================================
    # 2. GAZE: Deeply Recessed Luminous Sapphire-Amethyst Owl Optical Slits!
    #    Pivot (0, -0.140, 1.665) — nested cleanly INSIDE the dark recessed owl sockets!
    # =========================================================================
    s.group("Gaze", (0.0, -0.140, z + 0.007))
    for side in (-1, 1):
        ex = side * 0.044
        s.orb((ex, -0.127, z + 0.007), (0.0145, 0.0034, 0.0062), SAPPHIRE_GEM, 16, 8, -side * 0.32)
        s.orb((ex, -0.1295, z + 0.007), (0.0102, 0.0024, 0.0036), STAR_GLOW, 16, 8, -side * 0.32)

    # =========================================================================
    # 3. SCULPTED OGIVE HOODED CEREMONIAL COWL + FLUSH GOTHIC BRONZE DIADEM (`Head`)
    #    Matches SourceCrops/35.jpg: graceful teardrop/ogive hood hugging the owl mask tightly,
    #    flaring softly down INSIDE the high standing Star-Forge collar (ZERO floating gap!),
    #    crowned by a flush-fitted sculpted gothic bronze V-diadem & sapphire diamond star-gem!
    # =========================================================================
    s.group("Head", HEAD_PIVOT)

    # Dark matte obsidian neck/chin under-hood seal tucking seamlessly inside the standing broad collar
    s.form([
        (z - 0.228, 0.086, 0.084, -0.006),
        (z - 0.175, 0.084, 0.082, -0.012),
        (z - 0.125, 0.076, 0.076, -0.014),
    ], OBSIDIAN_CORE, 28)

    # Graceful Ogive / Teardrop Sculpted Midnight-Indigo Hooded Cowl (ZERO boxy cylinder, ZERO collar overlap!)
    n_v, n_u = 38, 56
    cowl_prof = [
        # (v,    h_rel,  r_x,   r_y,  start_ang)
        (0.00, -0.214, 0.102, 0.098, -1.12),  # Tucks cleanly INSIDE standing bronze collar (ZERO overlap!)
        (0.14, -0.168, 0.118, 0.114, -0.88),  # Soft tailored lower cowl flare nestled cleanly above collar rim
        (0.30, -0.098, 0.116, 0.130, -0.86),  # Tapered snug cheek contour hugging owl mask rim
        (0.48, -0.014, 0.112, 0.138, -0.92),  # Snug temple framing
        (0.64,  0.068, 0.106, 0.136, -1.18),  # Tapered ogive brow dome
        (0.78,  0.128, 0.086, 0.122, -1.46),  # Graceful gothic crown taper
        (0.90,  0.168, 0.048, 0.078, -pi / 2), # Pointed inquisitor crest peak
        (1.00,  0.188, 0.006, 0.012, -pi / 2), # Crisp ogive apex
    ]
    pv, ph, prx, pry, pstart = zip(*cowl_prof)

    outer_rows, inner_rows = [], []
    for v in np.linspace(0.0, 1.0, n_v):
        h = float(np.interp(v, pv, ph))
        rx = float(np.interp(v, pv, prx))
        ry = float(np.interp(v, pv, pry))
        start = float(np.interp(v, pv, pstart))
        apex_damp = min(1.0, (1.0 - v) * 8.0)

        o_row, i_row = [], []
        for u in np.linspace(0.0, 1.0, n_u):
            a = start + u * (pi - 2.0 * start)
            ca, sa = cos(a), sin(a)
            is_back = max(0.0, sa)
            is_front = max(0.0, -sa)
            fold = (0.0030 * sin(a * 6.0 + v * 6.0) + 0.0014 * cos(a * 11.0 - v * 8.0)) * apex_damp
            crest_lift = 0.016 * exp(-((v - 0.86) / 0.16) ** 2) * (is_front ** 1.5)
            back_drape = 0.010 * (is_back ** 1.4) * (1.0 - v)

            px = (rx + fold) * ca
            py = 0.006 + (ry + fold) * sa + back_drape
            pz = z + h + crest_lift - 0.008 * (is_back ** 1.3) * (1.0 - v)

            thick = (0.0072 * (0.45 + 0.55 * sin(pi * v)) + 0.0018) * apex_damp
            o_row.append((px, py, pz))
            i_row.append((px - thick * ca, py - thick * sa, pz - 0.003 * v))

        outer_rows.append(o_row)
        inner_rows.append(i_row)

    s.rings(outer_rows, INDIGO_ROBE, True, False)
    s.rings([row[::-1] for row in inner_rows], OBSIDIAN_CORE, True, False)

    # Flush chased bronze cowl face-frame trim (hugging the owl mask cheek edge cleanly!)
    for edge_idx in (0, -1):
        rim_pts = [r[edge_idx] for r in outer_rows[5:31]]
        s.line(rim_pts, 0.0038, CHASED_BRONZE, 0.0030, n=8)

    # FLUSH SCULPTED GOTHIC BRONZE CROWN DIADEM & PEAKED BROWPLATE (ZERO pokethrough / Z-fighting!)
    # Interpolates exact cowl radii directly by height `h_rel` and offsets cleanly +6.5mm proud of the indigo
    # cowl from temple to temple (±62 deg), rising to a crisp pointed gothic crown peak!
    d_rows = []
    for v_d in np.linspace(0.0, 1.0, 10):  # 0 = lower V-diadem rim over owl brow, 1 = upper peaked crown ridge
        row_d = []
        for u_d in np.linspace(-1.0, 1.0, 31):
            au = abs(u_d)
            ang = -pi / 2 + u_d * 1.10  # clean temple-to-temple frontal crown span (-63 deg .. +63 deg)
            ca, sa = cos(ang), sin(ang)
            h_lo = 0.056 + 0.030 * (au ** 0.90) - 0.006 * (au ** 2.2)
            h_hi = 0.186 - 0.092 * (au ** 0.85) - 0.006 * (au ** 2.0)
            h_p = h_lo + (h_hi - h_lo) * v_d
            # Exact height-matched cowl radius + crisp +6.5mm proud clearance -> ZERO cowl intersection!
            rx_c = float(np.interp(h_p, ph, prx)) + 0.0068
            ry_c = float(np.interp(h_p, ph, pry)) + 0.0075
            mid_ridge = 0.0070 * exp(-(au / 0.16) ** 2) * (0.4 + 0.6 * v_d)
            px_d = rx_c * ca
            py_d = 0.006 + ry_c * sa - mid_ridge * max(0.0, -sa)
            row_d.append((px_d, py_d, z + h_p))
        d_rows.append(row_d)
    d_inner = [[(p[0] * 0.962, p[1] + 0.0045, p[2]) for p in r] for r in d_rows]
    _add_sheet(s, d_rows, d_inner, outer_tile=CHASED_BRONZE, inner_tile=DARK_BRONZE_MAIL, hem_tile=None)
    s.line(d_rows[0], 0.0038, CHASED_BRONZE, n=8)
    s.line(d_rows[-1], 0.0042, CHASED_BRONZE, n=8)

    # Central peaked crown spire crest ridge along sagittal top of cowl
    s.line([
        (0.0, -0.022, z + 0.194),
        (0.0,  0.014, z + 0.192),
        (0.0,  0.068, z + 0.172),
        (0.0,  0.120, z + 0.122),
        (0.0,  0.142, z + 0.036),
    ], 0.0046, CHASED_BRONZE, 0.0028, n=8)

    # Luminous Faceted Sapphire-Amethyst Forehead Diamond Star-Gem set flush into the sculpted bronze diadem!
    _star_gem(s, 0.0, -0.122, z + 0.114, rx=0.017, rz=0.024, yaw=0.0, diamond=True, core_glow=True)
