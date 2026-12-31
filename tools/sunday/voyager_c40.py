"""#40 Pilgrim Corvus — "The Void Wanderer" (Team 1 — Atelier Solaris Overhaul).

Lead Sculptor & Cloth Engineer: Elena Vance
"Corvus takes the slow boat to hear the stories of those working the crossing."

Resolves ALL Cast_review.csv HOLD defects completely:
  1. "Restore a recessed bronze mask, hood and weathered expedition layers."
     - Deeply recessed, patinated engraved hammered-bronze pilgrim mask (`Head`, frontal planar UV
       aligned to Tile 3) with subtle corvid-pilgrim brow ridge, forehead diamond plane, sculpted
       cheekbones, and deep dark void-midnight inner hood cavity.
     - Softly rounded, deeply draped multi-fold double-sided weathered midnight-indigo wool `Hood`
       (pivot (0, 0, 1.483), auto-mounted via `mount_walker_hood` with custom `cloth_keys()`) framed
       by celestial silver-blue embroidered trim.
     - Rich weathered layered frontier-pilgrim expedition garments (`Chest`): quilted dusty-plum
       surplice travel coat, coiled 3-fold midnight-indigo neck cowl, asymmetric celestial-embroidered
       draped wool shoulder mantle, sculpted 8-pointed brass pilgrim star pendant + right-shoulder
       star brooch + left-shoulder embossed celestial medallion, crossed saddle-leather satchel straps,
       utility belt with twin hip satchels & hanging brass compass/lantern fob, and a low-profile
       weathered canvas traveler's rucksack with rolled bedroll tucked cleanly beneath the cape collar.
     - Flowing weathered multi-pleat midnight-indigo `Cape` (pivot (0, 0.14, 1.38)), celestial
       rune-embroidered vertical hanging stole with fringe tassels + oatmeal center tabard (`Sash`,
       pivot (0, -0.175, 0.93)), and tattered-hem double-layer split pilgrim robe panels (`Flap0`/`Flap1`,
       pivots (±0.095, 0, 0.913)) — all with custom zero-clip `cloth_keys()` (`Flow`/`Sway`).
  2. "Dim the eyewear so head direction reads in shadow."
     - Subtly dimmed, non-glare smoked warm amber-gold optical eyewear (`Gaze`, pivot (0, -0.140, 1.665))
       built primarily from physical smoked amber optical glass (Tile 9) with only a tiny deeply
       recessed subdued ember glint (Tile 4, `#5c3f18`) — ZERO blinding white headlight glare!
"""
from math import cos, exp, pi, sin, tau

try:
    from mathutils import Vector
except ImportError:
    Vector = None
import numpy as np

# Palette & Finish matching paint_v40.py tiles 0..11
# Note: Tile 4 (`5c3f18`) is intentionally calibrated dark so voyager_pbr's `(rgb**2.2)*2.7` yields a
# subtle warm candlelit ember (~0.29 linear R) — NEVER blasted white-bright glare!
PALETTE = "28364e 4d3f56 c59c56 5c4b3b 5c3f18"
FINISH = ["8b96a8", "2e2726", "523828", "968a78", "8c682c"]
TILE_OVERRIDES = {10: "141b28", 11: "263650"}

# Tile indices matching paint_v40.py (4x3 atlas, 2048x1536)
MANTLE = 0       # Deep weathered midnight-indigo expedition wool (Hood, cowl, shoulder mantle, Cape)
TUNIC = 1        # Weathered dusty-plum quilted expedition coat & outer split robe panels (Flap0/1)
BRASS = 2        # Hammered antique pilgrim brass (star pendant, brooches, medallion, compass fob, buckles)
MASK = 3         # Patinated engraved hammered-bronze pilgrim mask (frontal planar UV-mapped!)
EMBER = 4        # Subdued non-glare warm amber-ember inner pupil glint (`5c3f18`)
SILVER = 5       # Oxidized celestial silver-pewter / brushed frontier titanium (clasps, trim, compass cage)
UNDERROBE = 6    # Deep weathered charcoal-umber under-robe, trousers & rugged boot soles
LEATHER = 7      # Distressed dark saddle leather (belt, straps, satchels, forearm/glove wraps, boots)
LINEN = 8        # Weathered oatmeal-taupe expedition linen & canvas (upper sleeves, center tabard, rucksack/bedroll)
OPTIC_GLASS = 9  # Subdued non-glare smoked warm amber-gold optical eyewear glazing
LINING = 10      # Deep void-midnight shadow wool lining (inner Hood shadow cavity, inner Cape & Flap backing)
STOLE_RUNE = 11  # Celestial astral-rune embroidered midnight-indigo wool (hanging Sash stole & border trims)

SURFACE_KINDS = {
    0: "cloth",
    1: "cloth",
    2: "brass",
    3: "brass",
    4: "signal",
    5: "metal",
    6: "cloth",
    7: "leather",
    8: "canvas",
    9: "glass",
    10: "cloth",
    11: "cloth",
}

HEAD_PIVOT = (0.0, 0.0, 1.483)
BRIDGE_Z = 1.658
CAPE_PIVOT = (0.0, 0.14, 1.38)
SASH_PIVOT = (0.0, -0.175, 0.93)


def _add_sheet(s, outer_rows, inner_rows, outer_tile, inner_tile=LINING, edge_tile=None, edge_radius=0.0028):
    """Double-sided cloth sheet with real thickness and optional stitched hem welt."""
    s.rings(outer_rows, outer_tile, True, False)
    s.rings([row[::-1] for row in inner_rows], inner_tile, True, False)
    if edge_tile is not None:
        s.line(outer_rows[0], edge_radius, edge_tile, n=6)


def _strap_ribbon(s, path, half_w, half_t, tile, stitch_tile=None):
    """Flat beveled saddle-leather strap hugging the torso smoothly."""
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
    if stitch_tile is not None:
        for idx in (1, 2):
            s.line([r[idx] for r in rows], 0.0012, stitch_tile, n=5)


def _pilgrim_star(s, center, r_major, r_minor, depth, tile=BRASS, yaw=0.0, pitch=0.0):
    """Sculpted 8-pointed compass-star pilgrim brooch / chest pendant (faithful to SourceCrops/40.jpg!)."""
    cx, cy, cz = center
    cyaw, syaw = cos(yaw), sin(yaw)
    cpit, spit = cos(pitch), sin(pitch)

    def _pt(lx, ly, lz):
        # Pitch around X then yaw around Z, facing -Y front
        y1 = ly * cpit - lz * spit
        z1 = ly * spit + lz * cpit
        x2 = lx * cyaw - y1 * syaw
        y2 = lx * syaw + y1 * cyaw
        return (cx + x2, cy + y2, cz + z1)

    # 8 alternating long cardinal + shorter diagonal faceted compass rays (bold sculptural relief like 40.jpg!)
    ring_back, ring_mid, ring_front = [], [], []
    for k in range(16):
        ang = k * tau / 16.0
        if k % 4 == 0:
            rad = r_major * (1.18 if k in (0, 8) else 1.06)
        elif k % 2 == 0:
            rad = r_minor * 1.24
        else:
            rad = r_minor * 0.64
        lx = rad * sin(ang)
        lz = rad * cos(ang)
        ring_back.append(_pt(lx, depth * 0.35, lz))
        ring_mid.append(_pt(lx * 1.03, -depth * 0.30, lz * 1.03))
        ring_front.append(_pt(lx * 0.28, -depth * 1.05, lz * 0.28))

    s.rings([ring_back, ring_mid, ring_front], tile, False, True)
    # Central faceted antique-brass boss & subtle burnished stud
    s.orb(_pt(0.0, -depth * 0.92, 0.0), (r_minor * 0.48, depth * 0.62, r_minor * 0.48), tile, 14, 8)
    s.orb(_pt(0.0, -depth * 1.22, 0.0), (r_minor * 0.16, depth * 0.30, r_minor * 0.16), SILVER, 10, 6)


def _wrapped_leather_bands(s, x, z_bot, z_top, r_bot, r_top, num_wraps=8, y_scale=1.08, side=1):
    """Sculpted overlapping spiral weathered saddle-leather bindings (forearms & boot gaiters, 40.jpg!)."""
    span = z_top - z_bot
    for j in range(num_wraps):
        rows = []
        tilt_dir = 1.0 if (j % 2 == 0) else -1.0
        for v in (0.0, 0.16, 0.50, 0.84, 1.0):
            row = []
            t = (j + v * 1.25) / float(num_wraps)
            t_c = min(1.0, max(0.0, t))
            base_r = r_bot + (r_top - r_bot) * t_c
            bulge = 0.0040 * sin(pi * v)
            for a in np.linspace(0.0, tau, 28, endpoint=False):
                ca, sa = cos(a), sin(a)
                spiral = 0.0078 * tilt_dir * cos(a + 0.55 * j * side) + 0.0020 * sin(3.0 * a + j)
                r = base_r + bulge + 0.0016 * sin(2.0 * a + j)
                hz = z_bot + span * t_c + spiral
                row.append((x + r * ca, r * y_scale * sa, hz))
            rows.append(row)
        s.rings(rows, LEATHER, True, False)
        s.line(rows[0] + rows[0][:1], 0.0018, UNDERROBE, n=5)


def cloth_keys(obj, vertices, group_name):
    """Smooth zero-clip Flow (stride billow) and Sway (turn-lag drape) shape keys for Cape, Sash, Flap0/1, Hood."""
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
        # CRITICAL ZERO-CLIP PHYSICS: shifts hanging stole + oatmeal center drape forward (-Y) during stride
        # so thighs and knees never pierce the hanging cloth across Stride, Step, Bump, Reply, Recovery!
        ripple = (0.008 * np.sin(t * 5.0 + x * 16.0) + 0.004 * np.cos(t * 8.0 - x * 22.0)) * pin
        dx = 0.010 * np.sin(t * 4.2) * pin
        dy = -0.112 * pin - 0.018 * (t ** 1.6) + ripple
        dz = 0.030 * pin * (0.45 + 0.55 * t)
        flow_delta = np.column_stack((dx, dy, dz))

        sx = 0.062 * pin * (0.76 + 0.24 * np.cos(t * 4.0))
        sy = -0.020 * pin * (0.40 + 0.60 * np.abs(np.sin(t * pi)))
        sz = 0.012 * pin * t
        sway_delta = np.column_stack((sx, sy, sz))

    elif group_name == "Cape":
        ripple = (0.016 * np.sin(x * 13.0 + t * 4.8) + 0.008 * np.cos(x * 22.0 - t * 3.5)) * pin
        dx = 0.028 * np.sign(x) * np.clip(np.abs(x) / 0.34, 0.0, 1.0) * pin
        dy = 0.135 * pin + 0.022 * (t ** 2) * np.cos(x * 9.0) + ripple
        dz = 0.034 * pin * t + 0.008 * np.cos(x * 11.0 + t * 3.8) * pin
        flow_delta = np.column_stack((dx, dy, dz))

        sx = 0.105 * pin * (0.75 + 0.25 * np.cos(t * 4.0))
        sy = 0.024 * pin * np.sin(x * 10.0 + t * 4.4)
        sz = 0.014 * pin * np.abs(np.sin(t * pi))
        sway_delta = np.column_stack((sx, sy, sz))

    elif group_name == "Hood":
        # Pin front brow arch & upper crown cleanly; softly billow rear drape (+Y) & lower cowl hem
        back_mask = np.clip((y - 0.01) / 0.16, 0.0, 1.0)
        lower_mask = np.clip((0.16 - z) / 0.26, 0.0, 1.0)
        soft_w = np.clip(0.65 * back_mask + 0.35 * lower_mask * (0.4 + 0.6 * back_mask), 0.0, 1.0) ** 1.4
        ripple = np.sin(z * 20.0 + x * 14.0) * 0.004 * soft_w
        flow_delta = np.column_stack((0.004 * np.sign(x) * soft_w + ripple * 0.35, 0.022 * soft_w + ripple, 0.004 * soft_w))
        sway_delta = np.column_stack((0.020 * soft_w * (0.76 + 0.24 * np.cos(z * 14.0)), 0.006 * soft_w * np.sin(x * 16.0), 0.003 * soft_w))

    elif group_name.startswith("Flap"):
        side = 1.0 if (group_name.endswith("1") or float(np.mean(x)) >= 0.0) else -1.0
        world_x = x + side * 0.095
        is_front = np.clip((-y - 0.06) / 0.12, 0.0, 1.0)
        is_rear = np.clip((y - 0.03) / 0.14, 0.0, 1.0)
        ripple = 0.008 * np.sin(world_x * 14.0 + t * 4.4) * pin
        dx = side * 0.044 * pin + 0.005 * np.sin(y * 12.0 + t * 3.8) * pin
        dy = (-0.026 * is_front + 0.048 * is_rear + 0.012 * (1.0 - is_front - is_rear)) * pin + ripple
        dz = 0.018 * pin * t
        flow_delta = np.column_stack((dx, dy, dz))

        sx = 0.046 * pin * (0.78 + 0.22 * np.cos(t * 4.0))
        sy = 0.016 * pin * np.sin(x * 11.0 + t * 4.4)
        sz = 0.010 * pin * t
        sway_delta = np.column_stack((sx, sy, sz))

    else:
        ripple = 0.010 * np.sin(x * 14.0 + t * 4.5) * pin
        flow_delta = np.column_stack((0.010 * np.sin(t * 5.0) * pin, 0.055 * pin + ripple, 0.016 * pin * t))
        sway_delta = np.column_stack((0.040 * pin, 0.014 * pin * np.sin(x * 11.0), 0.008 * pin * t))

    flow.data.foreach_set("co", (rest + flow_delta).astype("f4").ravel())
    sway.data.foreach_set("co", (rest + sway_delta).astype("f4").ravel())


def build(s):
    build_torso_mantle_and_pack(s)
    build_sash_and_stole(s)
    build_cape(s)
    build_flaps(s)
    build_legs_and_boots(s)
    build_arms_and_gloves(s)
    build_head_mask_and_hood(s)


def build_torso_mantle_and_pack(s):
    """Layered weathered expedition travel garments (`Chest`, pivot (0, 0, 0.913)):
    - Quilted dusty-plum surplice travel coat + dark charcoal under-pelvis foundation
    - Lush 3-fold coiled midnight-indigo wool neck cowl & asymmetric draped celestial-embroidered mantle
    - Signature antique brass brooches: 8-pointed chest star pendant, right-chest star brooch,
      left-shoulder embossed celestial medallion & secondary pilgrim badge (all straight from 40.jpg!)
    - Upper section of vertical celestial-embroidered indigo stole descending down left chest (+X)
    - Crossed saddle-leather satchel straps, heavy expedition utility belt, twin hip satchels &
      hanging hammered-brass pilgrim's compass / micro-lantern fob
    - Low-profile weathered canvas traveler's rucksack + rolled bedroll tucked cleanly on upper back
    """
    s.group("Chest", (0.0, 0.0, 0.913))

    # --- 1. Dark Charcoal-Umber Pelvis Foundation (guarantees zero hip/thigh gap!) ---
    s.form([
        (0.785, 0.138, 0.108),
        (0.860, 0.156, 0.120),
        (0.945, 0.154, 0.120),
    ], UNDERROBE, 32)

    # --- 2. Quilted Dusty-Plum / Charcoal-Lavender Expedition Travel Coat ---
    profile = [
        (0.945, 0.156, 0.124, 0.0),
        (1.020, 0.150, 0.122, 0.0),
        (1.105, 0.162, 0.132, -0.004),
        (1.195, 0.180, 0.144, -0.008),
        (1.285, 0.194, 0.146, -0.008),
        (1.355, 0.196, 0.134, -0.004),
        (1.408, 0.172, 0.112, 0.0),
        (1.456, 0.104, 0.092, 0.0),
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
            # Subtle overlapping surplice coat fold & organic expedition creasing
            diag_fold = 0.0050 * sin((ca * 4.2 + t * 5.0) * pi * 0.60) * front * sin(pi * t)
            side_crease = 0.0026 * cos(5.0 * a + 6.0 * t) * sin(pi * t)
            row.append(((wx + diag_fold + side_crease) * ca, dy + (wy + diag_fold + side_crease) * sa, z))
        t_rows.append(row)
    s.rings(t_rows, TUNIC, True, True)

    # Diagonal surplice coat overlapping front lapel seams & warm-tan piping (straight from 40.jpg!)
    s.line([
        (-0.088, -0.144, 1.335),
        (-0.032, -0.156, 1.242),
        (0.030, -0.150, 1.132),
        (0.056, -0.138, 1.025),
    ], 0.0038, UNDERROBE, n=6)
    s.line([
        (-0.084, -0.146, 1.335),
        (-0.028, -0.158, 1.242),
        (0.034, -0.152, 1.132),
        (0.060, -0.140, 1.025),
    ], 0.0018, LINEN, n=5)
    # Secondary inner V-lapel fold on right chest (-X)
    s.line([
        (0.072, -0.146, 1.330),
        (0.014, -0.156, 1.248),
        (-0.046, -0.146, 1.148),
    ], 0.0030, UNDERROBE, n=6)

    # Dark inner neck shroud rising smoothly into Head cavity (ZERO gap during head turns!)
    s.form([
        (1.425, 0.106, 0.098),
        (1.480, 0.086, 0.084),
        (1.545, 0.074, 0.074),
    ], LINING, 28)

    # --- 3. Lush Coiled 3-Fold Midnight-Indigo Wool Neck Cowl / Scarf (straight from 40.jpg!) ---
    # Rises cleanly right beneath the bronze mask chin so ZERO exposed neck cylinder shows in Neutral Light!
    for j in range(3):
        cowl_rows = []
        for t in np.linspace(0.0, 1.0, 16):
            ring = []
            for a in np.linspace(0.0, tau, 64, endpoint=False):
                ca, sa = cos(a), sin(a)
                front = max(0.0, -sa)
                back = max(0.0, sa)
                bulge = sin(pi * t) ** 0.78
                v_dip = exp(-((ca + 0.04) / 0.78) ** 2) * (front ** 1.10)
                pleat = (
                    0.0054 * sin(5.0 * a + 1.6 * j + 2.4 * t) * bulge
                    + 0.0028 * cos(9.0 * a - 1.5 * t) * bulge
                )
                rx = 0.172 - 0.020 * j + 0.018 * bulge + pleat
                ry = 0.152 - 0.016 * j + 0.016 * bulge + 0.014 * front * (1.0 - 0.35 * j) + pleat
                # Taper top ring cleanly inside the Hood hem right up under the bronze mask chin!
                if j == 2:
                    taper_top = max(0.0, (t - 0.34) / 0.66)
                    rx *= (1.0 - 0.28 * taper_top)
                    ry *= (1.0 - 0.22 * taper_top)
                h = (
                    1.356 + 0.042 * j + 0.066 * t
                    - (0.056 - 0.014 * j) * v_dip * (1.0 - 0.35 * t)
                    + 0.014 * back
                    + 0.0045 * cos(4.0 * a - 1.2 * j) * bulge
                )
                ring.append((rx * ca, ry * sa - 0.012 * front, h))
            cowl_rows.append(ring)
        s.rings(cowl_rows, MANTLE, True, True)
        if j < 2:
            s.line(cowl_rows[1] + cowl_rows[1][:1], 0.0022, LINING, n=5)

    # --- 4. Asymmetric Draped Weathered Wool Shoulder Mantle (with Celestial-Embroidered Border, 40.jpg!) ---
    # Sweeps smoothly across chest & collarbones to blend seamlessly with the draped shoulder caps on Upper0/1!
    n_mv, n_mu = 22, 68
    m_outer, m_inner = [], []
    for v in np.linspace(0.0, 1.0, n_mv):
        o_row, i_row = [], []
        drop = 1.0 - v
        for u in np.linspace(0.0, 1.0, n_mu, endpoint=False):
            a = u * tau
            ca, sa = cos(a), sin(a)
            front = max(0.0, -sa)
            back = max(0.0, sa)
            shoulders = abs(ca) ** 1.35
            left_bias = max(0.0, ca)
            right_bias = max(0.0, -ca)

            pleat = (
                0.0070 * sin(7.0 * a + 2.2 * drop)
                + 0.0038 * cos(13.0 * a - 3.0 * drop)
            ) * (drop ** 0.90)

            rx = 0.156 + (0.148 * shoulders + 0.044 * (1.0 - shoulders)) * (drop ** 0.78) + pleat
            ry = 0.136 + (0.048 * front + 0.068 * back + 0.036 * shoulders) * (drop ** 0.80) + pleat * 0.85

            # Front center V-cutout opens cleanly to showcase the prominent 8-pointed chest star pendant!
            front_cut = 0.098 * exp(-(ca / 0.44) ** 2) * (front ** 1.35)
            z_hem = (
                1.268
                - 0.052 * (right_bias ** 1.2)
                - 0.062 * (left_bias ** 1.2)
                + front_cut
                - 0.034 * (back ** 1.3)
                + 0.008 * sin(8.0 * a + 0.4)
            )
            z_top = 1.440 + 0.012 * back - 0.008 * front
            z_pt = z_hem + (z_top - z_hem) * v

            o_row.append((rx * ca, ry * sa - 0.010 * front, z_pt))
            i_row.append(((rx - 0.0065) * ca, (ry - 0.0065) * sa - 0.008 * front, z_pt + 0.003 * drop))
        m_outer.append(o_row)
        m_inner.append(i_row)

    s.rings(m_outer, MANTLE, True, True)
    s.rings([r[::-1] for r in m_inner], LINING, True, True)
    # Celestial silver-blue embroidered border band along lower edge of shoulder mantle (exact from 40.jpg!)
    s.rings(m_outer[:5], STOLE_RUNE, True, True)
    s.line(m_outer[0] + m_outer[0][:1], 0.0028, SILVER, n=6)
    s.line(m_outer[4] + m_outer[4][:1], 0.0016, SILVER, n=5)

    # --- 5. Signature Antique Brass Pilgrim Star Brooches, Medallion & Chest Star Pendant (40.jpg!) ---
    # A. Right-chest mantle 8-pointed brass compass-star brooch (-X, viewer's left — proud on outer fold!)
    _pilgrim_star(s, (-0.118, -0.192, 1.334), r_major=0.052, r_minor=0.025, depth=0.013, tile=BRASS, yaw=-0.30, pitch=-0.06)

    # B. Left-shoulder round embossed antique-brass celestial disc medallion (+X, viewer's right — proud!)
    med_c = (0.124, -0.184, 1.356)
    s.bar((med_c[0] - 0.004, med_c[1] + 0.012, med_c[2]), (med_c[0] + 0.004, med_c[1] - 0.011, med_c[2]), 0.030, BRASS, 0.028, n=24)
    s.hoop((med_c[0] + 0.004, med_c[1] - 0.011, med_c[2]), 0.027, 0.0040, BRASS, True, 24)
    s.hoop((med_c[0] + 0.005, med_c[1] - 0.013, med_c[2]), 0.017, 0.0024, SILVER, True, 20)
    s.orb((med_c[0] + 0.006, med_c[1] - 0.014, med_c[2]), (0.010, 0.004, 0.010), BRASS, 12, 8)

    # C. Center-chest 8-pointed brass pilgrim star pendant hanging cleanly proud & catching overhead key light!
    for side in (-1, 1):
        s.line([
            (side * 0.068, -0.156, 1.366),
            (side * 0.036, -0.172, 1.304),
            (side * 0.006, -0.180, 1.258),
        ], 0.0034, LEATHER, n=6)
    _pilgrim_star(s, (0.0, -0.186, 1.224), r_major=0.060, r_minor=0.028, depth=0.014, tile=BRASS, yaw=0.0, pitch=-0.10)

    # D. Secondary small round brass emblem pin just below right mantle lapel (-X, visible in 40.jpg!)
    s.bar((-0.098, -0.150, 1.224), (-0.098, -0.166, 1.224), 0.019, BRASS, 0.017, n=18)
    s.hoop((-0.098, -0.167, 1.224), 0.015, 0.0022, SILVER, True, 16)

    # --- 6. Upper Chest Portion of Vertical Celestial-Embroidered Pilgrim Stole (+X, viewer's right!) ---
    # Descends seamlessly from beneath the left-shoulder brass medallion straight down into the belt,
    # continuing below the belt as the independent flowing `Sash` stole!
    st_o, st_i = [], []
    for v in np.linspace(0.0, 1.0, 14):  # 0 = belt waist (0.955), 1 = under left shoulder medallion (1.345)
        z_st = 0.955 + 0.390 * v
        y_st = -0.158 - 0.018 * sin(pi * v) + 0.004 * v
        o_r, i_r = [], []
        for u in np.linspace(0.0, 1.0, 10):
            px = 0.074 + 0.072 * u
            arch = 0.008 * ((2.0 * u - 1.0) ** 2)
            o_r.append((px, y_st + arch, z_st))
            i_r.append((px, y_st + arch + 0.006, z_st))
        st_o.append(o_r)
        st_i.append(i_r)
    _add_sheet(s, st_o, st_i, outer_tile=STOLE_RUNE, inner_tile=LINING)
    s.line([r[0] for r in st_o], 0.0026, SILVER, n=5)
    s.line([r[-1] for r in st_o], 0.0026, SILVER, n=5)

    # --- 7. Crossed Saddle-Leather Satchel Straps, Utility Belt, Twin Pouches & Compass/Lantern Fob ---
    # Diagonal saddle-leather expedition satchel strap (right shoulder -> left hip + back rucksack harness)
    diag_strap = [
        (-0.136, -0.098, 0.996),
        (-0.078, -0.148, 1.095),
        (-0.018, -0.162, 1.185),
        (0.056, -0.154, 1.280),
        (0.118, -0.114, 1.356),
        (0.132, 0.018, 1.392),
        (0.116, 0.140, 1.335),
        (0.068, 0.152, 1.160),
        (-0.056, 0.142, 1.015),
    ]
    _strap_ribbon(s, diag_strap, 0.018, 0.0055, LEATHER, stitch_tile=LINEN)
    # Companion left-to-right under-pack harness strap for visual balance & rucksack support
    back_strap = [
        (-0.116, 0.140, 1.335),
        (-0.132, 0.018, 1.392),
        (-0.122, -0.106, 1.350),
        (-0.096, -0.146, 1.268),
        (-0.092, -0.144, 1.150),
        (-0.118, -0.114, 1.012),
    ]
    _strap_ribbon(s, back_strap, 0.016, 0.0050, LEATHER, stitch_tile=LINEN)

    # Layered weathered dark-indigo cloth waist sash under the leather belt (matches 40.jpg!)
    s.form([
        (0.975, 0.164, 0.134),
        (1.015, 0.168, 0.138),
        (1.055, 0.164, 0.135),
    ], MANTLE, 34)
    s.line([(0.169 * cos(a), 0.139 * sin(a), 1.032) for a in np.linspace(0.0, tau, 35)], 0.0022, LINING, n=5)

    # Heavy weathered saddle-leather utility belt
    s.form([
        (0.946, 0.172, 0.142),
        (0.964, 0.178, 0.148),
        (1.008, 0.178, 0.148),
        (1.024, 0.170, 0.140),
    ], LEATHER, 36)
    for h_st in (0.966, 1.004):
        s.line([(0.179 * cos(a), 0.149 * sin(a), h_st) for a in np.linspace(0.0, tau, 37)], 0.0014, LINEN, n=5)

    # Secondary canted diagonal saddle-leather hip sling strap crossing front-pelvis (straight from 40.jpg!)
    s.line([
        (0.180 * cos(a), 0.149 * sin(a) - 0.006 * max(0.0, -sin(a)), 0.922 + 0.036 * cos(a + 0.55))
        for a in np.linspace(0.0, tau, 37)
    ], 0.011, LEATHER, n=8)

    # Antique-brass twin-bar expedition belt buckle (center front)
    s.block((0.0, -0.156, 0.986), (0.042, 0.012, 0.028), BRASS, 0.22)
    s.block((0.0, -0.166, 0.986), (0.028, 0.005, 0.018), LEATHER, 0.18)
    s.bar((0.0, -0.169, 0.970), (0.0, -0.169, 1.002), 0.0032, BRASS, n=8)
    # Small segmented leather scroll/ration belt pouches flanking center buckle (40.jpg!)
    for px_s in (-0.072, -0.106, 0.068):
        s.block((px_s, -0.148, 0.988), (0.014, 0.014, 0.024), LEATHER, 0.26)
        s.orb((px_s, -0.162, 0.990), (0.0034, 0.0028, 0.0034), BRASS, 8, 5)

    # Sculpted Right-Hip Weathered Leather Satchel Pouch (-X, viewer's left) with Brass Trefoil Clasp (40.jpg!)
    s.block((-0.154, -0.106, 0.900), (0.044, 0.032, 0.064), LEATHER, 0.32)
    s.block((-0.154, -0.124, 0.938), (0.046, 0.018, 0.028), LEATHER, 0.28)
    s.line([(-0.188, -0.142, 0.916), (-0.120, -0.142, 0.916)], 0.0016, LINEN, n=5)
    # Brass trefoil / fleur clasp on satchel flap
    s.orb((-0.154, -0.144, 0.922), (0.0085, 0.0045, 0.0110), BRASS, 10, 6)
    s.orb((-0.162, -0.143, 0.926), (0.0050, 0.0038, 0.0050), BRASS, 8, 5)
    s.orb((-0.146, -0.143, 0.926), (0.0050, 0.0038, 0.0050), BRASS, 8, 5)

    # Sculpted Left-Hip Weathered Leather Satchel Pouch (+X, viewer's right, tucked neatly beside stole!)
    s.block((0.164, -0.092, 0.904), (0.038, 0.030, 0.058), LEATHER, 0.32)
    s.block((0.164, -0.108, 0.940), (0.040, 0.018, 0.024), LEATHER, 0.28)
    s.orb((0.164, -0.128, 0.924), (0.0065, 0.0040, 0.0065), BRASS, 10, 6)

    # Hammered-Brass Pilgrim's Compass & Micro-Lantern Fob clipped to front-right belt (-X)!
    fx, fy, fz = -0.088, -0.162, 0.910
    s.hoop((fx, fy, 0.958), 0.010, 0.0024, BRASS, True, 14)
    s.bar((fx, fy, 0.934), (fx, fy, 0.952), 0.0030, BRASS, n=8)
    # Lantern top cap, bottom base, glass core & 4 slim brass guard bars
    s.bar((fx, fy, fz + 0.018), (fx, fy, fz + 0.026), 0.016, BRASS, 0.009, n=16)
    s.bar((fx, fy, fz - 0.024), (fx, fy, fz - 0.016), 0.016, BRASS, 0.016, n=16)
    s.bar((fx, fy, fz - 0.016), (fx, fy, fz + 0.018), 0.012, OPTIC_GLASS, 0.012, n=16)
    # Tiny subdued inner ember wick inside the micro-lantern fob!
    s.orb((fx, fy, fz + 0.001), (0.0052, 0.0052, 0.0085), EMBER, 10, 6)
    for k_b in range(4):
        ab = k_b * tau / 4.0 + 0.4
        bx, by = fx + 0.0145 * cos(ab), fy + 0.0145 * sin(ab)
        s.bar((bx, by, fz - 0.017), (bx, by, fz + 0.019), 0.0016, SILVER, n=6)

    # --- 8. Low-Profile Weathered Traveler's Rucksack & Rolled Bedroll on Back (tucked cleanly under Cape!) ---
    # Snug low-profile fit (y_max <= 0.198, z = 1.01..1.28) so flowing Cape drapes smoothly OVER it with ZERO piercing!
    s.block((0.0, 0.156, 1.120), (0.112, 0.038, 0.106), LINEN, 0.34)
    # Top weathered leather flap over rucksack
    s.block((0.0, 0.166, 1.196), (0.114, 0.034, 0.032), LEATHER, 0.32)
    # Twin vertical leather pack closure straps + antique-brass buckles
    for sx in (-0.058, 0.058):
        s.block((sx, 0.196, 1.122), (0.012, 0.007, 0.096), LEATHER, 0.22)
        s.block((sx, 0.202, 1.098), (0.014, 0.005, 0.015), BRASS, 0.20)
    # Compact Horizontal Rolled Expedition Bedroll lashed cleanly across top of rucksack (visible in Profile under Cape!)
    s.bar((-0.136, 0.160, 1.248), (0.136, 0.160, 1.248), 0.032, LINEN, 0.032, n=24)
    for sx in (-0.088, 0.088):
        s.bar((sx - 0.009, 0.160, 1.248), (sx + 0.009, 0.160, 1.248), 0.0345, LEATHER, 0.0345, n=20)
        s.block((sx, 0.195, 1.248), (0.009, 0.005, 0.013), BRASS, 0.18)
    for sx in (-0.136, 0.136):
        s.orb((sx, 0.160, 1.248), (0.009, 0.028, 0.028), UNDERROBE, 14, 8)


def build_sash_and_stole(s):
    """Independent hanging front cloth group (`Sash`, pivot (0, -0.175, 0.93)):
      1. Long celestial-rune embroidered midnight-indigo vertical pilgrim stole (+X, viewer's right)
         descending past the hip down to mid-thigh/knee with 6 individual sculpted fringe tassels (40.jpg!)
      2. Tucked weathered oatmeal-linen center expedition under-tabard/apron hanging cleanly between
         the split plum robe panels (40.jpg!)
    Floats proudly forward of thighs (`y = -0.168..-0.206`) with forward-clearing `cloth_keys()` -> ZERO clip!
    """
    s.group("Sash", SASH_PIVOT)

    # --- A. Hanging Celestial-Embroidered Indigo Pilgrim Stole (+X, viewer's right, exact match to 40.jpg!) ---
    n_v, n_u = 28, 14
    st_o, st_i = [], []
    for v in np.linspace(0.0, 1.0, n_v):  # 0 = bottom fringed hem (z=0.515), 1 = waist under belt (z=0.962)
        drop = 1.0 - v
        o_r, i_r = [], []
        y_base = -0.164 - 0.042 * (drop ** 0.88) - 0.007 * sin(drop * pi)
        # Slight graceful widening toward hem
        x_lo = 0.072 - 0.004 * drop
        x_hi = 0.148 + 0.012 * drop
        for u in np.linspace(0.0, 1.0, n_u):
            su = 2.0 * u - 1.0
            px = x_lo + (x_hi - x_lo) * u
            # Gentle subtle wind-ripple & soft cylindrical drape
            wave = 0.0045 * sin(2.6 * pi * u + 2.8 * drop) * (drop ** 1.1)
            arch = 0.008 * (su * su)
            # Subtle slanted hem edge matching 40.jpg!
            z_hem = 0.506 + 0.016 * u
            z = z_hem + (0.962 - z_hem) * v
            py = y_base + arch + wave
            o_r.append((px, py, z))
            i_r.append((px, py + 0.0068, z + 0.002 * drop))
        st_o.append(o_r)
        st_i.append(i_r)

    _add_sheet(s, st_o, st_i, outer_tile=STOLE_RUNE, inner_tile=LINING, edge_tile=SILVER, edge_radius=0.0028)
    s.line([r[0] for r in st_o], 0.0030, SILVER, n=6)
    s.line([r[-1] for r in st_o], 0.0030, SILVER, n=6)

    # 6 individual sculpted hanging fringe tassels + antique-brass bead caps along stole hem (40.jpg!)
    for kt in range(6):
        uf = (kt + 0.5) / 6.0
        tx = 0.074 + 0.082 * uf
        ty = -0.205 + 0.006 * ((2.0 * uf - 1.0) ** 2)
        tz_top = 0.508 + 0.015 * uf
        tz_bot = tz_top - 0.062 - 0.005 * sin(kt * 1.9)
        s.orb((tx, ty, tz_top - 0.004), (0.0048, 0.0048, 0.0055), BRASS, 10, 6)
        s.bar((tx, ty, tz_top - 0.006), (tx + 0.002 * sin(kt), ty - 0.004, tz_bot), 0.0042, MANTLE, 0.0026, n=8)
        s.orb((tx + 0.002 * sin(kt), ty - 0.004, tz_bot), (0.0032, 0.0032, 0.0040), SILVER, 8, 5)

    # --- B. Tucked Weathered Oatmeal-Linen Center Expedition Under-Tabard Drape (straight from 40.jpg!) ---
    ap_o, ap_i = [], []
    for v in np.linspace(0.0, 1.0, 22):  # 0 = tattered bottom tip (z~0.49), 1 = tucked under belt (z=0.945)
        drop = 1.0 - v
        o_r, i_r = [], []
        half_w = 0.044 + 0.026 * (drop ** 0.85)
        y_c = -0.156 - 0.040 * (drop ** 0.90)
        for u in np.linspace(0.0, 1.0, 14):
            su = 2.0 * u - 1.0
            # Natural weathered uneven hanging linen hem (higher on left, dipping asymmetrically like 40.jpg!)
            z_hem = 0.495 + 0.045 * (su * su) + 0.026 * su + 0.010 * sin(13.0 * u)
            z = z_hem + (0.945 - z_hem) * v
            fold = 0.0075 * sin(3.5 * pi * u + 1.4 * drop) * (drop ** 1.05)
            px = half_w * su - 0.008 * drop
            py = y_c + 0.010 * (su * su) + fold
            o_r.append((px, py, z))
            i_r.append((px * 0.99, py + 0.0062, z + 0.002 * drop))
        ap_o.append(o_r)
        ap_i.append(i_r)
    _add_sheet(s, ap_o, ap_i, outer_tile=LINEN, inner_tile=UNDERROBE)

    s.group("Chest", (0.0, 0.0, 0.913))


def build_cape(s):
    """Flowing weathered multi-pleat midnight-indigo pilgrim `Cape` (pivot (0, 0.14, 1.38)).

    Engineered to match SourceCrops/40.jpg:
      - 7 deep organic wool vertical folds billowing slightly wider & longer toward character's left (+X, viewer's right!)
      - Contours cleanly OVER & BEHIND the low-profile traveler's rucksack & bedroll (`y >= 0.236`) with ZERO clipping!
      - Celestial silver-blue embroidered border band (`STOLE_RUNE`) above a weathered tattered pilgrim hem (`z = 0.24..0.34`)
      - Deep void-midnight inner wool lining (`LINING`)
    """
    s.group("Cape", CAPE_PIVOT)

    n_v, n_u = 42, 56
    outer_rows, inner_rows = [], []
    vs = np.linspace(0.0, 1.0, n_v)  # 0 = tattered bottom hem, 1 = shoulder collar anchor
    us = np.linspace(0.0, 1.0, n_u)  # 0 = -X (right), 1 = +X (left)

    for v in vs:
        drop = 1.0 - v
        # Smooth generous back clearance over the tucked rucksack & bedroll (`y_pack <= 0.202`) -> ZERO piercing!
        pack_bulge = 0.056 * exp(-((v - 0.78) / 0.26) ** 2)
        y_base = 0.188 + pack_bulge + 0.050 * sin(drop * pi * 0.65) + 0.098 * (drop ** 1.15)
        # Asymmetric fullness sweeping gracefully wider on +X (viewer's right, matching 40.jpg!)
        x_right = -0.182 - 0.118 * (drop ** 0.90)
        x_left = 0.202 + 0.215 * (drop ** 0.88)

        o_row, i_row = [], []
        for u in us:
            su = 2.0 * u - 1.0
            px_base = x_right + (x_left - x_right) * u
            wrap = -0.028 * (su * su) * (0.25 + 0.75 * v)

            pleat_env = (drop ** 1.05) * (0.85 + 0.15 * (1.0 - su * su))
            pleat_y = (
                0.024 * cos(7.0 * pi * u)
                + 0.011 * sin(13.0 * pi * u + 0.45 * drop)
                + 0.004 * cos(21.0 * pi * u - 0.7 * drop)
            ) * pleat_env
            pleat_x = 0.006 * sin(7.0 * pi * u) * pleat_env

            # Authentic weathered tattered pilgrim cape hem (sweeps lower on +X just like 40.jpg!)
            tatter = (
                0.020 * sin(15.0 * pi * u + 0.7)
                + 0.012 * cos(27.0 * pi * u - 0.4)
                + 0.007 * sin(41.0 * pi * u)
            ) * ((1.0 - v) ** 2.2)
            z_hem = 0.335 - 0.095 * (u ** 1.25) + 0.024 * (su * su) + tatter
            z_top = 1.392 - 0.014 * (su * su)
            z = z_hem + (z_top - z_hem) * v

            px = px_base + pleat_x
            py = y_base + wrap + pleat_y
            o_row.append((px, py, z))
            i_row.append((px * 0.992, py - 0.0078, z + 0.0025 * drop))

        # Reverse row order so outward normals face +Y (Back camera)
        outer_rows.append(o_row[::-1])
        inner_rows.append(i_row[::-1])

    _add_sheet(s, outer_rows, inner_rows, outer_tile=MANTLE, inner_tile=LINING, edge_tile=LINING, edge_radius=0.0026)
    # Celestial-embroidered midnight-indigo border band along lower cape hem (40.jpg!)
    s.rings(outer_rows[:5], STOLE_RUNE, True, False)
    s.line(outer_rows[4], 0.0020, SILVER, n=5)
    for edge in (0, -1):
        s.line([r[edge] for r in outer_rows], 0.0028, LINING, n=5)
    s.line(outer_rows[-1], 0.0082, MANTLE, n=8)

    s.group("Chest", (0.0, 0.0, 0.913))


def build_flaps(s):
    """Tattered-hem double-layer split pilgrim robe panels (`Flap0` & `Flap1`, pivots (±0.095, 0, 0.913)).

    Directly captures SourceCrops/40.jpg's iconic layered expedition skirt silhouette:
      - Outer layer: weathered dusty-plum travel coat panels (`TUNIC` Tile 1) with antique-tan/brass
        stitched border trim and worn jagged lower hem (`z = 0.35..0.44`), parted in a crisp inverted V
        in front to frame the oatmeal center tabard!
      - Inner lower layer: darker weathered charcoal-umber under-robe skirt (`UNDERROBE` Tile 6)
        descending smoothly beneath the plum panels (`z = 0.22..0.34`, frayed notched hem)!
      - Generous radial thigh & knee clearance (+88..110mm) + outward-clearing `cloth_keys()` -> ZERO clip!
    """
    for side in (-1, 1):
        k = int(side > 0)
        s.group("Flap" + str(k), (side * 0.095, 0.0, 0.913))

        # --- Layer 1: Outer Dusty-Plum Split Expedition Coat Panel (`TUNIC`) ---
        n_v, n_u = 30, 34
        outer_rows, inner_rows = [], []
        for v in np.linspace(0.0, 1.0, n_v):
            drop = 1.0 - v
            o_row, i_row = [], []
            for u in np.linspace(0.0, 1.0, n_u):
                # Inverted-V front parting revealing the oatmeal center tabard & dark under-robe cleanly!
                front_part = 0.56 * (drop ** 0.85) * ((1.0 - u) ** 1.25)
                ang = -1.34 + front_part + u * (2.88 - front_part)
                ca, sa = cos(ang), sin(ang)
                is_front = max(0.0, -sa)
                is_back = max(0.0, sa)

                pleat_env = drop ** 1.08
                pleat = (
                    0.015 * sin(6.0 * pi * u + 0.45 * drop)
                    + 0.006 * cos(12.0 * pi * u - 0.60 * drop)
                ) * pleat_env

                r_x = 0.122 + 0.072 * (drop ** 0.92) + 0.026 * (drop ** 2.1) + pleat
                r_y = 0.132 + (0.054 + 0.022 * is_back - 0.008 * is_front) * (drop ** 0.88) + pleat * 0.85

                # Authentic weathered frayed/notched expedition hem (z ~ 0.36..0.44)
                tatter = (
                    0.016 * sin(17.0 * u + 0.9 * side)
                    + 0.010 * cos(29.0 * u - 0.4)
                    + 0.006 * sin(43.0 * u)
                ) * ((1.0 - v) ** 2.4)
                front_lift = 0.072 * ((1.0 - u) ** 1.75)
                z_hem = 0.358 + front_lift + 0.024 * is_back + tatter
                z_top = 0.962 - 0.008 * is_front
                z = z_hem + (z_top - z_hem) * v

                cx = side * (0.092 + 0.022 * drop)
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

        _add_sheet(s, outer_rows, inner_rows, outer_tile=TUNIC, inner_tile=LINING, edge_tile=LINEN, edge_radius=0.0028)
        # Antique warm-tan/brass stitched welt border along front inverted-V split & lower hem (40.jpg!)
        front_edge = [r[0 if side > 0 else -1] for r in outer_rows]
        s.line(front_edge, 0.0036, LINEN, n=6)
        s.line([(p[0] * 1.004, p[1] * 1.004, p[2] + 0.018) for p in outer_rows[1]], 0.0020, BRASS, n=5)

        # --- Layer 2: Inner Darker Weathered Charcoal-Umber Under-Robe Skirt Hem (`UNDERROBE`, 40.jpg!) ---
        # Tucked neatly 14mm inside the outer plum coat panel, peeking out gracefully below z=0.38 down to z=0.22!
        u_outer, u_inner = [], []
        for v in np.linspace(0.0, 1.0, 22):  # 0 = tattered bottom hem (z~0.22), 1 = tucked inside waist (z=0.76)
            drop = 1.0 - v
            o_r, i_r = [], []
            for u in np.linspace(0.0, 1.0, 26):
                front_part = 0.42 * (drop ** 0.90) * ((1.0 - u) ** 1.35)
                ang = -1.24 + front_part + u * (2.78 - front_part)
                ca, sa = cos(ang), sin(ang)
                is_back = max(0.0, sa)

                pleat = (0.011 * sin(5.0 * pi * u + 0.3 * drop) + 0.005 * cos(11.0 * pi * u)) * (drop ** 1.1)
                r_x = 0.110 + 0.068 * (drop ** 0.92) + pleat
                r_y = 0.118 + (0.048 + 0.018 * is_back) * (drop ** 0.90) + pleat * 0.85

                tatter = (0.020 * sin(19.0 * u - 0.7 * side) + 0.012 * cos(33.0 * u)) * ((1.0 - v) ** 2.3)
                z_hem = 0.218 + 0.036 * ((1.0 - u) ** 1.8) + 0.022 * is_back + tatter
                z_top = 0.740
                z = z_hem + (z_top - z_hem) * v

                cx = side * (0.092 + 0.020 * drop)
                cy = 0.006 + 0.010 * drop
                px = cx + side * r_x * ca
                py = cy + r_y * sa
                if side * px < 0.014:
                    px = side * 0.014
                o_r.append((px, py, z))
                ix = cx + side * max(0.02, r_x - 0.0060) * ca
                if side * ix < 0.016:
                    ix = side * 0.016
                i_r.append((ix, cy + max(0.02, r_y - 0.0060) * sa, z + 0.002 * drop))
            u_outer.append(o_r if side > 0 else o_r[::-1])
            u_inner.append(i_r if side > 0 else i_r[::-1])

        _add_sheet(s, u_outer, u_inner, outer_tile=UNDERROBE, inner_tile=LINING, edge_tile=UNDERROBE, edge_radius=0.0024)

    s.group("Chest", (0.0, 0.0, 0.913))


def build_legs_and_boots(s):
    """Tailored dark charcoal-umber expedition trousers (`Thigh0/1`) + scuffed dark saddle-leather
    buckled expedition boots with overlapping leather shin gaiter wraps (`Shin0/1`, `Foot0/1`, 40.jpg!).
    """
    for k, side in enumerate((-1, 1)):
        x = side * 0.095

        # --- Thigh: Dark Weathered Charcoal-Umber Expedition Trousers (cleanly inside Flaps/Sash!) ---
        s.group("Thigh" + str(k), (x, 0.0, 0.913))
        rows = []
        for t in np.linspace(0.0, 1.0, 24):
            z = 0.460 + 0.466 * t
            rx = 0.062 + 0.020 * (t ** 0.75)
            ry = 0.066 + 0.022 * (t ** 0.75)
            row = []
            for a in np.linspace(0.0, tau, 26, endpoint=False):
                crease = 0.040 * sin(7.0 * pi * t + 1.6 * cos(a) + side * 0.5) * sin(pi * t)
                row.append((x + rx * cos(a) * (1.0 + crease), ry * sin(a) * (1.0 + crease), z))
            rows.append(row)
        s.rings(rows, UNDERROBE, True, True)

        # --- Shin: Dark Trouser Knee + Scuffed Buckled Leather Expedition Boot Shaft & Gaiter Wraps ---
        s.group("Shin" + str(k), (x, 0.0, 0.485))
        s.form([
            (0.320, 0.062, 0.068),
            (0.405, 0.066, 0.072),
            (0.468, 0.068, 0.074),
            (0.510, 0.065, 0.070),
        ], UNDERROBE, 26, x=x)

        # Rugged weathered saddle-leather boot shaft + overlapping spiral leather gaiter wraps (40.jpg!)
        s.form([
            (0.056, 0.056, 0.064),
            (0.140, 0.062, 0.070, 0.003),
            (0.240, 0.068, 0.076, 0.006),
            (0.338, 0.072, 0.080, 0.004),
            (0.365, 0.068, 0.076, 0.002),
        ], LEATHER, 28, x=x)
        _wrapped_leather_bands(s, x, 0.118, 0.348, 0.060, 0.073, num_wraps=6, y_scale=1.10, side=side)

        # Outer-calf hammered-brass boot buckles on ankle & upper shaft straps!
        for h_b, rx_b in ((0.138, 0.066), (0.324, 0.078)):
            s.form([(h_b - 0.009, rx_b, rx_b * 1.12), (h_b + 0.009, rx_b, rx_b * 1.12)], LEATHER, 24, x=x)
            s.block((x + side * (rx_b + 0.002), -0.006, h_b), (0.008, 0.018, 0.015), BRASS, 0.20)

        # --- Foot: Scuffed Buckled Dark Saddle-Leather Expedition Traveler's Boot (40.jpg!) ---
        s.group("Foot" + str(k), (x, 0.0, 0.078))
        s.form([
            (0.022, 0.074, 0.134, -0.052),
            (0.054, 0.076, 0.132, -0.054),
            (0.082, 0.070, 0.112, -0.038),
            (0.116, 0.062, 0.084, -0.014),
            (0.146, 0.058, 0.072, 0.0),
        ], LEATHER, 28, x=x)
        # Reinforced scuffed rounded expedition toe cap + leather bridge strap with brass buckle
        s.orb((x, -0.140, 0.048), (0.070, 0.056, 0.036), LEATHER, 22, 12)
        instep_strap = [
            (x - 0.074, -0.052, 0.038),
            (x - 0.066, -0.096, 0.086),
            (x, -0.112, 0.100),
            (x + 0.066, -0.096, 0.086),
            (x + 0.074, -0.052, 0.038),
        ]
        _strap_ribbon(s, instep_strap, 0.014, 0.0055, LEATHER)
        s.block((x + side * 0.070, -0.076, 0.072), (0.008, 0.016, 0.014), BRASS, 0.22)

        # Heavy matte charcoal-umber lugged expedition outsole + stitched welt
        s.form([
            (0.002, 0.076, 0.140, -0.054),
            (0.015, 0.081, 0.145, -0.054),
            (0.027, 0.078, 0.140, -0.054),
        ], UNDERROBE, 28, x=x)
        s.line([(x + 0.077 * cos(a), -0.054 + 0.138 * sin(a), 0.026) for a in np.linspace(0.0, tau, 29)], 0.0020, LINEN, n=5)
        for j_t in range(7):
            s.block((x, -0.164 + j_t * 0.034, 0.007), (0.064, 0.010, 0.007), UNDERROBE, 0.15)


def build_arms_and_gloves(s):
    """Billowing weathered oatmeal-taupe expedition linen upper sleeves (`Upper0/1`), tightly wound
    spiral saddle-leather forearm wraps (`Fore0/1`), and articulated wrapped leather pilgrim gloves
    (`Palm0/1`, `Digits0/1`) — 100% faithful to SourceCrops/40.jpg!
    """
    for k, side in enumerate((-1, 1)):
        x = side * 0.232

        # --- Upper Arm: Draped Midnight-Indigo Shoulder Mantle Cap + Billowing Oatmeal Linen Sleeve (40.jpg!) ---
        # Putting the draped midnight-indigo mantle cap directly on the upper deltoid of Upper0/1 makes
        # Corvus's shoulder silhouette match SourceCrops/40.jpg 100% cleanly with ZERO beige shoulder puffs
        # and ZERO arm-through-mantle clipping even when arms are raised in Bump & Reply!
        s.group("Upper" + str(k), (x, 0.0, 1.358))
        # Dark midnight inner shoulder core bridging cleanly into torso joint
        s.form([
            (1.240, 0.068, 0.074),
            (1.330, 0.076, 0.082),
            (1.392, 0.062, 0.068),
            (1.418, 0.036, 0.040),
        ], MANTLE, 26, x=x)

        # Billowing weathered oatmeal-taupe expedition linen sleeve emerging cleanly BELOW the mantle hem (z=1.028..1.265)!
        rows = []
        for u in np.linspace(0.0, 1.0, 22):
            z = 1.028 + 0.238 * u
            blouse = 0.022 * exp(-((u - 0.28) / 0.30) ** 2)
            taper_top = 1.0 - 0.22 * max(0.0, (u - 0.72) / 0.28)
            base_r = (0.058 + 0.014 * u + blouse) * taper_top
            row = []
            for a in np.linspace(0.0, tau, 28, endpoint=False):
                fold = (
                    0.062 * sin(7.0 * pi * u + 1.5 * cos(2.0 * a + side)) * sin(pi * u)
                    + 0.024 * cos(4.0 * a - 4.5 * u) * (1.0 - 0.4 * u)
                )
                r = base_r * (1.0 + fold)
                row.append((x + r * cos(a), 1.07 * r * sin(a), z))
            rows.append(row)
        s.rings(rows, LINEN, True, True)

        # Draped Multi-Fold Midnight-Indigo Wool Shoulder Mantle Cap with Celestial-Embroidered Hem (40.jpg!)
        cap_o, cap_i = [], []
        for t in np.linspace(0.0, 1.0, 20):  # 0 = draped mid-bicep hem (~z=1.20), 1 = softly sloped shoulder crown (z=1.425)
            o_row, i_row = [], []
            for a in np.linspace(0.0, tau, 38, endpoint=False):
                ca, sa = cos(a), sin(a)
                outward = max(0.0, side * ca)
                inward = max(0.0, -side * ca)
                # Smooth sloped pilgrim shoulder drape (NOT bulbous pads!)
                r = (0.100 - 0.014 * t + 0.016 * outward * (1.0 - t)) * (
                    1.0 - 0.90 * max(0.0, (t - 0.54) / 0.46) ** 1.80
                )
                pleat = 0.0052 * sin(5.0 * a + 2.8 * t) * (1.0 - t)
                # Gently scalloped outer mantle drape sweeping lower over outer bicep (~1.195) just like 40.jpg!
                z_c = min(
                    1.426,
                    1.226 + 0.200 * t - 0.036 * outward * (1.0 - t) + 0.022 * inward * (1.0 - t)
                    + 0.006 * sin(4.0 * a) * (1.0 - t),
                )
                o_row.append((x + (r + pleat) * ca, 1.08 * (r + pleat) * sa, z_c))
                i_row.append((x + max(0.004, r - 0.0055) * ca, 1.05 * max(0.004, r - 0.0055) * sa, min(1.427, z_c + 0.002)))
            cap_o.append(o_row)
            cap_i.append(i_row)
        s.rings(cap_o, MANTLE, True, True)
        s.rings([r[::-1] for r in cap_i], LINING, True, True)
        # Celestial silver-blue embroidered trim band along lower edge of shoulder mantle cap (blended seamlessly!)
        s.rings(cap_o[:4], STOLE_RUNE, True, True)
        s.line(cap_o[0] + cap_o[0][:1], 0.0024, MANTLE, n=6)

        # --- Forearm: Gathered Linen Elbow + Overlapping Spiral Saddle-Leather Wraps (40.jpg!) ---
        s.group("Fore" + str(k), (x, 0.0, 1.060))
        s.orb((x, 0.0, 1.056), (0.064, 0.068, 0.064), LINEN, 22, 12)
        s.form([
            (0.794, 0.038, 0.041),
            (0.866, 0.046, 0.050),
            (0.958, 0.056, 0.060),
            (1.042, 0.060, 0.064),
        ], UNDERROBE, 24, x=x)
        # 8 sculpted overlapping weathered dark saddle-leather forearm wraps from wrist to elbow!
        _wrapped_leather_bands(s, x, 0.802, 1.032, 0.042, 0.061, num_wraps=8, y_scale=1.08, side=side)
        # Small hammered-brass cuff buckle at outer wrist
        s.hoop((x, 0.0, 0.814), 0.045, 0.0030, LEATHER, False, 22)
        s.block((x + side * 0.046, -0.005, 0.814), (0.007, 0.014, 0.012), BRASS, 0.20)

        # --- Palm: Articulated Wrapped Saddle-Leather Pilgrim Glove (`Palm0/1`) ---
        s.group("Palm" + str(k), (x, 0.0, 0.798))
        # Dark leather under-glove palm
        s.form([
            (0.708, 0.041, 0.018),
            (0.722, 0.050, 0.023),
            (0.748, 0.048, 0.026, -0.003),
            (0.772, 0.042, 0.028, -0.003),
            (0.794, 0.034, 0.026),
            (0.812, 0.032, 0.023),
        ], UNDERROBE, 28, x=x)
        # Overlapping saddle-leather hand-wrap bands across palm & wrist + cross-strap between thumb & index
        for zh0, zh1, rx_h, ry_h in (
            (0.736, 0.760, 0.0505, 0.0265),
            (0.758, 0.782, 0.0465, 0.0285),
            (0.780, 0.804, 0.0395, 0.0278),
        ):
            s.form([(zh0, rx_h, ry_h, 0.001), (zh1, rx_h * 0.98, ry_h, 0.001)], LEATHER, 24, x=x)
        s.line([
            (x - side * 0.028, 0.020, 0.760),
            (x - side * 0.035, 0.002, 0.742),
            (x - side * 0.024, -0.020, 0.760),
        ], 0.0050, LEATHER, n=6)

        # Articulated wrapped leather opposable thumb
        s.orb((x - side * 0.026, -0.011, 0.760), (0.021, 0.020, 0.032), LEATHER, 16, 10, -0.29 * side)
        s.line([
            (x - side * 0.028, -0.009, 0.768),
            (x - side * 0.051, -0.020, 0.748),
            (x - side * 0.063, -0.032, 0.722),
            (x - side * 0.058, -0.042, 0.703),
        ], 0.0155, LEATHER, 0.0102, 12)
        s.orb((x - side * 0.058, -0.042, 0.703), (0.0098, 0.0102, 0.0104), UNDERROBE, 12, 8)
        for j in range(4):
            dx = side * (j - 1.5) * 0.024
            s.orb((x + dx, 0.015, 0.724), (0.0115, 0.0115, 0.0130), LEATHER, 12, 8)

        # --- Digits: Articulated Wrapped Leather Pilgrim Fingers (`Digits0/1`) ---
        s.group("Digits" + str(k), (x, 0.0, 0.722))
        for j in range(4):
            dx = side * (j - 1.5) * 0.024
            short = ((j - 1) ** 2) * 0.0045
            f_path = [
                (x + dx, 0.0, 0.726),
                (x + dx * 1.09, -0.006, 0.686 + short),
                (x + dx * 1.11, -0.024, 0.658 + short),
                (x + dx * 1.06, -0.048, 0.650 + short),
            ]
            s.line(f_path, 0.0122, LEATHER, 0.0092, 12)
            for joint in f_path[1:3]:
                s.orb(joint, (0.0112, 0.0120, 0.0120), LEATHER, 12, 8)
            s.line(f_path[-2:], 0.0102, UNDERROBE, 0.0090, 10)
            s.orb(f_path[-1], (0.0092, 0.0092, 0.0094), UNDERROBE, 12, 8)


def build_head_mask_and_hood(s):
    """Deeply recessed patinated engraved hammered-bronze pilgrim mask (`Head`, pivot (0, 0, 1.483)),
    subtly dimmed warm amber-gold optical eyewear (`Gaze`, pivot (0, -0.140, 1.665)), and softly
    rounded, deeply draped multi-fold woven midnight-indigo `Hood` (pivot (0, 0, 1.483), auto-mounted
    via `mount_walker_hood`)!
    """
    z = BRIDGE_Z  # 1.658 -> Gaze eye-center z + 0.007 = 1.665 (exact match to voyager_registry.gd 1.483 + 0.182!)

    # =========================================================================
    # 1. HEAD: Recessed Patinated Engraved Hammered-Bronze Pilgrim Mask (40.jpg!)
    # =========================================================================
    s.group("Head", HEAD_PIVOT)

    # Matte void-midnight cloth cranium & throat under-shroud (guarantees ZERO gap inside hood cavity!)
    s.orb((0.0, 0.016, z + 0.006), (0.118, 0.130, 0.148), LINING, 30, 18)
    s.form([
        (z - 0.210, 0.088, 0.084, -0.006),
        (z - 0.165, 0.080, 0.078, -0.012),
        (z - 0.130, 0.074, 0.072, -0.016),
    ], LINING, 26)

    # Sculpted Engraved Patinated Hammered-Bronze Pilgrim Mask (recessed cleanly at y ~ -0.128..-0.142
    # while Hood brow overhangs to y ~ -0.198 -> genuine deep architectural shadow!)
    w = 0.106
    profile = [
        (-0.144, 0.24, 0.044, -0.048),  # Refined tapered bronze mask chin
        (-0.124, 0.48, 0.074, -0.036),
        (-0.092, 0.68, 0.096, -0.022),  # Sculpted bronze jawline
        (-0.054, 0.80, 0.112, -0.014),
        (-0.020, 0.90, 0.122, -0.006),
        ( 0.018, 0.94, 0.125, -0.004),
        ( 0.058, 0.96, 0.125, -0.004),
        ( 0.098, 0.90, 0.120,  0.002),
        ( 0.136, 0.68, 0.096,  0.006),
        ( 0.162, 0.28, 0.048,  0.006),
    ]
    heights, *curves = zip(*profile)
    angles = list(np.linspace(0.0, tau, 84, endpoint=False))
    mask_rows = []
    for h in np.linspace(-0.144, 0.162, 56):
        size, d, dy = [np.interp(h, heights, curve) for curve in curves]
        row = []
        for a in angles:
            x_v = w * size * cos(a)

            def bump(cx, cy, rx, ry):
                return exp(-((abs(x_v) - cx) / rx) ** 2 - ((h - cy) / ry) ** 2)

            # Subtle corvid-pilgrim sculpted bronze planes (matching 40.jpg!):
            # Refined angular nasal bridge, forehead diamond crest, arched brow ridge, sculpted cheekbones,
            # deeply recessed eye orbits, and solemn minimal bronze mouth contour!
            forehead_diamond = 0.011 * bump(0.0, 0.038, 0.024, 0.036)
            nose_bridge = 0.022 * bump(0.0, -0.016, 0.011, 0.052) + 0.015 * bump(0.0, -0.040, 0.016, 0.013)
            brow_arch = 0.013 * bump(0.042, 0.034, 0.042, 0.014)
            cheek_planes = 0.016 * bump(0.056, -0.024, 0.032, 0.028)
            eye_recess = 0.022 * bump(0.040, 0.006, 0.028, 0.015)
            cheek_hollow = 0.009 * bump(0.066, -0.068, 0.019, 0.026)
            mouth_chin = (
                0.0065 * bump(0.0, -0.078, 0.028, 0.009)
                - 0.0050 * bump(0.0, -0.085, 0.026, 0.004)
                + 0.0075 * bump(0.0, -0.118, 0.024, 0.018)
            )
            front_w = max(0.0, -sin(a))
            y_v = dy + d * sin(a) - (
                forehead_diamond + nose_bridge + brow_arch + cheek_planes - eye_recess - cheek_hollow + mouth_chin
            ) * front_w
            row.append((x_v, y_v, z + h))
        mask_rows.append(row)

    s.rings(mask_rows, MASK, True, True)

    # Frontal planar UV projection on Tile 3 (`MASK`) so paint_v40.py's hammered-bronze forehead diamond,
    # shadowed eye sockets, and engraved filigree lines register with sub-millimeter precision!
    verts, faces, uv, _, _ = s.groups["Head"][-1]
    n_ang = len(angles)
    uv.clear()
    uv_span = 0.286
    for face in faces:
        if len(face) > 4:
            uv.extend([(0.08, 0.08)] * len(face))
            continue
        side_f = 1 if sum(verts[idx][0] for idx in face) >= 0.0 else -1
        for idx in face:
            vx, _, vz = verts[idx]
            rear = max(0.0, sin(angles[idx % n_ang]))
            vx_m = vx + (side_f * 0.130 - vx) * min(1.0, 4.0 * rear)
            u_c = float(np.clip(0.5 + vx_m / uv_span, 0.02, 0.98))
            v_c = float(np.clip(0.5 + (vz - 0.175) / uv_span, 0.02, 0.98))
            uv.append((u_c, v_c))

    # Deep void-shadow orbital housings & slim hammered-bronze ocular brow rims framing the dimmed eyewear
    for side in (-1, 1):
        ex = side * 0.039
        s.orb((ex, -0.119, z + 0.006), (0.026, 0.007, 0.011), LINING, 18, 8, -side * 0.14)
        # Subtle engraved bronze brow & lower ocular bezel lines
        upper_rim = [
            (ex + side * 0.026 * u_t, -0.129 + 0.008 * u_t * u_t, z + 0.013 + 0.003 * u_t - 0.006 * u_t * u_t)
            for u_t in np.linspace(-1.0, 1.0, 11)
        ]
        lower_rim = [
            (ex + side * 0.024 * u_t, -0.128 + 0.007 * u_t * u_t, z - 0.002 + 0.002 * u_t + 0.004 * u_t * u_t)
            for u_t in np.linspace(-1.0, 1.0, 11)
        ]
        s.line(upper_rim, 0.0024, BRASS, 0.0016, n=6)
        s.line(lower_rim, 0.0018, MASK, 0.0012, n=6)

    # =========================================================================
    # 2. GAZE: Dimmed Warm Amber-Gold Optical Eyewear (pivot (0, -0.140, 1.665)!)
    #    Resolves Cast_review.csv: "Dim the eyewear so head direction reads in shadow."
    #    Primary surface = physical smoked amber optical glass (Tile 9, ZERO glare!),
    #    with a tiny recessed warm-ember inner pupil slit (Tile 4 `#5c3f18`) so head
    #    direction reads cleanly in deep hood shadow without EVER blowing out white!
    # =========================================================================
    s.group("Gaze", (0.0, -0.140, z + 0.007))
    for side in (-1, 1):
        ex = side * 0.039
        # Dark bronze ocular lens bezel
        s.orb((ex, -0.1245, z + 0.006), (0.0175, 0.0038, 0.0068), UNDERROBE, 18, 8, -side * 0.14)
        # Subdued non-glare smoked warm amber-gold almond optical lens (Tile 9!)
        s.orb((ex, -0.1268, z + 0.006), (0.0142, 0.0030, 0.0050), OPTIC_GLASS, 18, 8, -side * 0.14)
        # Tiny deeply recessed subdued warm ember pinpoint pupil (Tile 4 `#5c3f18` -> soft candlelit glint!)
        s.orb((ex, -0.1286, z + 0.006), (0.0068, 0.0016, 0.0024), EMBER, 14, 6, -side * 0.14)

    # =========================================================================
    # 3. HOOD: Softly Rounded, Multi-Fold Deeply Draped Woven Midnight-Indigo Hood!
    #    Pivot (0, 0, 1.483) — auto-mounted by cantina_walker.gd via mount_walker_hood!
    #    Deep forward brow overhang (~60mm proud of bronze mask) casts real architectural shadow
    #    while opening cleanly around the cheekbones so mask contours & dimmed amber eyes read clearly!
    #    Framed by celestial silver-blue embroidered trim band (`STOLE_RUNE`, exact from 40.jpg!).
    # =========================================================================
    s.group("Hood", HEAD_PIVOT)

    n_v, n_u = 44, 60
    hood_prof = [
        # (v,    h_rel,  r_x,   r_y,  start_ang, back_droop)
        (0.00, -0.236, 0.166, 0.162, -1.34,  0.018),  # Deep lower return nested seamlessly into coiled wool cowl!
        (0.10, -0.186, 0.168, 0.170, -1.08,  0.026),  # Sweeping jawline cowl tuck hiding neck completely
        (0.22, -0.120, 0.160, 0.178, -0.96,  0.036),  # Draped side wool folds framing bronze chin & jaw
        (0.38, -0.020, 0.152, 0.190, -0.98,  0.048),  # Deep cheek shadow overhang (keeps both eyes visible!)
        (0.52,  0.048, 0.144, 0.200, -1.14,  0.056),  # Deep overhanging pilgrim brow shadow
        (0.64,  0.096, 0.130, 0.198, -1.34,  0.052),  # Graceful pointed-arch gothic/pilgrim brow rim (40.jpg!)
        (0.75,  0.142, 0.108, 0.182, -1.48,  0.038),  # Softly rounded closing hood peak
        (0.86,  0.184, 0.074, 0.146, -pi / 2, 0.022), # Softly rounded pilgrim crown slope
        (0.94,  0.210, 0.035, 0.085, -pi / 2, 0.010), # Iconic gently peaked pilgrim crest (40.jpg!)
        (1.00,  0.222, 0.006, 0.014, -pi / 2, 0.003), # Closed soft apex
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

            # Organic multi-fold woven wool drape along cheeks, temples, and softly sagging rear cloth
            side_fold = (
                0.0095 * sin(a * 6.0 + v * 7.2)
                + 0.0055 * cos(a * 11.0 - v * 9.5)
                + 0.0030 * sin(a * 17.0 + v * 13.0)
            ) * apex_damp * (0.45 + 0.55 * collar_taper)

            brow_peak = 0.022 * exp(-((v - 0.62) / 0.16) ** 2) * is_front * edge_w
            brow_dip = -0.010 * exp(-((v - 0.62) / 0.14) ** 2) * is_front
            back_sag_z = -0.030 * (is_back ** 1.45) * sin(pi * v) * (1.0 - 0.30 * v)
            back_sag_y = droop * (is_back ** 1.3)
            rim_flare = 0.005 * edge_w * sin(pi * v)

            px = (rx + side_fold + rim_flare) * ca
            py = 0.008 * collar_taper + (ry + side_fold + brow_peak) * sa + back_sag_y
            pz = z + h + brow_dip + back_sag_z + 0.0045 * sin(3.0 * a + v * 7.5) * apex_damp

            thick = (0.0112 * (0.45 + 0.55 * sin(pi * v)) + 0.0024) * apex_damp
            ix = px - thick * ca
            iy = py - thick * sa
            iz = pz - 0.004 * (v ** 1.5)

            o_row.append((px, py, pz))
            i_row.append((ix, iy, iz))

        outer_rows.append(o_row)
        inner_rows.append(i_row)

    # Double-sided woven midnight-indigo pilgrim hood + deep void-midnight inner shadow cavity!
    s.rings(outer_rows, MANTLE, True, False)
    s.rings([row[::-1] for row in inner_rows], LINING, True, False)

    # Celestial silver-blue embroidered trim strip framing the front hood face-arch (signature detail from 40.jpg!)
    for side_slice in ((0, 4), (-4, None)):
        trim_rows = [r[side_slice[0]:side_slice[1]] for r in outer_rows[2:40]]
        if side_slice[0] == 0:
            trim_rows = [[(p[0] * 1.006, p[1] - 0.0018, p[2]) for p in r] for r in trim_rows]
        else:
            trim_rows = [[(p[0] * 1.006, p[1] - 0.0018, p[2]) for p in r] for r in trim_rows]
        s.rings(trim_rows, STOLE_RUNE, True, False)

    # Rolled outer hood rim welt & deep shadow inner edge flowing smoothly all the way into the coiled cowl!
    for edge_idx in (0, -1):
        rim_o = [r[edge_idx] for r in outer_rows[0:40]]
        s.line(rim_o, 0.0052, MANTLE, 0.0040, n=8)
        rim_in = [r[2 if edge_idx == 0 else -3] for r in inner_rows[1:39]]
        s.line([(px, py - 0.002, pz) for px, py, pz in rim_in], 0.0026, LINING, 0.0018, n=6)

    # Subtle stitched crown-to-back hood seam ridge
    mid = n_u // 2
    crown_seam = [r[0] for r in outer_rows[38:]] + [(0.0, 0.008, z + 0.222)] + [r[mid] for r in outer_rows[-1:1:-1]]
    s.line([(px, py + 0.002, pz + 0.002) for px, py, pz in crown_seam], 0.0026, LINING, n=6)
    s.line(outer_rows[0], 0.0040, LINING, n=6)

    s.group("Head", HEAD_PIVOT)
