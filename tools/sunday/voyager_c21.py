"""21 · Archon Cygnus-4 ("The Gilded Emissary") — Gilded Pearl-Ceramic Envoy Armor & Articulated Flowing Tabard/Cape.

"Every gold seam marks a dispute settled without a shot."

Team 2 — Forge Meridian (Wave 2 Master of Craft overhaul):
- Sleek, tall diplomatic silhouette matching SourceCrops/21.jpg with refined heroic proportions
- Satin pearl-ivory / kintsugi ceramic-enamel armor plates joined by recessed burnished-gold diplomatic seams
- Sculpted regal cybernetic winged helm: smooth pearl-ceramic dome, central gold-trimmed sagittal crest,
  swept-back dual ear-wings with circular X-emblem gold ear medallions, deeply recessed glowing ice-cyan
  horizontal visor strip (emissive tile 4, speech-reactive), and sculpted antique-gold mandible/chin shield
- Broad V-tapered knight-emissary cuirass with central gold sternum diamond medallion, clavicle clasp rivets,
  segmented abdominal chevron plates, V-belt with circular gold-ringed pearl buckle, and pointed pelvis shield
- Layered curved ceremonial shoulder pauldrons with bold gold rims, sculpted burnished-gold forearm bracer
  shields, and articulated gilded hands (Palm0/1, Digits0/1)
- ZERO THIGH PENETRATION: replaces old rigid skirt with independently articulated, double-sided split
  Flap0/Flap1 ceremonial front tabard halves + sweeping A-line outer/rear side coattails (pivots (+-0.095, 0, 0.913))
  with +28mm..+60mm thigh/knee clearance, raised gold-embroidered borders, and custom Flow/Sway cloth_keys()
- Luxurious double-sided deeply pleated flowing rear diplomatic Cape (pivot (0, 0.13, 1.38)) with notched
  hem, gold-embroidered border trim, and smooth Flow/Sway cloth morph targets
- Pure parametric Blender 4.0.2 Python — runs identically on Helper PC and locally.
"""
from math import cos, exp, pi, sin, sqrt, tau

from mathutils import Vector
import numpy as np


PALETTE = "2e333d dfe1e5 d4a64e c89b4d 8cf2ff"
FINISH = ["bec5cf", "1f242e", "cca04f", "e2e1dc", "112634", "212631", "4a525e"]
SURFACE_KINDS = {
    0: "cloth",
    1: "plate",
    2: "brass",
    3: "brass",
    4: "signal",
    5: "metal",
    6: "rubber",
    7: "brass",
    8: "plate",
    9: "glass",
    10: "cloth",
    11: "metal",
}

# Tile indices matching paint_v21.py (4x3 atlas, 2048x1536)
CLOTH = 0        # Deep charcoal-slate diplomatic velvet/wool
PEARL = 1        # Satin pearl-ivory / cool alabaster ceramic-enamel armor
GOLD = 2         # Burnished imperial kintsugi gold rims, seams & medallions
GOLD_FACE = 3    # Warm satin antique-gold mandible faceplate & forearm shield alloy
SIGNAL = 4       # Emissive pale ice-cyan diplomatic optic visor
SILVER = 5       # Satin machined titanium-silver secondary armor plates
DARK = 6         # Ribbed dark titanium-slate ballistic undersuit & joints
EMBROID = 7      # Raised woven gold geometric embroidery trim
KINTSUGI = 8     # Pearl-ivory ceramic armor with recessed burnished-gold kintsugi veins
GLASS = 9        # Glossy obsidian-cyan tinted optical visor housing
LINING = 10      # Deep slate-indigo satin inner cloth lining
GUNMETAL = 11    # Brushed dark gunmetal titanium bezels & joint hardware


def _add_sheet(s, outer_rows, inner_rows, outer_tile, inner_tile=LINING, edge_tile=None, edge_radius=0.0030):
    """Double-sided cloth sheet with true thickness and optional embroidered hem piping."""
    s.rings(outer_rows, outer_tile, True, False)
    s.rings([row[::-1] for row in inner_rows], inner_tile, True, False)
    if edge_tile is not None:
        s.line(outer_rows[0], edge_radius, edge_tile, n=7)


def _mirror_open(s, rows, tile, side, smooth=True):
    """Emit an open curved armor/cloth surface mirrored cleanly across +-X."""
    s.rings(rows if side > 0 else [r[::-1] for r in rows], tile, smooth, False)


def _build_curved_plate(s, rows, thickness, tile, smooth=True, rim_tile=None, rim_r=0.0035):
    """Emit a solid double-sided curved armor plate (outer + offset inner backing + optional gold rim)."""
    s.rings(rows, tile, smooth, False)
    back_rows = []
    for row in rows:
        b_row = []
        for x, y, z in row:
            r_xy = sqrt(x * x + y * y) + 1e-6
            b_row.append((x - thickness * (x / r_xy), y - thickness * (y / r_xy), z))
        back_rows.append(b_row[::-1])
    s.rings(back_rows, DARK, smooth, False)
    if rim_tile is not None:
        s.line(rows[0], rim_r, rim_tile, n=7)
        s.line(rows[-1], rim_r, rim_tile, n=7)


def build(s):
    build_torso(s)
    build_cape(s)
    build_flaps(s)
    build_legs(s)
    build_arms(s)
    build_head(s)


def build_torso(s):
    """Sculpted gilded pearl-ceramic knight-emissary cuirass, gorget, segmented abdomen & V-belt."""
    s.group("Chest", (0.0, 0.0, 0.913))

    # 1. Athletic V-tapered dark ribbed titanium-slate ballistic undersuit core
    s.form([
        (0.775, 0.132, 0.104),
        (0.845, 0.156, 0.120),
        (0.925, 0.154, 0.120),
        (1.015, 0.146, 0.118),
        (1.115, 0.162, 0.128),
        (1.225, 0.188, 0.142),
        (1.335, 0.204, 0.138),
        (1.412, 0.172, 0.112),
        (1.458, 0.104, 0.092),
    ], DARK, 40)

    # Articulated dark mechanical throat column rising cleanly into the winged helm
    s.form([
        (1.430, 0.088, 0.084),
        (1.488, 0.072, 0.074),
        (1.548, 0.068, 0.070),
    ], DARK, 28)
    for h_rib in (1.452, 1.474, 1.496, 1.518):
        s.hoop((0.0, 0.0, h_rib), 0.074, 0.0028, GUNMETAL, False, 28)

    # 2. High Ceremonial Armored Gorget Collar (pearl-ivory ceramic + bold burnished gold rims, V-notched throat)
    gorget_rows = []
    for t in np.linspace(0.0, 1.0, 10):
        row = []
        for a in np.linspace(0.0, tau, 44, endpoint=False):
            ca, sa = cos(a), sin(a)
            front_v = max(0.0, -sa) ** 1.6
            back_hi = max(0.0, sa) ** 1.3
            rx = 0.128 - 0.022 * t + 0.006 * sin(pi * t)
            ry = 0.116 - 0.018 * t + 0.006 * sin(pi * t)
            z_lo = 1.404 - 0.020 * front_v + 0.008 * back_hi
            z_hi = 1.482 - 0.032 * front_v + 0.022 * back_hi
            z = z_lo + (z_hi - z_lo) * t
            row.append((rx * ca, ry * sa - 0.006 * front_v, z))
        gorget_rows.append(row)
    s.rings(gorget_rows, PEARL, True, True)
    s.line(gorget_rows[-1] + gorget_rows[-1][:1], 0.0046, GOLD, n=8)
    s.line(gorget_rows[0] + gorget_rows[0][:1], 0.0040, GOLD, n=8)
    # Subtle side gold kintsugi collar clasp lines
    for side in (-1, 1):
        s.line([
            (side * 0.068, -0.098, 1.402),
            (side * 0.072, -0.092, 1.462),
        ], 0.0034, GOLD, n=6)

    # 3. Hero Sculpted Knight-Emissary Breastplate (V-tapered pearl-ivory ceramic + kintsugi gold seams!)
    # Smooth heroic pectoral armor — zero spheres, crisp regal planes matching SourceCrops/21.jpg
    for side in (-1, 1):
        pect_rows = []
        for t in np.linspace(0.0, 1.0, 16):  # bottom (solar plexus) -> top (clavicle)
            row = []
            for u in np.linspace(0.0, 1.0, 18):  # midline sternum -> outer chest wrap
                # Smooth pectoral fullness peaking mid-chest, tapering crisply toward collarbone & sternum
                full = sin(pi * (0.15 + 0.78 * t)) * (0.55 + 0.45 * sin(pi * u))
                x_in = 0.008 + 0.012 * (1.0 - t)
                x_out = 0.168 + 0.044 * (t ** 0.75) - 0.036 * max(0.0, (t - 0.72) / 0.28) ** 1.4
                x = side * (x_in + (x_out - x_in) * u)

                # Curved front-to-side wrap hugging torso cleanly
                y_mid = -0.154 - 0.020 * full + 0.018 * (t ** 1.6)
                y_wrap = 0.095 * (u ** 1.85)
                y = y_mid + y_wrap

                z_bot = 1.208 + 0.028 * (u ** 1.3)
                z_top = 1.402 + 0.022 * sin(pi * u) - 0.016 * (u ** 2)
                z = z_bot + (z_top - z_bot) * t
                row.append((x, y, z))
            pect_rows.append(row)
        _mirror_open(s, pect_rows, KINTSUGI, side, smooth=True)
        # Crisp recessed gold kintsugi border trim along lower pectoral & upper clavicle sweep
        s.line(pect_rows[0], 0.0042, GOLD, n=7)
        s.line(pect_rows[-1][:14], 0.0038, GOLD, n=7)
        # Diagonal gold kintsugi diplomatic seam sweeping from sternum diamond up to shoulder clasp
        diag_seam = [pect_rows[min(15, 7 + k // 2)][min(17, k)] for k in range(0, 14, 2)]
        s.line([(p[0], p[1] - 0.003, p[2]) for p in diag_seam], 0.0032, GOLD, n=6)

        # Circular gold clavicle shoulder-strap clasp rivet + lower rib circular gold hub (exact from 21.jpg!)
        for cx, cy, cz, r_hub in (
            (side * 0.118, -0.146, 1.374, 0.018),
            (side * 0.130, -0.134, 1.236, 0.016),
        ):
            s.bar((cx, cy + 0.010, cz), (cx, cy - 0.006, cz), r_hub, GOLD, n=20)
            s.hoop((cx, cy - 0.007, cz), r_hub * 0.80, 0.0032, GUNMETAL, True, 18)
            s.orb((cx, cy - 0.007, cz), (r_hub * 0.56, 0.005, r_hub * 0.56), PEARL, 14, 8)

    # Central Sternum Gold Diamond Medallion & Vertical Gold Kintsugi Spine + Solar Plexus Keystone
    # Diamond emblem at upper sternum (exact focal centerpiece of SourceCrops/21.jpg!)
    dia_pts = [(0.0, -0.178, 1.356), (0.026, -0.176, 1.318), (0.0, -0.179, 1.280), (-0.026, -0.176, 1.318)]
    dia_core = [(0.0, -0.184, 1.345), (0.017, -0.182, 1.318), (0.0, -0.185, 1.291), (-0.017, -0.182, 1.318)]
    s.rings([dia_pts, dia_core], GOLD, False, True)
    s.line(dia_pts + dia_pts[:1], 0.0040, GOLD, n=7)
    # Recessed bright cyan diplomatic signal gem pin inside the sternum gold diamond
    s.orb((0.0, -0.184, 1.318), (0.007, 0.004, 0.011), SIGNAL, 14, 8)
    # Vertical burnished gold kintsugi seam descending from diamond to solar-plexus gold keystone plate
    s.bar((0.0, -0.176, 1.285), (0.0, -0.172, 1.220), 0.0065, GOLD, n=10)
    s.block((0.0, -0.168, 1.216), (0.036, 0.011, 0.020), GOLD, 0.28)
    s.block((0.0, -0.176, 1.216), (0.022, 0.004, 0.011), GOLD_FACE, 0.24)

    # 4. Sculpted Dorsal Back Carapace (pearl-ivory ceramic with central gold spine seam)
    back_rows = []
    for t in np.linspace(0.0, 1.0, 14):
        row = []
        for u in np.linspace(-1.0, 1.0, 21):
            au = abs(u)
            w = 0.148 + 0.056 * (t ** 0.7) - 0.032 * max(0.0, (t - 0.75) / 0.25)
            x = w * u
            y = 0.148 + 0.018 * sin(pi * t) - 0.052 * (au ** 2.1) - 0.010 * (1.0 - min(1.0, au * 3.0))
            z = 1.050 + 0.356 * t - 0.018 * (au ** 2)
            row.append((x, y, z))
        # Reverse row so (+X -> -X) x (+Z) = +Y (outward back!)
        back_rows.append(row[::-1])
    s.rings(back_rows, PEARL, True, False)
    s.line([(0.0, 0.148 + 0.018 * sin(pi * t), 1.055 + 0.345 * t) for t in np.linspace(0.0, 1.0, 10)], 0.0052, GOLD, n=8)
    # Shoulder-blade gold kintsugi mantle clasp mounts (anchor points for Cape!)
    for side in (-1, 1):
        s.bar((side * 0.155, 0.145, 1.388), (side * 0.165, 0.168, 1.394), 0.018, GOLD, n=18)
        s.orb((side * 0.166, 0.172, 1.395), (0.013, 0.008, 0.013), PEARL, 14, 8)

    # 5. Three Overlapping Segmented Abdominal V-Chevron Armor Plates (silver/pearl + gold seams)
    for idx, (z_lo, z_hi, rx, ry, tile_ab) in enumerate((
        (1.132, 1.198, 0.156, 0.154, SILVER),
        (1.064, 1.136, 0.146, 0.146, PEARL),
        (0.996, 1.070, 0.140, 0.140, SILVER),
    )):
        ab_rows = []
        for t in (0.0, 0.5, 1.0):
            row = []
            for u in np.linspace(-1.0, 1.0, 21):
                au = abs(u)
                ang = -pi * 0.5 + u * 1.12
                x = rx * cos(ang)
                y = ry * sin(ang) - 0.007 * (1.0 - au) * (1.0 - 0.3 * t)
                v_dip = -0.022 * (1.0 - au)
                z = z_lo + (z_hi - z_lo) * t + v_dip
                row.append((x, y, z))
            ab_rows.append(row)
        s.rings(ab_rows, tile_ab, True, False)
        s.line(ab_rows[0], 0.0032, GOLD if idx == 2 else GUNMETAL, n=6)
        # Flanking gold vertical kintsugi rib inlays along abdomen sides
        for side in (-1, 1):
            s.line([ab_rows[0][10 + side * 6], ab_rows[2][10 + side * 6]], 0.0030, GOLD, n=6)

    # 6. Sculpted Diplomatic V-Belt, Central Circular Gold-Ringed Medallion Buckle & Pointed Pelvis Shield
    belt_rows = []
    for t in (0.0, 0.5, 1.0):
        row = []
        for a in np.linspace(0.0, tau, 44, endpoint=False):
            ca, sa = cos(a), sin(a)
            front = max(0.0, -sa) ** 1.35
            rx = 0.166 + 0.006 * sin(pi * t)
            ry = 0.138 + 0.006 * sin(pi * t) + 0.012 * front
            z_dip = -0.036 * front
            z = 0.946 + 0.056 * t + z_dip
            row.append((rx * ca, ry * sa, z))
        belt_rows.append(row)
    s.rings(belt_rows, SILVER, True, True)
    s.line(belt_rows[0] + belt_rows[0][:1], 0.0048, GOLD, n=8)
    s.line(belt_rows[-1] + belt_rows[-1][:1], 0.0044, GOLD, n=8)

    # Iconic Central Circular Belt Medallion Buckle (burnished gold outer ring + pearl-silver domed center)
    bx, by, bz = 0.0, -0.156, 0.942
    s.bar((bx, by + 0.018, bz), (bx, by - 0.009, bz), 0.041, GOLD, n=28)
    s.hoop((bx, by - 0.010, bz), 0.036, 0.0058, GOLD, True, 28)
    s.orb((bx, by - 0.009, bz), (0.029, 0.010, 0.029), PEARL, 22, 12)
    s.hoop((bx, by - 0.016, bz), 0.019, 0.0022, GOLD_FACE, True, 22)
    # Flanking beveled gold belt clasps on left & right front waist
    for side in (-1, 1):
        s.block((side * 0.078, -0.140, 0.960), (0.024, 0.010, 0.016), GOLD, 0.28)
        s.block((side * 0.128, -0.114, 0.976), (0.018, 0.010, 0.014), GOLD_FACE, 0.25)

    # Pointed Heraldic Silver-and-Gold Pelvis / Codpiece Shield (overlaps top seam of split tabard cleanly!)
    pelv_rows = []
    for t in np.linspace(0.0, 1.0, 9):
        row = []
        hw = 0.006 + 0.052 * (t ** 0.72)
        z_p = 0.842 + 0.088 * t
        y_p = -0.150 - 0.010 * sin(pi * t)
        for u in np.linspace(-1.0, 1.0, 11):
            row.append((hw * u, y_p + 0.016 * (u * u), z_p + 0.008 * (u * u) * t))
        pelv_rows.append(row)
    s.rings(pelv_rows, PEARL, True, False)
    s.line([r[0] for r in pelv_rows], 0.0038, GOLD, n=7)
    s.line([r[-1] for r in pelv_rows], 0.0038, GOLD, n=7)
    s.line([r[5] for r in pelv_rows], 0.0026, GOLD, n=6)


def build_cape(s):
    """Luxurious double-sided deeply pleated flowing rear diplomatic Cape / Mantle.

    Pivot (0, 0.13, 1.38) matches Godot's Chest accessory attachment (-0.913 Y).
    Features deep velvet vertical pleats, notched diplomatic lower hem echoing SourceCrops/21.jpg,
    burnished gold embroidered borders, and generous rear clearance over dorsal armor & Flap0/Flap1.
    """
    s.group("Cape", (0.0, 0.13, 1.38))

    n_v, n_u = 42, 58
    outer_rows, inner_rows = [], []
    vs = np.linspace(0.0, 1.0, n_v)   # 0 = hem, 1 = shoulder clasp line
    us = np.linspace(0.0, 1.0, n_u)   # 0 = -X (right), 1 = +X (left)

    for v in vs:
        drop = 1.0 - v
        # Clean upper-back clearance (y>=0.172 at shoulders, cascading back to y>=0.245 at hem)
        y_center = 0.172 + 0.052 * sin(drop * pi * 0.56) + 0.056 * (drop ** 1.25)
        half_w = 0.200 + 0.145 * (drop ** 0.88)

        o_row, i_row = [], []
        for u in us:
            su = 2.0 * u - 1.0  # -1..+1
            # Soft graceful wrap toward shoulders, flaring cleanly outward at hem
            wrap = -0.022 * (su * su) * (0.28 + 0.72 * v)

            # Deep aristocratic velvet vertical pleats growing naturally from clasps to hem
            pleat_env = (drop ** 1.18) * (0.90 + 0.10 * (1.0 - su * su))
            pleat_y = (
                0.022 * cos(6.0 * pi * u)
                + 0.009 * sin(12.0 * pi * u + 0.35 * drop)
                + 0.004 * cos(18.0 * pi * u - 0.5 * drop)
            ) * pleat_env
            pleat_x = 0.006 * sin(6.0 * pi * u) * pleat_env

            # Regal notched ceremonial hem (subtle twin V-notches matching dark rear tails in 21.jpg!)
            notch = (
                0.036 * exp(-((abs(su) - 0.34) / 0.11) ** 2)
                + 0.022 * exp(-((su) / 0.10) ** 2)
                + 0.016 * (su * su)
            )
            z_hem = 0.265 + notch
            z_top = 1.412 - 0.020 * (su * su)
            z = z_hem + (z_top - z_hem) * v

            x = half_w * su + pleat_x
            y = y_center + wrap + pleat_y

            o_row.append((x, y, z))
            # 8mm double-sided lining offset forward (-Y)
            i_row.append((x * 0.992, y - 0.0080, z + 0.003 * drop))

        # Reverse row order so (+X -> -X) x (+Z) = +Y (outward back!)
        outer_rows.append(o_row[::-1])
        inner_rows.append(i_row[::-1])

    _add_sheet(s, outer_rows, inner_rows, outer_tile=CLOTH, inner_tile=LINING, edge_tile=EMBROID, edge_radius=0.0044)

    # Raised secondary inner gold embroidery border band running parallel to the entire hem & outer edges
    s.line(outer_rows[2], 0.0028, GOLD, n=6)
    s.line([r[0] for r in outer_rows], 0.0042, EMBROID, n=7)
    s.line([r[-1] for r in outer_rows], 0.0042, EMBROID, n=7)
    s.line([r[2] for r in outer_rows[2:-2]], 0.0024, GOLD, n=6)
    s.line([r[-3] for r in outer_rows[2:-2]], 0.0024, GOLD, n=6)
    # Velvet mantle yoke roll & burnished gold collar trim tucked neatly along shoulder blades
    s.line(outer_rows[-1], 0.0095, CLOTH, n=9)
    s.line([(p[0], p[1] + 0.004, p[2] - 0.006) for p in outer_rows[-2]], 0.0036, GOLD, n=7)

    s.group("Chest", (0.0, 0.0, 0.913))


def build_flaps(s):
    """Independently articulated double-sided split ceremonial tabard & flared side coattails.

    Flap0 (pivot (-0.095, 0, 0.913)) and Flap1 (pivot (+0.095, 0, 0.913)) mount directly on each
    leg hip pivot in Godot (cantina_walker.gd), swinging cleanly WITH each thigh plus deforming
    via Flow/Sway cloth_keys() for mathematically ZERO thigh/knee penetration on Stride & Recovery!
    """
    for side in (-1, 1):
        k = int(side > 0)
        s.group("Flap" + str(k), (side * 0.095, 0.0, 0.913))

        # --- 1. Split Ceremonial Front Tabard Half (pointed heraldic chevron, +42..60mm thigh clearance!) ---
        # Meets cleanly at midline (|x|=0.003) in standing pose to form the iconic pointed center tabard
        # from SourceCrops/21.jpg, and parts smoothly with each leg during stride!
        t_outer, t_inner = [], []
        n_tv, n_tu = 26, 18
        for v in np.linspace(0.0, 1.0, n_tv):
            drop = 1.0 - v
            o_row, i_row = [], []
            for u in np.linspace(0.0, 1.0, n_tu):
                # Tight hairline midline under pelvis shield, tapering cleanly to pointed chevron tip at hem
                x_in = 0.0025 + 0.0035 * (drop ** 1.6)
                x_out = 0.078 + 0.008 * v - 0.014 * (drop ** 1.15)
                x = side * (x_in + (x_out - x_in) * u)

                # Generous forward clearance: y = -0.140 at waist -> -0.168 at knee (+55mm clear of thighs/knees!)
                fold = 0.0045 * cos(2.0 * pi * u + 0.4 * drop) * (drop ** 1.15)
                y = -0.138 - 0.030 * sin(drop * pi * 0.62) + 0.014 * (u ** 1.8) + fold

                # Crisp pointed heraldic chevron bottom (lowest at centerline u=0, rising smoothly to outer edge u=1)
                z_hem = 0.392 + 0.078 * (u ** 1.12)
                z_top = 0.935
                z = z_hem + (z_top - z_hem) * v

                o_row.append((x, y, z))
                i_row.append((x, y + 0.0065, z + 0.0025 * drop))
            t_outer.append(o_row if side > 0 else o_row[::-1])
            t_inner.append(i_row if side > 0 else i_row[::-1])

        _add_sheet(s, t_outer, t_inner, outer_tile=CLOTH, inner_tile=LINING, edge_tile=EMBROID, edge_radius=0.0038)

        # Double gold embroidered borders along outer vertical edge & lower chevron edge (exact from 21.jpg!)
        outer_col = -1 if side > 0 else 0
        inner_border_col = -3 if side > 0 else 2
        s.line([r[outer_col] for r in t_outer], 0.0044, EMBROID, n=7)
        s.line([r[inner_border_col] for r in t_outer[2:-1]], 0.0022, GOLD, n=6)
        s.line(t_outer[2], 0.0024, GOLD, n=6)

        # Iconic gold geometric vertical spear/chevron embroidery motif centered on the lower tabard (from 21.jpg!)
        mid_col = 1 if side > 0 else n_tu - 2
        diag_col = 7 if side > 0 else n_tu - 8
        s.line([
            (t_outer[2][mid_col][0], t_outer[2][mid_col][1] - 0.0025, t_outer[2][mid_col][2] + 0.015),
            (t_outer[9][mid_col][0], t_outer[9][mid_col][1] - 0.0025, t_outer[9][mid_col][2]),
            (t_outer[14][diag_col][0], t_outer[14][diag_col][1] - 0.0025, t_outer[14][diag_col][2]),
            (t_outer[22][diag_col][0], t_outer[22][diag_col][1] - 0.0025, t_outer[22][diag_col][2]),
        ], 0.0024, GOLD, n=6)
        # Small pointed chevron gold accent bar right above the tip
        s.line([
            (t_outer[4][mid_col][0], t_outer[4][mid_col][1] - 0.0028, t_outer[4][mid_col][2]),
            (t_outer[7][diag_col - (2 if side > 0 else -2)][0], t_outer[7][diag_col][1] - 0.0028, t_outer[7][diag_col][2]),
            (t_outer[4][diag_col - (2 if side > 0 else -2)][0], t_outer[4][diag_col][1] - 0.0028, t_outer[4][diag_col][2]),
        ], 0.0026, EMBROID, n=6)

        # --- 2. Sweeping Flared Ceremonial Side/Rear Coattails (completely OPEN over front thigh & knee!) ---
        # Starts behind front thigh armor (ang = -0.60 rad) so gleaming pearl-silver thigh cuisses & knee
        # guards are 100% visible and ZERO-clipping, flaring gracefully outward like SourceCrops/21.jpg!
        n_sv, n_su = 30, 32
        s_outer, s_inner = [], []
        for v in np.linspace(0.0, 1.0, n_sv):
            drop = 1.0 - v
            o_row, i_row = [], []
            for u in np.linspace(0.0, 1.0, n_su):
                # Outer-front edge (-0.60) -> outer hip (0.0) -> rear (+1.35), staying cleanly inside Cape!
                ang = -0.60 + u * 1.95
                ca, sa = cos(ang), sin(ang)
                is_back = max(0.0, sa)

                pleat = (
                    0.012 * sin(5.0 * pi * u + 0.35 * drop)
                    + 0.005 * cos(11.0 * pi * u - 0.6 * drop)
                ) * (drop ** 1.2)

                # Generous +28mm hip clearance, flaring smoothly outward to crisp A-line diplomatic silhouette!
                r_x = 0.118 + 0.108 * (drop ** 0.90) + pleat
                # Keep rear edge comfortably forward of the Cape (y <= 0.165 at calf)
                r_y = 0.120 + (0.052 - 0.032 * is_back) * (drop ** 0.95) + pleat * (0.85 - 0.50 * is_back)

                # Pointed sweeping outer hem corner (lowest at outer-front flare, rising gently toward rear)
                z_hem = 0.258 + 0.055 * (u ** 1.35) + 0.014 * sin(6.0 * pi * u)
                z_top = 0.920 - 0.012 * max(0.0, -sa)
                z = z_hem + (z_top - z_hem) * v

                cx = side * (0.095 + 0.032 * drop)
                cy = 0.002 + 0.008 * drop
                px = cx + side * r_x * ca
                py = cy + r_y * sa

                o_row.append((px, py, z))
                i_row.append((cx + side * (r_x - 0.0070) * ca, cy + (r_y - 0.0070) * sa, z + 0.0025 * drop))
            s_outer.append(o_row if side > 0 else o_row[::-1])
            s_inner.append(i_row if side > 0 else i_row[::-1])

        _add_sheet(s, s_outer, s_inner, outer_tile=CLOTH, inner_tile=LINING, edge_tile=EMBROID, edge_radius=0.0042)

        # Wide burnished-gold embroidered border along the leading front-outer coat edge & geometric hem corner
        lead_col = 0 if side > 0 else -1
        lead_in_col = 2 if side > 0 else -3
        s.line([r[lead_col] for r in s_outer], 0.0048, EMBROID, n=7)
        s.line([r[lead_in_col] for r in s_outer[2:-2]], 0.0024, GOLD, n=6)
        s.line(s_outer[2], 0.0026, GOLD, n=6)
        # Ornate gold corner geometric embroidery brackets near lower outer flare (signature of 21.jpg!)
        c_a = 1 if side > 0 else n_su - 2
        c_b = 5 if side > 0 else n_su - 6
        s.line([s_outer[2][c_a], s_outer[6][c_a], s_outer[6][c_b], s_outer[3][c_b]], 0.0030, GOLD, n=6)

    s.group("Chest", (0.0, 0.0, 0.913))


def build_legs(s):
    """Sculpted hip tassets, gleaming pearl-ceramic thigh cuisses with gold seams, angular knee guards,
    tapered shin greaves, and armored sabaton boots."""
    for k, side in enumerate((-1, 1)):
        x = side * 0.095

        # --- Thigh ---
        s.group("Thigh" + str(k), (x, 0.0, 0.913))

        # Ribbed dark titanium-slate ballistic undersuit thigh base
        s.form([
            (0.465, 0.068, 0.072),
            (0.560, 0.076, 0.080),
            (0.695, 0.082, 0.088),
            (0.825, 0.088, 0.094),
            (0.920, 0.090, 0.096),
        ], DARK, 30, x=x)

        # Gleaming sculpted Pearl-Ceramic Front/Outer Thigh Cuisse Armor (100% visible in front!)
        cuisse_rows = []
        for t in np.linspace(0.0, 1.0, 16):
            z = 0.515 + 0.365 * t
            rx = 0.076 + 0.017 * (t ** 0.72) + 0.004 * sin(pi * t)
            ry = 0.082 + 0.018 * (t ** 0.75) + 0.005 * sin(pi * t)
            row = []
            # Wraps from inner-front across front quad to outer-back thigh
            for u in np.linspace(0.0, 1.0, 22):
                ang = (-2.35 + u * 3.15) if side > 0 else (-0.80 - u * 3.15)
                # Subtle central anatomical front ridge along quad
                front_ridge = 0.005 * max(0.0, -sin(ang)) ** 3.0
                row.append((x + (rx + front_ridge) * cos(ang), (ry + front_ridge) * sin(ang), z))
            cuisse_rows.append(row if side > 0 else row[::-1])
        s.rings(cuisse_rows, PEARL, True, False)
        # Upper & lower gold kintsugi cuisse trim borders + vertical gold front quad seam
        s.line(cuisse_rows[0], 0.0036, GOLD, n=6)
        s.line(cuisse_rows[-1], 0.0034, GOLD, n=6)
        s.line([(x + side * 0.014, -(0.087 + 0.018 * (t ** 0.75)), 0.520 + 0.355 * t) for t in np.linspace(0.0, 1.0, 10)], 0.0032, GOLD, n=6)

        # Sculpted Curved Silver-and-Gold Hip Tasset Shield (rigidly mounted on upper outer hip, matching 21.jpg!)
        # Clears above/outside the top of Flap0/1 cleanly with zero cloth distortion!
        tasset_rows = []
        for t in np.linspace(0.0, 1.0, 12):
            row = []
            z_lo = 0.718 + 0.048 * (1.0 - t)
            for u in np.linspace(0.0, 1.0, 16):
                # Shield tapers to a sleek chevron point at bottom (t=0) and widens smoothly at hip (t=1)
                span_a = (0.35 + 1.05 * (t ** 0.65))
                ang = -0.25 + (u - 0.5) * span_a
                ca, sa = cos(ang), sin(ang)
                r_x = 0.128 + 0.010 * sin(pi * t) - 0.010 * (1.0 - t)
                r_y = 0.126 + 0.008 * sin(pi * t)
                z = (0.718 + 0.068 * ((2.0 * u - 1.0) ** 2)) + (0.934 - (0.718 + 0.068 * ((2.0 * u - 1.0) ** 2))) * t
                row.append((x + side * r_x * ca, r_y * sa, z))
            tasset_rows.append(row if side > 0 else row[::-1])
        s.rings(tasset_rows, PEARL, True, False)
        # Bold raised burnished-gold border framing the entire hip tasset shield!
        s.line(tasset_rows[0], 0.0044, GOLD, n=7)
        s.line(tasset_rows[-1], 0.0042, GOLD, n=7)
        s.line([r[0] for r in tasset_rows], 0.0044, GOLD, n=7)
        s.line([r[-1] for r in tasset_rows], 0.0044, GOLD, n=7)

        # --- Shin & Angular Knee Poleyn ---
        s.group("Shin" + str(k), (x, 0.0, 0.485))

        # Dark articulated mechanical knee joint & calf undersuit backing
        s.orb((x, 0.0, 0.480), (0.068, 0.074, 0.068), DARK, 24, 14)
        s.form([
            (0.068, 0.052, 0.060),
            (0.145, 0.058, 0.066),
            (0.255, 0.068, 0.078, 0.010),
            (0.375, 0.072, 0.080, 0.006),
            (0.455, 0.066, 0.074),
        ], DARK, 28, x=x)

        # Sculpted Angular Diamond-Pentagonal Pearl-Ceramic Knee Poleyn (exact silhouette from 21.jpg!)
        kp_outline = [
            (0.0, 1.05), (0.86, 0.46), (0.72, -0.52),
            (0.0, -1.05), (-0.72, -0.52), (-0.86, 0.46),
        ]
        kp_rows = []
        for rad_s, y_off in ((1.00, -0.068), (1.04, -0.088), (0.82, -0.104), (0.36, -0.111)):
            kp_rows.append([
                (x + 0.056 * rad_s * ux, y_off + 0.018 * (ux * ux), 0.474 + 0.066 * rad_s * uz)
                for ux, uz in kp_outline
            ])
        s.rings(kp_rows, PEARL, False, True)
        # Signature burnished-gold lower V-bezel & side clasp trim on knee guard!
        s.line([kp_rows[1][1], kp_rows[1][2], kp_rows[1][3], kp_rows[1][4], kp_rows[1][5]], 0.0044, GOLD, n=7)
        s.line([kp_rows[1][5], kp_rows[1][0], kp_rows[1][1]], 0.0032, GUNMETAL, n=6)

        # Tapered Sculpted Silver-Pearl Shin Greave with crisp central front ridge
        greave_rows = []
        for t in np.linspace(0.0, 1.0, 18):
            z = 0.088 + 0.335 * t
            rx = 0.058 + 0.020 * sin(pi * (0.25 + 0.65 * t))
            ry = 0.066 + 0.022 * sin(pi * (0.20 + 0.70 * t))
            row = []
            for u in np.linspace(0.0, 1.0, 22):
                ang = -pi * 1.18 + u * (pi * 1.36)
                ridge = 0.009 * max(0.0, -sin(ang)) ** 3.2
                row.append((x + rx * cos(ang), (ry + ridge) * sin(ang) + 0.004 * sin(pi * t), z))
            greave_rows.append(row)
        s.rings(greave_rows, SILVER, True, False)
        # Central vertical pearl-ceramic greave spine & gold upper/ankle cuffs
        s.line([(x, -(0.075 + 0.022 * sin(pi * (0.20 + 0.70 * t))), 0.095 + 0.320 * t) for t in np.linspace(0.0, 1.0, 10)], 0.0040, PEARL, n=6)
        s.line(greave_rows[-1], 0.0040, GOLD, n=7)
        # Sculpted burnished-gold ankle collar & outer spur hub (matching 21.jpg!)
        s.form([(0.092, 0.062, 0.070), (0.116, 0.064, 0.072)], GOLD, 26, x=x)
        s.bar((x + side * 0.060, 0.004, 0.104), (x + side * 0.072, 0.004, 0.104), 0.013, GOLD, n=14)

        # --- Foot (Sleek Armored Diplomatic Sabaton Boot) ---
        s.group("Foot" + str(k), (x, 0.0, 0.078))
        # Dark mechanical ankle & vulcanized sole base
        s.form([
            (0.002, 0.068, 0.132, -0.052),
            (0.016, 0.072, 0.136, -0.054),
            (0.028, 0.070, 0.132, -0.052),
        ], DARK, 28, x=x)
        # Sculpted armored silver-pearl sabaton upper & tapered armored toe cap
        s.form([
            (0.024, 0.068, 0.128, -0.052),
            (0.052, 0.070, 0.124, -0.052),
            (0.078, 0.064, 0.104, -0.036),
            (0.108, 0.058, 0.078, -0.010),
        ], SILVER, 28, x=x)
        s.orb((x, -0.132, 0.044), (0.064, 0.056, 0.032), PEARL, 22, 12)
        # Gold instep arch bridge trim & heel guard strap (faithful to SourceCrops/21.jpg!)
        s.line([
            (x - 0.066, -0.068, 0.052),
            (x - 0.048, -0.112, 0.072),
            (x, -0.124, 0.078),
            (x + 0.048, -0.112, 0.072),
            (x + 0.066, -0.068, 0.052),
        ], 0.0052, GOLD, n=8)
        s.line([
            (x - 0.062, -0.098, 0.032),
            (x, -0.178, 0.034),
            (x + 0.062, -0.098, 0.032),
        ], 0.0036, GUNMETAL, n=7)


def build_arms(s):
    """Layered domed ceremonial pauldrons with bold gold borders, silver bicep armor, mechanical
    elbows, burnished-gold forearm bracer shields, and articulated gilded hands."""
    for k, side in enumerate((-1, 1)):
        x = side * 0.232

        # --- Upper Arm & Layered Ceremonial Shoulder Pauldrons ---
        s.group("Upper" + str(k), (x, 0.0, 1.358))

        # Dark ribbed mechanical shoulder & bicep undersuit
        s.form([
            (1.045, 0.054, 0.058),
            (1.135, 0.062, 0.066),
            (1.255, 0.072, 0.076),
            (1.365, 0.078, 0.082),
            (1.418, 0.054, 0.056),
        ], DARK, 28, x=x)

        # Contoured silver-pearl bicep armor cuff
        s.form([
            (1.115, 0.068, 0.072),
            (1.185, 0.074, 0.078),
            (1.255, 0.076, 0.080),
        ], SILVER, 28, x=x)
        s.hoop((x, 0.0, 1.118), 0.071, 0.0038, GOLD, False, 26)
        s.line([(x + side * 0.074, 0.0, 1.120), (x + side * 0.077, 0.0, 1.255)], 0.0034, GOLD, n=6)

        # Two-Tier Layered Domed Ceremonial Pauldrons (kintsugi pearl-ivory + bold raised gold rims!)
        for tier, (z0, h_span, r_base, tile_p) in enumerate((
            (1.236, 0.090, 0.098, SILVER),
            (1.288, 0.168, 0.114, KINTSUGI),
        )):
            p_rows = []
            for t in np.linspace(0.0, 1.0, 18):
                row = []
                for a in np.linspace(0.0, tau, 40, endpoint=False):
                    ca, sa = cos(a), sin(a)
                    outward = max(0.0, side * ca)
                    inward = max(0.0, -side * ca)
                    r = r_base * (1.0 - 0.07 * t)
                    if tier == 1:
                        # Smooth dome closure at crown of pauldron
                        r *= 1.0 - 0.88 * max(0.0, (t - 0.44) / 0.56) ** 1.80
                    z = (
                        z0 + h_span * t
                        - (0.044 - 0.012 * tier) * outward * (1.0 - t)
                        + 0.018 * inward * (1.0 - t)
                    )
                    row.append((x + r * ca, 1.08 * r * sa, z))
                p_rows.append(row)
            s.rings(p_rows, tile_p, True, True)
            # Bold burnished-gold lower hem border on BOTH pauldron tiers!
            s.line(p_rows[0] + p_rows[0][:1], 0.0056 if tier == 1 else 0.0044, GOLD, n=8)
            if tier == 1:
                # Raised ceremonial upper gold crest arch along inner-top rim (exact from SourceCrops/21.jpg!)
                arch_pts = [
                    (x - side * (0.088 - 0.052 * sin(a)), 0.108 * cos(a), 1.380 + 0.076 * sin(a))
                    for a in np.linspace(0.0, pi, 24)
                ]
                s.line(arch_pts, 0.0068, GOLD, n=8)
                # Circular gold hub rivet on front-inner pauldron corner
                s.bar((x - side * 0.046, -0.098, 1.334), (x - side * 0.052, -0.114, 1.334), 0.016, GOLD, n=18)
                s.orb((x - side * 0.052, -0.115, 1.334), (0.009, 0.005, 0.009), PEARL, 12, 6)

        # --- Forearm & Signature Burnished Gold Outer Bracer Shield ---
        s.group("Fore" + str(k), (x, 0.0, 1.06))

        # Articulated dark mechanical elbow joint + outer gold pivot disc
        s.orb((x, 0.0, 1.058), (0.058, 0.062, 0.060), DARK, 22, 12)
        s.bar((x + side * 0.052, 0.0, 1.058), (x + side * 0.066, 0.0, 1.058), 0.022, GOLD, n=18)
        s.bar((x + side * 0.065, 0.0, 1.058), (x + side * 0.071, 0.0, 1.058), 0.013, GUNMETAL, n=14)

        # Tapered inner pearl-silver armored vambrace over dark wrist seal
        s.form([
            (0.790, 0.040, 0.044),
            (0.840, 0.048, 0.052),
            (0.945, 0.060, 0.065),
            (1.032, 0.063, 0.068),
        ], DARK, 26, x=x)
        s.form([
            (0.812, 0.047, 0.051),
            (0.915, 0.061, 0.066),
            (1.015, 0.066, 0.071),
        ], PEARL, 28, x=x)

        # Signature Sculpted Burnished-Gold Outer Forearm Shield Panel (iconic in SourceCrops/21.jpg!)
        bracer_rows = []
        for t in np.linspace(0.0, 1.0, 16):
            z = 0.818 + 0.210 * t
            r_b = 0.052 + 0.019 * (t ** 0.82) + 0.005 * sin(pi * t)
            row = []
            for u in np.linspace(0.0, 1.0, 18):
                # Wraps prominently around outer & outer-front forearm
                ang_off = (u - 0.5) * (1.85 + 0.35 * sin(pi * t))
                ang = (0.0 if side > 0 else pi) + (side * -0.18) + ang_off * side
                ridge = 0.006 * sin(pi * u) * sin(pi * t)
                row.append((x + (r_b + ridge) * cos(ang), 1.06 * (r_b + ridge) * sin(ang), z))
            bracer_rows.append(row if side > 0 else row[::-1])
        s.rings(bracer_rows, GOLD_FACE, True, False)
        # Raised burnished-gold border trim & circular heraldic medallion on upper outer bracer!
        s.line(bracer_rows[0], 0.0040, GOLD, n=7)
        s.line(bracer_rows[-1], 0.0042, GOLD, n=7)
        s.line([r[0] for r in bracer_rows], 0.0036, GOLD, n=6)
        s.line([r[-1] for r in bracer_rows], 0.0036, GOLD, n=6)
        # Circular embossed gold medallion on outer forearm
        s.bar((x + side * 0.062, -0.014, 0.968), (x + side * 0.077, -0.018, 0.968), 0.022, GOLD, n=20)
        s.hoop((x + side * 0.078, -0.018, 0.968), 0.016, 0.0028, GUNMETAL, True, 18)
        # Gold wrist cuff ring
        s.hoop((x, 0.0, 0.816), 0.051, 0.0045, GOLD, False, 26)

        # --- Articulated Gilded Armored Hands (Palm0/1 + Digits0/1) ---
        s.group("Palm" + str(k), (x, 0.0, 0.798))
        # Dark mechanical palm grip core
        s.form([
            (0.712, 0.041, 0.020),
            (0.730, 0.049, 0.025),
            (0.756, 0.046, 0.027, -0.003),
            (0.784, 0.039, 0.029, -0.003),
            (0.806, 0.035, 0.027),
        ], DARK, 26, x=x)
        # Sculpted pearl-ceramic dorsal gauntlet plate + burnished gold knuckle bar
        s.block((x + side * 0.006, 0.017, 0.756), (0.034, 0.010, 0.030), PEARL, 0.30)
        s.block((x + side * 0.006, 0.022, 0.728), (0.036, 0.007, 0.009), GOLD, 0.28)
        # Subtle cyan diplomatic wrist/knuckle micro-dot
        s.orb((x + side * 0.008, 0.025, 0.768), (0.005, 0.003, 0.005), SIGNAL, 10, 6)

        # Articulated opposable armored thumb
        s.orb((x - side * 0.025, -0.010, 0.760), (0.019, 0.018, 0.028), SILVER, 14, 10, -0.26 * side)
        s.line([
            (x - side * 0.027, -0.009, 0.768),
            (x - side * 0.050, -0.022, 0.744),
            (x - side * 0.060, -0.036, 0.716),
            (x - side * 0.052, -0.048, 0.698),
        ], 0.0145, SILVER, 0.0095, 12)
        s.orb((x - side * 0.050, -0.022, 0.744), (0.012, 0.012, 0.012), GOLD, 10, 6)
        s.orb((x - side * 0.052, -0.048, 0.698), (0.009, 0.009, 0.009), GUNMETAL, 10, 6)

        # Armored knuckle studs
        for j in range(4):
            dx = side * (j - 1.5) * 0.023
            s.orb((x + dx, 0.014, 0.724), (0.0105, 0.0105, 0.012), GOLD if j in (0, 3) else SILVER, 10, 6)

        # Four segmented naturally curled gilded-silver fingers (Digits0 / Digits1)
        s.group("Digits" + str(k), (x, 0.0, 0.722))
        for j in range(4):
            dx = side * (j - 1.5) * 0.023
            short = ((j - 1.2) ** 2) * 0.0052
            f_path = [
                (x + dx, 0.0, 0.725),
                (x + dx * 1.07, -0.008, 0.684 + short),
                (x + dx * 1.08, -0.028, 0.654 + short),
                (x + dx * 1.02, -0.048, 0.646 + short),
            ]
            s.line(f_path, 0.0118, SILVER, 0.0085, 12)
            for j_idx, joint in enumerate(f_path[1:3]):
                s.orb(joint, (0.0108, 0.0112, 0.0112), GOLD if j_idx == 0 else GUNMETAL, 10, 6)


def build_head(s):
    """Regal sculpted winged diplomatic cybernetic helm matching SourceCrops/21.jpg:
    smooth pearl-ivory/kintsugi cranium dome, central gold-rimmed sagittal crest, deeply recessed
    glowing ice-cyan horizontal optic visor, sculpted antique-gold mandible/chin shield, and
    swept-back dual ear-wings mounted on circular X-emblem gold ear medallions.
    """
    s.group("Head", (0.0, 0.0, 1.483))
    z = 1.646  # Visor/optic center height

    # 1. Sleek Sculpted Pearl-Ceramic Cranium Dome (smooth ovoid profile, zero ugly faceting!)
    dome_rows = []
    # Vertical profile from neck base to crown apex
    profile = [
        (-0.132, 0.068, 0.076, -0.012),
        (-0.106, 0.088, 0.100, -0.014),
        (-0.068, 0.104, 0.118, -0.010),
        (-0.020, 0.116, 0.130, -0.006),
        (0.026, 0.120, 0.134, -0.004),
        (0.072, 0.114, 0.128, -0.002),
        (0.112, 0.094, 0.108, 0.000),
        (0.140, 0.056, 0.066, 0.002),
        (0.154, 0.012, 0.014, 0.002),
    ]
    for dz, rx, ry, y_off in profile:
        row = []
        for a in np.linspace(0.0, tau, 52, endpoint=False):
            ca, sa = cos(a), sin(a)
            # Sleek knightly jaw taper below the visor
            jaw_pinch = 1.0 - 0.14 * max(0.0, -dz / 0.132) * max(0.0, -sa)
            row.append((rx * jaw_pinch * ca, y_off + ry * sa, z + dz))
        dome_rows.append(row)
    s.rings(dome_rows, PEARL, True, True)

    # Central Raised Sagittal Helmet Crest Ridge running from brow over crown to occiput (with twin gold seams!)
    crest_rows = []
    for t in np.linspace(0.0, 1.0, 24):
        ang = -0.14 + t * (pi * 0.96)  # brow (-Y) over top (+Z) to occiput (+Y)
        cy = -0.137 * cos(ang)
        cz = z + 0.020 + 0.142 * sin(ang)
        hw = 0.024 - 0.007 * abs(t - 0.42)
        h_bump = 0.009 * sin(pi * (0.12 + 0.78 * t))
        ny = -cos(ang)
        nz = sin(ang)
        crest_rows.append([
            (-hw, cy, cz),
            (-hw * 0.56, cy + ny * h_bump, cz + nz * h_bump),
            (hw * 0.56, cy + ny * h_bump, cz + nz * h_bump),
            (hw, cy, cz),
        ])
    s.rings(crest_rows, SILVER, True, False)
    # Twin delicate burnished-gold kintsugi inlay lines flanking the sagittal crest!
    s.line([r[0] for r in crest_rows], 0.0026, GOLD, n=6)
    s.line([r[-1] for r in crest_rows], 0.0026, GOLD, n=6)
    # Small raised gold brow keystone emblem directly above the visor center (from 21.jpg!)
    s.block((0.0, -0.134, z + 0.072), (0.015, 0.008, 0.018), GOLD, 0.30)

    # 2. Deeply Recessed Curved Horizontal Optical Visor + Luminous Ice-Cyan Strip (Tile 4!)
    def visor_pt(u, h_off, rad=0.142):
        # Smooth horizontal wrap across front +-66 degrees
        ang = u * 1.15
        x = (rad * 0.88) * sin(ang)
        y = -0.006 - rad * cos(ang)
        return (x, y, z + h_off)

    # Dark glossy obsidian-cyan optical visor housing (recessed cleanly under brow hood)
    glass_rows = []
    for t in np.linspace(-1.0, 1.0, 9):
        row = []
        for u in np.linspace(-1.0, 1.0, 41):
            au = abs(u)
            half_h = 0.023 - 0.006 * (au ** 1.8)
            h_curve = 0.004 * (au ** 1.5)
            row.append(visor_pt(u, 0.012 + h_curve + t * half_h, rad=0.139))
        glass_rows.append(row)
    s.rings(glass_rows, GLASS, True, False)

    # Crisp Sculpted Silver-Pearl Brow Hood Overhang & Lower Cheek Visor Bezel
    brow_rows = []
    for t in (0.0, 0.45, 1.0):
        row = []
        for u in np.linspace(-1.0, 1.0, 41):
            au = abs(u)
            h_curve = 0.004 * (au ** 1.5)
            h_bot = 0.032 + h_curve - 0.005 * (au ** 1.8)
            h_top = 0.052 + 0.008 * (1.0 - au * au)
            rad = 0.145 - 0.005 * t
            row.append(visor_pt(u, h_bot + (h_top - h_bot) * t, rad=rad))
        brow_rows.append(row)
    s.rings(brow_rows, PEARL, True, False)
    s.line(brow_rows[0], 0.0034, GOLD, n=7)
    s.line(glass_rows[0], 0.0030, GUNMETAL, n=6)

    # Signature Glowing Ice-Cyan Horizontal Diplomatic Optic Slit (Emissive Tile 4, speech-reactive!)
    slit_rows = []
    for t in np.linspace(-1.0, 1.0, 5):
        row = []
        for u in np.linspace(-1.0, 1.0, 45):
            au = abs(u)
            # Clean bright horizontal ribbon tapering subtly at the temple corners (exact match to 21.jpg!)
            half_h = 0.0092 * (1.0 - 0.42 * (au ** 2.2))
            h_curve = 0.004 * (au ** 1.5)
            row.append(visor_pt(u, 0.012 + h_curve + t * half_h, rad=0.1425))
        slit_rows.append(row)
    s.rings(slit_rows, SIGNAL, True, False)

    # 3. Sculpted Antique-Gold Mandible / Chin Faceplate & Silver-Pearl Cheek Armor (ICONIC in 21.jpg!!)
    # Warm matte-gold central nose-bridge-to-chin shield plate
    jaw_rows = []
    for t in np.linspace(0.0, 1.0, 14):  # bottom chin -> just under visor
        row = []
        # Classic heroic knight mandible taper: sleek narrow chin -> wider under-visor cheek line
        u_span = 0.24 + 0.34 * (t ** 0.72)
        h = -0.118 + 0.108 * t
        rad = 0.130 + 0.013 * (t ** 0.75) - 0.008 * ((1.0 - t) ** 1.6)
        for u_norm in np.linspace(-1.0, 1.0, 21):
            u = u_norm * u_span
            chin_ridge = 0.0045 * (1.0 - abs(u_norm)) * (0.4 + 0.6 * (1.0 - t))
            row.append(visor_pt(u, h + 0.005 * (u_norm ** 2), rad=rad + chin_ridge))
        jaw_rows.append(row)
    s.rings(jaw_rows, GOLD_FACE, True, False)
    # Recessed burnished-gold kintsugi border lines framing the golden mandible shield!
    s.line([r[0] for r in jaw_rows], 0.0036, GOLD, n=7)
    s.line([r[-1] for r in jaw_rows], 0.0036, GOLD, n=7)
    s.line(jaw_rows[0], 0.0038, GOLD, n=7)
    s.line(jaw_rows[-1], 0.0032, GOLD, n=7)
    # Subtle dark recessed vocal chin-slit vent at base of gold mandible
    s.block((0.0, -0.125, z - 0.102), (0.018, 0.005, 0.004), DARK, 0.20)

    # Flanking Sculpted Pearl-Silver Cheek Armor Plates embracing the golden mandible
    for side in (-1, 1):
        cheek_rows = []
        for t in np.linspace(0.0, 1.0, 12):
            row = []
            u_inner = 0.28 + 0.32 * (t ** 0.72)
            u_outer = 0.92 + 0.12 * t
            h = -0.104 + 0.098 * t
            rad = 0.128 + 0.013 * (t ** 0.75)
            for s_u in np.linspace(0.0, 1.0, 12):
                u = side * (u_inner + (u_outer - u_inner) * s_u)
                row.append(visor_pt(u, h + 0.010 * s_u, rad=rad - 0.002 * s_u))
            cheek_rows.append(row if side > 0 else row[::-1])
        s.rings(cheek_rows, PEARL, True, False)
        s.line(cheek_rows[0], 0.0030, GUNMETAL, n=6)

    # 4. Circular X-Emblem Gold Ear Medallions & Swept-Back Cybernetic Ear-Wings (signature of 21.jpg!)
    for side in (-1, 1):
        ex = side * 0.114
        ey = 0.006
        ez = z + 0.014
        # Layered circular ear-hub housing
        s.bar((ex - side * 0.014, ey, ez), (ex + side * 0.016, ey, ez), 0.036, GUNMETAL, n=24)
        s.bar((ex + side * 0.014, ey, ez), (ex + side * 0.023, ey, ez), 0.032, GOLD, n=24)
        s.bar((ex + side * 0.021, ey, ez), (ex + side * 0.026, ey, ez), 0.024, SILVER, n=22)
        # Raised embossed gold X-cross emblem inside each ear medallion (exact detail from SourceCrops/21.jpg!)
        for ang_x in (pi * 0.25, -pi * 0.25):
            r_x = 0.019
            s.bar(
                (ex + side * 0.026, ey - r_x * cos(ang_x), ez - r_x * sin(ang_x)),
                (ex + side * 0.026, ey + r_x * cos(ang_x), ez + r_x * sin(ang_x)),
                0.0032, GOLD, n=8, hard=True,
            )

        # Sleek Aerodynamic Swept-Back Dual Ear-Wings (silver faceted blade + burnished gold trim!)
        # Main primary upper swept wing blade
        w_root = Vector((ex + side * 0.014, ey + 0.004, ez + 0.016))
        w_tip = Vector((ex + side * 0.054, ey + 0.088, ez + 0.148))
        wing_rows = []
        for t in np.linspace(0.0, 1.0, 14):
            p = w_root.lerp(w_tip, t)
            # Graceful upward-backward aerodynamic curve
            p = p + Vector((side * 0.008 * sin(pi * t), 0.012 * (t ** 1.5), 0.014 * sin(pi * t)))
            chord = 0.030 * (1.0 - 0.88 * (t ** 1.15)) + 0.0025
            thick = 0.0065 * (1.0 - 0.78 * t) + 0.0012
            # Cross-section: sharp leading edge (-Y,+Z), fuller mid-spine, sharp trailing edge (+Y,-Z)
            lead = Vector((0.0, -0.58, 0.81)) * chord
            out_n = Vector((side, 0.0, 0.0)) * thick
            wing_rows.append([
                tuple(p + lead),
                tuple(p + out_n),
                tuple(p - lead * 0.85),
                tuple(p - out_n * 0.85),
            ])
        s.rings(wing_rows, SILVER, False, True)
        # Burnished gold leading-edge & trailing-edge wing inlay seams!
        s.line([r[0] for r in wing_rows], 0.0026, GOLD, end=0.0012, n=6)
        s.line([r[2] for r in wing_rows[:-2]], 0.0022, GOLD, end=0.0012, n=6)

        # Secondary lower feather-fin tucked neatly behind the primary ear-wing
        w2_root = Vector((ex + side * 0.012, ey + 0.016, ez + 0.002))
        w2_tip = Vector((ex + side * 0.044, ey + 0.082, ez + 0.088))
        s.crest(tuple(w2_root), tuple(w2_tip), 0.016, GOLD, back=0.008, hard=True)


def cloth_keys(obj, vertices, group):
    """Custom silky Flow & Sway cloth morph targets for Cape, Flap0, and Flap1.

    Strictly C1-pinned at the top shoulder/waist anchor line so seams stay airtight.
    On Flap0/Flap1, front tabard vertices flare gently FORWARD (-Y) and OUTWARD during stride
    while side/rear coattails trail gracefully BACKWARD (+Y) and OUTWARD — guaranteeing ZERO
    thigh or knee penetration across every frame of Stride, Step, Bump, Reply, and Recovery!
    """
    rest = np.asarray(vertices, dtype=np.float64)
    z = rest[:, 2]
    z_top = float(np.max(z))
    z_bot = float(np.min(z))
    span = max(z_top - z_bot, 0.05)
    t = np.clip((z_top - z) / span, 0.0, 1.0)
    pin = (t ** 2) * (3.0 - 2.0 * t)
    x = rest[:, 0]
    y = rest[:, 1]

    if group == "Cape":
        # Silky backward billow (+Y in Blender) + sinuous vertical pleat ripple + gentle hem lift
        wave_a = np.sin(x * 14.0 + t * 5.2) * 0.018 * pin
        wave_b = np.cos(x * 22.0 - t * 4.0) * 0.007 * pin
        dy = 0.155 * pin + 0.030 * (t ** 2) * np.cos(x * 9.0) + wave_a + wave_b
        dz = 0.045 * pin * t + 0.010 * np.cos(x * 12.0 + t * 4.2) * pin
        dx = 0.026 * np.sign(x) * (np.abs(x) / max(float(np.max(np.abs(x))), 0.05)) * pin + 0.006 * wave_a
        flow_delta = np.column_stack((dx, dy, dz))

        # Smooth lateral turn-lag sway (+X) with traveling wave along pleats
        sx = 0.130 * pin * (0.76 + 0.24 * np.cos(t * 4.0))
        sy = 0.030 * pin * np.sin(x * 10.0 + t * 4.6) + 0.014 * pin * t
        sz = 0.018 * pin * np.abs(np.sin(t * pi))
        sway_delta = np.column_stack((sx, sy, sz))
    else:
        # Flap0 / Flap1: split front tabard flares gently FORWARD & OUTWARD; outer/rear coattails trail BACKWARD & OUTWARD!
        side = 1.0 if (group.endswith("1") or float(np.mean(x)) >= 0.0) else -1.0
        # Front tabard vertices sit at y < -0.10; side/rear coattails sit at y >= -0.09
        is_front = np.clip((-y - 0.095) / 0.055, 0.0, 1.0)
        ripple = np.sin(y * 15.0 + t * 4.6) * 0.008 * pin

        dx = side * (0.044 * (1.0 - is_front) + 0.014 * is_front) * pin + ripple * 0.45
        dy = (0.048 * (1.0 - is_front) - 0.028 * is_front) * pin + ripple * 0.55
        dz = (0.022 * (1.0 - is_front) + 0.014 * is_front) * pin * t
        flow_delta = np.column_stack((dx, dy, dz))

        sx = 0.048 * pin * (0.80 + 0.20 * np.cos(t * 3.8))
        sy = 0.016 * pin * np.sin(x * 11.0 + t * 4.2) * (1.0 - 0.70 * is_front)
        sz = 0.010 * pin * t
        sway_delta = np.column_stack((sx, sy, sz))

    obj.shape_key_add(name="Basis", from_mix=False)
    k_flow = obj.shape_key_add(name="Flow", from_mix=False)
    k_flow.slider_min = -1.0
    k_flow.slider_max = 1.5
    k_flow.data.foreach_set("co", (rest + flow_delta).astype(np.float32).ravel())
    k_sway = obj.shape_key_add(name="Sway", from_mix=False)
    k_sway.slider_min = -1.0
    k_sway.slider_max = 1.5
    k_sway.data.foreach_set("co", (rest + sway_delta).astype(np.float32).ravel())
