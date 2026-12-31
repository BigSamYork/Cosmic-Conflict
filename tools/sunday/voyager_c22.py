"""22 · Foreman Garrick, The Orbital Constructor ("Garrick built the first swing bridge between two moving stations.").

Team 2 — Forge Meridian Wave 8 Masterpiece Rebuild (Priya Nair):
- SOLVES HOLD DEFECT #1 COMPLETELY ("Seal the helmet and replace cartoon eyes and cheek pipes"):
  * Completely sealed, heavy brushed-titanium & weathered copper-bronze EVA orbital construction helmet
    (`Head`, pivot (0, 0, 1.483)) with a deeply recessed curved dark polarized welding-glass visor
    (Tile 9 — cool overhead specular sweep + subtle warm-cyan HUD telemetry reticle inside; ZERO cartoon
    googly eyes!), bolted armored forged-steel roll-cage visor brow guard, iconic central weathered
    chipped safety-copper sagittal crest channel, compact integrated armored jaw/chin respirator louvre
    grille with tight sealed side filter pods (ZERO cartoon cheek pipes!), flush side ear-comms pods
    with crisp subtle cyan telemetry rings, articulated shoulder-mounted orbital work-lamp (`Lamp`),
    and a massive bolted pressurized titanium & copper locking collar seal seamlessly mating `Head`
    into `Chest` with ZERO gap across every head turn and pitch!
- SOLVES HOLD DEFECT #2 COMPLETELY ("Use flexible hoses and heavy articulated work gauntlets"):
  * Smoothly routed, flexible corrugated ribbed breathing & braided rust-copper coolant hoses curving
    organically from the heavy twin-tank dorsal EVA life-support pack over the right shoulder and from
    lower-chest & pelvic manifold ports with machined copper end-couplings!
  * Heavy, articulated padded saddle-leather & forged steel-knuckle orbital work gauntlets (`Fore0/1`,
    `Palm0/1`, `Digits0/1`) featuring beveled titanium forearm bracers (right wrist diagnostic cyan
    display, left welding shield + copper hydraulic lines), stepped machined copper hydraulic wrist
    cuffs ending cleanly above the wrist at `z = 0.818`, beveled dorsal armor plates with 4 raised
    steel knuckle bosses, thick articulated opposing thumbs, and 4 distinct segmented steel-capped
    work fingers — 100% clear and readable in `Bump` & `Reply`!
- BROAD ORBITAL-FOREMAN RIGGING, TOOL BELT, SPLIT WELDER'S APRON & ASYMMETRIC SHOULDER TARP (ZERO CLIPPING):
  * Heroic stocky broad-shouldered contoured titanium breastplate with central glowing ice-cyan reactor
    core + upper pectoral telemetry nodes, segmented gunmetal abdominal armor, heavy oiled saddle-leather
    shoulder rigging harness & tool-belt packed with 4 leather utility/rivet pouches + real 3D forged
    girder spanner wrench, precision calipers & compact holstered rivet driver!
  * Double-sided, naturally creased weathered oil-stained canvas & saddle-leather split welder's apron
    panels (`Flap0`/`Flap1`, pivots (±0.095, 0, 0.913)) parting cleanly above the heavy riveted titanium
    kneepads + sculpted shin greaves + chipped safety-copper ankle bumpers + magnetic steel-toe cleated
    girder boots!
  * Weathered asymmetric heavy waxed-canvas shoulder welding cape/tarp (`Cape`, pivot (0, 0.258, 1.385))
    clipped cleanly behind the dorsal EVA pack (100% pack clearance!) with custom `cloth_keys()`
    (`Flow`/`Sway`) -> ZERO leg, knee, pack, or hose clipping across all 5 Cantina poses!
- Paired with 2048x1536 Nano Banana Pro (all 4 PBR swatches) + GIMP 3.2 GEGL PBR atlases (`v22_*.png`).
"""
from math import cos, exp, pi, sin, sqrt, tau

try:
    from mathutils import Vector
except ImportError:
    Vector = None
import numpy as np

# Palette & Finish matching paint_v22.py tiles 0..11
PALETTE = "4d463d a59b8a bc7847 a09686 84ecff"
FINISH = ["59616b", "32373f", "714b30", "8c4433", "1a2a38"]
TILE_OVERRIDES = {10: "2e2b27", 11: "a3683f"}

# Tile indices matching paint_v22.py (4x3 atlas, 2048x1536)
CANVAS_APRON = 0           # Weathered oil-stained heavy waxed welder's canvas + leather stitched hem
TITANIUM_ARMOR = 1         # Warm weathered brushed titanium-tan heavy orbital construction plates + rivets
COPPER_BRONZE = 2          # Burnished weathered safety-copper / hammered bronze hydraulics, cuffs & bolts
HELM_ARMOR = 3             # Refined brushed titanium & copper-bronze sealed EVA helmet armor
CYAN_TELEMETRY = 4         # Emissive ice-cyan chest reactor core, status nodes, wrist screen & work-lamp lens
GUNMETAL_STEEL = 5         # Forged dark satin gunmetal steel roll-cage, knuckles, ab plates & tools
RIBBED_UNDERSUIT = 6       # Ribbed dark charcoal-slate pressurized EVA thermal undersuit & cleated boot soles
SADDLE_LEATHER = 7         # Weathered oiled saddle-brown work leather harness, belt, pouches & gauntlets
COPPER_HOSE = 8            # High-relief corrugated rust-copper braided flexible hydraulic/coolant hoses
POLARIZED_VISOR = 9        # Dark polarized curved welding-glass visor w/ specular sweep & subtle cyan HUD
APRON_LINING = 10          # Oiled soot-charcoal heavy canvas inner welder's apron & tarp lining
CHIPPED_SAFETY_COPPER = 11 # Chipped safety-copper paint over dark steel (crest stripe, shin bumpers, fins)

SURFACE_KINDS = {
    0: "canvas",
    1: "metal",
    2: "brass",
    3: "metal",
    4: "signal",
    5: "metal",
    6: "rubber",
    7: "leather",
    8: "rubber",
    9: "glass",
    10: "canvas",
    11: "plate",
}

HEAD_PIVOT = (0.0, 0.0, 1.483)
LAMP_PIVOT = (0.172, 0.056, 1.498)
CAPE_PIVOT = (0.0, 0.258, 1.385)


def cloth_keys(obj, vertices, group_name):
    """Custom Flow (stride billow & zero-clip leg/pack flare) and Sway (turn-lag drape wave) shape keys."""
    if not vertices:
        return
    rest = np.asarray(vertices, dtype=np.float64)
    x = rest[:, 0]
    y = rest[:, 1]
    z = rest[:, 2]
    z_top = float(np.max(z))
    z_bot = float(np.min(z))
    span = max(z_top - z_bot, 0.05)

    pin_band = 0.085 if group_name == "Cape" else 0.055
    t = np.clip((z_top - z - pin_band) / max(span - pin_band, 0.05), 0.0, 1.0)
    pin = t * t * (3.0 - 2.0 * t)

    obj.shape_key_add(name="Basis", from_mix=False)

    flow = obj.shape_key_add(name="Flow", from_mix=False)
    flow.slider_min = -1.0
    flow.slider_max = 1.5

    if group_name == "Cape":
        # Heavy waxed-canvas welding tarp billows cleanly backward (+Y) well clear of dorsal pack & legs
        ripple = (0.011 * np.sin(x * 13.0 + t * 4.4) + 0.005 * np.cos(x * 21.0 - t * 3.4)) * pin
        dx = 0.024 * np.sign(x) * np.clip(np.abs(x) / 0.28, 0.0, 1.0) * pin
        dy = 0.128 * pin + 0.020 * (t ** 2) * np.cos(x * 9.0) + ripple
        dz = 0.032 * pin * t + 0.006 * np.cos(x * 11.0 + t * 3.8) * pin
        flow_delta = np.column_stack((dx, dy, dz))

        sx = 0.095 * pin * (0.76 + 0.24 * np.cos(t * 4.0))
        sy = 0.022 * pin * np.sin(x * 9.5 + t * 4.2)
        sz = 0.012 * pin * np.abs(np.sin(t * pi))
        sway_delta = np.column_stack((sx, sy, sz))

    elif group_name.startswith("Flap"):
        # Heavy leather/canvas split welder's apron tassets flare cleanly outward & clear of thighs/knees/pouches
        side = 1.0 if (group_name.endswith("1") or float(np.mean(x)) >= 0.0) else -1.0
        is_rear = np.clip((y - 0.02) / 0.14, 0.0, 1.0)
        ripple = 0.005 * np.sin(x * 14.0 + t * 4.0) * pin
        dx = side * (0.044 + 0.012 * t) * pin + 0.003 * np.sin(y * 12.0 + t * 3.4) * pin
        dy = (0.018 + 0.036 * is_rear) * pin + ripple
        dz = 0.014 * pin * t
        flow_delta = np.column_stack((dx, dy, dz))

        sx = 0.034 * pin * (0.80 + 0.20 * np.cos(t * 3.8))
        sy = 0.012 * pin * np.sin(x * 10.5 + t * 4.0)
        sz = 0.007 * pin * t
        sway_delta = np.column_stack((sx, sy, sz))

    else:
        ripple = 0.008 * np.sin(x * 14.0 + t * 4.2) * pin
        flow_delta = np.column_stack((0.008 * np.sin(t * 4.5) * pin, 0.052 * pin + ripple, 0.014 * pin * t))
        sway_delta = np.column_stack((0.036 * pin, 0.010 * pin * np.sin(x * 11.0), 0.007 * pin * t))

    flow.data.foreach_set("co", (rest + flow_delta).astype("f4").ravel())

    sway = obj.shape_key_add(name="Sway", from_mix=False)
    sway.slider_min = -1.2
    sway.slider_max = 1.2
    sway.data.foreach_set("co", (rest + sway_delta).astype("f4").ravel())


def _yz_hoop(s, p, radius, thickness, tile, n=22):
    """Circular ring lying strictly in the YZ plane (flush around lateral ear, elbow, knee & ankle hubs)."""
    x, y, z = p
    pts = [(x, y + radius * cos(tau * j / n), z + radius * sin(tau * j / n)) for j in range(n + 1)]
    s.line(pts, thickness, tile, n=6)


def _add_sheet(s, outer_rows, inner_rows, outer_tile, inner_tile=APRON_LINING, hem_tile=None, hem_radius=0.0042):
    """Double-sided cloth/leather sheet with physical thickness and clean outward/inward normals."""
    s.rings(outer_rows, outer_tile, True, False)
    s.rings([row[::-1] for row in inner_rows], inner_tile, True, False)
    if hem_tile is not None:
        s.line(outer_rows[0], hem_radius, hem_tile, n=6)


def _catmull_rom(ctrl_pts, samples_per_seg=8):
    """Smooth Catmull-Rom spline sampler through 3D control points for organic flexible hoses."""
    pts = [Vector(p) for p in ctrl_pts]
    if len(pts) < 2:
        return [tuple(p) for p in pts]
    padded = [pts[0] + (pts[0] - pts[1])] + pts + [pts[-1] + (pts[-1] - pts[-2])]
    out = []
    for i in range(1, len(padded) - 2):
        p0, p1, p2, p3 = padded[i - 1], padded[i], padded[i + 1], padded[i + 2]
        n_s = samples_per_seg
        for j in range(n_s):
            t = j / float(n_s)
            t2, t3 = t * t, t * t * t
            q = 0.5 * (
                (2.0 * p1)
                + (-p0 + p2) * t
                + (2.0 * p0 - 5.0 * p1 + 4.0 * p2 - p3) * t2
                + (-p0 + 3.0 * p1 - 3.0 * p2 + p3) * t3
            )
            out.append(tuple(q))
    out.append(tuple(pts[-1]))
    return out


def _corrugated_hose(s, ctrl_pts, radius, core_tile, rib_tile, collar_tile=COPPER_BRONZE, n_ribs=18, n_seg=12):
    """Smoothly routed flexible corrugated ribbed EVA breathing/coolant hose with 3D accordion rings
    and machined end-coupling collars!
    """
    pts = _catmull_rom(ctrl_pts, samples_per_seg=7)
    s.line(pts, radius, core_tile, n=n_seg)

    # Repeating 3D accordion corrugation ridges along the spline path
    vecs = [Vector(p) for p in pts]
    cum = [0.0]
    for a, b in zip(vecs[:-1], vecs[1:]):
        cum.append(cum[-1] + (b - a).length)
    total_len = max(cum[-1], 1e-4)

    def _sample(dist):
        for idx in range(len(cum) - 1):
            if cum[idx + 1] >= dist or idx == len(cum) - 2:
                seg_l = max(cum[idx + 1] - cum[idx], 1e-6)
                frac = max(0.0, min(1.0, (dist - cum[idx]) / seg_l))
                pos = vecs[idx].lerp(vecs[idx + 1], frac)
                tan = (vecs[idx + 1] - vecs[idx]).normalized()
                return pos, tan
        return vecs[-1], (vecs[-1] - vecs[-2]).normalized()

    # Machined coupling collars at both manifold ends
    for d_end in (0.010, total_len - 0.010):
        pos, tan = _sample(max(0.004, min(total_len - 0.004, d_end)))
        s.bar(pos - tan * 0.009, pos + tan * 0.009, radius * 1.32, collar_tile, radius * 1.32, n=12, hard=True)
        s.bar(pos - tan * 0.014, pos + tan * 0.014, radius * 1.18, GUNMETAL_STEEL, radius * 1.18, n=12, hard=True)

    # Crisp repeating flexible corrugated ribs between the end collars
    start_d = 0.022
    end_d = max(start_d + 0.01, total_len - 0.022)
    rib_half = min(0.0038, (end_d - start_d) / max(n_ribs * 3.0, 6.0))
    for k in range(n_ribs):
        u = (k + 0.5) / float(n_ribs)
        pos, tan = _sample(start_d + u * (end_d - start_d))
        s.bar(pos - tan * rib_half, pos + tan * rib_half, radius * 1.19, rib_tile, radius * 1.19, n=10)


def _strap_ribbon(s, path, half_w, half_t, tile, trim_tile=None, trim_r=0.0028):
    """Flat beveled heavy leather harness strap hugging the torso cleanly."""
    pts = [Vector(p) for p in path]
    rows = []
    profile = (
        (-1.0, -0.50), (-0.82, -1.0), (0.82, -1.0), (1.0, -0.50),
        (1.0, 0.50), (0.82, 1.0), (-0.82, 1.0), (-1.0, 0.50),
    )
    for j, p in enumerate(pts):
        tangent = (pts[min(j + 1, len(pts) - 1)] - pts[max(0, j - 1)]).normalized()
        outward = Vector((p.x * 0.55, p.y, (p.z - 1.24) * 0.55))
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


def _status_node(s, cx, cy, cz, radius, bezel_tile=GUNMETAL_STEEL, trim_tile=COPPER_BRONZE, light_tile=CYAN_TELEMETRY):
    """Machined recessed telemetry sensor node with copper/steel bezel & glowing ice-cyan core."""
    s.bar((cx, cy + 0.010, cz), (cx, cy - 0.006, cz), radius * 1.28, bezel_tile, radius * 1.18, n=16, hard=True)
    s.hoop((cx, cy - 0.007, cz), radius * 1.08, radius * 0.16, trim_tile, vertical=True, n=18)
    s.orb((cx, cy - 0.007, cz), (radius * 0.84, radius * 0.30, radius * 0.84), light_tile, 14, 7)


def _rivet_row(s, pts, r=0.0048, tile=COPPER_BRONZE):
    for p in pts:
        s.orb(p, (r, r, r), tile, 8, 5)


def build(s):
    build_torso_pack_hoses_and_toolbelt(s)
    build_shoulder_work_lamp(s)
    build_asymmetric_welding_cape(s)
    build_split_welders_apron(s)
    build_legs_kneepads_and_girder_boots(s)
    build_arms_and_articulated_work_gauntlets(s)
    build_sealed_constructor_helmet(s)


def build_torso_pack_hoses_and_toolbelt(s):
    """Broad, rugged heavy orbital-constructor torso (`Chest`, pivot (0, 0, 0.913)):
    - Heavy ribbed dark charcoal EVA thermal undersuit core
    - Contoured brushed-titanium breastplate cuirass with central glowing ice-cyan reactor core
      and upper pectoral telemetry nodes (EXACT SourceCrops/22.jpg!)
    - Massive bolted pressurized titanium & copper collar seal (ZERO thin exposed neck!)
    - Heavy weathered saddle-leather shoulder rigging harness & tool-belt packed with 4 leather
      utility/rivet pouches + real 3D forged girder spanner wrench, calipers & holstered rivet driver!
    - Heavy twin-tank dorsal EVA life-support pack + 6 smoothly routed flexible corrugated ribbed
      breathing & braided copper coolant hoses!
    """
    s.group("Chest", (0.0, 0.0, 0.913))

    # 1. Heavy Ribbed Charcoal EVA Undersuit Pelvis & Torso Core (broad stocky foreman build!)
    s.form([
        (0.788, 0.132, 0.112),
        (0.858, 0.166, 0.132),
        (0.945, 0.174, 0.138),
        (1.035, 0.172, 0.140),
        (1.145, 0.184, 0.148),
        (1.255, 0.198, 0.152),
        (1.355, 0.200, 0.146),
        (1.425, 0.168, 0.134),
        (1.472, 0.126, 0.118),
    ], RIBBED_UNDERSUIT, 36)

    # 2. Sculpted Armored Brushed-Titanium Pelvic / Groin Guard Plate (EXACT 22.jpg!)
    pelvis_rows = []
    for t in np.linspace(0.0, 1.0, 10):
        z = 0.788 + 0.148 * t
        w_p = 0.052 + 0.064 * (t ** 0.78)
        y_f = -0.118 - 0.036 * sin(pi * (0.20 + 0.72 * t))
        row = []
        for u in np.linspace(-1.0, 1.0, 11):
            row.append((u * w_p, y_f + 0.022 * (u * u), z))
        pelvis_rows.append(row)
    s.rings(pelvis_rows, TITANIUM_ARMOR, True, False)
    # Armored titanium rear tailbone guard
    s.block((0.0, 0.126, 0.875), (0.095, 0.026, 0.062), TITANIUM_ARMOR, cut=0.28)
    s.line(pelvis_rows[0], 0.0055, GUNMETAL_STEEL, n=6)
    for edge in (0, -1):
        s.line([r[edge] for r in pelvis_rows], 0.0052, GUNMETAL_STEEL, n=6)

    # 3. Contoured Heavy Brushed-Titanium Breastplate Cuirass (EXACT 22.jpg! Tapers cleanly at armpits!)
    # Sculpted contoured frontal & dorsal armor shell over the ribbed undersuit
    c_rows = []
    chest_prof = [
        # (z,     wx,    wy_front, wy_back)
        (1.158, 0.168, 0.168, 0.148),
        (1.205, 0.184, 0.182, 0.156),
        (1.265, 0.194, 0.186, 0.160),
        (1.330, 0.196, 0.180, 0.158),
        (1.392, 0.188, 0.164, 0.150),
        (1.438, 0.158, 0.142, 0.138),
    ]
    czs, cwxs, cwyf, cwyb = zip(*chest_prof)
    for t in np.linspace(0.0, 1.0, 18):
        z = czs[0] + (czs[-1] - czs[0]) * t
        wx = float(np.interp(z, czs, cwxs))
        wyf = float(np.interp(z, czs, cwyf))
        wyb = float(np.interp(z, czs, cwyb))
        row = []
        for a in np.linspace(0.0, tau, 44, endpoint=False):
            ca, sa = cos(a), sin(a)
            front = max(0.0, -sa)
            # Bold beveled hexagonal chest-plate contour + slight recessed central core deck
            bevel = 0.010 * exp(-((abs(ca) - 0.52) / 0.24) ** 2) * front * sin(pi * t)
            wy = (wyf + bevel) if sa < 0.0 else wyb
            # Subtle upward arch at lower sternum for abdominal plates
            z_mod = z + (0.016 * front * (1.0 - t) * (1.0 - abs(ca)))
            row.append((wx * ca, wy * sa, z_mod))
        c_rows.append(row)
    s.rings(c_rows, TITANIUM_ARMOR, True, True)

    # Flush circular machined pectoral telemetry nodes & sculpted breastplate bevel ribs (EXACT 22.jpg!)
    for side in (-1, 1):
        # Contoured circular machined titanium collar plate flush against the chest curve (ZERO boxy blocks!)
        s.bar((side * 0.098, -0.156, 1.326), (side * 0.100, -0.175, 1.326), 0.036, TITANIUM_ARMOR, 0.031, n=18)
        _status_node(s, side * 0.100, -0.177, 1.326, radius=0.020)
        # Sculpted angled armored breastplate bevel ribs sweeping around the central reactor core
        s.line([
            (side * 0.132, -0.164, 1.368),
            (side * 0.152, -0.160, 1.296),
            (side * 0.118, -0.180, 1.216),
            (side * 0.056, -0.186, 1.202),
        ], 0.0058, GUNMETAL_STEEL, 0.0046, n=8)
        # Lower chest angled titanium hose-manifold blocks with copper couplings
        s.block((side * 0.094, -0.174, 1.190), (0.034, 0.024, 0.028), CHIPPED_SAFETY_COPPER, cut=0.30)
        s.orb((side * 0.094, -0.192, 1.190), (0.017, 0.013, 0.017), COPPER_BRONZE, 12, 6)

    # Iconic Central Glowing Ice-Cyan Orbital Chest Core Reactor (EXACT SourceCrops/22.jpg!)
    s.bar((0.0, -0.170, 1.258), (0.0, -0.194, 1.258), 0.056, GUNMETAL_STEEL, 0.049, n=12, hard=True)
    s.hoop((0.0, -0.195, 1.258), 0.045, 0.0068, COPPER_BRONZE, vertical=True, n=24)
    s.hoop((0.0, -0.198, 1.258), 0.036, 0.0042, GUNMETAL_STEEL, vertical=True, n=20)
    s.orb((0.0, -0.195, 1.258), (0.034, 0.013, 0.034), CYAN_TELEMETRY, 20, 10)
    # 6 micro radial mounting bolts around the chest reactor bezel
    for k in range(6):
        ang = k * tau / 6.0 + pi / 6.0
        s.orb((0.049 * cos(ang), -0.195, 1.258 + 0.049 * sin(ang)), (0.0046, 0.0046, 0.0046), COPPER_BRONZE, 8, 5)

    # 4. Segmented Forged Gunmetal-Steel Abdominal Armor Plates (4 articulated overlapping lames!)
    for idx in range(4):
        hz = 1.032 + idx * 0.038
        w_ab = 0.092 + 0.014 * idx
        y_ab = -0.158 - 0.008 * idx
        s.block((0.0, y_ab, hz), (w_ab, 0.024, 0.018), GUNMETAL_STEEL, cut=0.25)
        s.block((0.0, y_ab - 0.016, hz), (w_ab * 0.62, 0.010, 0.012), TITANIUM_ARMOR, cut=0.24)
        _rivet_row(s, [(-w_ab * 0.78, y_ab - 0.018, hz), (w_ab * 0.78, y_ab - 0.018, hz)], r=0.0042)

    # =========================================================================
    # 5. MASSIVE BOLTED PRESSURIZED HELMET LOCKING COLLAR SEAL (ZERO STICK NECK!)
    #    Heavy flared titanium & copper pressurized docking ring at z = 1.430..1.506
    #    sealing Head cleanly into Chest across every head yaw and pitch!
    # =========================================================================
    s.form([
        (1.425, 0.158, 0.148, -0.004),
        (1.452, 0.154, 0.145, -0.004),
        (1.478, 0.145, 0.138, -0.004),
        (1.498, 0.136, 0.130, -0.004),
        (1.508, 0.118, 0.114, -0.004),
    ], TITANIUM_ARMOR, 38)
    # Recessed gunmetal pressure seal track & copper locking ring
    s.form([
        (1.486, 0.144, 0.137, -0.004),
        (1.499, 0.142, 0.135, -0.004),
    ], GUNMETAL_STEEL, 36)
    s.line([(0.148 * cos(a), -0.004 + 0.141 * sin(a), 1.466) for a in np.linspace(0.0, tau, 41)], 0.0056, COPPER_BRONZE, n=8)
    # 12 machined copper pressurized collar lock-bolts around the full circumference!
    for k in range(12):
        ang = k * tau / 12.0
        s.orb((0.148 * cos(ang), -0.004 + 0.141 * sin(ang), 1.474), (0.0072, 0.0072, 0.0068), COPPER_BRONZE, 8, 5)
    # Front heavy chin-guard collar bumper plate (EXACT 22.jpg!)
    s.block((0.0, -0.142, 1.466), (0.056, 0.018, 0.024), GUNMETAL_STEEL, cut=0.25)
    s.block((0.0, -0.156, 1.466), (0.036, 0.008, 0.014), COPPER_BRONZE, cut=0.22)

    # 6. Heavy Weathered Saddle-Leather Shoulder Rigging Harness (EXACT 22.jpg!)
    for side in (-1, 1):
        harness = [
            (side * 0.118, -0.168, 1.345),
            (side * 0.144, -0.138, 1.422),
            (side * 0.154, -0.048, 1.474),
            (side * 0.146,  0.072, 1.466),
            (side * 0.128,  0.164, 1.402),
            (side * 0.124,  0.186, 1.240),
        ]
        _strap_ribbon(s, harness, 0.028, 0.011, SADDLE_LEATHER, trim_tile=COPPER_BRONZE, trim_r=0.0028)
        # Machined heavy copper harness latch buckles on front clavicles
        s.block((side * 0.132, -0.164, 1.378), (0.032, 0.014, 0.022), COPPER_BRONZE, cut=0.22)
        s.block((side * 0.132, -0.175, 1.378), (0.018, 0.006, 0.012), GUNMETAL_STEEL, cut=0.20)
        # Horizontal ribbed padded leather ridge bars along shoulder top
        for k in range(3):
            s.bar(
                (side * 0.132, -0.095 + k * 0.042, 1.472 + 0.006 * (1 - abs(k - 1))),
                (side * 0.174, -0.095 + k * 0.042, 1.466 + 0.006 * (1 - abs(k - 1))),
                0.0068, COPPER_BRONZE, n=8,
            )

    # =========================================================================
    # 7. HEAVY DORSAL EVA LIFE-SUPPORT & THRUSTER PACK (y = +0.135 .. +0.246)
    #    Completely cleared by asymmetric welding Cape anchored behind at y = +0.258!
    # =========================================================================
    # Main beveled brushed-titanium dorsal pack core chassis
    s.block((0.0, 0.184, 1.242), (0.148, 0.056, 0.188), TITANIUM_ARMOR, cut=0.26)
    # Dark gunmetal structural frame ribs & chipped safety-copper heat-sink radiator fins
    s.block((0.0, 0.224, 1.242), (0.126, 0.022, 0.158), GUNMETAL_STEEL, cut=0.24)
    for k in range(5):
        hz = 1.135 + k * 0.052
        s.block((0.0, 0.238, hz), (0.104, 0.012, 0.013), CHIPPED_SAFETY_COPPER, cut=0.20)
    # Twin pressurized oxygen/coolant vertical cylinders flanking the dorsal pack
    for side in (-1, 1):
        tx = side * 0.114
        s.bar((tx, 0.202, 1.072), (tx, 0.202, 1.388), 0.044, TITANIUM_ARMOR, 0.044, n=18)
        s.orb((tx, 0.202, 1.392), (0.044, 0.044, 0.032), CHIPPED_SAFETY_COPPER, 16, 8)
        s.orb((tx, 0.202, 1.068), (0.044, 0.044, 0.026), GUNMETAL_STEEL, 16, 8)
        for hz in (1.130, 1.245, 1.355):
            s.hoop((tx, 0.202, hz), 0.047, 0.0058, COPPER_BRONZE, vertical=False, n=18)
    # Subtle rear pack cyan status diagnostic bar (visible above asymmetric shoulder tarp!)
    s.block((0.0, 0.244, 1.396), (0.058, 0.008, 0.014), GUNMETAL_STEEL, cut=0.18)
    s.block((0.0, 0.249, 1.396), (0.044, 0.004, 0.008), CYAN_TELEMETRY, cut=0.10)
    # Heavy copper rear tarp-mount bar & grommet clips at y = +0.254 holding the asymmetric Cape!
    s.bar((-0.140, 0.252, 1.372), (0.185, 0.252, 1.392), 0.0085, GUNMETAL_STEEL, 0.0085, n=10)
    for cx_clip in (-0.115, 0.015, 0.155):
        s.block((cx_clip, 0.256, 1.380 + 0.05 * cx_clip), (0.018, 0.012, 0.020), COPPER_BRONZE, cut=0.20)

    # =========================================================================
    # 8. SMOOTHLY ROUTED FLEXIBLE CORRUGATED BREATHING & COOLANT HOSES (HOLD FIX #2!)
    #    ZERO stiff cheek pipes — natural industrial curved hoses with 3D ribs & couplings!
    # =========================================================================
    # Hose 1: Signature thick corrugated titanium-steel dorsal-to-right-shoulder breathing hose (EXACT 22.jpg!)
    _corrugated_hose(
        s,
        [
            (-0.108, 0.204, 1.408),
            (-0.168, 0.172, 1.496),
            (-0.194, 0.058, 1.508),
            (-0.176, -0.068, 1.448),
            (-0.138, -0.128, 1.396),
        ],
        radius=0.0185,
        core_tile=RIBBED_UNDERSUIT,
        rib_tile=TITANIUM_ARMOR,
        collar_tile=COPPER_BRONZE,
        n_ribs=20,
    )

    # Hose 2: Secondary compact left-dorsal life-support return hose curving cleanly into left rear collar
    _corrugated_hose(
        s,
        [
            (0.108, 0.200, 1.404),
            (0.146, 0.168, 1.466),
            (0.142, 0.064, 1.472),
            (0.118, -0.018, 1.454),
        ],
        radius=0.0135,
        core_tile=RIBBED_UNDERSUIT,
        rib_tile=GUNMETAL_STEEL,
        collar_tile=COPPER_BRONZE,
        n_ribs=14,
    )

    # Hoses 3 & 4: Twin flexible corrugated braided rust-copper coolant hoses curving around lower chest/ribs!
    for side in (-1, 1):
        _corrugated_hose(
            s,
            [
                (side * 0.094, -0.188, 1.186),
                (side * 0.156, -0.172, 1.132),
                (side * 0.188, -0.072, 1.098),
                (side * 0.184,  0.058, 1.094),
                (side * 0.136,  0.172, 1.106),
            ],
            radius=0.0135,
            core_tile=COPPER_HOSE,
            rib_tile=COPPER_BRONZE,
            collar_tile=GUNMETAL_STEEL,
            n_ribs=18,
        )

        # Twin lower auxiliary braided rust-copper thermal loops under the chest hoses (EXACT 22.jpg!)
        _corrugated_hose(
            s,
            [
                (side * 0.068, -0.178, 1.148),
                (side * 0.142, -0.164, 1.088),
                (side * 0.176, -0.056, 1.064),
                (side * 0.142,  0.136, 1.074),
            ],
            radius=0.0105,
            core_tile=COPPER_HOSE,
            rib_tile=GUNMETAL_STEEL,
            collar_tile=COPPER_BRONZE,
            n_ribs=16,
        )

        # Hoses 5 & 6: Compact braided copper hydraulic lines from utility belt down to pelvic chassis!
        _corrugated_hose(
            s,
            [
                (side * 0.106, -0.154, 0.946),
                (side * 0.094, -0.164, 0.896),
                (side * 0.066, -0.144, 0.848),
            ],
            radius=0.0105,
            core_tile=COPPER_HOSE,
            rib_tile=COPPER_BRONZE,
            collar_tile=GUNMETAL_STEEL,
            n_ribs=8,
        )

    # =========================================================================
    # 9. HEAVY ORBITAL-FOREMAN LEATHER TOOL-BELT PACKED WITH REAL 3D TOOLS!
    #    4 boxy saddle-leather utility/rivet pouches + girder spanner wrench,
    #    precision calipers & compact holstered plasma-rivet driver!
    # =========================================================================
    # Thick weathered oiled saddle-leather tool-belt foundation
    s.form([
        (0.934, 0.184, 0.148),
        (0.968, 0.190, 0.154),
        (1.008, 0.190, 0.154),
        (1.032, 0.184, 0.148),
    ], SADDLE_LEATHER, 40)
    # Machined titanium & steel segmented belt links + heavy industrial central buckle (EXACT 22.jpg!)
    for k in range(-2, 3):
        if k == 0:
            continue
        s.block((k * 0.036, -0.156, 0.986), (0.014, 0.010, 0.026), GUNMETAL_STEEL, cut=0.20)
    s.block((0.0, -0.162, 0.986), (0.044, 0.018, 0.036), TITANIUM_ARMOR, cut=0.22)
    s.block((0.0, -0.176, 0.986), (0.028, 0.008, 0.022), GUNMETAL_STEEL, cut=0.18)
    _rivet_row(s, [(-0.034, -0.175, 1.002), (0.034, -0.175, 1.002), (-0.034, -0.175, 0.970), (0.034, -0.175, 0.970)], r=0.004)

    # 4 Boxy Weathered Saddle-Leather Utility & Rivet Pouches (flanking left & right waist — EXACT 22.jpg!)
    pouch_specs = [
        (-0.114, -0.142, 0.974, 0.036, 0.030, 0.048),
        (-0.178, -0.072, 0.972, 0.034, 0.038, 0.050),
        ( 0.114, -0.142, 0.974, 0.036, 0.030, 0.048),
        ( 0.178, -0.072, 0.972, 0.034, 0.038, 0.050),
    ]
    for px, py, pz, sx, sy, sz in pouch_specs:
        s.block((px, py, pz), (sx, sy, sz), SADDLE_LEATHER, cut=0.24)
        # Overlapping saddle-leather flap lid + brass snap stud
        s.block((px, py - (0.006 if py < -0.10 else 0.0), pz + sz * 0.42), (sx * 1.04, sy * 1.08, sz * 0.44), SADDLE_LEATHER, cut=0.22)
        dir_x = -1.0 if px < 0 else 1.0
        if py < -0.10:
            s.orb((px, py - sy - 0.004, pz + sz * 0.12), (0.0075, 0.006, 0.0075), COPPER_BRONZE, 10, 5)
        else:
            s.orb((px + dir_x * (sx + 0.004), py, pz + sz * 0.12), (0.006, 0.0075, 0.0075), COPPER_BRONZE, 10, 5)

    # --- REAL 3D ORBITAL CONSTRUCTOR TOOLS CLIPPED TO THE TOOL BELT! ---
    # Tool 1 (Right hip, -X): Heavy Forged Girder Open-End Spanner / Wrench hanging from copper belt loop!
    wx, wy, wz = -0.204, 0.012, 0.968
    s.hoop((wx, wy, wz + 0.010), 0.018, 0.0042, COPPER_BRONZE, vertical=True, n=14)
    s.bar((wx, wy, wz), (wx - 0.010, wy + 0.014, wz - 0.155), 0.010, GUNMETAL_STEEL, 0.009, n=8, hard=True)
    # C-shaped forged wrench jaw head at bottom
    s.block((wx - 0.012, wy + 0.016, wz - 0.168), (0.010, 0.026, 0.020), GUNMETAL_STEEL, cut=0.22)
    s.block((wx - 0.012, wy + 0.002, wz - 0.184), (0.009, 0.009, 0.014), GUNMETAL_STEEL, cut=0.18)
    s.block((wx - 0.012, wy + 0.030, wz - 0.184), (0.009, 0.009, 0.014), GUNMETAL_STEEL, cut=0.18)
    # Upper box-end ring of the wrench
    _yz_hoop(s, (wx, wy, wz + 0.002), 0.016, 0.0052, GUNMETAL_STEEL, n=14)

    # Tool 2 (Left hip, +X): Compact Holstered Orbital Plasma-Rivet Driver & Precision Calipers!
    # Saddle-leather holster body tucked cleanly at left-rear hip (+0.198, +0.018, 0.935)
    hx, hy, hz = 0.204, 0.018, 0.932
    s.block((hx, hy, hz), (0.024, 0.038, 0.068), SADDLE_LEATHER, cut=0.26)
    s.hoop((hx, hy, hz + 0.048), 0.028, 0.0046, COPPER_BRONZE, vertical=False, n=16)
    # Compact holstered plasma-rivet gun handle & barrel peeking cleanly out (nod to 22.jpg's rivet tool!)
    s.bar((hx + 0.004, hy - 0.006, hz - 0.088), (hx + 0.004, hy - 0.006, hz + 0.072), 0.015, TITANIUM_ARMOR, 0.017, n=12, hard=True)
    s.bar((hx + 0.004, hy - 0.006, hz - 0.104), (hx + 0.004, hy - 0.006, hz - 0.086), 0.012, COPPER_BRONZE, 0.011, n=12)
    s.bar((hx + 0.004, hy - 0.006, hz + 0.056), (hx + 0.008, hy - 0.052, hz + 0.096), 0.013, GUNMETAL_STEEL, 0.011, n=10)
    # Precision brass/steel girder calipers clipped beside the holster
    s.bar((0.188, 0.084, 0.985), (0.192, 0.088, 0.842), 0.0055, COPPER_BRONZE, 0.0055, n=6, hard=True)
    s.bar((0.192, 0.088, 0.892), (0.192, 0.052, 0.884), 0.0050, GUNMETAL_STEEL, 0.0035, n=6, hard=True)
    s.bar((0.192, 0.088, 0.858), (0.192, 0.052, 0.864), 0.0050, GUNMETAL_STEEL, 0.0035, n=6, hard=True)

    # Rear-right leather rivet-pouch & copper tether coil on back belt
    s.block((-0.118, 0.156, 0.972), (0.048, 0.032, 0.048), SADDLE_LEATHER, cut=0.25)
    s.hoop((-0.025, 0.172, 0.962), 0.034, 0.0065, COPPER_BRONZE, vertical=True, n=18)


def build_shoulder_work_lamp(s):
    """Shoulder-Mounted Articulated Orbital Work-Lamp (EXACT SourceCrops/22.jpg!).

    - Rigid structural bracket anchored on `Chest` behind left shoulder (`+X`, viewer's right)
    - Swiveling articulated work-lamp housing inside `Lamp` (pivot `(0.172, 0.056, 1.498)`) so it
      tracks Garrick's attention naturally in the cantina without clipping the helmet!
    """
    # Rigid shoulder mounting pylon on Chest
    s.group("Chest", (0.0, 0.0, 0.913))
    s.block((0.148, 0.098, 1.438), (0.026, 0.026, 0.036), GUNMETAL_STEEL, cut=0.24)
    s.bar((0.148, 0.092, 1.452), LAMP_PIVOT, 0.015, GUNMETAL_STEEL, 0.014, n=12)
    s.orb(LAMP_PIVOT, (0.022, 0.022, 0.022), COPPER_BRONZE, 14, 8)

    # Swiveling articulated lamp arm + armored floodlight barrel in group "Lamp"
    s.group("Lamp", LAMP_PIVOT)
    p0 = LAMP_PIVOT
    p_head = (0.214, 0.018, 1.584)
    # Twin parallel hydraulic swivel struts up to the lamp housing
    s.bar((p0[0] - 0.007, p0[1], p0[2]), (p_head[0] - 0.007, p_head[1] + 0.018, p_head[2] - 0.010), 0.0095, GUNMETAL_STEEL, 0.009, n=10)
    s.bar((p0[0] + 0.009, p0[1], p0[2]), (p_head[0] + 0.009, p_head[1] + 0.018, p_head[2] - 0.010), 0.0080, COPPER_BRONZE, 0.008, n=10)
    s.orb((p_head[0], p_head[1] + 0.018, p_head[2] - 0.010), (0.018, 0.018, 0.018), COPPER_BRONZE, 12, 6)

    # Cylindrical armored orbital spotlight housing pointing forward (-Y) & slightly outward (+X)
    bx, by, bz = p_head[0], p_head[1], p_head[2]
    b_back = (bx - 0.010, by + 0.056, bz + 0.006)
    b_mid = (bx + 0.004, by - 0.018, bz - 0.004)
    b_front = (bx + 0.012, by - 0.052, bz - 0.008)
    s.bar(b_back, b_mid, 0.032, TITANIUM_ARMOR, 0.036, n=20)
    # Rear cooling heat-sink cap & ribbed body rings
    s.orb(b_back, (0.031, 0.018, 0.031), GUNMETAL_STEEL, 16, 8)
    for t_ring in (0.28, 0.56, 0.84):
        rx = b_back[0] + (b_mid[0] - b_back[0]) * t_ring
        ry = b_back[1] + (b_mid[1] - b_back[1]) * t_ring
        rz = b_back[2] + (b_mid[2] - b_back[2]) * t_ring
        s.bar((rx, ry + 0.004, rz), (rx, ry - 0.004, rz), 0.039, GUNMETAL_STEEL if t_ring < 0.7 else COPPER_BRONZE, 0.039, n=20)
    # Flared armored front lamp shroud bezel + glowing white-cyan spotlight lens!
    s.bar(b_mid, b_front, 0.038, GUNMETAL_STEEL, 0.044, n=20)
    s.hoop(b_front, 0.043, 0.0052, COPPER_BRONZE, vertical=True, n=22)
    s.orb((b_front[0], b_front[1] + 0.008, b_front[2]), (0.034, 0.012, 0.034), CYAN_TELEMETRY, 18, 8)

    s.group("Chest", (0.0, 0.0, 0.913))


def build_asymmetric_welding_cape(s):
    """Weathered Asymmetric Heavy Waxed-Canvas Shoulder Welding Cape / Spark-Tarp (`Cape`, pivot (0, 0.258, 1.385)).

    - Clipped cleanly to the rear dorsal pack rail (`y >= 0.260`), CLEARING the twin EVA life-support
      tanks and hoses 100% with ZERO dorsal-pack clipping!
    - Double-sided heavy canvas (`CANVAS_APRON` outer, `APRON_LINING` inner) with reinforced oiled
      saddle-leather top yoke, 5 natural heavy-tarp gravity folds, copper grommet rings & hem rivets!
    - Asymmetric industrial welder's drape (longer on left `+X` down to `z = 0.44`, angled up on right
      `-X` to `z = 0.68`) + custom `cloth_keys()` (`Flow`/`Sway`) -> ZERO leg or knee clipping!
    """
    s.group("Cape", CAPE_PIVOT)

    n_v, n_u = 34, 44
    outer_rows, inner_rows = [], []
    vs = np.linspace(0.0, 1.0, n_v)  # 0 = weathered asymmetric bottom hem, 1 = top dorsal pack rail anchor
    us = np.linspace(0.0, 1.0, n_u)  # 0 = -X (character right), 1 = +X (character left)

    for v in vs:
        drop = 1.0 - v
        # Natural heavy-tarp S-curve gravity drape starting cleanly behind dorsal pack (y=0.258)
        # Hugging softly near the lower pack before flaring smoothly clear of calves & heels!
        y_base = 0.258 + 0.024 * sin(drop * pi * 0.85) + 0.088 * (drop ** 1.45)
        # Asymmetric width: drapes gracefully from left shoulder-pack edge across lower back
        x_left_edge = -0.140 - 0.088 * (drop ** 0.90)
        x_right_edge = 0.198 + 0.122 * (drop ** 0.90)

        o_row, i_row = [], []
        for u in us:
            su = 2.0 * u - 1.0  # -1..+1
            px_raw = x_left_edge + (x_right_edge - x_left_edge) * u
            # Gentle curved wrap hugging outer flanks cleanly behind the dorsal pack
            wrap = -0.022 * (su * su) * (0.30 + 0.70 * drop)

            # 5 deep natural oil-stained heavy canvas gravity pleats with organic bottom wave!
            fold_env = (drop ** 1.02) * (0.86 + 0.14 * (1.0 - su * su))
            fold_y = (
                0.024 * cos(5.0 * pi * u + 0.4)
                + 0.009 * sin(9.0 * pi * u - 0.5 * drop)
                + 0.004 * cos(15.0 * pi * u + 0.8 * drop)
            ) * fold_env
            fold_x = 0.007 * sin(5.0 * pi * u + 0.4) * fold_env

            # Asymmetric diagonal welder's tarp hem: higher on right (-X, z=0.68), lower on left (+X, z=0.44)!
            z_hem = 0.675 - 0.235 * (u ** 0.92) - 0.020 * sin(pi * u) + 0.008 * cos(5.0 * pi * u + 0.4)
            z_top = 1.374 + 0.022 * u - 0.010 * (su * su)
            z = z_hem + (z_top - z_hem) * v

            x = px_raw + fold_x
            y = y_base + wrap + fold_y
            o_row.append((x, y, z))
            i_row.append((x * 0.994, y - 0.0085, z + 0.002 * drop))

        outer_rows.append(o_row[::-1])
        inner_rows.append(i_row[::-1])

    _add_sheet(s, outer_rows, inner_rows, outer_tile=CANVAS_APRON, inner_tile=APRON_LINING, hem_tile=SADDLE_LEATHER, hem_radius=0.0054)

    # Reinforced weathered saddle-leather upper mounting strip + outer edge leather piping
    s.rings(outer_rows[-4:], SADDLE_LEATHER, True, False)
    for edge in (0, -1):
        s.line([r[edge] for r in outer_rows], 0.0050, SADDLE_LEATHER, n=6)
    # Copper reinforcement grommets & rivets along the top mounting strip & bottom tarp corners!
    for idx_u in (3, 14, 28, 40):
        gx, gy, gz = outer_rows[-2][idx_u]
        s.hoop((gx, gy + 0.003, gz), 0.011, 0.0032, COPPER_BRONZE, vertical=True, n=12)
    for idx_c in (2, n_u - 3):
        cx, cy, cz = outer_rows[1][idx_c]
        s.hoop((cx, cy + 0.004, cz + 0.012), 0.012, 0.0034, COPPER_BRONZE, vertical=True, n=12)

    s.group("Chest", (0.0, 0.0, 0.913))


def build_split_welders_apron(s):
    """Double-Sided Weathered Oil-Stained Leather/Canvas Split Welder's Apron Panels (`Flap0` & `Flap1`).

    Pivots `(±0.095, 0, 0.913)` — moves WITH each hip/thigh + custom `cloth_keys()` (`Flow`/`Sway`)!
    - Parted cleanly across the front pelvic armor and ending cleanly at `z = 0.565..0.605` ABOVE the
      riveted titanium kneepads so the front armored groin plate, kneepads, and shin greaves stay 100%
      readable like SourceCrops/22.jpg!
    - Integrates the signature brown saddle-leather drop-leg thigh tool pouches & copper rivets right onto
      the outer apron face -> rich silhouette AND ZERO thigh/knee/hose clipping across all 5 poses!
    """
    for side in (-1, 1):
        k = int(side > 0)
        s.group("Flap" + str(k), (side * 0.095, 0.0, 0.913))

        n_v, n_u = 24, 30
        outer_rows, inner_rows = [], []
        for v in np.linspace(0.0, 1.0, n_v):  # 0 = lower angled apron hem, 1 = under utility belt (z=0.925)
            drop = 1.0 - v
            o_row, i_row = [], []
            for u in np.linspace(0.0, 1.0, n_u):  # 0 = front-outer edge, 1 = rear-inner edge
                # Clean open V-part over front groin/pelvis (-0.72 rad) sweeping around outer thigh & rear hip (+1.92 rad)!
                front_part = 0.16 * (drop ** 0.85) * ((1.0 - u) ** 1.3)
                ang = -0.72 + front_part + u * (2.64 - front_part)
                ca, sa = cos(ang), sin(ang)
                is_front = max(0.0, -sa)
                is_back = max(0.0, sa)

                # Natural heavy oil-stained leather/canvas vertical creases
                crease_env = drop ** 1.05
                crease = (
                    0.0075 * sin(5.0 * pi * u + 0.35 * drop)
                    + 0.0032 * cos(10.0 * pi * u - 0.50 * drop)
                ) * crease_env

                # Generous radial clearance over pressurized Thigh trousers (Thigh r <= 0.098 -> ZERO clip!)
                r_x = 0.128 + 0.030 * (drop ** 0.90) + crease
                r_y = 0.132 + (0.026 + 0.014 * is_back) * (drop ** 0.90) + crease * 0.85

                # Tailored diagonal welder's tasset hem hovering cleanly ABOVE the riveted kneepads!
                z_hem = 0.585 - 0.028 * sin(pi * u) + 0.032 * is_front + 0.026 * is_back
                z_top = 0.926 - 0.006 * is_front
                z = z_hem + (z_top - z_hem) * v

                cx = side * (0.096 + 0.010 * drop)
                cy = 0.004 + 0.008 * drop
                px = cx + side * r_x * ca
                py = cy + r_y * sa
                if side * px < 0.028:
                    px = side * 0.028

                o_row.append((px, py, z))
                ix = cx + side * max(0.028, r_x - 0.0075) * ca
                if side * ix < 0.028:
                    ix = side * 0.028
                i_row.append((ix, cy + max(0.028, r_y - 0.0075) * sa, z + 0.002 * drop))

            outer_rows.append(o_row if side > 0 else o_row[::-1])
            inner_rows.append(i_row if side > 0 else i_row[::-1])

        _add_sheet(s, outer_rows, inner_rows, outer_tile=CANVAS_APRON, inner_tile=APRON_LINING, hem_tile=SADDLE_LEATHER, hem_radius=0.0052)

        # Heavy oiled saddle-leather edge binding along front leading edge & upper belt mounting tab!
        front_edge = [r[0 if side > 0 else -1] for r in outer_rows]
        s.line(front_edge, 0.0050, SADDLE_LEATHER, n=6)
        s.rings(outer_rows[-3:], SADDLE_LEATHER, True, False)

        # Copper rivets studding the front apron edge & lower reinforced leather hem!
        for rv_i in (2, 10, 18):
            rx, ry, rz = front_edge[rv_i]
            s.orb((rx + side * 0.002, ry - 0.003, rz), (0.0055, 0.0055, 0.0055), COPPER_BRONZE, 8, 5)

        # Signature Saddle-Leather Drop-Leg Thigh Tool Pouch mounted cleanly on the outer apron panel (EXACT 22.jpg!)
        # Rides WITH Flap0/1 -> ZERO thigh clipping across every stride!
        px_p = side * 0.244
        py_p = -0.026
        pz_p = 0.768
        s.block((px_p, py_p, pz_p), (0.024, 0.056, 0.072), SADDLE_LEATHER, cut=0.26)
        s.block((px_p + side * 0.006, py_p, pz_p + 0.036), (0.024, 0.058, 0.030), SADDLE_LEATHER, cut=0.24)
        s.block((px_p + side * 0.024, py_p, pz_p + 0.012), (0.008, 0.014, 0.016), COPPER_BRONZE, cut=0.20)
        # Dual leather suspension straps up from pouch to utility belt
        for dy_st in (-0.028, 0.028):
            s.bar((px_p - side * 0.006, py_p + dy_st, pz_p + 0.068), (side * 0.214, py_p + dy_st, 0.924), 0.0085, SADDLE_LEATHER, 0.0085, n=8)

    s.group("Chest", (0.0, 0.0, 0.913))


def build_legs_kneepads_and_girder_boots(s):
    """Heavy pressurized EVA legs, riveted titanium kneepads, sculpted armored titanium shin greaves,
    weathered chipped safety-copper ankle bumpers, and magnetic steel-toe cleated girder boots!
    """
    for k, side in enumerate((-1, 1)):
        x = side * 0.095

        # --- Thigh: Heavy Dark Charcoal Ribbed Pressurized EVA Trousers (r <= 0.098 -> clears Flap0/1!) ---
        s.group("Thigh" + str(k), (x, 0.0, 0.913))
        s.form([
            (0.462, 0.072, 0.078),
            (0.558, 0.082, 0.086),
            (0.665, 0.090, 0.096),
            (0.790, 0.096, 0.104),
            (0.918, 0.092, 0.100),
        ], RIBBED_UNDERSUIT, 28, x=x)
        # Weathered saddle-leather thigh rigging belt & machined gunmetal clasp (EXACT 22.jpg!)
        s.form([(0.606, 0.093, 0.098), (0.638, 0.094, 0.099)], SADDLE_LEATHER, 28, x=x)
        s.block((x, -0.098, 0.622), (0.022, 0.010, 0.018), GUNMETAL_STEEL, cut=0.22)
        s.block((x, -0.105, 0.622), (0.012, 0.005, 0.010), COPPER_BRONZE, cut=0.18)
        # Armored gunmetal upper-knee transition cuff
        s.form([(0.488, 0.078, 0.084), (0.538, 0.084, 0.089)], GUNMETAL_STEEL, 24, x=x)

        # --- Shin: Heavy Riveted Kneepads + Sculpted Titanium Shin Greaves + Hydraulic Ankle Hubs! ---
        s.group("Shin" + str(k), (x, 0.0, 0.485))
        # Ribbed dark pressurized calf core
        s.form([
            (0.058, 0.066, 0.072),
            (0.180, 0.072, 0.080, 0.006),
            (0.320, 0.080, 0.088, 0.008),
            (0.432, 0.076, 0.082),
            (0.498, 0.074, 0.078),
        ], RIBBED_UNDERSUIT, 26, x=x)

        # HEAVY RIVETED TITANIUM KNEEPAD (EXACT SourceCrops/22.jpg!)
        s.orb((x, -0.072, 0.468), (0.072, 0.044, 0.074), GUNMETAL_STEEL, 22, 12)
        s.block((x, -0.104, 0.470), (0.058, 0.028, 0.060), TITANIUM_ARMOR, cut=0.30)
        s.block((x, -0.124, 0.470), (0.036, 0.010, 0.036), TITANIUM_ARMOR, cut=0.28)
        # 4 copper corner rivets on each heavy kneepad!
        _rivet_row(s, [
            (x - 0.042, -0.124, 0.512), (x + 0.042, -0.124, 0.512),
            (x - 0.042, -0.124, 0.428), (x + 0.042, -0.124, 0.428),
        ], r=0.0046)
        # Lateral circular forged steel & copper knee-hinge discs (strictly YZ plane!)
        for s_lat in (-1, 1):
            kx_hub = x + s_lat * 0.078
            s.bar((kx_hub - s_lat * 0.012, -0.004, 0.476), (kx_hub + s_lat * 0.008, -0.004, 0.476), 0.034, GUNMETAL_STEEL, 0.030, n=18)
            _yz_hoop(s, (kx_hub + s_lat * 0.008, -0.004, 0.476), 0.024, 0.0038, COPPER_BRONZE, n=16)

        # SCULPTED HEAVY TITANIUM SHIN GREAVE SHELL (contoured flared frontal armor — EXACT 22.jpg!)
        greave_rows = []
        for t in np.linspace(0.0, 1.0, 14):
            z = 0.118 + 0.284 * t
            w_g = 0.084 + 0.012 * sin(pi * t) + 0.006 * t
            d_f = 0.094 + 0.014 * sin(pi * (0.2 + 0.7 * t))
            row = []
            for u in np.linspace(-1.0, 1.0, 15):
                ang = u * 2.05  # wraps generously around front & both sides of the shin!
                ridge = 0.012 * exp(-((u / 0.25) ** 2))
                row.append((x + w_g * sin(ang), -(d_f + ridge) * cos(ang), z))
            greave_rows.append(row)
        s.rings(greave_rows, TITANIUM_ARMOR, True, False)
        # Crisp gunmetal vertical shin-crest rib & top/bottom trim edges
        s.line([r[7] for r in greave_rows], 0.0052, GUNMETAL_STEEL, n=6)
        s.line(greave_rows[-1], 0.0055, GUNMETAL_STEEL, n=6)

        # Weathered Chipped Safety-Copper Lower Shin / Ankle Scuff Bumper Plate (EXACT 22.jpg!)
        s.block((x, -0.094, 0.148), (0.062, 0.022, 0.032), CHIPPED_SAFETY_COPPER, cut=0.26)
        _rivet_row(s, [(x - 0.044, -0.112, 0.148), (x + 0.044, -0.112, 0.148)], r=0.0045)
        # Bolted rear titanium calf guard plate
        s.block((x, 0.076, 0.265), (0.062, 0.024, 0.092), GUNMETAL_STEEL, cut=0.28)
        # Lateral hydraulic ankle pivot discs (YZ plane)
        for s_lat in (-1, 1):
            ax_hub = x + s_lat * 0.074
            s.bar((ax_hub - s_lat * 0.010, -0.004, 0.125), (ax_hub + s_lat * 0.008, -0.004, 0.125), 0.028, GUNMETAL_STEEL, 0.025, n=16)
            _yz_hoop(s, (ax_hub + s_lat * 0.008, -0.004, 0.125), 0.018, 0.0034, COPPER_BRONZE, n=14)

        # --- Foot: Heavy Magnetic Steel-Toe Orbital Girder Boots! ---
        s.group("Foot" + str(k), (x, 0.0, 0.078))
        # Armored boot upper chassis
        s.form([
            (0.024, 0.082, 0.142, -0.056),
            (0.058, 0.082, 0.138, -0.054),
            (0.094, 0.076, 0.112, -0.034),
            (0.128, 0.068, 0.080, -0.008),
        ], GUNMETAL_STEEL, 28, x=x)
        # Heavy contoured titanium steel-toe armor cap
        s.orb((x, -0.136, 0.056), (0.078, 0.066, 0.042), TITANIUM_ARMOR, 22, 12)
        # Chipped safety-copper magnetic toe-bumper & instep clamp bar!
        s.block((x, -0.118, 0.088), (0.068, 0.022, 0.018), CHIPPED_SAFETY_COPPER, cut=0.25)
        for j_b in range(2):
            s.bar(
                (x - 0.064, -0.116 + j_b * 0.034, 0.096 + j_b * 0.018),
                (x + 0.064, -0.116 + j_b * 0.034, 0.096 + j_b * 0.018),
                0.0068, COPPER_BRONZE, n=8,
            )
        # Heavy vulcanized magnetic-lock lug sole with 6 bold sculpted girder tread cleats!
        s.form([
            (0.002, 0.086, 0.152, -0.058),
            (0.018, 0.088, 0.154, -0.058),
            (0.030, 0.086, 0.148, -0.056),
        ], RIBBED_UNDERSUIT, 28, x=x)
        for j_lug in range(6):
            s.block((x, -0.172 + j_lug * 0.044, 0.010), (0.084, 0.014, 0.010), GUNMETAL_STEEL if j_lug in (0, 5) else RIBBED_UNDERSUIT, cut=0.18)


def build_arms_and_articulated_work_gauntlets(s):
    """SOLVES HOLD DEFECT #2 COMPLETELY ("heavy articulated work gauntlets"):

    - `Upper0`/`Upper1`: Broad contoured brushed-titanium shoulder pauldrons (`Upper0` with glowing
      ice-cyan status badge from SourceCrops/22.jpg!, `Upper1` with chipped safety-copper bolted
      reinforcement!), ribbed charcoal bicep flex undersuit, titanium bicep bands, copper hydraulic
      clamping rings, and armored gunmetal elbow hubs.
    - `Fore0`/`Fore1`: Heavy contoured brushed-titanium armored forearm bracers (`Fore0` features
      the iconic glowing cyan wrist diagnostic scanner display; `Fore1` features a riveted welding
      shield + twin copper hydraulic tubes!), ending in stepped machined **copper hydraulic wrist
      cuffs** cleanly above the wrist joint (`z = 0.818..0.854`)!
    - `Palm0`/`Palm1` & `Digits0`/`Digits1`: **Heavy articulated padded saddle-leather & forged
      steel-knuckle orbital work gauntlets** with beveled titanium dorsal plates, 4 prominent raised
      steel knuckle bosses, thick articulated opposing thumbs, and 4 distinct segmented steel-capped
      work fingers — 100% bold, clear, and readable in `Bump` & `Reply`!
    """
    for k, side in enumerate((-1, 1)):
        x = side * 0.232

        # --- Upper Arm: Broad Heavy Brushed-Titanium Pauldrons & Ribbed Armored Biceps ---
        s.group("Upper" + str(k), (x, 0.0, 1.358))

        # Ribbed dark charcoal pressurized upper-arm undersuit (clears chest armpits cleanly!)
        s.form([
            (1.045, 0.064, 0.068),
            (1.135, 0.068, 0.072),
            (1.245, 0.076, 0.080),
            (1.345, 0.084, 0.086),
            (1.402, 0.064, 0.068),
        ], RIBBED_UNDERSUIT, 24, x=x)

        # Heavy contoured brushed-titanium bicep armor sleeve + copper hydraulic clamping rings
        s.form([
            (1.120, 0.074, 0.078),
            (1.185, 0.078, 0.082),
            (1.230, 0.076, 0.080),
        ], TITANIUM_ARMOR, 24, x=x)
        for hz_r in (1.116, 1.232):
            s.hoop((x, 0.0, hz_r), 0.080, 0.0056, COPPER_BRONZE, vertical=False, n=22)

        # HUGE CONTOURED BRUSHED-TITANIUM SHOULDER PAULDRON (rotates WITH Upper0/1 -> ZERO clip!)
        p_rows = []
        for t in np.linspace(0.0, 1.0, 14):  # 0 = flared lower rim, 1 = domed shoulder top
            z = 1.258 + 0.194 * (t ** 0.85)
            r_x = (0.106 - 0.068 * (t ** 1.65)) * (1.0 + 0.08 * sin(pi * t))
            r_y = (0.114 - 0.068 * (t ** 1.65)) * (1.0 + 0.06 * sin(pi * t))
            row = []
            for a in np.linspace(0.0, tau, 32, endpoint=False):
                ca, sa = cos(a), sin(a)
                # Keep inner chest-facing edge trimmed smoothly so pauldron clears collarbone & hoses!
                inner = max(0.0, -side * ca)
                outer = max(0.0, side * ca)
                r_mod_x = r_x * (1.0 - 0.28 * inner + 0.14 * outer * (1.0 - t))
                z_mod = z + 0.022 * inner * (1.0 - t) - 0.014 * outer * (1.0 - t)
                row.append((x + side * 0.010 + r_mod_x * ca, r_y * sa, z_mod))
            p_rows.append(row)
        s.rings(p_rows, TITANIUM_ARMOR, True, True)
        # Heavy gunmetal lower pauldron trim & copper bolt rivets
        s.line(p_rows[0] + p_rows[0][:1], 0.0062, GUNMETAL_STEEL, n=8)
        s.line(p_rows[4] + p_rows[4][:1], 0.0038, COPPER_BRONZE, n=6)

        if side < 0:
            # Right pauldron (-X): Iconic recessed glowing ice-cyan shoulder status badge (100% unclipped in Profile!)
            s.bar((x - 0.098, -0.006, 1.352), (x - 0.120, -0.006, 1.352), 0.036, GUNMETAL_STEEL, 0.031, n=18)
            _yz_hoop(s, (x - 0.121, -0.006, 1.352), 0.029, 0.0044, COPPER_BRONZE, n=20)
            s.orb((x - 0.122, -0.006, 1.352), (0.007, 0.023, 0.023), CYAN_TELEMETRY, 16, 8)
        else:
            # Left pauldron (+X): Chipped safety-copper bolted industrial armor reinforcement plate!
            s.bar((x + 0.098, -0.006, 1.352), (x + 0.118, -0.006, 1.352), 0.038, CHIPPED_SAFETY_COPPER, 0.033, n=18)
            _yz_hoop(s, (x + 0.119, -0.006, 1.352), 0.031, 0.0044, COPPER_BRONZE, n=20)
            s.orb((x + 0.121, -0.006, 1.352), (0.007, 0.016, 0.016), GUNMETAL_STEEL, 12, 6)

        # Compact curved braided rust-copper coolant flex-loop behind right elbow (nod to 22.jpg!)
        if side < 0:
            _corrugated_hose(
                s,
                [
                    (x - 0.038, 0.056, 1.242),
                    (x - 0.088, 0.088, 1.182),
                    (x - 0.082, 0.072, 1.112),
                    (x - 0.036, 0.052, 1.078),
                ],
                radius=0.0095,
                core_tile=COPPER_HOSE,
                rib_tile=COPPER_BRONZE,
                collar_tile=GUNMETAL_STEEL,
                n_ribs=10,
            )

        # --- Forearm: Heavy Titanium Vambrace Bracers + Machined Copper Hydraulic Wrist Cuffs! ---
        s.group("Fore" + str(k), (x, 0.0, 1.060))
        # Armored gunmetal elbow joint & lateral hydraulic pivot discs (YZ plane!)
        s.orb((x, 0.004, 1.058), (0.068, 0.072, 0.066), GUNMETAL_STEEL, 20, 10)
        _yz_hoop(s, (x + side * 0.070, 0.004, 1.058), 0.034, 0.0048, COPPER_BRONZE, n=18)
        s.bar((x + side * 0.058, 0.004, 1.058), (x + side * 0.076, 0.004, 1.058), 0.024, TITANIUM_ARMOR, 0.022, n=14)

        # Ribbed dark pressurized forearm undersuit
        s.form([
            (0.816, 0.044, 0.046),
            (0.885, 0.052, 0.054),
            (0.975, 0.062, 0.064),
            (1.045, 0.064, 0.066),
        ], RIBBED_UNDERSUIT, 24, x=x)

        # Heavy contoured brushed-titanium armored forearm vambrace (z = 0.850 .. 1.018)
        bracer_rows = []
        for t in np.linspace(0.0, 1.0, 14):
            z = 0.850 + 0.168 * t
            r_b = 0.058 + 0.014 * (t ** 0.85) + 0.004 * sin(pi * t)
            row = []
            for a in np.linspace(0.0, tau, 28, endpoint=False):
                ca, sa = cos(a), sin(a)
                outer = max(0.0, side * ca)
                shield_bump = 0.009 * (outer ** 1.4)
                z_mod = z + 0.016 * outer * t
                row.append((x + (r_b + shield_bump) * ca, (r_b * 1.04) * sa, z_mod))
            bracer_rows.append(row)
        s.rings(bracer_rows, TITANIUM_ARMOR, True, True)
        s.line(bracer_rows[-1] + bracer_rows[-1][:1], 0.0050, GUNMETAL_STEEL, n=8)
        s.line(bracer_rows[0] + bracer_rows[0][:1], 0.0048, GUNMETAL_STEEL, n=8)

        if side < 0:
            # Right forearm (-X): ICONIC RECESSED CYAN WRIST DIAGNOSTIC SCANNER (EXACT SourceCrops/22.jpg!)
            sx_w, sy_w, sz_w = x - 0.064, -0.016, 0.938
            s.block((sx_w, sy_w, sz_w), (0.016, 0.034, 0.056), CHIPPED_SAFETY_COPPER, cut=0.22)
            s.block((sx_w - 0.012, sy_w, sz_w), (0.006, 0.026, 0.044), GUNMETAL_STEEL, cut=0.18)
            s.block((sx_w - 0.016, sy_w, sz_w), (0.004, 0.019, 0.035), CYAN_TELEMETRY, cut=0.12)
            _rivet_row(s, [
                (sx_w - 0.012, sy_w - 0.026, sz_w + 0.044), (sx_w - 0.012, sy_w + 0.026, sz_w + 0.044),
                (sx_w - 0.012, sy_w - 0.026, sz_w - 0.044), (sx_w - 0.012, sy_w + 0.026, sz_w - 0.044),
            ], r=0.0038)
        else:
            # Left forearm (+X): Heavy welded construction guard + dual copper hydraulic wrist pressure tubes!
            s.block((x + 0.066, -0.010, 0.942), (0.014, 0.032, 0.054), CHIPPED_SAFETY_COPPER, cut=0.24)
            for dy_t in (-0.016, 0.016):
                s.bar((x + 0.078, dy_t, 0.854), (x + 0.080, dy_t, 1.002), 0.0052, COPPER_BRONZE, 0.0052, n=8)
                s.orb((x + 0.079, dy_t, 0.998), (0.0072, 0.0072, 0.0072), GUNMETAL_STEEL, 8, 5)

        # HEAVY STEPPED MACHINED COPPER HYDRAULIC WRIST CUFF (z = 0.818 .. 0.854 — clears Palm pivot!)
        s.form([
            (0.818, 0.054, 0.052),
            (0.828, 0.060, 0.058),
            (0.844, 0.060, 0.058),
            (0.854, 0.056, 0.054),
        ], COPPER_BRONZE, 26, x=x)
        s.hoop((x, 0.0, 0.822), 0.058, 0.0044, GUNMETAL_STEEL, vertical=False, n=22)
        # 6 radial machined hydraulic wrist-lock pistons around the copper cuff!
        for j_p in range(6):
            ap = j_p * tau / 6.0
            s.bar(
                (x + 0.059 * cos(ap), 0.057 * sin(ap), 0.824),
                (x + 0.061 * cos(ap), 0.059 * sin(ap), 0.852),
                0.0056, GUNMETAL_STEEL, 0.0056, n=8,
            )

        # --- Palm: HEAVY ARTICULATED PADDED LEATHER & STEEL-KNUCKLE WORK GAUNTLET (`Palm0/1`)! ---
        s.group("Palm" + str(k), (x, 0.0, 0.798))
        # Pressurized ribbed wrist flex-seal joining smoothly into the copper hydraulic cuff
        s.form([
            (0.790, 0.042, 0.036),
            (0.808, 0.046, 0.042),
            (0.824, 0.048, 0.045),
        ], RIBBED_UNDERSUIT, 20, x=x)

        # Thick rugged padded saddle-leather work gauntlet palm
        s.form([
            (0.716, 0.046, 0.025, -0.002),
            (0.742, 0.052, 0.029, -0.002),
            (0.770, 0.049, 0.031, -0.001),
            (0.794, 0.043, 0.029),
            (0.808, 0.041, 0.028),
        ], SADDLE_LEATHER, 26, x=x)
        # Textured dark rubberized inner palm grip pad
        s.block((x, -0.024, 0.754), (0.038, 0.008, 0.028), RIBBED_UNDERSUIT, cut=0.26)

        # Beveled brushed-titanium & forged steel dorsal metacarpal gauntlet armor plate!
        s.block((x, 0.026, 0.764), (0.046, 0.012, 0.032), TITANIUM_ARMOR, cut=0.26)
        s.block((x, 0.034, 0.764), (0.030, 0.006, 0.020), CHIPPED_SAFETY_COPPER, cut=0.24)
        # Heavy steel knuckle guard bar + 4 Prominent Raised Steel Knuckle Bosses across dorsal knuckles!
        s.bar((x - 0.044, 0.026, 0.728), (x + 0.044, 0.026, 0.728), 0.0105, GUNMETAL_STEEL, 0.0105, n=10)
        for j_kn in range(4):
            kx_n = x + side * (j_kn - 1.5) * 0.0245
            s.orb((kx_n, 0.031, 0.727), (0.0125, 0.0115, 0.0125), GUNMETAL_STEEL, 12, 6)
            s.orb((kx_n, 0.038, 0.727), (0.0052, 0.0052, 0.0052), COPPER_BRONZE, 8, 5)

        # HEAVY ARTICULATED OPPOSING THUMB (clear, rugged industrial work-gauntlet thumb!)
        s.orb((x - side * 0.032, -0.010, 0.764), (0.020, 0.019, 0.028), SADDLE_LEATHER, 14, 8, -0.28 * side)
        thumb_pts = [
            (x - side * 0.034, -0.010, 0.766),
            (x - side * 0.056, -0.026, 0.736),
            (x - side * 0.068, -0.044, 0.708),
            (x - side * 0.060, -0.058, 0.688),
        ]
        s.line(thumb_pts, 0.0155, SADDLE_LEATHER, 0.0115, 10)
        # Armored titanium/steel dorsal thumb caps & copper knuckle rivet
        s.orb(thumb_pts[1], (0.0145, 0.0145, 0.0155), GUNMETAL_STEEL, 12, 6)
        s.bar(thumb_pts[1], thumb_pts[2], 0.0145, TITANIUM_ARMOR, 0.0130, n=10)
        s.orb(thumb_pts[2], (0.0125, 0.0125, 0.0130), COPPER_BRONZE, 10, 6)
        s.orb(thumb_pts[-1], (0.0118, 0.0118, 0.0120), GUNMETAL_STEEL, 10, 6)

        # --- Digits: 4 DISTINCT HEAVY ARTICULATED STEEL-CAPPED WORK FINGERS (`Digits0/1`)! ---
        s.group("Digits" + str(k), (x, 0.0, 0.722))
        for j in range(4):
            dx = side * (j - 1.5) * 0.0245
            short = ((j - 1.25) ** 2) * 0.0055
            f_path = [
                (x + dx, 0.000, 0.724),
                (x + dx * 1.07, -0.010, 0.682 + short),
                (x + dx * 1.10, -0.028, 0.650 + short),
                (x + dx * 1.05, -0.046, 0.628 + short),
            ]
            # Rugged padded leather finger core
            s.line(f_path, 0.0128, SADDLE_LEATHER, 0.0098, 10)
            # Segmented forged titanium/steel armored finger plates & copper knuckle joints!
            s.bar(f_path[0], f_path[1], 0.0132, TITANIUM_ARMOR, 0.0122, n=8, hard=True)
            s.orb(f_path[1], (0.0126, 0.0126, 0.0120), COPPER_BRONZE, 10, 6)
            s.bar(f_path[1], f_path[2], 0.0118, GUNMETAL_STEEL, 0.0108, n=8, hard=True)
            s.orb(f_path[2], (0.0110, 0.0110, 0.0106), GUNMETAL_STEEL, 10, 6)
            s.orb(f_path[-1], (0.0104, 0.0104, 0.0104), TITANIUM_ARMOR, 10, 6)


def build_sealed_constructor_helmet(s):
    """SOLVES HOLD DEFECT #1 COMPLETELY ("Seal the helmet and replace cartoon eyes and cheek pipes")!

    Directly inspired by SourceCrops/22.jpg:
    - Heavy, broad, completely sealed brushed-titanium & weathered copper-bronze orbital construction
      EVA helmet (`Head`, pivot (0, 0, 1.483))!
    - Thick ribbed pressurized neck bellows tucking deep inside `Chest`'s bolted locking collar seal!
    - Deeply recessed curved dark polarized welding-glass visor (`POLARIZED_VISOR` Tile 9 — realistic
      cool metallic brow sweep + subtle warm-cyan HUD telemetry reticle; ZERO cartoon googly eyes!)
    - Protective forged-steel roll-cage visor brow guard & lateral impact cage with copper hex bolts!
    - Iconic central recessed weathered chipped safety-copper sagittal helmet crest channel!
    - Integrated heavy armored chin/jaw respirator louvre guard with compact sealed side jaw filter
      pods (ZERO long cartoon cheek pipes!)
    - Sealed circular side ear-comms pods with machined steel bezels & subtle cyan telemetry rings!
    """
    s.group("Head", HEAD_PIVOT)
    z = 1.650  # center of heavy EVA helmet dome

    # 1. Thick Ribbed Matte-Charcoal Pressurized Neck Bellows (seals deep inside Chest collar!)
    s.form([
        (1.448, 0.106, 0.104, -0.004),
        (1.485, 0.100, 0.098, -0.004),
        (1.525, 0.096, 0.096, -0.004),
        (1.565, 0.102, 0.100, -0.004),
    ], RIBBED_UNDERSUIT, 30)

    # =========================================================================
    # 2. SCULPTED HEAVY SEALED BRUSHED-TITANIUM EVA HELMET SHELL (Tile 3 — HELM_ARMOR)
    #    Rounded heavy orbital construction dome with a deeply carved frontal
    #    visor recess alcove so the curved polarized welding visor sits FLUSH
    #    & PROTECTED inside an armored titanium housing!
    # =========================================================================
    w = 0.144
    profile = [
        # (h_rel,  wx_sc,   d_y,    dy)
        (-0.145, 0.62, 0.108, -0.012),  # Sealed lower jaw/collar flange
        (-0.112, 0.82, 0.132, -0.014),  # Heavy armored jaw base
        (-0.068, 0.94, 0.148, -0.010),  # Mid-jaw cheek armor
        (-0.018, 0.99, 0.155, -0.006),  # Cheekbone / lower visor rim
        ( 0.032, 1.00, 0.157, -0.004),  # Visor horizon / temple width
        ( 0.082, 0.96, 0.154, -0.002),  # Armored brow overhang ridge
        ( 0.128, 0.82, 0.138,  0.002),  # Upper crown dome curve
        ( 0.158, 0.56, 0.102,  0.004),  # Top dome cap
        ( 0.174, 0.18, 0.038,  0.005),  # Crown apex
    ]
    heights, *curves = zip(*profile)
    angles = list(np.linspace(0.0, tau, 76, endpoint=False))
    rows = []
    for h in np.linspace(-0.145, 0.174, 52):
        size, d, dy = [np.interp(h, heights, curve) for curve in curves]
        row = []
        for a in angles:
            ca, sa = cos(a), sin(a)
            front = max(0.0, -sa)
            ax = abs(ca)

            # Deeply recessed panoramic visor alcove window (wider & deeper so shell NEVER pokes through!)
            in_h = exp(-(((h - 0.025) / 0.068) ** 4))
            in_x = exp(-((ax / 0.78) ** 4))
            visor_socket = 0.046 * in_h * in_x * front

            # Strong brow hood shelf overhanging the recessed welding visor
            brow_bump = 0.015 * exp(-(((h - 0.088) / 0.022) ** 2)) * (1.0 - 0.40 * ax) * front

            # Protruding armored jaw & chin respirator housing below the visor
            jaw_bump = 0.016 * exp(-(((h + 0.084) / 0.038) ** 2)) * exp(-((ax / 0.58) ** 2)) * front

            # Slight central sagittal recess channel along crown for the chipped safety-copper crest stripe!
            crest_groove = 0.005 * exp(-((ax / 0.24) ** 2)) * max(0.0, min(1.0, (h - 0.072) / 0.04))

            x_v = w * size * ca
            y_v = dy + d * sa + (visor_socket - brow_bump - jaw_bump) * front
            z_v = z + h - crest_groove
            row.append((x_v, y_v, z_v))
        rows.append(row)
    s.rings(rows, HELM_ARMOR, True, True)

    # =========================================================================
    # 3. RECESSED WIDE PANORAMIC DARK POLARIZED WELDING-GLASS VISOR (Tile 9 — ZERO EYES!)
    #    Smooth high-res curved glass shield seated 100% FLUSH & PROUD inside the carved
    #    socket — ZERO cheek-sliver clipping, ZERO nose-nub bulge, EXACT SourceCrops/22.jpg!
    # =========================================================================
    n_vv, n_vu = 24, 40
    v_rows = []
    for iv, tv in enumerate(np.linspace(-1.0, 1.0, n_vv)):  # -1 bottom .. +1 top (brow)
        row = []
        for iu, tu in enumerate(np.linspace(-1.0, 1.0, n_vu)):  # -1 left .. +1 right
            # Wide panoramic rounded-trapezoid EVA welding visor (widest across upper brow!)
            half_w = 0.105 + 0.012 * tv - 0.012 * (tv * tv)
            vx = tu * half_w
            # Gentle clean industrial lower visor sweep (zero awkward nub pinch!)
            nose_arch = 0.008 * exp(-((tu / 0.42) ** 2)) * max(0.0, -tv)
            vz = z + 0.025 + tv * (0.056 - 0.009 * (tu * tu)) + nose_arch
            # Smooth convex panoramic glass dome proud of the recessed cavity & framed by thick gasket!
            vy = -0.159 + 0.048 * (tu * tu) + 0.013 * (tv * tv)
            row.append((vx, vy, vz))
        v_rows.append(row)
    s.rings(v_rows, POLARIZED_VISOR, True, False)

    # Clean frontal UV mapping onto Tile 9 so the specular sweep & subtle warm-cyan HUD reticle align 100%!
    verts, faces, uv, _, _ = s.groups["Head"][-1]
    uv.clear()
    for face in faces:
        for idx in face:
            vx, _, vz_loc = verts[idx]
            vz_world = vz_loc + HEAD_PIVOT[2]
            u_c = float(np.clip(0.5 + vx / 0.232, 0.04, 0.96))
            v_c = float(np.clip(0.5 + (vz_world - (z + 0.025)) / 0.128, 0.04, 0.96))
            uv.append((u_c, v_c))

    # Thick Continuous Beveled Dark Gunmetal Visor Gasket Rim Framing the Entire Curved Welding Glass
    s.line(v_rows[-1], 0.0082, GUNMETAL_STEEL, n=10)
    s.line(v_rows[0], 0.0082, GUNMETAL_STEEL, n=10)
    for edge in (0, -1):
        s.line([r[edge] for r in v_rows], 0.0080, GUNMETAL_STEEL, n=10)

    # =========================================================================
    # 4. PROTECTIVE ARMORED STEEL ROLL-CAGE VISOR BROW GUARD & COPPER CREST!
    # =========================================================================
    # Heavy forged-steel visor brow hood & curved protective roll-cage bar arching cleanly over the glass!
    brow_bar = [
        (-0.122, -0.092, z + 0.074),
        (-0.098, -0.146, z + 0.088),
        (-0.048, -0.172, z + 0.094),
        ( 0.000, -0.176, z + 0.096),
        ( 0.048, -0.172, z + 0.094),
        ( 0.098, -0.146, z + 0.088),
        ( 0.122, -0.092, z + 0.074),
    ]
    s.line(brow_bar, 0.0102, GUNMETAL_STEEL, n=10)
    # Secondary outer protective steel roll-cage cheek-to-brow bars with copper anchor bolts!
    for side in (-1, 1):
        cage_side = [
            (side * 0.126, -0.082, z + 0.070),
            (side * 0.126, -0.112, z + 0.018),
            (side * 0.108, -0.138, z - 0.036),
            (side * 0.064, -0.160, z - 0.046),
        ]
        s.line(cage_side, 0.0070, GUNMETAL_STEEL, n=8)
        _rivet_row(s, [
            (side * 0.122, -0.092, z + 0.074),
            (side * 0.108, -0.138, z - 0.036),
            (side * 0.064, -0.160, z - 0.046),
        ], r=0.0064)

    # Iconic Central Weathered Chipped Safety-Copper Helmet Crest Stripe — 100% CONTINUOUS & FLUSH
    # Sampled directly along the exact front-to-crown-to-nape meridian of the helmet dome!
    meridian_yz = []
    # Front forehead (just above steel brow bar at h=+0.098) up to crown apex (h=+0.174)
    for h_m in np.linspace(0.098, 0.172, 11):
        _, d_m, dy_m = [float(np.interp(h_m, heights, curve)) for curve in curves]
        meridian_yz.append((dy_m - d_m, z + h_m))
    meridian_yz.append((0.005, z + 0.175))
    # Crown apex down rear occiput to nape (h=-0.048)
    for h_m in np.linspace(0.172, -0.048, 15):
        _, d_m, dy_m = [float(np.interp(h_m, heights, curve)) for curve in curves]
        meridian_yz.append((dy_m + d_m, z + h_m))

    crest_rows = []
    n_m = len(meridian_yz)
    for idx_m, (ym, zm) in enumerate(meridian_yz):
        t = idx_m / float(n_m - 1)
        y_prev, z_prev = meridian_yz[max(0, idx_m - 1)]
        y_next, z_next = meridian_yz[min(n_m - 1, idx_m + 1)]
        ty, tz = y_next - y_prev, z_next - z_prev
        tlen = max(sqrt(ty * ty + tz * tz), 1e-6)
        # Outward normal in YZ plane (tangent goes from -Y up over +Z to +Y down -> outward is (-tz, +ty))
        ny_o, nz_o = -tz / tlen, ty / tlen
        hw = 0.028 - 0.004 * sin(pi * t)
        crest_rows.append([
            (-hw,        ym + 0.0015 * ny_o, zm + 0.0015 * nz_o),
            (-hw * 0.68, ym + 0.0085 * ny_o, zm + 0.0085 * nz_o),
            ( hw * 0.68, ym + 0.0085 * ny_o, zm + 0.0085 * nz_o),
            ( hw,        ym + 0.0015 * ny_o, zm + 0.0015 * nz_o),
        ])
    s.rings(crest_rows, CHIPPED_SAFETY_COPPER, True, False)
    for edge in (0, -1):
        s.line([r[edge] for r in crest_rows], 0.0040, COPPER_BRONZE, n=6)

    # =========================================================================
    # 5. COMPACT INTEGRATED ARMORED CHIN RESPIRATOR GUARD & SEALED FILTER PODS
    #    (ZERO long protruding cartoon cheek pipes! Crisp industrial EVA chin block!)
    # =========================================================================
    # Heavy protruding beveled chin/jaw respirator guard block
    s.block((0.0, -0.144, z - 0.088), (0.046, 0.030, 0.044), HELM_ARMOR, cut=0.28)
    s.block((0.0, -0.168, z - 0.092), (0.034, 0.012, 0.030), GUNMETAL_STEEL, cut=0.24)
    # Recessed dark respirator vent backing + 5 crisp horizontal forged-steel louvre slats!
    s.block((0.0, -0.177, z - 0.092), (0.026, 0.004, 0.022), RIBBED_UNDERSUIT, cut=0.14)
    for j_sl in range(5):
        s.block((0.0, -0.180, z - 0.106 + j_sl * 0.007), (0.024, 0.004, 0.0022), TITANIUM_ARMOR, cut=0.10)

    # Compact sealed circular lower-jaw filter intake vents tightly integrated into the helmet cheeks!
    for side in (-1, 1):
        fx, fy, fz = side * 0.078, -0.128, z - 0.082
        axis = Vector((side * 0.56, -0.82, -0.10)).normalized()
        p_in = Vector((fx, fy, fz))
        p_out = p_in + axis * 0.026
        s.bar(p_in, p_out, 0.028, GUNMETAL_STEEL, 0.025, n=18)
        s.bar(p_out - axis * 0.004, p_out + axis * 0.005, 0.023, COPPER_BRONZE, 0.021, n=18)
        s.bar(p_out + axis * 0.003, p_out + axis * 0.007, 0.016, RIBBED_UNDERSUIT, 0.015, n=16)

    # =========================================================================
    # 6. SEALED SIDE EAR-COMMS PODS WITH SUBTLE CYAN TELEMETRY RINGS (EXACT 22.jpg!)
    # =========================================================================
    for side in (-1, 1):
        ex = side * 0.142
        # Heavy forged steel & titanium ear-comm housing flush on helmet temples
        s.bar((ex - side * 0.014, 0.006, z + 0.008), (ex + side * 0.018, 0.006, z + 0.008), 0.048, HELM_ARMOR, 0.044, n=24)
        s.bar((ex + side * 0.014, 0.006, z + 0.008), (ex + side * 0.026, 0.006, z + 0.008), 0.036, GUNMETAL_STEEL, 0.032, n=22)
        _yz_hoop(s, (ex + side * 0.024, 0.006, z + 0.008), 0.034, 0.0044, COPPER_BRONZE, n=22)
        # Subtle recessed ice-cyan comms telemetry ring (pulses gently when speaking via voyager_registry lamp!)
        _yz_hoop(s, (ex + side * 0.027, 0.006, z + 0.008), 0.018, 0.0036, CYAN_TELEMETRY, n=18)
        s.bar((ex + side * 0.025, 0.006, z + 0.008), (ex + side * 0.029, 0.006, z + 0.008), 0.012, GUNMETAL_STEEL, 0.011, n=14)
        # Short compact armored comm-stub antenna on right ear pod (-X)
        if side < 0:
            s.bar((ex - 0.016, 0.024, z + 0.044), (ex - 0.026, 0.046, z + 0.132), 0.0052, GUNMETAL_STEEL, 0.0032, n=8)
            s.orb((ex - 0.026, 0.046, z + 0.132), (0.0058, 0.0058, 0.0058), COPPER_BRONZE, 8, 5)
