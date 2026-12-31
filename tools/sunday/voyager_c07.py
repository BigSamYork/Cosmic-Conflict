"""#07 Silas Vane — "The Nebula Shadow" (Team 1 — Atelier Solaris Overhaul).

Lead Sculptor & Cloth Engineer: Elena Vance
- Naturally draped, multi-fold double-sided flowing `Hood` (pivot (0, 0, 1.483)) with deep
  shadow lining, stitched dark leather hem trim, and custom `Flow`/`Sway` cloth morphs
  (auto-mounted by cantina_walker.gd via mount_walker_hood!)
- Continuous sculpted dark carbon-titanium faceplate with deeply recessed luminous nebula-violet
  optics (tile 11) and bold twin circular glowing cyan respirator vents (tile 4)
- Asymmetric nocturnal-scout shoulders: draped weathered plum-charcoal shawl mantle (-X) +
  layered brushed dark slate-titanium pauldron (+X)
- Cross-wrapped indigo scout tunic, crossed distressed tobacco-brown leather harness with
  glowing cyan acoustic comm-beacon (-X), utility belt with acoustic sensor pouches & side satchel
- Deeply pleated, double-sided flowing split `Flap0`/`Flap1` trench coat tails (zero leg/knee clipping)
  + flowing tattered-hem rear storm-cape (`Cape`, pivot (0, 0.13, 1.38)) with custom `cloth_keys()`
- Armored slate-titanium forearm bracers (dual cyan status bars on +X), faceted octagonal kneepads,
  rugged dark leather-and-canvas combat boots
- EXACT `Receiver` mount (0.236, 0.195, 1.529) & `Probe1` extended listening fingertips preserved
  for < 3.0 mm clearance in test_cantina_flight_cut.gd!
"""
from math import cos, exp, pi, sin, tau

from mathutils import Vector
import numpy as np

# Palette & Finish: deep waxed plum-indigo canvas, gunmetal trim, dark carbon mask, cyan & violet glows
PALETTE = "2e2940 353652 848194 272532 42f2ff"
FINISH = ["494b60", "201f29", "593f2e", "847566", "141520"]
TILE_OVERRIDES = {10: "1c1828", 11: "d275ff"}
SURFACE_KINDS = {
    0: "cloth",
    1: "cloth",
    2: "metal",
    3: "plate",
    4: "signal",
    5: "metal",
    6: "cloth",
    7: "leather",
    8: "canvas",
    9: "glass",
    10: "cloth",
    11: "signal",
}


def _add_sheet(s, outer_rows, inner_rows, outer_tile, inner_tile=10, edge_tile=None, edge_radius=0.0026):
    """Build a double-sided cloth sheet with genuine thickness and optional subtle hem piping."""
    s.rings(outer_rows, outer_tile, True, False)
    s.rings([row[::-1] for row in inner_rows], inner_tile, True, False)
    if edge_tile is not None:
        s.line(outer_rows[0], edge_radius, edge_tile, n=6)


def _strap_ribbon(s, path, half_w, half_t, tile, stitch_tile=None):
    """Build a flat beveled leather harness strap along a 3D path."""
    pts = [Vector(p) for p in path]
    rows = []
    for j, p in enumerate(pts):
        tangent = (pts[min(j + 1, len(pts) - 1)] - pts[max(0, j - 1)]).normalized()
        outward = Vector((p.x, p.y, 0.0))
        if outward.length < 1e-4:
            outward = Vector((0.0, -1.0, 0.0))
        else:
            outward = outward.normalized()
        outward = (outward - tangent * outward.dot(tangent)).normalized()
        across = tangent.cross(outward).normalized()
        sec = []
        for u, v in (
            (-1.0, -0.55), (-0.82, -1.0), (0.82, -1.0), (1.0, -0.55),
            (1.0, 0.55), (0.82, 1.0), (-0.82, 1.0), (-1.0, 0.55),
        ):
            sec.append(tuple(p + across * (u * half_w) + outward * (v * half_t)))
        rows.append(sec)
    s.rings(rows, tile, True, True)
    if stitch_tile is not None:
        for idx in (1, 2):
            s.line([r[idx] for r in rows], 0.0013, stitch_tile, n=5)


def build(s):
    build_torso(s)
    build_listening_rig(s)
    build_cape(s)
    build_flaps(s)
    build_legs(s)
    build_arms(s)
    build_head_and_hood(s)


def build_torso(s):
    s.group("Chest", (0.0, 0.0, 0.913))

    # Lean nocturnal-scout pelvis & hip core (charcoal tactical trousers with front fly seam)
    s.form([
        (0.768, 0.140, 0.112),
        (0.836, 0.156, 0.123),
        (0.914, 0.158, 0.126),
        (0.974, 0.151, 0.122),
    ], 6, 32)
    # Subtle sculpted tactical trouser front fly & hip seam lines so pelvis reads tailored
    s.line([(0.0, -0.126, 0.955), (0.0, -0.124, 0.855), (0.0, -0.114, 0.785)], 0.0040, 3, n=6)
    for side in (-1, 1):
        s.line([(side * 0.032, -0.122, 0.952), (side * 0.072, -0.112, 0.862)], 0.0030, 3, n=5)

    # Cross-wrapped midnight-indigo scout tunic with sculpted athletic V-taper & natural creases
    tunic_rows = []
    profile = [
        (0.954, 0.156, 0.126),
        (1.018, 0.146, 0.120),
        (1.095, 0.150, 0.126),
        (1.185, 0.170, 0.139),
        (1.275, 0.190, 0.146),
        (1.348, 0.196, 0.134),
        (1.398, 0.176, 0.110),
        (1.448, 0.104, 0.090),
    ]
    zs, wxs, wys = zip(*profile)
    for t in np.linspace(0.0, 1.0, 26):
        z = zs[0] + (zs[-1] - zs[0]) * t
        wx = float(np.interp(z, zs, wxs))
        wy = float(np.interp(z, zs, wys))
        row = []
        for a in np.linspace(0.0, tau, 44, endpoint=False):
            ca, sa = cos(a), sin(a)
            front = max(0.0, -sa)
            # Subtle diagonal wrap fold across front chest (matching 07.jpg kimono-wrap tunic)
            diag_fold = 0.0055 * sin((ca * 4.5 + t * 5.2) * pi * 0.65) * front * sin(pi * t)
            side_crease = 0.0030 * cos(5.0 * a + 7.0 * t) * sin(pi * t)
            row.append(((wx + diag_fold + side_crease) * ca, (wy + diag_fold + side_crease) * sa, z))
        tunic_rows.append(row)
    s.rings(tunic_rows, 1, True, True)

    # Diagonal cross-wrap overlapping front tunic lapel fold seated flush on tunic surface
    lapel_pts = [
        (-0.072, -0.116, 0.996),
        (-0.020, -0.128, 1.095),
        (0.042, -0.142, 1.212),
        (0.098, -0.136, 1.328),
        (0.118, -0.110, 1.385),
    ]
    s.line(lapel_pts, 0.0075, 0, 0.0060, n=8)
    s.line([(x + 0.004, y - 0.0035, z) for x, y, z in lapel_pts], 0.0018, 8, n=5)

    # Dark sealed neck under-collar
    s.form([
        (1.425, 0.092, 0.088),
        (1.495, 0.078, 0.078),
        (1.568, 0.066, 0.068),
    ], 6, 26)

    # Thick multi-fold wrapped plum-charcoal neck scarf / cowl (anchors Hood smoothly!)
    for j in range(3):
        rows = []
        for t in np.linspace(0.0, 1.0, 13):
            ring = []
            for a in np.linspace(0.0, tau, 64, endpoint=False):
                front_drop = max(0.0, -sin(a)) ** 1.3
                back_lift = max(0.0, sin(a)) ** 1.2
                bulge = sin(pi * t) ** 0.85
                rx = 0.162 - 0.015 * j + 0.015 * bulge + 0.005 * sin(4.0 * a + 1.1 * j)
                ry = 0.152 - 0.013 * j + 0.015 * bulge + 0.005 * cos(3.0 * a - 0.8 * j)
                h = (
                    1.380 + 0.032 * j + 0.054 * t
                    - 0.030 * front_drop * (1.0 - 0.25 * j)
                    + 0.012 * back_lift
                    + 0.005 * sin(5.0 * a + 0.9 * j) * bulge
                )
                ring.append((rx * cos(a), ry * sin(a) - 0.012 * front_drop, h))
            rows.append(ring)
        s.rings(rows, 0, True, True)

    # Asymmetric right-shoulder (-X) draped weathered shawl mantle (faithful to 07.jpg!)
    _build_right_shoulder_shawl(s)

    # Crossed distressed tobacco-brown leather chest harness straps (X-pattern from 07.jpg)
    strap_a = [
        (-0.140, -0.090, 0.996),
        (-0.072, -0.136, 1.106),
        (0.012, -0.154, 1.224),
        (0.096, -0.148, 1.326),
        (0.146, -0.106, 1.396),
        (0.152, 0.025, 1.422),
        (0.126, 0.142, 1.365),
    ]
    strap_b = [
        (0.140, -0.090, 0.996),
        (0.074, -0.136, 1.102),
        (-0.010, -0.160, 1.220),
        (-0.096, -0.150, 1.324),
        (-0.144, -0.108, 1.396),
        (-0.148, 0.025, 1.420),
        (-0.116, 0.142, 1.362),
    ]
    _strap_ribbon(s, strap_a, 0.019, 0.0075, 7, stitch_tile=8)
    _strap_ribbon(s, strap_b, 0.019, 0.0075, 7, stitch_tile=8)

    # Vertical left-chest stabilizer harness strap framing the left pauldron (exact detail from 07.jpg!)
    left_vert = [
        (0.136, -0.105, 1.005),
        (0.146, -0.118, 1.145),
        (0.142, -0.132, 1.285),
        (0.146, -0.102, 1.398),
    ]
    _strap_ribbon(s, left_vert, 0.017, 0.0070, 7, stitch_tile=8)

    # Brushed gunmetal-titanium strap adjustment buckles on chest harness
    for bx, by, bz in ((-0.076, -0.143, 1.102), (0.078, -0.143, 1.102), (0.146, -0.136, 1.298)):
        s.block((bx, by, bz), (0.019, 0.008, 0.016), 2, 0.24)
        s.block((bx, by - 0.006, bz), (0.012, 0.004, 0.010), 5, 0.18)

    # Angled Glowing Cyan Acoustic Comm-Beacon Pad on right-chest strap (-X, tilted to follow strap like 07.jpg!)
    cx, cy, cz = -0.102, -0.156, 1.326
    ang_b = 0.56  # Tilted ~32 deg along right-chest diagonal harness strap
    ca_b, sa_b = cos(ang_b), sin(ang_b)
    def _tilted_pad(hw, hd, hh, y_off, tile_b, cut=0.28):
        outline = [(-1 + cut, -1), (1 - cut, -1), (1, -1 + cut), (1, 1 - cut),
                   (1 - cut, 1), (-1 + cut, 1), (-1, 1 - cut), (-1, -1 + cut)]
        pad_rows = []
        for ty, r_s in ((-1.0, 0.84), (-0.75, 1.0), (0.75, 1.0), (1.0, 0.84)):
            row = []
            for ou, ov in outline:
                lx = hw * ou * r_s
                lz = hh * ov * r_s
                wx = cx + lx * ca_b - lz * sa_b
                wz = cz + lx * sa_b + lz * ca_b
                wy = cy + y_off + hd * ty
                row.append((wx, wy, wz))
            pad_rows.append(row)
        s.rings(pad_rows, tile_b, False, True)

    _tilted_pad(0.039, 0.012, 0.039, 0.005, 7, 0.34)
    _tilted_pad(0.035, 0.008, 0.035, -0.006, 5, 0.30)
    _tilted_pad(0.028, 0.004, 0.028, -0.014, 9, 0.24)
    _tilted_pad(0.024, 0.003, 0.024, -0.017, 4, 0.22)
    for sx in (-1, 1):
        for sz in (-1, 1):
            lx, lz = sx * 0.028, sz * 0.028
            s.orb((cx + lx * ca_b - lz * sa_b, cy - 0.013, cz + lx * sa_b + lz * ca_b), (0.0032, 0.003, 0.0032), 2, 8, 5)

    # Heavy Segmented Leather Tactical Utility Belt + Brushed Titanium Buckle + Acoustic Pouches
    s.form([
        (0.946, 0.168, 0.134),
        (0.962, 0.174, 0.139),
        (1.006, 0.172, 0.138),
        (1.022, 0.165, 0.132),
    ], 6, 36)
    s.form([
        (0.954, 0.178, 0.142),
        (1.000, 0.177, 0.142),
    ], 7, 36)
    for h_st in (0.959, 0.995):
        s.hoop((0.0, 0.0, h_st), 0.160, 0.0020, 8, False, 32)
    # Crisp rectangular brushed gunmetal-titanium center belt buckle
    s.block((0.0, -0.147, 0.977), (0.042, 0.014, 0.027), 2, 0.18)
    s.block((0.0, -0.160, 0.977), (0.028, 0.005, 0.017), 5, 0.15)
    s.block((-0.008, -0.164, 0.977), (0.005, 0.004, 0.021), 2, 0.15)
    for side in (-1, 1):
        for k in range(3):
            s.block((side * (0.062 + 0.024 * k), -0.146 + 0.008 * k, 0.977), (0.007, 0.008, 0.026), 6, 0.20)

    # Front-Right (-X) dark slate tactical utility pouch
    s.block((-0.118, -0.136, 0.968), (0.044, 0.030, 0.052), 5, 0.30)
    s.block((-0.118, -0.165, 0.986), (0.046, 0.009, 0.028), 0, 0.28)
    s.block((-0.118, -0.174, 0.968), (0.009, 0.004, 0.012), 2, 0.20)
    # Outer Right Hip (-X) hanging distressed brown leather field satchel (exact match to 07.jpg!)
    s.block((-0.186, -0.048, 0.878), (0.034, 0.044, 0.068), 7, 0.32)
    s.block((-0.218, -0.048, 0.902), (0.009, 0.045, 0.034), 7, 0.28)
    s.block((-0.226, -0.048, 0.882), (0.004, 0.012, 0.014), 2, 0.20)
    s.line([(-0.178, -0.052, 0.946), (-0.186, -0.052, 0.982)], 0.009, 7, n=6)

    # Front-Left (+X) twin acoustic sensor pouches with glowing cyan acoustic vial cell (from 07.jpg!)
    s.block((0.114, -0.136, 0.968), (0.038, 0.030, 0.052), 5, 0.28)
    s.block((0.114, -0.165, 0.990), (0.040, 0.009, 0.024), 0, 0.26)
    # Glowing cyan acoustic sensor cell nested in front-left pouch!
    s.block((0.114, -0.168, 0.946), (0.014, 0.007, 0.020), 9, 0.20)
    s.block((0.114, -0.174, 0.946), (0.010, 0.004, 0.016), 4, 0.18)

    s.block((0.172, -0.106, 0.966), (0.030, 0.028, 0.048), 5, 0.28)
    s.block((0.174, -0.133, 0.986), (0.032, 0.008, 0.022), 7, 0.26)
    # Hanging lower-left acoustic canister pouch
    s.bar((0.194, -0.048, 0.828), (0.194, -0.048, 0.908), 0.024, 5, 0.022, n=18)
    s.hoop((0.194, -0.048, 0.892), 0.025, 0.004, 7, False, 16)
    s.hoop((0.194, -0.048, 0.846), 0.025, 0.004, 2, False, 16)


def _build_right_shoulder_shawl(s):
    """Draped weathered plum-charcoal shawl sweeping over the right shoulder (-X, viewer's left)."""
    outer_rows, inner_rows = [], []
    n_v, n_u = 24, 52
    for v in np.linspace(0.0, 1.0, n_v):
        o_row, i_row = [], []
        # Covers right side (-X) from front chest (-1.15 rad) around right shoulder (pi) to upper back (+2.10 rad)
        for u in np.linspace(0.0, 1.0, n_u):
            # Angle a centered on pi (-X): spans from 0.60*pi (back-right) through pi (-X) to 1.48*pi (front-chest)
            a = 0.56 * pi + u * 0.92 * pi
            ca, sa = cos(a), sin(a)
            right_focus = max(0.0, -ca) ** 0.85
            front_bias = max(0.0, -sa)

            tatter = (
                0.014 * sin(9.0 * pi * u + 0.4)
                + 0.008 * cos(17.0 * pi * u - 0.6)
                + 0.005 * sin(25.0 * pi * u)
            ) * ((1.0 - v) ** 1.4)
            hem_z = 1.388 - 0.132 * right_focus - 0.028 * front_bias * right_focus + tatter
            top_z = 1.464 - 0.014 * front_bias
            z = hem_z + (top_z - hem_z) * v

            pleat = (
                0.007 * sin(4.0 * pi * u + 2.4 * v) * sin(pi * (0.15 + 0.75 * v))
                + 0.004 * cos(9.0 * pi * u - 3.5 * v) * (1.0 - 0.5 * v)
            )
            wx = 0.215 - 0.072 * v + 0.024 * right_focus * (1.0 - 0.45 * v) + pleat
            wy = 0.178 - 0.048 * v + 0.014 * front_bias * (1.0 - v) + pleat

            px = wx * ca
            py = wy * sa
            o_row.append((px, py, z))
            i_row.append((px * 0.962, py * 0.962, z + 0.003 * (1.0 - v)))
        outer_rows.append(o_row[::-1])
        inner_rows.append(i_row[::-1])
    _add_sheet(s, outer_rows, inner_rows, outer_tile=0, inner_tile=10, edge_tile=10, edge_radius=0.0024)


def build_listening_rig(s):
    """Sleek back acoustic transceiver pack + EXACT `Receiver` mount for <3.0 mm finger gap!

    CRITICAL REGRESSION LOCK:
      - Receiver pivot: (0.236, 0.195, 1.529)
      - Outer pickup grille front face: centered at (0.400, 0.145, 1.701)
        -> Receiver-local (0.164, 0.172, 0.050) in Godot space!
    """
    s.group("Chest", (0.0, 0.0, 0.913))

    # Sleek contoured dark-leather & slate-titanium rear acoustic transceiver pack (much slimmer than Refit4!)
    s.block((0.058, 0.150, 1.230), (0.104, 0.046, 0.156), 5, 0.34)
    s.block((0.058, 0.188, 1.230), (0.088, 0.014, 0.134), 7, 0.30)
    for h_band in (1.135, 1.230, 1.325):
        s.block((0.058, 0.198, h_band), (0.098, 0.009, 0.016), 6, 0.22)
        s.block((0.012, 0.207, h_band), (0.014, 0.004, 0.012), 2, 0.20)
    # Subtle cyan telemetry indicator slit on pack side
    s.block((0.058, 0.204, 1.280), (0.036, 0.003, 0.006), 9, 0.15)
    s.block((0.058, 0.207, 1.280), (0.024, 0.002, 0.003), 4, 0.15)

    # Reinforced articulated spine conduit running cleanly up to the Receiver pivot (0.236, 0.195, 1.529)
    s.line([(0.136, 0.168, 1.095), (0.172, 0.198, 1.320), (0.236, 0.195, 1.529)], 0.026, 6, n=16)
    s.line([
        (0.148, 0.168, 1.098), (0.198, 0.136, 1.258),
        (0.186, 0.008, 1.418), (0.142, -0.118, 1.376),
    ], 0.018, 7, n=10)
    for z_cl in (1.252, 1.348):
        s.block((0.166, 0.192, z_cl), (0.044, 0.038, 0.018), 7, 0.28)
        s.block((0.172, 0.232, z_cl), (0.015, 0.005, 0.014), 2, 0.22)

    # --- RECEIVER GROUP (EXACT PIVOT & OUTER PICKUP GRILLE COORDINATES LOCKED!) ---
    s.group("Receiver", (0.236, 0.195, 1.529))
    # Articulated titanium ball-joint base
    s.orb((0.236, 0.195, 1.529), (0.032, 0.032, 0.032), 5, 22, 12)
    s.hoop((0.236, 0.195, 1.529), 0.033, 0.004, 2, False, 20)

    # Angled directional transceiver boom rod (echoing the angular T-frame silhouette in 07.jpg!)
    s.bar((0.236, 0.195, 1.530), (0.310, 0.195, 1.734), 0.021, 5, 0.018, 22)
    # Distressed leather grip wrap + dark ribbed acoustic damper rings along shaft
    s.bar((0.250, 0.195, 1.569), (0.278, 0.195, 1.646), 0.025, 7, n=22)
    for j in range(6):
        x_r = 0.252 + 0.004 * j
        s.bar((x_r, 0.195, 1.573 + 0.011 * j), (x_r + 0.001, 0.195, 1.576 + 0.011 * j), 0.027, 6, n=16)

    # Secondary structural diagonal brace (gives crisp scout-rig silhouette from 07.jpg without blocking fingertips!)
    s.bar((0.276, 0.214, 1.640), (0.352, 0.214, 1.716), 0.007, 2, n=10)
    s.bar((0.276, 0.214, 1.640), (0.246, 0.214, 1.756), 0.007, 2, n=10)

    # Main T-crossbar
    s.bar((0.215, 0.195, 1.769), (0.408, 0.195, 1.699), 0.023, 5, n=20)
    s.hoop((0.310, 0.195, 1.734), 0.026, 0.004, 2, True, 18)

    # Inner (s=-1) & Outer (s=+1) directional acoustic pickup pods
    # EXACT front face of outer pod at y = 0.145 -> local.z = 0.050 in Godot Receiver coords!
    for side_p in (-1, 1):
        xp = 0.310 + 0.090 * side_p
        hp = 1.734 - 0.033 * side_p
        s.bar((xp, 0.236, hp), (xp, 0.156, hp), 0.037, 5, n=26)
        s.bar((xp, 0.238, hp), (xp, 0.228, hp), 0.030, 3, n=22)
        s.hoop((xp, 0.154, hp), 0.034, 0.0048, 2, True, 28)
        s.orb((xp, 0.153, hp), (0.028, 0.006, 0.028), 9, 20, 10)
        for j in range(-2, 3):
            s.block((xp, 0.147, hp + j * 0.009), (0.019 - 0.002 * j * j, 0.002, 0.002), 5, 0.12)

    # Center T-junction acoustic telemetry housing & glowing cyan frequency strip
    s.block((0.310, 0.168, 1.734), (0.021, 0.009, 0.014), 3, 0.22)
    s.block((0.310, 0.158, 1.734), (0.012, 0.002, 0.0035), 4, 0.15)

    s.group("Chest", (0.0, 0.0, 0.913))


def build_cape(s):
    """Flowing, deeply pleated rear storm-cape / tattered central rear scout tail.

    Pivot (0, 0.13, 1.38). Clears the sleek acoustic back pack & Receiver boom cleanly on +X,
    connects seamlessly into the right-shoulder shawl (-X), and cascades down to a dramatic
    notched/tattered dark plum-indigo hem visible between the legs (matching SourceCrops/07.jpg!).
    """
    s.group("Cape", (0.0, 0.13, 1.38))

    n_v, n_u = 38, 52
    outer_rows, inner_rows = [], []
    vs = np.linspace(0.0, 1.0, n_v)  # 0 = tattered hem, 1 = upper back attachment
    us = np.linspace(0.0, 1.0, n_u)  # 0 = -X (right), 1 = +X (left)

    for v in vs:
        drop = 1.0 - v
        # Hugging upper shoulder-yoke drape curving naturally over slim pack with zero detached air-gap!
        pack_bump = 0.044 * exp(-((v - 0.72) / 0.24) ** 2)
        y_center = 0.148 + pack_bump + 0.030 * sin(drop * pi * 0.65) + 0.032 * (drop ** 1.35)

        # Asymmetric top yoke: full coverage on -X (merges with right shawl), tucked cleanly inside
        # Receiver spine on +X at top, then fans smoothly behind both legs below the pack!
        x_left = -0.195 - 0.042 * (drop ** 0.85)
        x_right = 0.148 + 0.088 * (drop ** 0.78)

        o_row, i_row = [], []
        for u in us:
            su = 2.0 * u - 1.0  # -1..+1
            wrap = -0.026 * (su ** 2) * (0.30 + 0.70 * v)

            pleat_env = (drop ** 1.15) * (0.86 + 0.14 * (1.0 - su * su))
            pleat_y = (
                0.019 * cos(7.0 * pi * u + 0.35 * drop)
                + 0.009 * sin(13.0 * pi * u - 0.70 * drop)
                + 0.004 * cos(21.0 * pi * u + 1.1 * drop)
            ) * pleat_env
            pleat_x = 0.005 * sin(7.0 * pi * u + 0.35 * drop) * pleat_env

            # Signature tattered/notched central scout tail hem (peeks cleanly between Silas's knees!)
            center_tail = -0.095 * exp(-(su / 0.42) ** 2)
            tatter = (
                0.032 * sin(7.0 * pi * u + 0.5)
                + 0.017 * cos(15.0 * pi * u - 0.4)
                + 0.009 * sin(23.0 * pi * u + 0.2)
            )
            z_hem = 0.510 + center_tail + 0.045 * (su ** 2) + tatter
            z_top = 1.410 - 0.016 * (su ** 2)
            z = z_hem + (z_top - z_hem) * v

            x = x_left + (x_right - x_left) * u + pleat_x
            y = y_center + wrap + pleat_y

            o_row.append((x, y, z))
            i_row.append((x * 0.992, y - 0.0072, z + 0.003 * drop))

        outer_rows.append(o_row[::-1])
        inner_rows.append(i_row[::-1])

    _add_sheet(s, outer_rows, inner_rows, outer_tile=0, inner_tile=10, edge_tile=10, edge_radius=0.0028)
    s.line([p for p in outer_rows[-1]], 0.008, 0, n=7)
    s.group("Chest", (0.0, 0.0, 0.913))


def build_flaps(s):
    """Deeply pleated, double-sided flowing split trench coat tails (`Flap0` & `Flap1`).

    Pivots (±0.095, 0, 0.913). Hugs the hips organically (NO stiff flared bell cone!),
    splits cleanly open in front in an inverted-V revealing dark tactical trousers,
    and features notched scout hem points with ZERO knee/leg clipping across all poses!
    """
    for side in (-1, 1):
        k = int(side > 0)
        s.group("Flap" + str(k), (side * 0.095, 0.0, 0.913))

        n_v, n_u = 30, 38
        outer_rows, inner_rows = [], []
        for v in np.linspace(0.0, 1.0, n_v):
            drop = 1.0 - v
            o_row, i_row = [], []
            for u in np.linspace(0.0, 1.0, n_u):
                # Tailored inverted-V parting matching 07.jpg: starts close beneath belt buckle (-1.40 rad),
                # sweeping gracefully outward across upper-front thighs to clear kneepads cleanly!
                front_part = 0.54 * (drop ** 0.90) * ((1.0 - u) ** 1.38)
                ang = -1.40 + front_part + u * (2.96 - front_part)
                ca, sa = cos(ang), sin(ang)
                is_back = max(0.0, sa)
                is_front = max(0.0, -sa)

                # Deep organic vertical gravity pleats (zero plastic smoothness!)
                pleat = (
                    0.014 * sin(7.0 * pi * u + 0.55 * drop)
                    + 0.006 * cos(13.0 * pi * u - 0.85 * drop)
                    + 0.003 * sin(21.0 * pi * u + 1.2 * drop)
                ) * (drop ** 1.18)

                # Sleek tailored A-line drape (hugs hips nicely, gently widens toward knees, rear clears Cape!)
                r_x = 0.114 + 0.068 * (drop ** 0.95) + pleat
                r_y = (
                    0.124
                    + (0.044 - 0.024 * is_back + 0.016 * is_front) * (drop ** 0.95)
                    + pleat * (0.88 - 0.42 * is_back)
                )

                # Iconic pointed/notched scout coat hem from 07.jpg:
                # Sharp front-outer corner point (~0.49), jagged side notch (~0.56), flowing rear (~0.51)
                front_point = -0.062 * exp(-((u - 0.18) / 0.16) ** 2)
                side_notch = 0.048 * exp(-((u - 0.50) / 0.14) ** 2)
                tatter = 0.016 * sin(11.0 * pi * u + 0.6 * side) + 0.009 * cos(19.0 * pi * u)
                z_hem = 0.525 + front_point + side_notch + 0.040 * ((1.0 - u) ** 2) + tatter
                z_top = 0.956 - 0.008 * is_front
                z = z_hem + (z_top - z_hem) * v

                cx = side * (0.088 + 0.026 * drop)
                cy = 0.004 + 0.010 * drop
                px = cx + side * r_x * ca
                py = cy + r_y * sa
                o_row.append((px, py, z))
                i_row.append((cx + side * (r_x - 0.0068) * ca, cy + (r_y - 0.0068) * sa, z + 0.003 * drop))

            outer_rows.append(o_row if side > 0 else o_row[::-1])
            inner_rows.append(i_row if side > 0 else i_row[::-1])

        _add_sheet(s, outer_rows, inner_rows, outer_tile=1, inner_tile=10, edge_tile=0, edge_radius=0.0028)
        # Subtle weathered plum-dark vertical front border trim + fine waxed stitching (NO bright gold!)
        front_edge = [r[0 if side > 0 else -1] for r in outer_rows]
        s.line(front_edge, 0.0036, 0, n=6)
        s.line([(x, y - 0.0025, z) for x, y, z in front_edge[2:-2]], 0.0014, 8, n=5)

    s.group("Chest", (0.0, 0.0, 0.913))


def build_legs(s):
    """Creased dark-charcoal tactical trousers, faceted octagonal slate-titanium kneepads,
    and rugged dark weathered leather-and-canvas combat boots (faithful to 07.jpg!)."""
    for k, side in enumerate((-1, 1)):
        x = side * 0.095

        # --- Thigh ---
        s.group("Thigh" + str(k), (x, 0.0, 0.913))
        rows = []
        for t in np.linspace(0.0, 1.0, 26):
            z = 0.456 + 0.474 * t
            rx = 0.066 + 0.028 * (t ** 0.74) + 0.006 * sin(pi * t)
            ry = 0.072 + 0.035 * (t ** 0.76) + 0.006 * sin(pi * t)
            row = []
            for a in np.linspace(0.0, tau, 28, endpoint=False):
                # Loose tactical trouser fabric creases gathering slightly above the knee
                crease = (
                    0.042 * sin(8.0 * pi * t + 1.9 * cos(a) + side * 0.7) * sin(pi * t)
                    + 0.022 * cos(4.0 * a - 6.0 * t) * (1.0 - t)
                )
                row.append((x + rx * cos(a) * (1.0 + crease), ry * sin(a) * (1.0 + crease), z))
            rows.append(row)
        s.rings(rows, 6, True, True)

        # --- Shin: Faceted Octagonal Titanium Kneepad + Bloused Calf + Tactical Combat Boot ---
        s.group("Shin" + str(k), (x, 0.0, 0.485))

        # Bloused dark charcoal trouser calf tucked cleanly into combat boot cuff
        calf_rows = []
        for t in np.linspace(0.0, 1.0, 16):
            z = 0.315 + 0.205 * t
            blouse = 0.012 * exp(-((t - 0.38) / 0.28) ** 2)
            rx = 0.066 + blouse + 0.004 * sin(pi * t)
            ry = 0.074 + blouse + 0.005 * sin(pi * t)
            row = []
            for a in np.linspace(0.0, tau, 26, endpoint=False):
                wrinkle = 0.04 * sin(6.0 * pi * t + 2.0 * cos(a)) * sin(pi * t)
                row.append((x + rx * cos(a) * (1.0 + wrinkle), ry * sin(a) * (1.0 + wrinkle), z))
            calf_rows.append(row)
        s.rings(calf_rows, 6, True, True)

        # Faceted Octagonal Anodized Dark Slate-Titanium Kneepad (iconic shape in 07.jpg!)
        oct_pts = [
            (-0.46, 1.00), (0.46, 1.00), (0.98, 0.46), (0.98, -0.46),
            (0.46, -1.00), (-0.46, -1.00), (-0.98, -0.46), (-0.98, 0.46),
        ]
        kp_rows = []
        for rad_s, y_off in ((1.00, -0.068), (1.06, -0.088), (0.86, -0.104), (0.50, -0.111)):
            kp_rows.append([
                (x + 0.055 * rad_s * ux, y_off + 0.018 * (ux * ux), 0.468 + 0.064 * rad_s * uz)
                for ux, uz in oct_pts
            ])
        s.rings(kp_rows, 5, False, True)
        # Beveled dark gunmetal edge framing + twin rear leather knee straps
        s.line(kp_rows[1] + kp_rows[1][:1], 0.0038, 2, n=6)
        for h_k in (0.436, 0.494):
            s.form([(h_k, 0.074, 0.082), (h_k + 0.015, 0.074, 0.082)], 7, 24, x=x)

        # Rugged Dark Weathered Tactical Combat Boot Shaft (dark plum-charcoal leather matching 07.jpg!)
        s.form([
            (0.056, 0.058, 0.066),
            (0.115, 0.062, 0.072),
            (0.175, 0.067, 0.078, 0.004),
            (0.245, 0.072, 0.084, 0.010),
            (0.305, 0.076, 0.088, 0.008),
            (0.342, 0.080, 0.091, 0.004),
            (0.358, 0.073, 0.083, 0.002),
        ], 3, 30, x=x)

        # Padded top dark-charcoal boot cuff collar
        s.form([
            (0.328, 0.082, 0.093, 0.004),
            (0.344, 0.084, 0.095, 0.003),
            (0.356, 0.080, 0.090, 0.002),
        ], 0, 30, x=x)

        # Contoured tapered armored shin greave hugging front of boot shaft cleanly
        s.form([
            (0.132, 0.026, 0.008),
            (0.168, 0.042, 0.014),
            (0.240, 0.046, 0.016),
            (0.305, 0.044, 0.014),
            (0.332, 0.026, 0.008),
        ], 5, 18, x=x, y=-0.074)

        # Two crisp horizontal dark-leather tactical cinch straps with brushed titanium buckles (from 07.jpg!)
        for h_b, rx_b, ry_b in ((0.140, 0.070, 0.083), (0.285, 0.080, 0.093)):
            s.form([(h_b, rx_b, ry_b, 0.004), (h_b + 0.022, rx_b, ry_b, 0.004)], 7, 26, x=x)
            s.block((x + side * rx_b, -0.006, h_b + 0.011), (0.009, 0.020, 0.016), 2, 0.22)
            s.block((x + side * (rx_b + 0.005), -0.006, h_b + 0.011), (0.004, 0.012, 0.010), 5, 0.18)

        # --- Foot: Heavy Dark Tactical Combat Boot with Instep Strap & Lugged Sole ---
        s.group("Foot" + str(k), (x, 0.0, 0.078))
        s.form([
            (0.022, 0.074, 0.132, -0.052),
            (0.052, 0.076, 0.130, -0.054),
            (0.078, 0.070, 0.112, -0.040),
            (0.112, 0.062, 0.086, -0.014),
            (0.144, 0.059, 0.072, 0.0),
        ], 3, 28, x=x)
        # Reinforced dark matte-carbon tactical toe cap
        s.orb((x, -0.140, 0.048), (0.070, 0.058, 0.036), 6, 22, 12)
        # Horizontal instep dark-leather bridge strap + titanium clasp
        s.form([(0.062, 0.079, 0.044), (0.084, 0.077, 0.040)], 7, 22, x=x, y=-0.084)
        s.block((x + side * 0.076, -0.084, 0.073), (0.008, 0.015, 0.012), 2, 0.20)
        # Thick dark rubber lugged sole + subtle stitched welt
        s.form([
            (0.002, 0.076, 0.139, -0.054),
            (0.015, 0.081, 0.143, -0.054),
            (0.028, 0.078, 0.138, -0.054),
        ], 6, 28, x=x)
        s.line([(x + 0.077 * cos(a), -0.054 + 0.136 * sin(a), 0.027) for a in np.linspace(0.0, tau, 29)], 0.0024, 8, n=5)
        for j in range(7):
            s.block((x, -0.162 + j * 0.034, 0.007), (0.064, 0.010, 0.007), 6, 0.15)


def build_arms(s):
    """Asymmetric right cloth shawl cap + left layered slate-titanium pauldron, creased sleeves,
    armored forearm bracers (dual glowing cyan status bars on +X), & EXACT `Probe1` listening hand!"""
    for k, side in enumerate((-1, 1)):
        x = side * 0.232

        # --- Upper Arm ---
        s.group("Upper" + str(k), (x, 0.0, 1.358))
        rows = []
        z_span = 0.376 if k == 0 else 0.394
        for u in np.linspace(0.0, 1.0, 30):
            z = 1.036 + z_span * u
            base_r = (0.054 + 0.029 * u) * min(1.0, ((1.0 - u) ** 0.45) * 2.8) + 0.008
            row = []
            for a in np.linspace(0.0, tau, 28, endpoint=False):
                fold = sin(11.0 * pi * u + 0.7 * cos(3.0 * a) + 1.5 * sin(a + u * 4.5)) ** 3
                r = base_r * (1.0 + 0.08 * fold * (1.0 - 0.65 * u) + 0.03 * sin(4.0 * a + 4.0 * u))
                row.append((x + r * cos(a), 1.08 * r * sin(a), z + 0.008 * cos(a + 0.5) * sin(pi * u)))
            rows.append(row)
        s.rings(rows, 1, True, True)

        # Bicep distressed leather cinch band + small gunmetal buckle
        s.form([(1.186, 0.070, 0.076), (1.210, 0.071, 0.077)], 7, 26, x=x)
        s.block((x + side * 0.072, -0.006, 1.198), (0.008, 0.017, 0.014), 2, 0.22)

        if k == 0:
            # RIGHT SHOULDER (-X, viewer's left): Sleek draped weathered plum-charcoal shawl mantle cap
            s.form([(1.242, 0.080, 0.086), (1.272, 0.082, 0.088)], 5, 28, x=x)
            cap_o, cap_i = [], []
            for t in np.linspace(0.0, 1.0, 20):
                o_row, i_row = [], []
                for a in np.linspace(0.0, tau, 38, endpoint=False):
                    outward = max(0.0, -cos(a))
                    inward = max(0.0, cos(a))
                    # Sleeker sloped drape at top, flaring gracefully outward at the ragged cloth hem!
                    r = (0.112 - 0.022 * t + 0.018 * outward * (1.0 - t)) * (
                        1.0 - 0.92 * max(0.0, (t - 0.62) / 0.38) ** 1.85
                    )
                    pleat = 0.005 * sin(5.0 * a + 3.0 * t) * (1.0 - t)
                    notch = 0.014 * sin(9.0 * a) * ((1.0 - t) ** 1.55)
                    z = 1.244 + 0.204 * t - 0.056 * outward * (1.0 - t) + 0.018 * inward * (1.0 - t) + notch
                    px = x + (r + pleat) * cos(a)
                    py = (1.08 * (r + pleat)) * sin(a)
                    o_row.append((px, py, z))
                    i_row.append((x + max(0.004, r - 0.006) * cos(a), 1.05 * max(0.004, r - 0.006) * sin(a), z + 0.002))
                cap_o.append(o_row)
                cap_i.append(i_row)
            s.rings(cap_o, 0, True, True)
            s.rings([r[::-1] for r in cap_i], 10, True, True)
            s.line(cap_o[0] + cap_o[0][:1], 0.0024, 10, n=6)
        else:
            # LEFT SHOULDER (+X, viewer's right): Sculpted Layered Anodized Slate-Titanium Pauldron (07.jpg!)
            for tier, (z0, h_span, r_base, tile_p) in enumerate((
                (1.244, 0.068, 0.095, 5),
                (1.298, 0.148, 0.106, 5),
            )):
                p_rows = []
                for t in np.linspace(0.0, 1.0, 16):
                    row = []
                    for a in np.linspace(0.0, tau, 36, endpoint=False):
                        outward = max(0.0, cos(a))
                        r = r_base * (1.0 - 0.08 * t)
                        if tier == 1:
                            r *= 1.0 - 0.88 * max(0.0, (t - 0.44) / 0.56) ** 1.85
                        z = z0 + h_span * t - (0.044 - 0.010 * tier) * outward * (1.0 - t)
                        row.append((x + r * cos(a), 1.09 * r * sin(a), z))
                    p_rows.append(row)
                s.rings(p_rows, tile_p, True, True)
                s.line(p_rows[0] + p_rows[0][:1], 0.0038, 2 if tier == 1 else 3, n=7)
            # Subtle brushed titanium rivets & scout chevron accent on upper pauldron
            for a_deg in (-52, 0, 52):
                ar = a_deg * pi / 180.0
                s.orb((x + 0.104 * cos(ar), 0.112 * sin(ar), 1.304 - 0.020 * max(0.0, cos(ar))), (0.0048, 0.0048, 0.0048), 2, 10, 6)
            # Crisp subtle scout chevron crest on outer-front pauldron face
            s.bar((x + 0.072, -0.064, 1.376), (x + 0.084, -0.056, 1.362), 0.0032, 8, n=6)
            s.bar((x + 0.096, -0.042, 1.376), (x + 0.084, -0.056, 1.362), 0.0032, 8, n=6)

        # --- Forearm: Armored Dark Slate-Titanium Bracers + Leather Straps ---
        s.group("Fore" + str(k), (x, 0.0, 1.06))
        s.orb((x, 0.0, 1.056), (0.057, 0.063, 0.060), 1, 20, 12)
        s.form([
            (0.790, 0.039, 0.043),
            (0.845, 0.046, 0.050),
            (0.945, 0.058, 0.063),
            (1.044, 0.062, 0.068),
        ], 1, 26, x=x)

        # Contoured armored slate-titanium vambrace shell
        v_rows = []
        for t in np.linspace(0.0, 1.0, 18):
            z_v = 0.812 + 0.205 * t
            row = []
            for a in np.linspace(0.0, tau, 28, endpoint=False):
                outer_ridge = max(0.0, side * cos(a)) ** 2.2
                r = 0.048 + 0.020 * t + 0.011 * outer_ridge * sin(pi * (0.15 + 0.7 * t))
                row.append((x + r * cos(a), 1.08 * r * sin(a), z_v))
            v_rows.append(row)
        s.rings(v_rows, 5, True, True)
        # Beveled wrist & elbow trim rims
        s.line(v_rows[0] + v_rows[0][:1], 0.0034, 2, n=6)
        s.line(v_rows[-1] + v_rows[-1][:1], 0.0034, 2, n=6)

        # Twin distressed tobacco-brown leather bracer cinch straps + gunmetal buckles
        for h_st, r_st in ((0.858, 0.056), (0.958, 0.066)):
            s.form([(h_st, r_st, r_st * 1.08), (h_st + 0.020, r_st, r_st * 1.08)], 7, 26, x=x)
            s.block((x - side * r_st, -0.008, h_st + 0.010), (0.007, 0.016, 0.013), 2, 0.20)

        # Dorsal armored bracer plate on outer face
        s.block((x + side * 0.062, -0.006, 0.916), (0.011, 0.030, 0.080), 3, 0.26)
        if k == 1:
            # LEFT BRACER (+X, viewer's right): Two crisp vertical glowing cyan status bars (iconic in 07.jpg!)
            s.block((x + 0.072, -0.006, 0.916), (0.004, 0.022, 0.058), 9, 0.18)
            for dy_bar in (-0.008, 0.008):
                s.block((x + 0.075, -0.006 + dy_bar, 0.916), (0.0028, 0.0040, 0.044), 4, 0.15)
        else:
            # RIGHT BRACER (-X): Subtle brushed titanium bevel ribs
            for dz_rib in (-0.026, 0.0, 0.026):
                s.block((x - 0.072, -0.006, 0.916 + dz_rib), (0.003, 0.020, 0.006), 2, 0.18)

        # --- Armored Tactical Glove (Palm0/1, Digits0/1, & EXACT Probe1!) ---
        s.group("Palm" + str(k), (x, 0.0, 0.798))
        s.form([
            (0.706, 0.041, 0.018),
            (0.720, 0.052, 0.023),
            (0.746, 0.049, 0.026, -0.003),
            (0.770, 0.042, 0.029, -0.004),
            (0.792, 0.032, 0.027),
            (0.810, 0.030, 0.022),
        ], 6, 30, x=x)
        # Sculpted slate-titanium dorsal hand armor plate
        s.block((x + side * 0.004, 0.018, 0.750), (0.034, 0.009, 0.028), 5, 0.28)
        # Opposable thumb
        s.orb((x - side * 0.026, -0.012, 0.757), (0.022, 0.021, 0.035), 6, 18, 12, -0.31 * side)
        s.line([
            (x - side * 0.028, -0.009, 0.770),
            (x - side * 0.052, -0.020, 0.751),
            (x - side * 0.065, -0.031, 0.725),
            (x - side * 0.061, -0.041, 0.706),
        ], 0.017, 6, 0.011, 12)
        s.orb((x - side * 0.061, -0.041, 0.706), (0.010, 0.011, 0.011), 5, 16, 8)
        for j in range(4):
            dx = side * (j - 1.5) * 0.025
            s.line([(x + dx * 0.62, 0.019, 0.782), (x + dx * 0.93, 0.024, 0.750), (x + dx, 0.020, 0.725)], 0.0032, 5, 0.0048, 8)
            s.orb((x + dx, 0.015, 0.724), (0.012, 0.012, 0.014), 5, 14, 8)

        # Fingers: CRITICAL REGRESSION LOCK on Probe1 (k==1, j in (0, 1))!
        for j in range(4):
            dx = side * (j - 1.5) * 0.025
            group = "Probe1" if (k == 1 and j < 2) else ("Digits" + str(k))
            s.group(group, (x, 0.0, 0.722))
            if j == 0 or group == "Probe1":
                path = [
                    (x + dx, 0.0, 0.726),
                    (x + dx * 1.08, 0.0, 0.682),
                    (x + dx * 1.14, -0.002, 0.651),
                    (x + dx * 1.18, -0.006, 0.627),
                ]
            else:
                short = ((j - 1) ** 2) * 0.004
                path = [
                    (x + dx, 0.0, 0.727),
                    (x + dx * 1.10, -0.005, 0.686 + short),
                    (x + dx * 1.12, -0.026, 0.660 + short),
                    (x + dx * 1.07, -0.051, 0.656 + short),
                ]
            s.line(path, 0.013, 6, 0.010, 12)
            for joint in path[1:3]:
                s.orb(joint, (0.012, 0.013, 0.013), 5, 14, 8)
            s.line(path[-2:], 0.011, 5, 0.010, 12)
            s.orb(path[-1], (0.010, 0.010, 0.010), 6, 18, 12)


def build_head_and_hood(s):
    """Continuous dark carbon faceplate, recessed luminous nebula-violet optics (tile 11),
    bold twin circular glowing cyan respirator vents (tile 4), and a naturally draped,
    multi-fold flowing double-sided `Hood` group (pivot (0, 0, 1.483))."""
    z = 1.638

    # =========================================================================
    # 1. HEAD: Inner Balaclava, Continuous Dark Faceplate, Violet Optics & Respirator
    # =========================================================================
    s.group("Head", (0.0, 0.0, 1.483))

    # Sleek hooded inner cranium & deep dark matte balaclava extending smoothly into neck scarf (ZERO chin gap!)
    s.orb((0.0, 0.005, z + 0.004), (0.098, 0.120, 0.144), 6, 32, 18)
    s.form([
        (z - 0.180, 0.072, 0.076, -0.024),
        (z - 0.140, 0.068, 0.076, -0.044),
        (z - 0.084, 0.088, 0.080, -0.046),
        (z + 0.024, 0.096, 0.094, -0.038),
        (z + 0.108, 0.082, 0.080, -0.024),
    ], 6, 32)

    # Continuous sculpted dark carbon-composite faceplate sweeping seamlessly into the hood crown shadow
    def shield(x_p, h_p, offset=0.0):
        return (x_p, -0.156 + 0.052 * ((x_p / 0.094) ** 2) + 0.015 * ((h_p / 0.095) ** 2) - offset, z + h_p)

    shell = []
    for t in np.linspace(0.0, 1.0, 28):
        row = []
        for u in np.linspace(-1.0, 1.0, 48):
            h_p = -0.038 + 0.172 * t + 0.012 * abs(u) * (1.0 - t) - 0.022 * u * u * t
            brow_ridge = 0.0055 * exp(-((t - 0.44) / 0.14) ** 2) * (0.35 + 0.65 * abs(u))
            row.append(shield(u * (0.095 - 0.036 * (t ** 2.6)), h_p, brow_ridge))
        shell.append(row)
    s.rings(shell, 3, True, False)

    # Delicate sculpted slate-titanium brow arc framing the fierce recessed optics (NO blocky forehead stripe!)
    s.line([shield(u, 0.046 + 0.009 * cos(u * 50.0), 0.0032) for u in np.linspace(-0.068, 0.068, 38)], 0.0022, 5, n=7)

    # Recessed Luminous Nebula-Violet Eyes (Tile 11 — Material Slot 2!)
    for side in (-1, 1):
        ex = side * 0.041
        for tile_e, rx_e, ry_e, off_e in ((9, 0.032, 0.0145, 0.0022), (11, 0.022, 0.0095, 0.0045)):
            e_rows = []
            for v_e in np.linspace(-1.0, 1.0, 11):
                e_rows.append([
                    shield(
                        ex + u_e * rx_e,
                        0.020 + ry_e * v_e * ((1.0 - 0.96 * u_e * u_e) ** 0.65) + 0.0085 * side * u_e,
                        off_e,
                    )
                    for u_e in np.linspace(-1.0, 1.0, 22)
                ])
            s.rings(e_rows, tile_e, True, False)
            if tile_e == 9:
                s.line(e_rows[0] + e_rows[-1][::-1] + [e_rows[0][0]], 0.0022, 5, n=8)

    # Sculpted Half-Mask Respirator Housing (faithful to 07.jpg!)
    s.form([
        (z - 0.144, 0.048, 0.056, -0.090),
        (z - 0.104, 0.080, 0.058, -0.098),
        (z - 0.064, 0.096, 0.058, -0.090),
        (z - 0.022, 0.084, 0.050, -0.112),
        (z + 0.014, 0.044, 0.028, -0.122),
    ], 3, 32)
    s.form([
        (z - 0.126, 0.027, 0.023, -0.156),
        (z - 0.090, 0.040, 0.034, -0.158),
        (z - 0.036, 0.032, 0.038, -0.148),
        (z + 0.018, 0.015, 0.020, -0.134),
    ], 5, 22)
    s.crest((0.0, -0.156, z + 0.014), (0.0, -0.190, z - 0.084), 0.014, 5, back=-0.008, hard=False)
    s.orb((0.0, -0.186, z - 0.104), (0.022, 0.010, 0.020), 3, 18, 10)
    s.hoop((0.0, -0.193, z - 0.104), 0.016, 0.0028, 2, True, 18)
    s.orb((0.0, -0.194, z - 0.104), (0.013, 0.004, 0.013), 9, 14, 8)
    for j in range(-1, 2):
        s.block((0.0, -0.197, z - 0.104 + j * 0.006), (0.012, 0.002, 0.0018), 5, 0.10)

    # BOLD TWIN CIRCULAR GLOWING CYAN RESPIRATOR FILTER CANISTERS (Photorealistic acoustic turbine vents!)
    for side in (-1, 1):
        base = Vector((side * 0.044, -0.118, z - 0.074))
        axis = Vector((side * 0.42, -0.90, -0.07)).normalized()
        u_ax = axis.orthogonal().normalized()
        v_ax = axis.cross(u_ax).normalized()

        # Stepped dark carbon & slate-titanium canister barrel
        s.bar(base, base + axis * 0.068, 0.041, 3, 0.038, n=28)
        s.bar(base + axis * 0.044, base + axis * 0.060, 0.041, 5, 0.040, n=28)
        s.bar(base + axis * 0.060, base + axis * 0.072, 0.037, 2, 0.034, n=28)

        # Bright luminous circular cyan filter disc (tile 4) recessed inside dark carbon housing
        s.bar(base + axis * 0.068, base + axis * 0.074, 0.029, 9, n=26)
        s.bar(base + axis * 0.072, base + axis * 0.076, 0.0272, 4, n=28)

        # Crisp dark outer housing bezel + delicate recessed concentric diffuser ring (lets the cyan disc shine!)
        bezel_pts = [
            tuple(base + axis * 0.075 + (u_ax * cos(a) + v_ax * sin(a)) * 0.030)
            for a in np.linspace(0.0, tau, 25)
        ]
        s.line(bezel_pts, 0.0038, 3, n=6)
        inner_ring = [
            tuple(base + axis * 0.077 + (u_ax * cos(a) + v_ax * sin(a)) * 0.0175)
            for a in np.linspace(0.0, tau, 25)
        ]
        s.line(inner_ring, 0.0014, 3, n=5)
        for ang_v in (0.0, pi / 3.0, 2.0 * pi / 3.0):
            edge_v = (u_ax * cos(ang_v) + v_ax * sin(ang_v)) * 0.0265
            c_v = base + axis * 0.077
            s.bar(c_v - edge_v, c_v + edge_v, 0.0010, 3, n=5, hard=True)
        # Tiny dark titanium acoustic diffuser center pin
        s.bar(base + axis * 0.075, base + axis * 0.0785, 0.0042, 5, n=12)

        # Sculpted cheek mask retention strap running back into hood shadow
        s.line([
            (side * 0.026, -0.172, z - 0.028),
            (side * 0.068, -0.142, z - 0.018),
            (side * 0.094, -0.088, z + 0.004),
            (side * 0.098, -0.020, z + 0.012),
        ], 0.0065, 5, 0.0045, n=8)

    # =========================================================================
    # 2. HOOD: Naturally Draped, Multi-Fold Double-Sided Flowing Hood Group!
    #    Pivot (0, 0, 1.483) — auto-mounted by cantina_walker.gd via mount_walker_hood!
    #    Teardrop face arch sweeping seamlessly INTO the wrapped neck scarf (ZERO blunt corners!)
    # =========================================================================
    s.group("Hood", (0.0, 0.0, 1.483))

    n_v, n_u = 42, 58
    # Note: lower collar (v=0..0.18) closes smoothly inward around front neck (start -> -pi/2)
    # so the hood tucks organically into the wrapped neck scarf with ZERO floating square tabs!
    hood_prof = [
        (0.00, -0.188, 0.148, 0.142, -1.28,  0.014),  # Soft tapered inner collar nested inside neck scarf!
        (0.08, -0.160, 0.156, 0.152, -1.04,  0.018),  # Curved teardrop jaw sweep
        (0.18, -0.118, 0.154, 0.162, -0.88,  0.026),  # Generous respirator cheek clearance
        (0.36, -0.032, 0.150, 0.174, -0.90,  0.042),  # Deep side drape folds framing respirator
        (0.54,  0.044, 0.144, 0.184, -1.04,  0.054),  # Swept temple arch
        (0.66,  0.090, 0.132, 0.186, -1.26,  0.050),  # Shadowed brow overhang hood rim
        (0.76,  0.126, 0.118, 0.176, -1.46,  0.038),  # Upper hood arch closing toward brow peak
        (0.86,  0.158, 0.094, 0.150, -pi / 2, 0.024), # Crown slope
        (0.94,  0.180, 0.056, 0.102, -pi / 2, 0.011), # Softly peaked scout hood crest
        (1.00,  0.192, 0.008, 0.016, -pi / 2, 0.004), # Closed crown apex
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
                0.010 * sin(a * 6.0 + v * 7.5)
                + 0.006 * cos(a * 11.0 - v * 10.0)
                + 0.0035 * sin(a * 17.0 + v * 14.0)
            ) * apex_damp * (0.45 + 0.55 * collar_taper)

            brow_peak = 0.024 * exp(-((v - 0.72) / 0.14) ** 2) * is_front * edge_w
            back_sag_z = -0.024 * (is_back ** 1.5) * sin(pi * v) * (1.0 - 0.35 * v)
            back_sag_y = droop * (is_back ** 1.3)
            rim_flare = 0.006 * edge_w * sin(pi * v)

            px = (rx + side_fold + rim_flare) * ca
            py = 0.010 * collar_taper + (ry + side_fold + brow_peak) * sa + back_sag_y
            pz = z + h + back_sag_z + 0.005 * sin(3.0 * a + v * 8.0) * apex_damp

            thick = (0.010 * (0.45 + 0.55 * sin(pi * v)) + 0.002) * apex_damp
            ix = px - thick * ca
            iy = py - thick * sa
            iz = pz - 0.004 * (v ** 1.5)

            o_row.append((px, py, pz))
            i_row.append((ix, iy, iz))

        outer_rows.append(o_row)
        inner_rows.append(i_row)

    # Outer waxed plum-indigo hood shell + deep dark plum-black shadow lining (double-sided!)
    s.rings(outer_rows, 0, True, False)
    s.rings([row[::-1] for row in inner_rows], 10, True, False)

    # Sleek rolled dark plum-canvas & subtle dark stitched binding along face opening (NO bulky tan rope!)
    for edge_idx in (0, -1):
        rim_path = [r[edge_idx] for r in outer_rows[2:36]]
        s.line(rim_path, 0.0046, 0, 0.0036, n=8)
        in_path = [r[edge_idx] for r in inner_rows[2:36]]
        s.line(in_path, 0.0042, 10, 0.0032, n=6)
        # Fine dark waxed stitch line tucked neatly behind the rolled cloth hem
        for p, q in zip(rim_path[2::3], rim_path[3::3]):
            s.bar((p[0] * 0.995, p[1] - 0.0038, p[2]), (q[0] * 0.995, q[1] - 0.0038, q[2]), 0.0010, 8, n=5)

    # Subtle tailored center-back seam ridge (matching waxed canvas, dark stitched seam)
    mid = n_u // 2
    crown_seam = [r[0] for r in outer_rows[34:]] + [(0.0, 0.012, z + 0.195)] + [r[mid] for r in outer_rows[-1:1:-1]]
    s.line([(px, py + 0.002, pz + 0.002) for px, py, pz in crown_seam], 0.0032, 10, n=6)
    s.line(outer_rows[0], 0.0036, 10, n=6)

    s.group("Head", (0.0, 0.0, 1.483))


def cloth_keys(obj, vertices, group):
    """Custom silky Flow & Sway cloth morph targets for Cape, Flap0, Flap1, and Hood.

    - Cape: dramatic backward stride billow + sinuous pleat ripple + lateral turn-lag sway
    - Flap0/Flap1: outward & backward parting flare with front-edge forward bias (ZERO knee clipping!)
    - Hood: crown & inner rim stay anchored to head while rear draped fold & lower cowl softly ripple!
    """
    rest = np.asarray(vertices, dtype=np.float64)
    z = rest[:, 2]
    x = rest[:, 0]
    y = rest[:, 1]
    z_top = float(np.max(z))
    z_bot = float(np.min(z))
    span = max(z_top - z_bot, 0.05)
    t = np.clip((z_top - z) / span, 0.0, 1.0)
    pin = (t ** 2) * (3.0 - 2.0 * t)

    if group == "Cape":
        wave_a = np.sin(x * 16.0 + t * 5.8) * 0.016 * pin
        wave_b = np.cos(x * 24.0 - t * 4.4) * 0.007 * pin
        dy = 0.140 * pin + 0.030 * (t ** 2) * np.cos(x * 10.0) + wave_a + wave_b
        dz = 0.040 * pin * t + 0.010 * np.cos(x * 13.0 + t * 4.5) * pin
        dx = 0.022 * np.sign(x) * (np.abs(x) / max(float(np.max(np.abs(x))), 0.05)) * pin + 0.005 * wave_a
        flow_delta = np.column_stack((dx, dy, dz))

        sx = 0.118 * pin * (0.76 + 0.24 * np.cos(t * 4.2))
        sy = 0.030 * pin * np.sin(x * 11.0 + t * 4.8) + 0.012 * pin * t
        sz = 0.016 * pin * np.abs(np.sin(t * pi))
        sway_delta = np.column_stack((sx, sy, sz))

    elif group == "Hood":
        # Anchor the front brow opening & crown snugly; gently billow the back cloth fold (+Y) & lower cowl!
        back_mask = np.clip((y - 0.01) / 0.16, 0.0, 1.0)
        lower_mask = np.clip((0.18 - z) / 0.26, 0.0, 1.0)
        soft_w = np.clip(0.65 * back_mask + 0.35 * lower_mask * (0.4 + 0.6 * back_mask), 0.0, 1.0) ** 1.4
        ripple = np.sin(z * 26.0 + x * 14.0) * 0.005 * soft_w
        dx = 0.005 * np.sign(x) * soft_w + ripple * 0.4
        dy = 0.028 * soft_w + ripple
        dz = 0.007 * soft_w
        flow_delta = np.column_stack((dx, dy, dz))

        sx = 0.026 * soft_w * (0.75 + 0.25 * np.cos(z * 14.0))
        sy = 0.008 * soft_w * np.sin(x * 16.0)
        sz = 0.004 * soft_w
        sway_delta = np.column_stack((sx, sy, sz))

    else:  # Flap0 / Flap1
        side = 1.0 if (group.endswith("1") or float(np.mean(x)) >= 0.0) else -1.0
        is_front = np.clip((-y - 0.08) / 0.08, 0.0, 1.0)
        ripple = np.sin(y * 16.0 + t * 5.0) * 0.009 * pin
        dx = side * (0.044 + 0.014 * is_front) * pin + ripple * 0.45
        dy = (0.048 * (1.0 - is_front) - 0.024 * is_front) * pin + ripple * 0.55
        dz = 0.020 * pin * t
        flow_delta = np.column_stack((dx, dy, dz))

        sx = 0.050 * pin * (0.80 + 0.20 * np.cos(t * 4.0))
        sy = 0.018 * pin * np.sin(x * 12.0 + t * 4.5) * (1.0 - 0.6 * is_front)
        sz = 0.010 * pin * t
        sway_delta = np.column_stack((sx, sy, sz))

    obj.shape_key_add(name="Basis", from_mix=False)
    k_flow = obj.shape_key_add(name="Flow", from_mix=False)
    k_flow.data.foreach_set("co", (rest + flow_delta).astype(np.float32).ravel())
    k_sway = obj.shape_key_add(name="Sway", from_mix=False)
    k_sway.data.foreach_set("co", (rest + sway_delta).astype(np.float32).ravel())
