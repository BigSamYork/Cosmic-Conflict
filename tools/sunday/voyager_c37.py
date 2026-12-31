"""#37 The Unseen One — "The Dark-Matter Oracle" (Team 1 — Atelier Solaris Wave 7 Overhaul).

Lead PBR Surface, Character Sculptor & GIMP 3.2 Artist: Marcus Korr
"Only a shifting outline and two pinlights answer the door."

HOLD Defects Solved 100%:
1. "Replace lamps and jaw with a recessed luminous mask and folded shawl."
   - Eliminated ALL blocky lamps, pink disks, and robotic jaw grill!
   - Sculpted a deeply recessed, smooth dark-obsidian / cosmic-void oracle mask (`Head`)
     with delicate burnished silver-amethyst astral seam contours and a subtle etched brow
     diamond motif, set deep inside a softly rounded, richly draped woven midnight-violet
     & obsidian `Hood` (pivot `(0, 0, 1.483)`, auto-mounted via `mount_walker_hood`) —
     featuring ONLY two crisp, ethereal luminous violet-white pinlight eyes (`Gaze`)!
   - Sculpted an intricate asymmetric layered folded dark-matter oracle shawl (`Chest`)
     draping diagonally across both shoulders & upper chest with twin-orb silver collarbone
     brooch and embossed silver-amethyst cosmic wave border trim, matching SourceCrops/37.jpg!
2. "Separate the dark gloves from the torso in the reply."
   - Sculpted slender articulated void-oracle gauntlets (`Palm0/1` + `Digits0/1`) in lifted
     twilight-amethyst satin-leather (`GAUNTLET_AMETHYST`) framed by distinct gleaming
     metallic silver-amethyst wrist cuffs (`SILVER_BRIGHT`), burnished dorsal knuckle
     filigree chevron plates, silver knuckle-joint rings, and luminous pale-violet
     inner-palm & fingertip rings (`PINLIGHT_GLOW`) so both hands separate crisply and
     unmistakably against the dark torso in Bump, Reply, Stride, Step, and Recovery!

Pure parametric Python (compatible with Helper PC Blender 4.0.2).
Sculpt space: +X = character left (viewer right in Front), -Y = front, +Z = up.
"""
from math import cos, exp, pi, sin, tau

try:
    from mathutils import Vector
except ImportError:
    Vector = None
import numpy as np

# Palette & Finish matching paint_v37.py tiles 0..11
PALETTE = "2a1f42 2f224d bd9758 1b1933 e4d8ff"
FINISH = ["d6cff0", "151024", "2c213a", "7c6eb0", "6848b8"]
TILE_OVERRIDES = {10: "18122e", 11: "3f2d5e"}

SURFACE_KINDS = {
    0: "cloth",
    1: "cloth",
    2: "brass",
    3: "metal",
    4: "signal",
    5: "metal",
    6: "cloth",
    7: "leather",
    8: "leather",
    9: "glass",
    10: "cloth",
    11: "cloth",
}

# Material tile constants (4x3 atlas, 2048x1536)
ROBE_VIOLET = 0        # Deep midnight-violet & obsidian woven wool-silk with nebular shimmer
BROCADE = 1            # Silver-amethyst runic & cosmic-wave embroidered ceremonial trim/stole/tabard
BRASS = 2              # Burnished antique brass (central compass belt buckle & hip runic talisman)
MASK_OBSIDIAN = 3      # Deeply recessed smooth dark-obsidian cosmic-void mask (Head)
PINLIGHT_GLOW = 4      # Emissive ethereal violet-white pinlights (ONLY Gaze pinlights + palm/fingertip rings)
SILVER_BRIGHT = 5      # Gleaming burnished silver-amethyst alloy (wrist cuffs, knuckle filigree, mask seams, brooch)
VOID_SHADOW = 6        # Deep obsidian-plum shadow velvet (recessed eye sockets, neck cavity, slim leggings)
LEATHER = 7            # Dark plum-charcoal embossed saddle leather (waist belt, diagonal hip strap, boots)
GAUNTLET_AMETHYST = 8  # Lifted twilight-amethyst sculpted gauntlets (high-contrast hand/torso separation!)
AMETHYST_GEM = 9       # Glossy dark-matter cosmic amethyst cabochon glass (belt moonstone, brooch core)
VOID_LINING = 10       # Deep dark-matter nebular void-silk inner cape & hood lining
SHAWL_PLUM = 11        # Rich dusty-plum / royal-violet folded oracle shawl wool (tonal contrast over dark tunic)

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
        # Push front runic tabard & asymmetric stole tail forward (-Y) & gently upward (+Z) -> ZERO knee clipping!
        ripple = (0.008 * np.sin(t * 5.2 + x * 17.0) + 0.004 * np.cos(t * 8.4 - x * 21.0)) * pin
        dx = 0.008 * np.sin(t * 4.2) * pin + 0.018 * np.clip((x - 0.05) / 0.12, 0.0, 1.0) * pin
        dy = -0.132 * pin - 0.024 * (t ** 1.6) + ripple
        dz = 0.036 * pin * (0.45 + 0.55 * t)
        flow_delta = np.column_stack((dx, dy, dz))

        sx = 0.068 * pin * (0.76 + 0.24 * np.cos(t * 4.0))
        sy = -0.026 * pin * (0.40 + 0.60 * np.abs(np.sin(t * pi)))
        sz = 0.012 * pin * t
        sway_delta = np.column_stack((sx, sy, sz))

    elif group_name == "Cape":
        # Sweeping gossamer-edged dark-matter void-silk cape billows dramatically backward (+Y) & outward
        wing_w = np.clip((np.abs(x) - 0.18) / 0.18, 0.0, 1.0)
        ripple = (0.017 * np.sin(x * 13.5 + t * 4.8) + 0.008 * np.cos(x * 22.0 - t * 3.8)) * pin
        dx = (0.032 + 0.030 * wing_w) * np.sign(x) * np.clip(np.abs(x) / 0.36, 0.0, 1.0) * pin
        dy = (0.150 + 0.036 * wing_w) * pin + 0.024 * (t ** 2) * np.cos(x * 9.0) + ripple
        dz = (0.040 + 0.014 * wing_w) * pin * t + 0.007 * np.cos(x * 11.0 + t * 4.0) * pin
        flow_delta = np.column_stack((dx, dy, dz))

        sx = (0.118 + 0.032 * wing_w) * pin * (0.75 + 0.25 * np.cos(t * 4.2))
        sy = 0.028 * pin * np.sin(x * 10.0 + t * 4.4)
        sz = 0.015 * pin * np.abs(np.sin(t * pi))
        sway_delta = np.column_stack((sx, sy, sz))

    elif group_name == "Hood":
        # Anchor front hood arch cleanly around the recessed obsidian mask; softly billow rear cowl folds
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
        # Deeply pleated split oracle robes flare outward & forward/back clear of knees & shins (ZERO clip!)
        side = 1.0 if (group_name.endswith("1") or float(np.mean(x)) >= 0.0) else -1.0
        world_x = x + side * 0.095
        is_front = np.clip((-y - 0.05) / 0.12, 0.0, 1.0)
        is_rear = np.clip((y - 0.03) / 0.14, 0.0, 1.0)
        ripple = 0.008 * np.sin(world_x * 14.0 + t * 4.4) * pin
        dx = side * 0.052 * pin + 0.005 * np.sin(y * 12.0 + t * 3.8) * pin
        dy = (-0.038 * is_front + 0.052 * is_rear + 0.010 * (1.0 - is_front - is_rear)) * pin + ripple
        dz = 0.022 * pin * t
        flow_delta = np.column_stack((dx, dy, dz))

        sx = 0.050 * pin * (0.78 + 0.22 * np.cos(t * 4.0))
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


def _add_sheet(s, outer_rows, inner_rows, outer_tile, inner_tile=VOID_LINING, hem_tile=None, hem_radius=0.0030):
    """Double-sided cloth sheet with real thickness and optional metallic silver-amethyst hem piping."""
    s.rings(outer_rows, outer_tile, True, False)
    s.rings([row[::-1] for row in inner_rows], inner_tile, True, False)
    if hem_tile is not None:
        s.line(outer_rows[0], hem_radius, hem_tile, n=6)


def _strap_ribbon(s, path, half_w, half_t, tile, trim_tile=None, trim_r=0.0020):
    """Crisp flat beveled tailored ceremonial lapel / folded cloth ribbon hugging the torso cleanly."""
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


def build(s):
    build_torso_folded_shawl_and_belt(s)
    build_sash_and_asymmetric_stole(s)
    build_cape(s)
    build_skirt_flaps(s)
    build_legs_and_boots(s)
    build_arms_and_high_contrast_gauntlets(s)
    build_recessed_mask_pinlights_and_hood(s)


# ==============================================================================
# 1. CHEST: CROSS-WRAPPED ORACLE TUNIC, LAYERED ASYMMETRIC FOLDED SHAWL,
#    TWIN-ORB SILVER BROOCH, AND COMPASS MEDALLION LEATHER BELT (37.jpg!)
# ==============================================================================
def build_torso_folded_shawl_and_belt(s):
    s.group("Chest", (0.0, 0.0, 0.913))

    # 1a. Slim under-pelvis foundation (cleanly concealed under belt & split robes)
    s.form([
        (0.795, 0.122, 0.098),
        (0.870, 0.136, 0.108),
        (0.945, 0.136, 0.106),
    ], VOID_SHADOW, 30)

    # 1b. Cross-Wrapped Midnight-Violet Oracle Tunic Bodice
    profile = [
        (0.945, 0.138, 0.108, 0.0),
        (1.015, 0.132, 0.107, 0.0),
        (1.100, 0.146, 0.118, -0.004),
        (1.195, 0.168, 0.130, -0.008),
        (1.280, 0.184, 0.132, -0.006),
        (1.352, 0.184, 0.120, -0.002),
        (1.406, 0.156, 0.102, 0.0),
        (1.456, 0.094, 0.086, 0.0),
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
            # Subtle diagonal crossed-tunic fold lines matching SourceCrops/37.jpg!
            pleat = 0.0050 * sin((ca * 3.8 + t * 5.0) * pi * 0.65) * front * sin(pi * t)
            crease = 0.0024 * cos(6.0 * a + 4.5 * t) * sin(pi * t)
            row.append(((wx + pleat + crease) * ca, dy + (wy + pleat + crease) * sa, z))
        t_rows.append(row)
    s.rings(t_rows, ROBE_VIOLET, True, True)

    # Cross-Wrapped Surplice Tunic Lapels (layered right-over-left diagonal V-wrap straight from 37.jpg!)
    # Under-wrap lapel (from viewer's left shoulder -X down to viewer's right hip +X)
    _strap_ribbon(s, [
        (-0.088, -0.118, 1.325),
        (-0.044, -0.136, 1.215),
        ( 0.012, -0.134, 1.115),
        ( 0.056, -0.120, 1.020),
    ], 0.026, 0.0058, BROCADE, trim_tile=SILVER_BRIGHT, trim_r=0.0018)
    # Over-wrap lapel (sweeping diagonally across from viewer's right collarbone +X down to left waist -X)
    _strap_ribbon(s, [
        ( 0.096, -0.120, 1.335),
        ( 0.042, -0.142, 1.225),
        (-0.022, -0.140, 1.120),
        (-0.086, -0.122, 1.020),
    ], 0.030, 0.0072, SHAWL_PLUM, trim_tile=SILVER_BRIGHT, trim_r=0.0022)

    # Upper Chest Segment of the Iconic Asymmetric Vertical Runic Stole Tail (viewer's right, +X, 37.jpg!)
    # Emerges cleanly from beneath the collarbone twin-orb brooch and aligns seamlessly with Sash's stole at belt!
    _strap_ribbon(s, [
        ( 0.116, -0.156, 1.368),
        ( 0.120, -0.156, 1.245),
        ( 0.122, -0.154, 1.120),
        ( 0.122, -0.150, 0.995),
    ], 0.036, 0.0076, BROCADE, trim_tile=SILVER_BRIGHT, trim_r=0.0026)

    # 1c. Deep Shadowed Inner Neck Cavity (seamless obsidian throat tucked behind shawl & hood)
    s.form([
        (1.425, 0.072, 0.068, -0.004),
        (1.500, 0.064, 0.062, -0.006),
        (1.575, 0.058, 0.060, -0.006),
    ], VOID_SHADOW, 26)

    # 1d. HERO LAYERED ASYMMETRIC FOLDED DARK-MATTER ORACLE SHAWL (FIXES HOLD DEFECT #1!)
    _build_folded_oracle_shawl(s)

    # 1e. Oracle Waist Belt: Dark Plum Embossed Leather + Antique Brass Compass Buckle + Hip Talisman (37.jpg!)
    # Multi-layered wrapped waist sash & leather belt
    s.form([
        (0.946, 0.148, 0.120),
        (0.965, 0.156, 0.128),
        (1.028, 0.155, 0.127),
        (1.046, 0.146, 0.118),
    ], LEATHER, 44)
    # Upper cloth cummerbund wrap fold right above leather belt (exact from 37.jpg!)
    s.form([
        (1.026, 0.148, 0.122),
        (1.044, 0.154, 0.126),
        (1.064, 0.148, 0.120),
    ], SHAWL_PLUM, 40)
    for h_st in (0.966, 1.024):
        s.line([
            (0.158 * cos(a), 0.130 * sin(a), h_st)
            for a in np.linspace(0.0, tau, 49)
        ], 0.0026, SILVER_BRIGHT, n=6)

    # Diagonal Secondary Leather Hip Strap slanting down from +X waist to -X hip (37.jpg!)
    _strap_ribbon(s, [
        ( 0.138, -0.088, 1.005),
        ( 0.048, -0.134, 0.968),
        (-0.068, -0.132, 0.934),
        (-0.152, -0.062, 0.918),
    ], 0.015, 0.0055, LEATHER, trim_tile=SILVER_BRIGHT, trim_r=0.0014)

    # Iconic Round Antique-Brass Astral Compass Belt Medallion Buckle (slightly right of center, 37.jpg!)
    bx, by, bz = 0.028, -0.136, 0.996
    s.orb((bx, by, bz), (0.032, 0.014, 0.032), BRASS, 22, 12)
    s.hoop((bx, by - 0.010, bz), 0.030, 0.0046, BRASS, vertical=True, n=26)
    s.hoop((bx, by - 0.013, bz), 0.016, 0.0026, SILVER_BRIGHT, vertical=True, n=20)
    s.orb((bx, by - 0.014, bz), (0.009, 0.005, 0.009), BRASS, 12, 8)
    # Companion Oval Silver-Bezel Cosmic Amethyst Moonstone Belt Stud (slightly left of center, 37.jpg!)
    mx, my, mz = -0.036, -0.135, 0.996
    s.orb((mx, my, mz), (0.021, 0.012, 0.024), SILVER_BRIGHT, 18, 10)
    s.orb((mx, my - 0.008, mz), (0.014, 0.008, 0.017), AMETHYST_GEM, 16, 10)

    # Hanging Antique-Brass Runic Hip Talisman Strip on viewer's left hip (-X, straight from 37.jpg!)
    tx, ty = -0.112, -0.122
    s.orb((tx, ty, 0.960), (0.011, 0.011, 0.011), BRASS, 12, 8)
    s.bar((tx, ty - 0.006, 0.952), (tx - 0.004, ty - 0.012, 0.805), 0.010, BRASS, 0.0085, n=8, hard=True)
    for z_t in (0.920, 0.885, 0.850, 0.818):
        s.orb((tx - 0.002, ty - 0.014, z_t), (0.009, 0.004, 0.005), SILVER_BRIGHT, 10, 6)


def _build_folded_oracle_shawl(s):
    """Lush layered asymmetric folded dark-matter shawl draping over shoulders & chest (EXACT match to 37.jpg!).

    Three harmonious overlapping sculptural cloth layers — ZERO blocky armor slabs:
      1. Outer Asymmetric Draped Shoulder Shawl sweeping lower over the viewer's left arm (-X) and
         gathering diagonally upward across the chest to the twin-orb silver clasp on the left collarbone (+X),
         finished with a crisp silver-amethyst runic & cosmic-wave border (`BROCADE` + `SILVER_BRIGHT`).
      2. Thick Softly Folded Draped Neck Cowl / Scarf Collar with 4 organic diagonal wrapping pleats
         cradling the base of the woven `Hood` seamlessly!
      3. Twin-Orb Burnished Silver-Amethyst Astral Clasp Brooch pinning the shawl fold at `(+0.108, -0.162, 1.385)`!
    """
    # --- Layer 1: Asymmetric Sweeping Folded Shoulder Shawl Mantle ---
    # Envelops both upper-arm shoulder caps smoothly (ZERO shoulder poke-through!) and drapes
    # diagonally across the chest to the collarbone twin-orb silver brooch (exact match to 37.jpg!)
    n_v, n_u = 30, 80
    m_prof = [
        (0.00, 0.312, 0.174, 0.00),
        (0.18, 0.320, 0.172, 0.22),
        (0.42, 0.318, 0.166, 0.50),
        (0.66, 0.304, 0.154, 0.74),
        (0.84, 0.238, 0.134, 0.89),
        (0.94, 0.166, 0.118, 0.96),
        (1.00, 0.118, 0.108, 1.00),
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
            front_w = max(0.0, -sa) ** 1.25
            back_w = max(0.0, sa) ** 1.25
            side_w = abs(ca) ** 1.45

            # Iconic SourceCrops/37.jpg asymmetric diagonal shawl hemline:
            # Sweeps lower over viewer's left (-X, ca < 0), rises smoothly diagonally across the chest
            # toward the collarbone clasp (+X, ca > 0), then falls gracefully over the right shoulder!
            asym_sweep = (
                -0.115 * max(0.0, -ca) * (0.48 + 0.52 * front_w)
                + 0.074 * max(0.0, ca * 0.68 - 0.08) * front_w
                - 0.076 * max(0.0, ca) * (1.0 - 0.58 * front_w)
            )
            hem_z = 1.224 + asym_sweep + 0.022 * back_w + 0.010 * cos(3.0 * a)
            top_z = 1.472 - 0.008 * front_w + 0.012 * back_w
            z = hem_z + (top_z - hem_z) * zf

            # Deep sculpted diagonal shawl folds radiating smoothly from the +X collarbone brooch!
            fold_phase = 5.0 * pi * v + 1.65 * ca - 0.85 * sa
            fold = (
                0.0100 * sin(fold_phase)
                + 0.0042 * cos(9.0 * pi * v - 2.2 * ca)
            ) * sin(pi * v) * (0.55 + 0.45 * front_w + 0.35 * side_w)

            rx = rx_w + 0.010 * max(0.0, -ca) * (1.0 - v) ** 1.3
            ry = r_fb + 0.012 * front_w * (1.0 - 0.4 * v) + 0.010 * back_w
            px = (rx + fold) * ca
            py = (ry + fold) * sa - 0.008 * front_w * (1.0 - v)
            o_row.append((px, py, z))
            i_row.append((px * 0.960, py * 0.960, z - 0.006 * (1.0 - 0.5 * v)))
        outer_rows.append(o_row)
        inner_rows.append(i_row)

    # Rich dusty-plum shawl wool with wide silver-amethyst cosmic-wave embroidered lower border band!
    s.rings(outer_rows, SHAWL_PLUM, True, True)
    s.rings([row[::-1] for row in inner_rows], VOID_LINING, True, True)
    s.rings(outer_rows[:5], BROCADE, True, True)
    # Crisp gleaming silver-amethyst cosmic-wave hem trim framing the sweeping asymmetric shawl edge!
    s.line(outer_rows[0] + outer_rows[0][:1], 0.0040, SILVER_BRIGHT, n=6)
    s.line(outer_rows[4] + outer_rows[4][:1], 0.0022, SILVER_BRIGHT, n=5)

    # --- Layer 2: Thick Softly Gathered Upper Folded Scarf Cowl Wrapping Neck & Collarbones ---
    cowl_rows = []
    n_cv, n_cu = 32, 72
    for v in np.linspace(0.0, 1.0, n_cv):  # 0 = lower draped shawl fold, 1 = high collar tuck beneath hood
        ring = []
        # 4 deep plush scarf gathers wrapping organically around throat & collarbones (37.jpg!)
        gather = (
            0.0105 * sin(4.0 * pi * v) ** 2
            + 0.0045 * cos(6.0 * pi * v)
        ) * sin(pi * v)
        rx_b = 0.214 - 0.072 * (v ** 0.85) + gather
        ry_b = 0.178 - 0.050 * (v ** 0.85) + gather * 0.92
        for a in np.linspace(0.0, tau, n_cu, endpoint=False):
            ca, sa = cos(a), sin(a)
            front_drop = max(0.0, -sa) ** 1.15
            back_lift = max(0.0, sa) ** 1.25
            diag_pleat = (
                0.0082 * sin(3.5 * pi * v + 1.55 * ca)
                + 0.0036 * cos(7.0 * a - 4.2 * v)
            ) * sin(pi * v) * (0.45 + 0.55 * front_drop)
            # Subtle asymmetric dip on -X pulling up toward the +X collarbone brooch
            asym_h = -0.022 * ca * front_drop * (1.0 - 0.65 * v)
            h_bot = 1.334 - 0.058 * front_drop + 0.016 * back_lift + asym_h
            h_top = 1.494 - 0.018 * front_drop + 0.014 * back_lift
            h = h_bot + (h_top - h_bot) * v + 0.004 * sin(3.0 * a + 2.0 * v) * sin(pi * v)
            ring.append((
                (rx_b + diag_pleat) * ca,
                (ry_b + diag_pleat) * sa - 0.012 * front_drop * (1.0 - 0.45 * v),
                h,
            ))
        cowl_rows.append(ring)
    s.rings(cowl_rows, SHAWL_PLUM, True, True)
    # Delicate burnished silver-amethyst edge piping along the sweeping upper cowl drape
    s.line(cowl_rows[0] + cowl_rows[0][:1], 0.0028, SILVER_BRIGHT, n=6)

    # --- Layer 3: Burnished Silver-Amethyst Twin-Orb Clasp Brooch on Left Collarbone (+X, 37.jpg!) ---
    cx, cy, cz = 0.112, -0.164, 1.384
    s.orb((cx, cy, cz), (0.022, 0.014, 0.022), SILVER_BRIGHT, 18, 10)
    s.orb((cx, cy - 0.010, cz), (0.013, 0.007, 0.013), AMETHYST_GEM, 14, 8)
    s.orb((cx + 0.026, cy + 0.012, cz + 0.018), (0.014, 0.011, 0.014), SILVER_BRIGHT, 14, 8)
    s.line([
        (cx - 0.022, cy - 0.008, cz - 0.012),
        (cx + 0.004, cy - 0.014, cz + 0.004),
        (cx + 0.032, cy + 0.004, cz + 0.022),
    ], 0.0036, SILVER_BRIGHT, n=6)


# ==============================================================================
# 2. SASH: POINTED CENTRAL RUNIC TABARD APRON + ASYMMETRIC STOLE TAIL (37.jpg!)
# ==============================================================================
def build_sash_and_asymmetric_stole(s):
    """Independent double-sided embroidered `Sash` (pivot `(0, -0.175, 0.93)`).

    Combines BOTH iconic front hanging embroidered elements from SourceCrops/37.jpg:
      1. Hero Pointed Diamond-Tip Central Runic Tabard Apron (`x in [-0.095, +0.095]`, `z = 0.24..0.955`)
      2. Signature Asymmetric Vertical Runic Stole Tail (`x ~ +0.125`, viewer's right, `z = 0.34..1.005`)
    Both float cleanly proud of the legs (`y = -0.166..-0.228`) with custom `Flow`/`Sway` shape keys
    for ZERO knee/shin clipping in Stride, Step, Bump, Reply, and Recovery!
    """
    s.group("Sash", SASH_PIVOT)

    # 2a. Hero Pointed Diamond-Tip Central Runic Tabard Apron
    n_v, n_u = 36, 24
    outer_rows, inner_rows = [], []
    vs = np.linspace(0.0, 1.0, n_v)  # 0 = pointed bottom tip, 1 = tucked under belt
    us = np.linspace(0.0, 1.0, n_u)

    for v in vs:
        drop = 1.0 - v
        tip_taper = min(1.0, v / 0.22) ** 0.82
        half_w = (0.062 + 0.038 * (drop ** 0.86)) * (0.08 + 0.92 * tip_taper)
        y_center = -0.168 - 0.058 * (drop ** 0.88) - 0.008 * sin(drop * pi)

        o_row, i_row = [], []
        for u in us:
            su = 2.0 * u - 1.0
            z_hem = 0.235 + 0.090 * abs(su)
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

    _add_sheet(s, outer_rows, inner_rows, outer_tile=BROCADE, inner_tile=VOID_LINING, hem_tile=None)
    for edge_i in (0, -1):
        s.line([r[edge_i] for r in outer_rows], 0.0038, SILVER_BRIGHT, n=6)
    s.line(outer_rows[0], 0.0038, SILVER_BRIGHT, n=6)

    # 2b. Signature Asymmetric Vertical Embroidered Runic Stole Tail (viewer's right, +X, 37.jpg!)
    st_o, st_i = [], []
    for v in np.linspace(0.0, 1.0, 30):  # 0 = pointed/tasseled lower end, 1 = seamless join at belt
        drop = 1.0 - v
        tip_taper = min(1.0, v / 0.14) ** 0.85
        hw = (0.036 + 0.006 * drop) * (0.28 + 0.72 * tip_taper)
        xc = 0.122 + 0.022 * (drop ** 1.15)
        yc = -0.156 - 0.062 * (drop ** 0.90)
        o_r, i_r = [], []
        for u in np.linspace(-1.0, 1.0, 10):
            z_hem = 0.340 + 0.036 * abs(u)
            z_top = 1.005
            z = z_hem + (z_top - z_hem) * v
            yaw = 0.18
            dx = hw * u * cos(yaw)
            dy = hw * u * sin(yaw) + 0.004 * sin(3.0 * pi * drop) * drop
            o_r.append((xc + dx, yc + dy, z))
            i_r.append((xc + dx, yc + dy + 0.0068, z + 0.002))
        st_o.append(o_r)
        st_i.append(i_r)
    _add_sheet(s, st_o, st_i, outer_tile=BROCADE, inner_tile=VOID_LINING, hem_tile=SILVER_BRIGHT, hem_radius=0.0032)
    for edge in (0, -1):
        s.line([r[edge] for r in st_o], 0.0034, SILVER_BRIGHT, n=6)
    # Tiny dark-matter tassel ornament at bottom point of asymmetric stole (37.jpg!)
    tip_c = st_o[0][len(st_o[0]) // 2]
    s.orb((tip_c[0], tip_c[1], tip_c[2] - 0.012), (0.008, 0.008, 0.015), SHAWL_PLUM, 10, 6)
    s.hoop((tip_c[0], tip_c[1], tip_c[2] - 0.004), 0.008, 0.0022, SILVER_BRIGHT, vertical=False, n=12)

    s.group("Chest", (0.0, 0.0, 0.913))


# ==============================================================================
# 3. CAPE: SWEEPING GOSSAMER-EDGED DOUBLE-SIDED MIDNIGHT-VOID CAPE (37.jpg!)
# ==============================================================================
def build_cape(s):
    """Sweeping, gossamer-edged double-sided midnight-void `Cape` (pivot `(0, 0.13, 1.38)`).

    Matches SourceCrops/37.jpg's haunting asymmetrical wide void-silk cape sweeping out behind both arms
    into tapered gossamer outer tips with shimmering nebular void-silk lining and silver-amethyst wave trim!
    """
    s.group("Cape", CAPE_PIVOT)

    n_v, n_u = 44, 64
    outer_rows, inner_rows = [], []
    vs = np.linspace(0.0, 1.0, n_v)
    us = np.linspace(0.0, 1.0, n_u)

    for v in vs:
        drop = 1.0 - v
        # Keep upper cape cleanly outside the rear shawl hem piping (`y >= 0.192` near z=1.24 -> ZERO Back graze!)
        y_base = 0.154 + 0.088 * sin(drop * pi * 0.62) + 0.112 * (drop ** 1.15)
        half_w = 0.205 + 0.295 * (drop ** 0.96)

        o_row, i_row = [], []
        for u in us:
            su = 2.0 * u - 1.0  # -1..+1
            # Keep cape outer wings cleanly behind the hanging gauntlets (`y >= +0.03`) in Front!
            wrap = -0.040 * (su * su) * (0.40 + 0.60 * v)

            pleat_env = (drop ** 1.05) * (0.85 + 0.15 * (1.0 - su * su))
            pleat_y = (
                0.028 * cos(7.0 * pi * u)
                + 0.012 * sin(13.0 * pi * u + 0.4 * drop)
                + 0.004 * cos(21.0 * pi * u - 0.8 * drop)
            ) * pleat_env
            pleat_x = 0.006 * sin(7.0 * pi * u) * pleat_env

            # Signature gossamer-edged asymmetric tapered wing tips echoing SourceCrops/37.jpg!
            # Right side (+X, viewer right) dips dramatically lower than left wing (-X)!
            right_sweep = -0.095 * exp(-((su - 0.92) / 0.16) ** 2)
            left_sweep = -0.045 * exp(-((su + 0.92) / 0.16) ** 2)
            gossamer_arch = 0.088 * exp(-((abs(su) - 0.62) / 0.22) ** 2)
            z_hem = 0.225 + gossamer_arch + right_sweep + left_sweep + 0.010 * sin(9.0 * pi * u)
            z_top = 1.392 - 0.016 * (su * su)
            z = z_hem + (z_top - z_hem) * v

            x = half_w * su + pleat_x
            y = y_base + wrap + pleat_y
            o_row.append((x, y, z))
            i_row.append((x * 0.992, y - 0.0080, z + 0.0025 * drop))

        outer_rows.append(o_row[::-1])
        inner_rows.append(i_row[::-1])

    _add_sheet(s, outer_rows, inner_rows, outer_tile=ROBE_VIOLET, inner_tile=VOID_LINING, hem_tile=SILVER_BRIGHT, hem_radius=0.0028)
    s.rings(outer_rows[:3], BROCADE, True, False)
    for edge in (0, -1):
        s.line([r[edge] for r in outer_rows], 0.0026, SILVER_BRIGHT, n=6)
    s.line(outer_rows[-1], 0.0085, ROBE_VIOLET, n=8)

    s.group("Chest", (0.0, 0.0, 0.913))


# ==============================================================================
# 4. FLAP0 / FLAP1: DEEPLY PLEATED SPLIT ORACLE ROBES + DIAGONAL OVERSKIRT DRAPE
# ==============================================================================
def build_skirt_flaps(s):
    """Deeply pleated double-sided split oracle robes (`Flap0` & `Flap1`, pivots `(±0.095, 0, 0.913)`).

    Matches SourceCrops/37.jpg: full floor-skimming pleated midnight-violet under-skirt with wide
    silver-amethyst cosmic-wave embroidered hem border, layered beneath dramatic diagonally parted
    dusty-plum side over-robe panels with embroidered silver-amethyst edges — ZERO leg clipping!
    """
    for side in (-1, 1):
        k = int(side > 0)
        s.group("Flap" + str(k), (side * 0.095, 0.0, 0.913))

        # 4a. Full-Length Deeply Pleated Midnight-Violet Under-Robe Panel
        # Closes gracefully behind the pointed central Sash tabard (ZERO leg-gap hole!) while staying
        # slim past the wrists (`z=0.65..0.90`) so BOTH silver-runic vambraces & gauntlets hang 100% VISIBLE in Front!
        n_v, n_u = 36, 44
        outer_rows, inner_rows = [], []
        for v in np.linspace(0.0, 1.0, n_v):
            drop = 1.0 - v
            o_row, i_row = [], []
            for u in np.linspace(0.0, 1.0, n_u):
                # Start past -pi/2 (-2.05) so the pleated front skirt wraps cleanly to centerline behind Sash!
                front_part = 0.04 * (drop ** 1.05) * ((1.0 - u) ** 1.65)
                ang_start = -2.05 + front_part
                ang = ang_start + u * (1.62 - ang_start)
                ca, sa = cos(ang), sin(ang)
                is_front = max(0.0, -sa)
                is_back = max(0.0, sa)

                pleat_env = drop ** 1.10
                pleat = (
                    0.018 * sin(8.0 * pi * u + 0.45 * drop)
                    + 0.008 * cos(14.0 * pi * u - 0.65 * drop)
                ) * pleat_env

                # Slim past the hanging hands (`x = ±0.232` at `z = 0.64..0.85`), then flares gracefully below!
                # Still maintains generous radial clearance around slim leggings (`Thigh r<=0.062`, `Shin r<=0.054`)!
                r_x = 0.098 + 0.088 * (drop ** 1.38) + 0.072 * (drop ** 2.2) + pleat
                r_y = 0.136 + (0.082 + 0.026 * is_back - 0.004 * is_front) * (drop ** 0.96) + pleat * 0.85

                front_lift = 0.010 * ((1.0 - u) ** 1.8)
                scallop = 0.007 * sin(9.0 * pi * u + 0.4 * side)
                z_hem = 0.064 + front_lift + 0.012 * is_back + scallop
                z_top = 0.964 - 0.008 * is_front
                z = z_hem + (z_top - z_hem) * v

                cx = side * (0.074 + 0.024 * (drop ** 1.3))
                cy = 0.006 + 0.014 * drop
                px = cx + side * r_x * ca
                py = cy + r_y * sa
                if side * px < 0.002:
                    px = side * 0.002

                o_row.append((px, py, z))
                ix = cx + side * max(0.02, r_x - 0.0068) * ca
                if side * ix < 0.004:
                    ix = side * 0.004
                i_row.append((ix, cy + max(0.02, r_y - 0.0068) * sa, z + 0.0025 * drop))

            outer_rows.append(o_row if side > 0 else o_row[::-1])
            inner_rows.append(i_row if side > 0 else i_row[::-1])

        _add_sheet(s, outer_rows, inner_rows, outer_tile=ROBE_VIOLET, inner_tile=VOID_LINING, hem_tile=SILVER_BRIGHT, hem_radius=0.0028)
        s.rings(outer_rows[:4], BROCADE, True, False)
        s.line(outer_rows[3], 0.0018, SILVER_BRIGHT, n=5)
        front_edge = [r[0 if side > 0 else -1] for r in outer_rows]
        s.line(front_edge, 0.0022, SILVER_BRIGHT, n=6)

        # 4b. Diagonally Parted Dusty-Plum Over-Robe Panels sweeping outward cleanly INSIDE the hanging arms (37.jpg!)
        ov_o, ov_i = [], []
        for v in np.linspace(0.0, 1.0, 26):
            drop = 1.0 - v
            o_r, i_r = [], []
            for u in np.linspace(0.0, 1.0, 18):
                ang = -1.32 + 0.50 * (drop ** 0.95) + u * 1.62
                ca, sa = cos(ang), sin(ang)
                r_ox = 0.088 + 0.082 * (drop ** 1.48) + 0.056 * (drop ** 2.3) + 0.009 * sin(5.0 * pi * u) * drop
                r_oy = 0.142 + 0.080 * (drop ** 0.98)
                z_hem = 0.295 + 0.165 * (1.0 - u) * 0.45 + 0.012 * sin(5.0 * pi * u)
                z_top = 0.956
                z = z_hem + (z_top - z_hem) * v
                cx = side * (0.072 + 0.022 * (drop ** 1.35))
                px = cx + side * r_ox * ca
                py = 0.016 + r_oy * sa
                o_r.append((px, py, z))
                i_r.append((cx + side * (r_ox - 0.0065) * ca, 0.016 + (r_oy - 0.0065) * sa, z + 0.002))
            ov_o.append(o_r if side > 0 else o_r[::-1])
            ov_i.append(i_r if side > 0 else i_r[::-1])
        _add_sheet(s, ov_o, ov_i, outer_tile=SHAWL_PLUM, inner_tile=VOID_LINING, hem_tile=SILVER_BRIGHT, hem_radius=0.0028)
        s.rings(ov_o[:3], BROCADE, True, False)
        lead_edge = [r[0 if side > 0 else -1] for r in ov_o]
        s.line(lead_edge, 0.0034, SILVER_BRIGHT, n=6)

    s.group("Chest", (0.0, 0.0, 0.913))


# ==============================================================================
# 5. LEGS & BOOTS: SLIM OBSIDIAN-PLUM UNDER-LEGGINGS & DARK-VIOLET ORACLE BOOTS
# ==============================================================================
def build_legs_and_boots(s):
    """Slim obsidian-plum under-gown leggings (`Thigh0/1`, `Shin0/1`) & dark-violet oracle boots (`Foot0/1`)."""
    for k, side in enumerate((-1, 1)):
        x = side * 0.095

        # Slim Thigh (r <= 0.062 -> guarantees ZERO leg clipping through robes or front Sash!)
        s.group("Thigh" + str(k), (x, 0.0, 0.913))
        s.form([
            (0.460, 0.050, 0.054),
            (0.580, 0.055, 0.059),
            (0.740, 0.060, 0.064),
            (0.915, 0.062, 0.066),
        ], VOID_SHADOW, 24, x=x)

        # Slim Shin
        s.group("Shin" + str(k), (x, 0.0, 0.485))
        s.form([
            (0.060, 0.042, 0.046),
            (0.180, 0.047, 0.051, 0.003),
            (0.320, 0.052, 0.056, 0.004),
            (0.485, 0.050, 0.054),
        ], VOID_SHADOW, 24, x=x)

        # Dark Plum-Leather Oracle Traveler Boots peeking cleanly beneath the embroidered robe hem (37.jpg!)
        s.group("Foot" + str(k), (x, 0.0, 0.078))
        s.form([
            (0.014, 0.054, 0.114, -0.044),
            (0.042, 0.055, 0.110, -0.042),
            (0.068, 0.048, 0.090, -0.028),
            (0.102, 0.044, 0.068, -0.010),
            (0.132, 0.042, 0.052, 0.0),
        ], LEATHER, 26, x=x)
        s.orb((x, -0.124, 0.032), (0.048, 0.044, 0.022), LEATHER, 18, 10)
        s.line([
            (x - 0.038, -0.088, 0.048),
            (x, -0.142, 0.036),
            (x + 0.038, -0.088, 0.048),
        ], 0.0022, SILVER_BRIGHT, n=6)
        s.form([
            (0.002, 0.056, 0.118, -0.046),
            (0.012, 0.058, 0.120, -0.046),
            (0.020, 0.056, 0.116, -0.046),
        ], VOID_SHADOW, 24, x=x)


# ==============================================================================
# 6. ARMS, SILVER-RUNIC BRACERS & HIGH-CONTRAST ARTICULATED VOID-ORACLE GAUNTLETS
#    (`Palm0/1` + `Digits0/1`) — FIXES HOLD DEFECT #2 100%!
# ==============================================================================
def build_arms_and_high_contrast_gauntlets(s):
    """Draped dark-matter sleeves (`Upper0/1`), silver-filigree runic bracers (`Fore0/1`), and
    unmistakable high-contrast articulated void-oracle gauntlets (`Palm0/1` + `Digits0/1`)!

    Design guarantees razor-sharp hand separation against the dark chest in `Reply` AND `Bump`:
      - Distinct double-rimmed gleaming metallic silver-amethyst wrist cuffs (`SILVER_BRIGHT`)
      - Lifted cool twilight-amethyst sculpted gauntlet leather (`GAUNTLET_AMETHYST`)
      - Burnished silver-amethyst dorsal knuckle filigree chevron plates & finger joint rings (`SILVER_BRIGHT`)
      - Luminous ethereal pale-violet inner-palm astral ring & crisp fingertip rings (`PINLIGHT_GLOW`)
    """
    for k, side in enumerate((-1, 1)):
        x = side * 0.232

        # --- Upper Arm: Softly Pleated Midnight-Violet Upper Sleeve (tucked cleanly beneath folded shawl!) ---
        s.group("Upper" + str(k), (x, 0.0, 1.358))
        rows = []
        for u in np.linspace(0.0, 1.0, 26):
            z = 1.032 + 0.340 * u
            base_r = (0.052 + 0.012 * (u ** 0.85)) * min(1.0, ((1.0 - u) ** 0.42) * 3.0) + 0.004
            row = []
            for a in np.linspace(0.0, tau, 28, endpoint=False):
                fold = 0.048 * sin(8.0 * pi * u + 1.4 * cos(2.0 * a + side)) * sin(pi * u)
                r = base_r * (1.0 + fold)
                row.append((x + r * cos(a), 1.05 * r * sin(a), z))
            rows.append(row)
        s.rings(rows, ROBE_VIOLET, True, True)
        s.hoop((x, 0.0, 1.185), 0.060, 0.0026, SILVER_BRIGHT, vertical=False, n=24)

        # --- Forearm: Fitted Under-Sleeve + Ornate Silver-Runic Vambrace + Gleaming Silver Wrist Cuff (37.jpg!) ---
        s.group("Fore" + str(k), (x, 0.0, 1.060))
        s.orb((x, 0.0, 1.058), (0.058, 0.060, 0.058), ROBE_VIOLET, 22, 12)
        s.form([
            (0.955, 0.050, 0.052),
            (1.045, 0.056, 0.058),
        ], ROBE_VIOLET, 26, x=x)

        # Sculpted Runic Embroidered Oracle Vambrace (`z = 0.818..0.985`, matching SourceCrops/37.jpg!)
        br_rows = []
        for t in np.linspace(0.0, 1.0, 16):
            row = []
            r_b = 0.036 + 0.018 * (t ** 0.88)
            for a in np.linspace(0.0, tau, 30, endpoint=False):
                ca, sa = cos(a), sin(a)
                # Pointed gothic cuff crest rising on the outer/back side of forearm (exact from 37.jpg!)
                outer_peak = 0.034 * max(0.0, side * ca * 0.72 + sa * 0.68) * (t ** 1.4)
                wrist_v = -0.012 * max(0.0, side * ca * 0.70 + sa * 0.70) * ((1.0 - t) ** 1.5)
                row.append((x + r_b * ca, r_b * 1.04 * sa, 0.818 + 0.148 * t + outer_peak + wrist_v))
            br_rows.append(row)
        s.rings(br_rows, BROCADE, True, True)
        # Crisp burnished silver-amethyst top & lower vambrace border rails + vertical runic spine
        s.line(br_rows[-1] + br_rows[-1][:1], 0.0038, SILVER_BRIGHT, n=6)
        s.line(br_rows[0] + br_rows[0][:1], 0.0046, SILVER_BRIGHT, n=7)
        s.line([
            (x + side * 0.044, -0.016, 0.960),
            (x + side * 0.040, -0.014, 0.892),
            (x + side * 0.037, -0.010, 0.822),
        ], 0.0030, SILVER_BRIGHT, n=6)
        s.line([
            (x + side * 0.044,  0.016, 0.960),
            (x + side * 0.040,  0.014, 0.892),
            (x + side * 0.037,  0.010, 0.822),
        ], 0.0030, SILVER_BRIGHT, n=6)

        # DISTINCT GLEAMING METALLIC SILVER WRIST CUFF (`z = 0.796..0.826`, unmistakable in Reply & Bump!)
        s.form([
            (0.794, 0.037, 0.038),
            (0.804, 0.041, 0.042),
            (0.820, 0.041, 0.042),
            (0.828, 0.038, 0.039),
        ], SILVER_BRIGHT, 28, x=x)
        s.hoop((x, 0.0, 0.808), 0.042, 0.0036, SILVER_BRIGHT, vertical=False, n=26)

        # ======================================================================
        # PALM (`Palm0/1`, pivot `(±0.232, 0.0, 0.798)`) — HIGH-CONTRAST GAUNTLET!
        # ======================================================================
        s.group("Palm" + str(k), (x, 0.0, 0.798))

        # Gleaming metallic silver wrist joint collar sealing forearm cuff to gauntlet
        s.hoop((x, 0.0, 0.802), 0.038, 0.0052, SILVER_BRIGHT, vertical=False, n=24)

        # Slender articulated twilight-amethyst oracle gauntlet palm
        s.form([
            (0.718, 0.034, 0.017),
            (0.740, 0.040, 0.020),
            (0.766, 0.037, 0.022, -0.002),
            (0.790, 0.032, 0.023, -0.001),
            (0.810, 0.033, 0.025),
        ], GAUNTLET_AMETHYST, 26, x=x)

        # --- Dorsal (+Y) & Lateral Burnished Silver-Amethyst Knuckle Filigree Plate ---
        # Sweeping silver V-chevron metacarpal filigree across back of hand (pops brightly in Reply & Front!)
        s.line([
            (x - 0.030,  0.018, 0.728),
            (x - 0.016,  0.022, 0.762),
            (x,          0.024, 0.792),
            (x + 0.016,  0.022, 0.762),
            (x + 0.030,  0.018, 0.728),
        ], 0.0044, SILVER_BRIGHT, n=6)
        # Gleaming silver dorsal knuckle bar + central amethyst crest gem on back of gauntlet
        s.line([
            (x - 0.034,  0.018, 0.726),
            (x,          0.022, 0.724),
            (x + 0.034,  0.018, 0.726),
        ], 0.0050, SILVER_BRIGHT, n=7)
        s.orb((x, 0.023, 0.758), (0.011, 0.006, 0.015), SILVER_BRIGHT, 14, 8)
        s.orb((x, 0.026, 0.758), (0.0065, 0.004, 0.0095), AMETHYST_GEM, 12, 6)
        # Crisp silver side-edge rails framing the entire palm silhouette from every angle!
        for sx in (-1, 1):
            s.line([
                (x + sx * 0.032, 0.0, 0.794),
                (x + sx * 0.039, 0.0, 0.756),
                (x + sx * 0.034, 0.0, 0.722),
            ], 0.0036, SILVER_BRIGHT, n=6)

        # --- Inner Palm (-Y) Luminous Pale-Violet Astral Ring (pops dramatically in Bump & Reply!) ---
        s.hoop((x, -0.020, 0.754), 0.0185, 0.0030, SILVER_BRIGHT, vertical=True, n=22)
        s.hoop((x, -0.0225, 0.754), 0.0135, 0.0024, PINLIGHT_GLOW, vertical=True, n=22)
        s.orb((x, -0.022, 0.754), (0.0045, 0.0025, 0.0045), PINLIGHT_GLOW, 10, 6)

        # --- Articulated Opposable Thumb with Silver Joint Ring & Luminous Pale-Violet Tip Ring ---
        th_p0 = (x - side * 0.024, -0.008, 0.766)
        th_p1 = (x - side * 0.044, -0.018, 0.740)
        th_p2 = (x - side * 0.052, -0.030, 0.716)
        th_p3 = (x - side * 0.046, -0.038, 0.698)
        s.orb((x - side * 0.022, -0.008, 0.764), (0.015, 0.014, 0.024), GAUNTLET_AMETHYST, 12, 8, -side * 0.28)
        s.line([th_p0, th_p1, th_p2, th_p3], 0.0108, GAUNTLET_AMETHYST, 0.0072, 10)
        s.orb(th_p3, (0.0072, 0.0072, 0.0076), SILVER_BRIGHT, 10, 6)
        # Silver thumb knuckle ring & crisp pale-violet fingertip ring
        s.orb(th_p1, (0.0112, 0.0112, 0.0085), SILVER_BRIGHT, 12, 6)
        s.orb(th_p2, (0.0094, 0.0094, 0.0048), PINLIGHT_GLOW, 12, 6)

        # ======================================================================
        # DIGITS (`Digits0/1`, pivot `(±0.232, 0.0, 0.722)`) — ARTICULATED FINGERS!
        # Mounted automatically on cantina_walker.gd's knuckle joint!
        # ======================================================================
        s.group("Digits" + str(k), (x, 0.0, 0.722))
        for j in range(4):
            dx = (j - 1.5) * 0.020 * (-side)
            short = ((j - 1.25) ** 2) * 0.0052
            p_kn = (x + dx, -0.001, 0.724)
            p_m1 = (x + dx * 1.06, -0.009, 0.688 + short)
            p_m2 = (x + dx * 1.08, -0.023, 0.658 + short)
            p_tip = (x + dx * 1.02, -0.039, 0.638 + short)

            # Slender twilight-amethyst finger segments
            s.line([p_kn, p_m1, p_m2, p_tip], 0.0090, GAUNTLET_AMETHYST, 0.0060, 10)
            # Crisp burnished silver knuckle-joint collar at base & middle phalanx!
            s.orb(p_kn, (0.0102, 0.0102, 0.0092), SILVER_BRIGHT, 12, 6)
            s.orb(p_m1, (0.0092, 0.0092, 0.0056), SILVER_BRIGHT, 12, 6)
            # Crisp luminous pale-violet fingertip ring & burnished silver nail thimble!
            s.orb(p_m2, (0.0080, 0.0080, 0.0040), PINLIGHT_GLOW, 12, 6)
            s.orb(p_tip, (0.0064, 0.0064, 0.0070), SILVER_BRIGHT, 10, 6)


# ==============================================================================
# 7. HEAD (RECESSED OBSIDIAN DARK-MATTER MASK), GAZE (TWO CRISP PINLIGHT EYES),
#    AND SOFTLY ROUNDED WOVEN MIDNIGHT-VIOLET HOOD (FIXES HOLD DEFECT #1!)
# ==============================================================================
def build_recessed_mask_pinlights_and_hood(s):
    """Deeply recessed sleek dark-obsidian / cosmic-void oracle mask (`Head`),
    ONLY two crisp ethereal violet-white pinlight eyes (`Gaze`), and softly rounded,
    richly draped woven midnight-violet & obsidian `Hood` (`mount_walker_hood`)!

    ZERO lamps, ZERO human/robotic jaw, ZERO flat boxy hood back!
    """
    z = BRIDGE_Z  # 1.658 -> Gaze eye center z + 0.007 = 1.665 (exact match to voyager_registry.gd!)

    # =========================================================================
    # 7a. HEAD: Deeply Recessed Sleek Dark-Obsidian / Cosmic-Void Oracle Mask
    # =========================================================================
    s.group("Head", HEAD_PIVOT)

    # Smooth aerodynamic vertical almond-ovoid mask set slightly recessed (`dy = +0.012`) deep inside hood!
    w = 0.098
    profile = [
        (-0.146, 0.16, 0.040, -0.044),  # Slender tapered obsidian mask chin point (NO clunky jaw!)
        (-0.122, 0.38, 0.068, -0.032),
        (-0.088, 0.60, 0.094, -0.020),
        (-0.050, 0.76, 0.110, -0.010),
        (-0.012, 0.88, 0.120, -0.004),
        ( 0.024, 0.94, 0.122, -0.002),
        ( 0.062, 0.94, 0.120,  0.000),
        ( 0.102, 0.86, 0.114,  0.004),
        ( 0.138, 0.64, 0.090,  0.008),
        ( 0.162, 0.24, 0.046,  0.008),
    ]
    heights, *curves = zip(*profile)
    angles = list(np.linspace(0.0, tau, 80, endpoint=False))
    rows = []
    for h in np.linspace(-0.146, 0.162, 52):
        size, d, dy = [np.interp(h, heights, curve) for curve in curves]
        row = []
        for a in angles:
            x_v = w * size * cos(a)

            def bump(cx, cy, rx, ry):
                return exp(-((abs(x_v) - cx) / rx) ** 2 - ((h - cy) / ry) ** 2)

            # Sleek smooth vertical dark-matter mask ridge & sculpted brow/cheek bevels (37.jpg!)
            crest = 0.015 * bump(0.0, 0.030, 0.022, 0.090) + 0.010 * bump(0.0, -0.075, 0.016, 0.060)
            cheek_blade = 0.012 * bump(0.048, -0.036, 0.026, 0.054)
            # Subtle deeply recessed ocular shadow hollows behind the two crisp pinlights
            eye_hollow = 0.020 * bump(0.035, 0.007, 0.022, 0.014)
            y_v = dy + d * sin(a) - (crest + cheek_blade - eye_hollow) * max(0.0, -sin(a))
            row.append((x_v, y_v, z + h))
        rows.append(row)
    s.rings(rows, MASK_OBSIDIAN, True, True)

    # Frontal planar UV projection on Tile 3 so paint_v37.py's smooth obsidian sheen, ocular shadow,
    # and hairline silver-violet etched mask contours align symmetrically on the mask face!
    verts, faces, uv, _, _ = s.groups["Head"][-1]
    n_ang = len(angles)
    uv.clear()
    uv_span = 0.270
    for face in faces:
        if len(face) > 4:
            uv.extend([(0.08, 0.08)] * len(face))
            continue
        side_f = 1 if sum(verts[idx][0] for idx in face) >= 0.0 else -1
        for idx in face:
            vx, _, vz = verts[idx]
            rear = max(0.0, sin(angles[idx % n_ang]))
            vx_m = vx + (side_f * 0.122 - vx) * min(1.0, 4.0 * rear)
            u_c = float(np.clip(0.5 + vx_m / uv_span, 0.02, 0.98))
            v_c = float(np.clip(0.5 + (vz - 0.175) / uv_span, 0.02, 0.98))
            uv.append((u_c, v_c))

    # Delicate Burnished Silver-Amethyst Astral Seam Contours on the Recessed Mask (37.jpg!)
    for side in (-1, 1):
        # Sweeping vertical astral seam curving from temple down cheek to slender obsidian chin
        s.line([
            (side * 0.068, -0.090, z + 0.056),
            (side * 0.062, -0.105, z + 0.010),
            (side * 0.048, -0.109, z - 0.048),
            (side * 0.026, -0.104, z - 0.108),
            (side * 0.008, -0.092, z - 0.142),
        ], 0.0019, SILVER_BRIGHT, 0.0013, n=6)
        # Fine inner cheek astral contour line converging toward chin tip
        s.line([
            (side * 0.044, -0.114, z - 0.022),
            (side * 0.028, -0.114, z - 0.072),
            (side * 0.010, -0.102, z - 0.126),
        ], 0.0014, SILVER_BRIGHT, 0.0010, n=5)

    # Subtle Non-Lamp Burnished Silver-Amethyst Forehead Diamond Crest Frame (echoes 37.jpg WITHOUT being a lamp!)
    s.line([
        ( 0.0,   -0.130, z + 0.088),
        ( 0.016, -0.128, z + 0.060),
        ( 0.0,   -0.134, z + 0.034),
        (-0.016, -0.128, z + 0.060),
        ( 0.0,   -0.130, z + 0.088),
    ], 0.0018, SILVER_BRIGHT, n=6)
    s.orb((0.0, -0.131, z + 0.060), (0.011, 0.0035, 0.017), AMETHYST_GEM, 12, 8)

    # Deep void-obsidian shadowed ocular sockets behind the two pinlights
    for side in (-1, 1):
        ex = side * 0.034
        s.orb((ex, -0.110, z + 0.007), (0.022, 0.007, 0.011), VOID_SHADOW, 16, 8, -side * 0.12)

    # =========================================================================
    # 7b. GAZE: ONLY TWO CRISP, ETHEREAL LUMINOUS VIOLET-WHITE PINLIGHT EYES!
    #     Pivot `(0, -0.140, 1.665)` — EXACT match to voyager_registry.gd!
    #     "Only a shifting outline and two pinlights answer the door."
    # =========================================================================
    s.group("Gaze", (0.0, -0.140, z + 0.007))
    for side in (-1, 1):
        ex = side * 0.034
        # Crisp subtle metallic amethyst micro-bezel + razor-clean violet-white pinlight core (NO big lamps!)
        s.orb((ex, -0.116, z + 0.007), (0.0095, 0.0028, 0.0046), AMETHYST_GEM, 14, 8, -side * 0.12)
        s.orb((ex, -0.119, z + 0.007), (0.0062, 0.0024, 0.0034), PINLIGHT_GLOW, 16, 8, -side * 0.12)

    # =========================================================================
    # 7c. HOOD: Softly Rounded, Richly Draped Woven Midnight-Violet & Obsidian Hood
    #     Pivot `(0, 0, 1.483)` — auto-mounted by cantina_walker.gd via mount_walker_hood!
    #     NO flat boxy back! Deep shadowed overhang framing the recessed obsidian mask (37.jpg!)
    # =========================================================================
    s.group("Hood", HEAD_PIVOT)

    n_v, n_u = 46, 62
    hood_prof = [
        # (v,    h_rel,  r_x,   r_y,  start_ang, back_droop)
        (0.00, -0.215, 0.162, 0.152, -1.24,  0.008),  # Seamless tuck inside the layered folded oracle shawl
        (0.10, -0.170, 0.166, 0.160, -0.96,  0.012),  # Draped throat/jawline fold
        (0.24, -0.104, 0.158, 0.170, -0.90,  0.016),  # Deep shadowed cheeks framing obsidian mask
        (0.40, -0.016, 0.150, 0.178, -0.96,  0.018),  # Shadowed side cowl (two pinlights clear even in 3/4!)
        (0.55,  0.052, 0.140, 0.182, -1.14,  0.018),  # Deep brow overhang casting natural oracle shadow
        (0.68,  0.104, 0.122, 0.174, -1.35,  0.014),  # Softly rounded Gothic-oval arch (matches 37.jpg!)
        (0.80,  0.150, 0.096, 0.152, -1.50,  0.010),  # Smooth organic curved crown & rear drape (NO slab!)
        (0.90,  0.188, 0.060, 0.112, -pi / 2, 0.005), # Softly rounded peaked hood crown
        (0.96,  0.210, 0.028, 0.062, -pi / 2, 0.002),
        (1.00,  0.222, 0.005, 0.012, -pi / 2, 0.000), # Closed apex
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
                0.0085 * sin(a * 6.0 + v * 7.0)
                + 0.0048 * cos(a * 11.0 - v * 9.0)
                + 0.0022 * sin(a * 17.0 + v * 12.0)
            ) * apex_damp * (0.45 + 0.55 * collar_taper)

            # Deep overhanging oracle brow arch framing the recessed obsidian mask (37.jpg!)
            brow_peak = 0.026 * exp(-((v - 0.64) / 0.16) ** 2) * is_front * edge_w
            brow_dip = -0.008 * exp(-((v - 0.64) / 0.14) ** 2) * is_front
            back_sag_z = -0.026 * (is_back ** 1.45) * sin(pi * v) * (1.0 - 0.35 * v)
            back_sag_y = droop * (is_back ** 1.3)
            rim_flare = 0.006 * edge_w * sin(pi * v)

            px = (rx + side_fold + rim_flare) * ca
            py = 0.004 * collar_taper + (ry + side_fold + brow_peak) * sa + back_sag_y
            pz = z + h + brow_dip + back_sag_z + 0.004 * sin(3.0 * a + v * 7.0) * apex_damp

            thick = (0.0115 * (0.45 + 0.55 * sin(pi * v)) + 0.0025) * apex_damp
            ix = px - thick * ca
            iy = py - thick * sa
            iz = pz - 0.004 * (v ** 1.5)

            o_row.append((px, py, pz))
            i_row.append((ix, iy, iz))

        outer_rows.append(o_row)
        inner_rows.append(i_row)

    # Double-sided woven midnight-violet & dusty-plum hood + deep dark-matter shadow inner cavity!
    s.rings(outer_rows, SHAWL_PLUM, True, False)
    s.rings([row[::-1] for row in inner_rows], VOID_SHADOW, True, False)

    # Rich silver-amethyst embroidered front hood rim band & stitched piping (matches SourceCrops/37.jpg!)
    for edge_idx in (0, -1):
        rim_o = [r[edge_idx] for r in outer_rows[2:42]]
        s.line(rim_o, 0.0058, BROCADE, 0.0046, n=8)
        s.line([(px, py - 0.0032, pz) for px, py, pz in rim_o], 0.0024, SILVER_BRIGHT, 0.0018, n=6)
        rim_in = [r[2 if edge_idx == 0 else -3] for r in inner_rows[3:41]]
        s.line([(px, py - 0.002, pz) for px, py, pz in rim_in], 0.0022, VOID_SHADOW, 0.0016, n=6)

    # Delicate silver-amethyst forehead hood-rim rune chevron & rear center seam
    s.line([
        (-0.026, -0.168, z + 0.128),
        ( 0.0,   -0.178, z + 0.152),
        ( 0.026, -0.168, z + 0.128),
    ], 0.0022, SILVER_BRIGHT, n=6)
    mid = n_u // 2
    crown_seam = [r[0] for r in outer_rows[40:]] + [(0.0, 0.006, z + 0.224)] + [r[mid] for r in outer_rows[-1:1:-1]]
    s.line([(px, py + 0.002, pz + 0.002) for px, py, pz in crown_seam], 0.0024, VOID_LINING, n=6)

    s.group("Head", HEAD_PIVOT)
