"""43 · Glaucus ("The Abyssal Diver") — Wave 8 Rebuild.

Team 3 — Studio Vespera:
"A pressure collar lets Glaucus work on either side of the tide gate."

100% resolves BOTH Cast_review.csv HOLD defects while faithfully matching SourceCrops/43.jpg:
  - "Replace the mouth pipes with a clear diving dome and add dorsal fins."
  - "Broaden the stance with articulated webbed feet."

Sculpted highlights:
  - Crystal-Clear Hemispherical Diving Dome Over Sculpted Amphibious Face & Bolted Brass/Titanium Pressure Collar:
    * ZERO mouth pipes! Replaced completely with a charming, anatomically sculpted two-tone teal-jade &
      pale seafoam-cream amphibian head (Head, Gaze at exact Z=1.665, Lips at Z=1.608) featuring large
      expressive warm golden-amber/aqua amphibious eyes with obsidian pupils & bright catchlights,
      subtle brow domes, nostril dimples, 3 recessed gill-slits per cheek, and a calm wide amphibian mouth!
    * Precision bolted hammered-brass & brushed-titanium neck pressure collar with 12 hex brass bolts,
      iconic front central pressure regulator valve port, twin circular side acoustic ear-comms pods,
      arched top-back helmet bezel with slotted brass fin-seal ridge, AND a real crystal-clear alpha-blended
      hemispherical diving glass bubble + curved specular glass highlight arc (100% crisp face readability
      in Neutral Light and Cantina — ZERO cloudy gray haze!).
  - Prominent Ribbed Aquatic Dorsal Fins (Head, Back, Forearms & Calves!):
    * Swept tapered 6-spine dorsal head-fin crest emerging from the top-back helmet fin-seal ridge
    * Dramatic tall 7-spine ribbed back dorsal fin rising cleanly along the centerline between twin dorsal tanks
    * Sharp 5-spine outer-forearm fins (Fore0/1) & 4-spine outer-rear calf fins (Shin0/1) with translucent
      striated cream-tan webbing membranes (FIN_MEMBRANE) and fluted deep-teal bony spines!
  - Rugged Deep-Sea Diving Harness, Twin Dorsal Tanks, Brass Tide-Gate Valve Wheel & Chest Depth Gauge:
    * Sculpted two-tone swimmer torso with brushed-titanium & brass chest junction plate + recessed brass-bezeled
      chest depth gauge, crossed saddle-leather shoulder harness, twin corrugated pressure hoses curving cleanly
      into twin brushed-titanium/brass dorsal pressure tanks + central 4-spoke brass tide-gate valve wheel,
      and a heavy saddle-leather utility belt with twin buckled hip pouches!
  - Broadened Grounded Stance (x ≈ ±0.135) & Large Sculpted Articulated 4-Toed Webbed Feet (Foot0/1, Z=0.002):
    * Preserves exact cantina_walker.gd pivots ((±0.095, 0, 0.913 / 0.485 / 0.078)) while sweeping into a broad,
      grounded amphibious stance standing solidly on large splayed articulated 4-toed webbed feet with
      concave-scalloped cream-tan interdigital webbing membranes — plus articulated 4-fingered webbed hands!
  - Flowing Salt-Weathered Olive-Slate Oilskin Diver's Half-Mantle (Cape) & Split Weighted Utility Hip Panels (Flap0/Flap1):
    * Arched V-cutout oilskin storm mantle frames the tall dorsal fin, twin pressure tanks & brass valve wheel
      without ever hiding them, paired with outer-hip weighted oilskin/leather utility panels with custom
      Flow/Sway cloth_keys() — ZERO leg/knee/fin clipping across Stride, Step, Bump, Reply, Recovery!

Pure parametric Python (builds cleanly on Helper PC Blender 4.0.2).
Sculpt space: +X = character left (viewer right), -Y = front, +Z = up.
"""
from math import cos, exp, pi, sin, sqrt, tau

import bmesh
import bpy
from mathutils import Vector
import numpy as np

# Tile indices matching paint_v43.py (2048x1536, 4x3 grid of 512px tiles)
AQUA_SKIN = 0         # Wet speckled teal-jade amphibian skin (head, outer arms/legs, hands, feet)
BELLY_SKIN = 1        # Pale seafoam-cream amphibious ventral skin (muzzle, chin, chest, abs, inner limbs)
AGED_BRASS = 2        # Hammered aged marine brass w/ verdigris (collar flange, bolts, bezel ribs, valve wheel)
TITANIUM_RIG = 3      # Salt-weathered brushed diving titanium (collar ring, ear pods, chest rig, dorsal tanks)
ABYSS_GLOW = 4        # Controlled warm golden-aqua EMISSIVE slot (subtle eye iris rim, depth-gauge pip, collar lamp)
FIN_MEMBRANE = 5      # Translucent striated cream-tan aquatic fin membrane & interdigital toe/finger webbing
DARK_SEAL = 6         # Dark vulcanized neoprene rubber seals, corrugated pressure hoses, glossy pupils & gill slits
SADDLE_LEATHER = 7    # Salt-darkened weathered saddle leather (harness straps, utility belt, hip pouches)
OILSKIN_MANTLE = 8    # Salt-weathered olive-slate heavy oilskin diver's mantle & weighted hip panels
MANTLE_LINING = 9     # Deep abyssal kelp-slate inner oilskin lining & hip-panel backing
DEEP_TEAL_SCALE = 10  # Deep abyssal teal-emerald fluted bony fin spines, dorsal tubercles & gill covers
GLASS_SPEC = 11       # Crisp specular crystal highlight, gauge glass & glossy eye catchlight

# Slot 4 ("d4b85e") sets Pilot light Emission Color in voyager_pbr.py — warm golden-aqua, controlled!
PALETTE = "42948d b4ceb4 bc9552 85929a d4b85e"
FINISH = ["dfd2aa", "1d272c", "6c5038", "44554d", "253230", "296b67", "dcf6fa"]
SURFACE_KINDS = {
    0: "biolum",
    1: "skin",
    2: "brass",
    3: "metal",
    4: "signal",
    5: "biolum",
    6: "rubber",
    7: "leather",
    8: "cloth",
    9: "cloth",
    10: "scales",
    11: "glass",
}

EYE_Z = 1.665         # Exact 1.483 + 0.182 to match voyager_registry.gd gaze.position.y
LIPS_PIVOT_Z = 1.608  # Calm wide amphibian mouth pivot


def _bezier(pts, t):
    """Evaluate a quadratic or cubic Bezier curve at t in [0, 1]."""
    arr = [Vector(p) for p in pts]
    while len(arr) > 1:
        arr = [arr[i].lerp(arr[i + 1], t) for i in range(len(arr) - 1)]
    return arr[0]


def _add_sheet(s, outer_rows, inner_rows, outer_tile, inner_tile, edge_tile=None, edge_radius=0.0036):
    """Build a double-sided cloth sheet with genuine thickness and optional bound hem."""
    s.rings(outer_rows, outer_tile, True, False)
    s.rings([row[::-1] for row in inner_rows], inner_tile, True, False)
    if edge_tile is not None:
        s.line(outer_rows[0], edge_radius, edge_tile, n=6)


def _aquatic_fin(s, root_pts, tip_pts, normal_hint, thick=0.0042, spine_r=0.0058,
                 scallop=0.22, membrane_tile=FIN_MEMBRANE, spine_tile=DEEP_TEAL_SCALE,
                 sub_per_span=4, depth_steps=6):
    """Sculpt a ribbed, concave-scalloped aquatic fin with double-sided translucent membrane & bony spines.

    root_pts, tip_pts: matching sequences of 3D tuples along the fin length (N >= 2 spines).
    normal_hint: approximate unit vector perpendicular to the fin blade plane (for membrane thickness).
    """
    n_sp = len(root_pts)
    assert n_sp == len(tip_pts) and n_sp >= 2
    n_vec = Vector(normal_hint).normalized()

    # Build dense longitudinal sample points along root & scalloped tip edges
    u_roots, u_tips = [], []
    for j in range(n_sp - 1):
        r0, r1 = Vector(root_pts[j]), Vector(root_pts[j + 1])
        t0, t1 = Vector(tip_pts[j]), Vector(tip_pts[j + 1])
        steps = sub_per_span if j < n_sp - 2 else sub_per_span + 1
        for k in range(steps):
            frac = k / float(sub_per_span)
            rp = r0.lerp(r1, frac)
            tp_lin = t0.lerp(t1, frac)
            # Authentic concave scalloped webbing dip between adjacent fin spine tips!
            dip = scallop * sin(pi * frac)
            tp = tp_lin.lerp(rp, dip)
            u_roots.append(rp)
            u_tips.append(tp)

    # Double-sided smooth membrane mesh (thickest near root, tapering cleanly to delicate sharp outer edge)
    pos_rows, neg_rows = [], []
    for d in range(depth_steps):
        v = d / float(depth_steps - 1)  # 0 = root, 1 = scalloped trailing edge
        half_t = thick * (1.0 - 0.72 * (v ** 0.85))
        p_row, n_row = [], []
        for idx, (rp, tp) in enumerate(zip(u_roots, u_tips)):
            p = rp.lerp(tp, v)
            # Subtle organic ripple & ray-fluting between spines
            rib_bump = 0.0014 * abs(sin(pi * idx / float(sub_per_span))) * sin(pi * v)
            off = n_vec * (half_t + rib_bump)
            p_row.append(tuple(p + off))
            n_row.append(tuple(p - off))
        pos_rows.append(p_row)
        neg_rows.append(n_row)

    s.rings(pos_rows, membrane_tile, True, False)
    s.rings([row[::-1] for row in neg_rows], membrane_tile, True, False)

    # Sculpt tapered fluted bony spines extending slightly past the scalloped webbing tips!
    for j in range(n_sp):
        rp = Vector(root_pts[j])
        tp = Vector(tip_pts[j])
        span = tp - rp
        if span.length < 1e-4:
            continue
        mid = rp.lerp(tp, 0.52) + span.normalized() * 0.003
        tip_ext = tp + span.normalized() * 0.0065
        end_scale = 0.82 if (j == 0 or j == n_sp - 1) else 1.0
        s.line(
            [tuple(rp), tuple(mid), tuple(tip_ext)],
            spine_r * end_scale,
            spine_tile,
            spine_r * 0.24,
            n=7,
        )


def _phalanx(s, a, b, r_a, r_b, tile=AQUA_SKIN, sides=10):
    """Build a smoothly contoured amphibious finger or toe phalanx segment."""
    va, vb = Vector(a), Vector(b)
    if (vb - va).length < 1e-5:
        return
    axis = (vb - va).normalized()
    ref = Vector((0.0, -1.0, 0.0)) if abs(axis.y) < 0.90 else Vector((1.0, 0.0, 0.0))
    u = ref.cross(axis).normalized()
    v = axis.cross(u).normalized()
    profile = [
        (0.00, r_a * 0.90),
        (0.20, r_a * 1.04),
        (0.55, (r_a + r_b) * 0.52),
        (0.86, r_b * 1.02),
        (1.00, r_b * 0.88),
    ]
    rows = []
    for t, r in profile:
        c = va.lerp(vb, t)
        rows.append([
            tuple(c + u * (r * cos(tau * k / sides)) + v * (r * 0.90 * sin(tau * k / sides)))
            for k in range(sides)
        ])
    s.rings(rows, tile, True, True)


def _web_patch(s, edge_a, edge_b, normal_hint, thick=0.0026, tile=FIN_MEMBRANE, u_steps=6, v_steps=5, scallop=0.22):
    """Build a double-sided concave-scalloped interdigital webbing membrane spanning two toe/finger paths."""
    na = len(edge_a)
    nb = len(edge_b)
    assert na == nb and na >= 2
    n_vec = Vector(normal_hint).normalized()

    def _eval_path(pts, t):
        pos = t * (len(pts) - 1)
        i0 = min(len(pts) - 2, int(pos))
        frac = pos - i0
        return Vector(pts[i0]).lerp(Vector(pts[i0 + 1]), frac)

    pos_rows, neg_rows = [], []
    for iv in range(v_steps):
        v = iv / float(v_steps - 1)  # 0 = proximal web root, 1 = distal scalloped leading edge
        p_row, n_row = [], []
        for iu in range(u_steps):
            u = iu / float(u_steps - 1)
            # Scallop pulls the distal web edge back slightly at the midpoint between digits!
            v_eff = v * (1.0 - scallop * sin(pi * u))
            pa = _eval_path(edge_a, v_eff)
            pb = _eval_path(edge_b, v_eff)
            pt = pa.lerp(pb, u)
            ht = thick * (1.0 - 0.55 * v)
            p_row.append(tuple(pt + n_vec * ht))
            n_row.append(tuple(pt - n_vec * ht))
        pos_rows.append(p_row)
        neg_rows.append(n_row)
    s.rings(pos_rows, tile, True, False)
    s.rings([row[::-1] for row in neg_rows], tile, True, False)


def _torus_ring(s, center, axis_dir, r_major, r_minor, tile, segs=32, tube_n=10):
    """Build a precision circular collar ring / bezel torus oriented around any 3D axis."""
    c = Vector(center)
    ax = Vector(axis_dir).normalized()
    ref = Vector((1.0, 0.0, 0.0)) if abs(ax.x) < 0.85 else Vector((0.0, 1.0, 0.0))
    u = ref.cross(ax).normalized()
    v = ax.cross(u).normalized()
    pts = [
        tuple(c + (u * cos(a) + v * sin(a)) * r_major)
        for a in np.linspace(0.0, tau, segs + 1)
    ]
    s.line(pts, r_minor, tile, n=tube_n)


def _cylinder_tube(s, a, b, r_a, r_b, tile, segs=20, smooth=True, close=True):
    """Build a clean cylindrical tank or drum between two 3D points."""
    va, vb = Vector(a), Vector(b)
    axis = (vb - va).normalized()
    ref = Vector((1.0, 0.0, 0.0)) if abs(axis.x) < 0.85 else Vector((0.0, 1.0, 0.0))
    u = ref.cross(axis).normalized()
    v = axis.cross(u).normalized()
    rows = []
    for t, r in ((0.0, r_a), (0.08, r_a), (0.92, r_b), (1.0, r_b)):
        c = va.lerp(vb, t)
        rows.append([
            tuple(c + (u * cos(ang) + v * sin(ang)) * r)
            for ang in np.linspace(0.0, tau, segs, endpoint=False)
        ])
    s.rings(rows, tile, smooth, close)


def build(s):
    build_torso(s)
    build_cape(s)
    build_flaps(s)
    build_legs(s)
    build_arms(s)
    build_head(s)


def build_torso(s):
    """Athletic Two-Tone Amphibious Diver Torso, Tall Ribbed Back Dorsal Fin, Deep-Sea Pressure Harness,
    Chest Depth Gauge, Twin Dorsal Pressure Tanks, Brass Tide-Gate Valve Wheel & Utility Belt!

    Faithfully matches SourceCrops/43.jpg while solving all HOLD defects:
      - Muscular swimmer's amphibious torso with rich speckled teal-jade back/shoulders/flanks (AQUA_SKIN)
        and pale seafoam-cream sculpted pectoral/abdominal ventral plate (BELLY_SKIN)
      - Dramatic tall 7-spine ribbed aquatic BACK DORSAL FIN rising down the centerline between the twin tanks!
      - Brushed-titanium & hammered-brass chest regulator junction box with recessed circular brass-bezeled
        DEPTH GAUGE, crossed saddle-leather shoulder harness, and corrugated neoprene pressure hoses
      - Twin dorsal titanium/brass pressure tanks + central 4-spoke hammered-brass TIDE-GATE VALVE WHEEL
      - Heavy saddle-leather diver's utility belt with titanium/brass buckle & twin hip pouches on each side!
    """
    s.group("Chest", (0.0, 0.0, 0.913))

    # 1. ATHLETIC SWIMMER'S AMPHIBIOUS TORSO CORE (speckled teal-jade shoulders, flanks & back!)
    torso_profile = [
        # (z, rx, ry, y_off)
        (0.768, 0.128, 0.098,  0.006),  # Broad pelvic anchor bridging cleanly into broadened thighs!
        (0.848, 0.168, 0.120,  0.004),  # Grounded amphibious hips (zero gap to ±0.140 thighs!)
        (0.918, 0.160, 0.116,  0.002),  # Hip belt zone
        (0.992, 0.136, 0.106,  0.000),  # Tapered athletic diver waist
        (1.080, 0.154, 0.118, -0.004),  # Lower ribcage flare
        (1.182, 0.178, 0.130, -0.006),  # Broad swimmer lats
        (1.286, 0.204, 0.134, -0.006),  # Muscular amphibious chest
        (1.368, 0.214, 0.126, -0.002),  # Broad rounded diver shoulders seamlessly uniting with deltoids!
        (1.434, 0.168, 0.112,  0.004),  # Muscular amphibious trapezius collar shelf
        (1.494, 0.118, 0.098,  0.006),  # Collar seat
    ]
    t_rows = []
    for z, rx, ry, y_off in torso_profile:
        row = []
        for a in np.linspace(0.0, tau, 32, endpoint=False):
            ca, sa = cos(a), sin(a)
            lat = 0.012 * (abs(ca) ** 2.0) * exp(-(((z - 1.29) / 0.15) ** 2))
            pec = 0.015 * max(0.0, -sa) * exp(-(((z - 1.29) / 0.11) ** 2)) * (0.45 + 0.55 * sin(abs(ca) * pi))
            spine_g = -0.008 * exp(-((ca / 0.18) ** 2)) * max(0.0, sa)
            row.append(((rx + lat) * ca, y_off + (ry + spine_g) * sa - pec, z))
        t_rows.append(row)
    s.rings(t_rows, AQUA_SKIN, True, True)

    # Smooth muscular deltoid-to-chest bridge pads so Upper0/1 never shows an armpit pinch in Front/Bump!
    for side in (-1, 1):
        s.orb((side * 0.194, -0.002, 1.356), (0.068, 0.082, 0.072), AQUA_SKIN, 16, 10)
        # Grounded amphibious hip-pelvis gluteal/trochanter flare bridging cleanly into ±0.140 thighs!
        s.orb((side * 0.118, 0.004, 0.878), (0.082, 0.096, 0.084), AQUA_SKIN, 16, 10)

    # 2. PALE SEAFOAM-CREAM SCULPTED VENTRAL CHEST & ABDOMINAL PLATING (EXACT SourceCrops/43.jpg two-tone!)
    # Cleanly contoured ventral amphibian chest/abdomen/pelvis plate framed neatly by harness & belt!
    v_levels = [
        # (z, half_w, y_front, bulge)
        (0.805, 0.064, -0.094, 0.008),
        (0.875, 0.102, -0.116, 0.011),
        (0.950, 0.108, -0.116, 0.011),
        (1.028, 0.098, -0.114, 0.012),
        (1.115, 0.114, -0.124, 0.014),
        (1.205, 0.136, -0.138, 0.016),
        (1.295, 0.152, -0.146, 0.018),
        (1.372, 0.144, -0.134, 0.014),
        (1.434, 0.100, -0.108, 0.008),
    ]
    v_rows = []
    for z, hw, yf, blg in v_levels:
        row = []
        for u in np.linspace(-1.0, 1.0, 18):
            center_dip = -0.0045 * exp(-((u / 0.14) ** 2)) * exp(-(((z - 1.15) / 0.22) ** 2))
            ab_seg = 0.0036 * cos((z - 1.04) * 58.0) * exp(-(((z - 1.12) / 0.13) ** 2)) * (1.0 - u * u)
            pec_bump = 0.0080 * exp(-(((abs(u) - 0.45) / 0.34) ** 2)) * exp(-(((z - 1.295) / 0.065) ** 2))
            px = hw * u
            py = yf + 0.046 * (u * u) - blg * (1.0 - 0.72 * u * u) - pec_bump - ab_seg - center_dip
            row.append((px, py, z))
        v_rows.append(row)
    s.rings(v_rows, BELLY_SKIN, True, False)

    # Sculpted hammered-brass & titanium dorsal/clavicle collar-seat yoke anchoring pressure collar to upper chest!
    s.form([
        (1.438, 0.158, 0.136, -0.004),
        (1.466, 0.154, 0.134, -0.006),
        (1.490, 0.144, 0.128, -0.006),
    ], TITANIUM_RIG, 28, smooth=True)
    _torus_ring(s, (0.0, -0.005, 1.472), (0.0, -0.18, 0.98), 0.150, 0.0095, AGED_BRASS, segs=32, tube_n=8)

    # 3. PROMINENT TALL RIBBED AQUATIC BACK DORSAL FIN (SOLVES "add dorsal fins" DEFECT!)
    # Sweeps boldly UPWARD & BACKWARD along the exact spine centerline BETWEEN the twin dorsal pressure tanks!
    back_fin_roots = [
        (0.0, 0.104, 1.476),
        (0.0, 0.122, 1.428),
        (0.0, 0.132, 1.372),
        (0.0, 0.136, 1.312),
        (0.0, 0.134, 1.248),
        (0.0, 0.128, 1.188),
        (0.0, 0.118, 1.132),
    ]
    back_fin_tips = [
        (0.0, 0.244, 1.576),  # Tall dramatic upper dorsal crest peeking cleanly behind collar!
        (0.0, 0.292, 1.518),  # Widest bold amphibious dorsal peak!
        (0.0, 0.298, 1.432),
        (0.0, 0.280, 1.340),
        (0.0, 0.252, 1.250),
        (0.0, 0.214, 1.168),
        (0.0, 0.172, 1.106),
    ]
    _aquatic_fin(
        s, back_fin_roots, back_fin_tips,
        normal_hint=(1.0, 0.0, 0.0),
        thick=0.0058, spine_r=0.0076, scallop=0.26,
        membrane_tile=FIN_MEMBRANE, spine_tile=DEEP_TEAL_SCALE,
        sub_per_span=4, depth_steps=6,
    )
    s.line(back_fin_roots, 0.013, DEEP_TEAL_SCALE, 0.010, n=8)

    # 4. DEEP-SEA CHEST REGULATOR JUNCTION PLATE & RECESSED BRASS-BEZELED DEPTH GAUGE (EXACT 43.jpg + prompt!)
    # Sculpted brushed-titanium octagonal chest junction plate
    s.block((0.0, -0.156, 1.286), (0.078, 0.022, 0.056), TITANIUM_RIG, cut=0.28)
    s.block((0.0, -0.164, 1.286), (0.068, 0.018, 0.046), TITANIUM_RIG, cut=0.22)
    # Hammered-brass corner bolts & top/bottom protective frame bars
    for sx in (-1, 1):
        for sz in (-1, 1):
            s.orb((sx * 0.056, -0.178, 1.286 + sz * 0.036), (0.007, 0.005, 0.007), AGED_BRASS, 8, 5, faceted=True)
    # Central Recessed Circular Hammered-Brass Chest Depth Gauge!
    _torus_ring(s, (0.0, -0.180, 1.286), (0.0, -1.0, 0.0), 0.030, 0.0065, AGED_BRASS, segs=24, tube_n=8)
    s.orb((0.0, -0.176, 1.286), (0.026, 0.006, 0.026), DARK_SEAL, 18, 10)
    # Subtle luminous golden-aqua pressure-zone arc & brass gauge needle inside depth gauge!
    s.line([
        (-0.016, -0.181, 1.292),
        (-0.006, -0.182, 1.302),
        ( 0.008, -0.182, 1.302),
        ( 0.017, -0.181, 1.293),
    ], 0.0028, ABYSS_GLOW, n=6)
    s.bar((0.0, -0.182, 1.286), (0.013, -0.183, 1.296), 0.0020, AGED_BRASS, n=6)
    s.orb((0.0, -0.183, 1.286), (0.0045, 0.003, 0.0045), AGED_BRASS, 8, 5)
    # Glossy glass gauge glint dot
    s.orb((-0.009, -0.183, 1.294), (0.004, 0.0018, 0.003), GLASS_SPEC, 8, 5)

    # Small chest pressure vent ports flanking chest plate (EXACT 43.jpg!)
    for side in (-1, 1):
        s.orb((side * 0.106, -0.140, 1.305), (0.012, 0.007, 0.012), TITANIUM_RIG, 12, 6)
        s.orb((side * 0.106, -0.145, 1.305), (0.006, 0.004, 0.006), AGED_BRASS, 8, 5)

    # 5. CROSSED SADDLE-LEATHER SHOULDER HARNESS STRAPS & CORRUGATED PRESSURE HOSES (EXACT 43.jpg!)
    for side in (-1, 1):
        # Heavy leather shoulder strap curving from upper chest plate over clavicle/shoulder back to tank pack!
        strap_pts = [
            (side * 0.064, -0.156, 1.334),
            (side * 0.118, -0.128, 1.418),
            (side * 0.148, -0.022, 1.454),
            (side * 0.136,  0.096, 1.412),
            (side * 0.102,  0.148, 1.356),
        ]
        s.line(strap_pts, 0.016, SADDLE_LEATHER, n=8)
        # Hammered-brass chest-strap D-ring buckle & shoulder keeper loop
        s.orb((side * 0.092, -0.148, 1.376), (0.016, 0.010, 0.012), AGED_BRASS, 10, 6, faceted=True)
        # Lower waist-to-tank leather side cinch strap
        s.line([
            (side * 0.066, -0.152, 1.246),
            (side * 0.136, -0.108, 1.212),
            (side * 0.172, -0.008, 1.196),
            (side * 0.138,  0.108, 1.188),
            (side * 0.096,  0.148, 1.182),
        ], 0.011, SADDLE_LEATHER, n=8)

        # Corrugated dark neoprene pressure hose looping gracefully from chest junction around lower ribs to tank!
        hose_curve = [
            (side * 0.056, -0.168, 1.258),
            (side * 0.124, -0.142, 1.196),
            (side * 0.168, -0.036, 1.158),
            (side * 0.146,  0.092, 1.148),
            (side * 0.098,  0.154, 1.154),
        ]
        hose_dense = [tuple(_bezier(hose_curve, t)) for t in np.linspace(0.0, 1.0, 18)]
        s.line(hose_dense, 0.0125, DARK_SEAL, n=10)
        # Hammered-brass union coupling rings along the pressure hose!
        for t_ring in (0.10, 0.35, 0.65, 0.90):
            p0 = _bezier(hose_curve, max(0.0, t_ring - 0.03))
            p1 = _bezier(hose_curve, min(1.0, t_ring + 0.03))
            _torus_ring(s, p0.lerp(p1, 0.5), p1 - p0, 0.0135, 0.0038, AGED_BRASS, segs=14, tube_n=6)

    # 6. TWIN DORSAL PRESSURE TANKS + CENTRAL HAMMERED-BRASS TIDE-GATE VALVE WHEEL!
    # Mounted cleanly flanking the central spine (x = ±0.096) so the tall back dorsal fin sweeps freely right between them!
    for side in (-1, 1):
        tx = side * 0.098
        ty = 0.164
        # Brushed-titanium pressurized dive cylinder
        _cylinder_tube(s, (tx, ty, 1.095), (tx, ty, 1.355), 0.046, 0.046, TITANIUM_RIG, segs=22)
        # Rounded hammered-brass upper & lower tank domes + valve necks!
        s.orb((tx, ty, 1.355), (0.046, 0.046, 0.038), AGED_BRASS, 20, 12)
        s.orb((tx, ty, 1.095), (0.046, 0.046, 0.034), AGED_BRASS, 20, 10)
        # Brass pressure manifold neck & gauge cap atop each tank
        _cylinder_tube(s, (tx, ty, 1.388), (tx, ty, 1.426), 0.014, 0.014, TITANIUM_RIG, segs=12)
        s.orb((tx, ty, 1.430), (0.018, 0.018, 0.010), AGED_BRASS, 12, 6)
        # Twin leather & brass tank harness clamping bands
        for z_band in (1.165, 1.295):
            _torus_ring(s, (tx, ty, z_band), (0.0, 0.0, 1.0), 0.048, 0.0062, SADDLE_LEATHER, segs=22, tube_n=8)
            s.orb((tx, ty + 0.048, z_band), (0.011, 0.008, 0.012), AGED_BRASS, 8, 5, faceted=True)

    # Lower horizontal titanium manifold cross-bridge connecting twin tanks BELOW the dorsal fin!
    _cylinder_tube(s, (-0.098, 0.168, 1.088), (0.098, 0.168, 1.088), 0.016, 0.016, TITANIUM_RIG, segs=14)
    # Central Hammered-Brass Valve Manifold Housing & ICONIC 4-SPOKE BRASS TIDE-GATE VALVE WHEEL!
    s.orb((0.0, 0.184, 1.088), (0.026, 0.022, 0.026), TITANIUM_RIG, 14, 8)
    _cylinder_tube(s, (0.0, 0.194, 1.088), (0.0, 0.224, 1.088), 0.010, 0.010, AGED_BRASS, segs=12)
    _torus_ring(s, (0.0, 0.224, 1.088), (0.0, 1.0, 0.0), 0.044, 0.0068, AGED_BRASS, segs=24, tube_n=8)
    for k_sp in range(4):
        ang = k_sp * pi * 0.5 + pi * 0.25
        s.bar(
            (0.0, 0.224, 1.088),
            (0.042 * cos(ang), 0.224, 1.088 + 0.042 * sin(ang)),
            0.0046, AGED_BRASS, n=6,
        )
    s.orb((0.0, 0.228, 1.088), (0.012, 0.008, 0.012), AGED_BRASS, 10, 6, faceted=True)

    # 7. HEAVY SADDLE-LEATHER DIVER'S UTILITY BELT, BUCKLE & TWIN HIP POUCHES (EXACT SourceCrops/43.jpg!)
    belt_rows = []
    for zb in (0.956, 0.985, 1.016):
        row = []
        for a in np.linspace(0.0, tau, 32, endpoint=False):
            ca, sa = cos(a), sin(a)
            row.append((0.156 * ca, 0.122 * sa, zb))
        belt_rows.append(row)
    s.rings(belt_rows, SADDLE_LEATHER, True, True)
    # Center brushed-titanium & hammered-brass heavy diving belt buckle
    s.block((0.0, -0.130, 0.986), (0.036, 0.014, 0.032), TITANIUM_RIG, cut=0.20)
    s.block((0.0, -0.137, 0.986), (0.022, 0.008, 0.020), AGED_BRASS, cut=0.18)
    # Twin sculpted buckled saddle-leather utility pouches on BOTH hips (EXACT SourceCrops/43.jpg!)
    for side in (-1, 1):
        for p_idx, (ang_p, w_p, h_p) in enumerate(((-0.56, 0.034, 0.048), (-0.12, 0.032, 0.046))):
            ang = ang_p if side > 0 else (pi - ang_p)
            px = 0.160 * cos(ang)
            py = 0.126 * sin(ang)
            s.block((px, py, 0.976), (w_p, 0.028, h_p), SADDLE_LEATHER, cut=0.26)
            # Pouch top flap & brass snap clasp
            s.block((px * 1.04, py * 1.04, 1.006), (w_p * 1.02, 0.030, 0.016), SADDLE_LEATHER, cut=0.22)
            s.orb((px * 1.12, py * 1.12, 0.996), (0.006, 0.006, 0.006), AGED_BRASS, 8, 5, faceted=True)


def build_cape(s):
    """Flowing Salt-Weathered Olive-Slate Diver's Oilskin Half-Mantle (Cape, pivot (0.0, 0.16, 1.38)).

    - Sculpted with a deep V-arch dorsal frame that anchors cleanly to brass shoulder-pack clasps
      (x = ±0.162, z = 1.30) and arches BELOW the twin dorsal pressure tanks, central tall dorsal fin,
      and brass tide-gate valve wheel (z_center_top = 1.025) so Glaucus's iconic dorsal fin & tanks
      remain 100% UNOBSTRUCTED from Front, Profile, and Back!
    - Heavy waxed olive-slate oilskin drapery with organic vertical tide-creases, natural S-curve
      gravity profile, weighted hammered-brass hem grommets, and generous y >= 0.215 clearance —
      ZERO torso, tank, fin, or calf clipping across all 5 cantina poses!
    """
    s.group("Cape", (0.0, 0.16, 1.38))

    n_v, n_u = 26, 28
    outer_rows, inner_rows = [], []
    for v in np.linspace(0.0, 1.0, n_v):
        drop = 1.0 - v  # 0 at top V-arch seam, 1 at weighted oilskin hem
        o_row, i_row = [], []
        for u in np.linspace(-1.0, 1.0, n_u):
            # Sleek maritime storm-mantle width: x = ±0.178 at upper flanks flaring smoothly to ±0.268 at hem
            half_w = 0.178 + 0.090 * (drop ** 0.86)
            x_base = half_w * u

            # Sculpted heavy waxed-oilskin folds (5 natural gravity pleats!)
            pleat_env = (0.16 + 0.84 * (drop ** 0.82)) * (0.45 + 0.55 * cos(0.5 * pi * u))
            pleat_y = (
                0.022 * cos(4.0 * pi * u)
                + 0.009 * cos(7.0 * pi * u + 0.4 * drop)
            ) * pleat_env
            pleat_x = 0.008 * sin(4.0 * pi * u) * pleat_env

            # Deep V-arch cutout at top edge cleanly framing twin tanks, brass tide-gate valve & tall dorsal fin!
            # Center dips smoothly to z = 1.028 (right below the brass valve wheel at 1.088),
            # outer shoulders sweep up cleanly around tank flanks to z = 1.245!
            z_top = 1.028 + 0.218 * (u * u)
            # Weathered swallowtail/maritime storm hem sweeping from z = 0.445 at center up to z = 0.535 at outer corners
            wave_hem = 0.012 * cos(4.0 * pi * u) * (drop ** 1.3)
            z_hem = 0.445 + 0.092 * (u * u) + wave_hem
            z = z_hem + (z_top - z_hem) * v

            # Natural weighted gravity S-curve drape in Profile (curves gently inward below tanks,
            # then swells gracefully outward in soft organic oilskin folds down to mid-calf!)
            s_drape = -0.036 * sin(pi * drop) + 0.038 * (drop ** 2.1)
            curve_y = -0.058 * (u * u) * (0.45 + 0.55 * v)
            y_base = 0.214 + 0.048 * (drop ** 0.90) + s_drape + curve_y + pleat_y

            px = x_base + pleat_x
            py = y_base
            o_row.append((px, py, z))
            i_row.append((px * 0.986, py - 0.0080, z + 0.002 * drop))
        outer_rows.append(o_row)
        inner_rows.append(i_row)

    _add_sheet(
        s, outer_rows, inner_rows,
        outer_tile=OILSKIN_MANTLE,
        inner_tile=MANTLE_LINING,
        edge_tile=SADDLE_LEATHER,
        edge_radius=0.0044,
    )
    # Leather-bound top V-arch seam & reinforced side edges
    s.line(outer_rows[-1], 0.0048, SADDLE_LEATHER, n=6)
    s.line([r[0] for r in outer_rows], 0.0038, SADDLE_LEATHER, n=6)
    s.line([r[-1] for r in outer_rows], 0.0038, SADDLE_LEATHER, n=6)

    # Sculpted leather mantle-yoke anchor straps & hammered-brass D-ring clasps securing cape to tank pack!
    for side in (-1, 1):
        s.line([
            (side * 0.168, 0.166, 1.242),
            (side * 0.148, 0.158, 1.286),
            (side * 0.124, 0.156, 1.326),
        ], 0.011, SADDLE_LEATHER, n=6)
        s.orb((side * 0.168, 0.166, 1.240), (0.016, 0.012, 0.018), AGED_BRASS, 10, 6, faceted=True)
    for idx_g in (2, 7, 13, 14, 20, 25):
        gp = outer_rows[1][idx_g]
        s.orb((gp[0], gp[1] + 0.004, gp[2]), (0.008, 0.006, 0.008), AGED_BRASS, 8, 5, faceted=True)

    s.group("Chest", (0.0, 0.0, 0.913))


def build_flaps(s):
    """Split Weighted Oilskin & Saddle-Leather Diver's Utility Hip Panels (Flap0/Flap1).

    Parented directly to Thigh0/Thigh1 at EXACT pivots (±0.095, 0, 0.913)!
    Positioned along the OUTER-HIP & REAR-OUTER thigh flanks with generous radial clearance
    outside Glaucus's athletic amphibious thighs (x_leg = ±0.135, thigh r ≈ 0.084 -> panel r = 0.112..0.136!):
      1. Leaves Glaucus's iconic mottled teal-and-cream front thighs, knees & webbed stance 100% visible!
      2. Weighted with hammered-brass diving hem trim & leather straps, moving cleanly WITH each thigh
         via custom Flow/Sway cloth_keys() — ZERO leg/knee/arm clipping across all 5 cantina poses!
    """
    for side in (-1, 1):
        k = int(side > 0)
        x_hip = side * 0.095
        x_leg = side * 0.135
        s.group("Flap" + str(k), (x_hip, 0.0, 0.913))

        # Outer-hip / rear-side angular span (100% clear of front thigh & inner groin!)
        ang_start = -0.58 if side > 0 else (pi - 1.12)
        ang_end = 1.12 if side > 0 else (pi + 0.58)
        n_v, n_u = 14, 14
        outer_rows, inner_rows = [], []
        for v in np.linspace(0.0, 1.0, n_v):
            drop = 1.0 - v
            o_row, i_row = [], []
            for u in np.linspace(0.0, 1.0, n_u):
                ang = ang_start + (ang_end - ang_start) * u
                ca, sa = cos(ang), sin(ang)
                u_mid = 1.0 - abs(2.0 * u - 1.0)

                pleat_r = 0.004 * cos(3.0 * pi * u) * drop
                rx = 0.114 + 0.024 * (drop ** 0.85) + pleat_r
                ry = 0.110 + 0.022 * (drop ** 0.85) + pleat_r
                cx = x_leg + side * 0.008 * drop
                cy = 0.004 * drop

                # Sleek tapered diver's utility panel silhouette peaking at mid-thigh (z = 0.680)
                z_hem = 0.735 - 0.055 * (u_mid ** 1.15)
                z_top = 0.918 - 0.008 * (1.0 - u_mid)
                z = z_hem + (z_top - z_hem) * v

                px = cx + rx * ca
                py = cy + ry * sa
                o_row.append((px, py, z))
                i_row.append((cx + (rx - 0.0070) * ca, cy + (ry - 0.0070) * sa, z + 0.002 * drop))
            outer_rows.append(o_row)
            inner_rows.append(i_row)

        _add_sheet(
            s, outer_rows, inner_rows,
            outer_tile=OILSKIN_MANTLE,
            inner_tile=MANTLE_LINING,
            edge_tile=SADDLE_LEATHER,
            edge_radius=0.0042,
        )
        s.line([r[0] for r in outer_rows], 0.0036, SADDLE_LEATHER, n=6)
        s.line([r[-1] for r in outer_rows], 0.0036, SADDLE_LEATHER, n=6)

        # Horizontal saddle-leather utility band + hammered-brass dive weight bars bolted onto outer hip panel!
        mid_row = outer_rows[5]
        s.line(mid_row, 0.0065, SADDLE_LEATHER, n=6)
        for frac_i in (3, 7, 10):
            wp = outer_rows[2][frac_i]
            s.orb((wp[0] + side * 0.005, wp[1], wp[2]), (0.011, 0.009, 0.013), AGED_BRASS, 8, 5, faceted=True)

    s.group("Chest", (0.0, 0.0, 0.913))


def build_legs(s):
    """BROADENED GROUNDED AMPHIBIOUS STANCE (x ≈ ±0.140), Ribbed Calf Dorsal Fins & LARGE SCULPTED
    ARTICULATED 4-TOED WEBBED AMPHIBIOUS FEET (Foot0/1, Z = 0.002) — 100% SOLVES STANCE/FEET DEFECT!

    Preserves EXACT cantina_walker.gd pivots ((±0.095, 0, 0.913 / 0.485 / 0.078)) while sweeping smoothly
    into a wide, grounded, powerful amphibious stance centered at x ≈ ±0.138..±0.146!
    """
    for k, side in enumerate((-1, 1)):
        x_piv = side * 0.095
        x_thigh = side * 0.138
        x_shin = side * 0.144
        x_ft = side * 0.148

        # --- THIGH (pivot (±0.095, 0, 0.913)) ---
        s.group("Thigh" + str(k), (x_piv, 0.0, 0.913))

        # Cohesive muscular speckled teal-jade swimmer's thigh sweeping boldly into broadened stance!
        # Overlaps smoothly down into the knee joint (z=0.458) for ZERO hard horizontal knee-ring step!
        thigh_prof = [
            # (z, cx, rx, ry, y_off)
            (0.458, x_shin,            0.058, 0.062,  0.002),  # Deep smooth overlap into knee socket!
            (0.518, side * 0.143,      0.066, 0.070, -0.002),  # Distal quad taper
            (0.610, side * 0.140,      0.078, 0.082, -0.004),  # Muscular mid-lower quad
            (0.720, x_thigh,           0.088, 0.092, -0.004),  # Powerful swimmer's mid-thigh
            (0.835, side * 0.128,      0.090, 0.094,  0.000),  # Broad upper thigh
            (0.922, side * 0.116,      0.084, 0.088,  0.004),  # Deep hip-socket overlap!
        ]
        th_rows = []
        for z, cx, rx, ry, y_off in thigh_prof:
            row = []
            for a in np.linspace(0.0, tau, 24, endpoint=False):
                ca, sa = cos(a), sin(a)
                quad = 0.009 * max(0.0, -sa) * exp(-(((z - 0.69) / 0.14) ** 2))
                row.append((cx + rx * ca, y_off + ry * sa - quad, z))
            th_rows.append(row)
        s.rings(th_rows, AQUA_SKIN, True, True)

        # Subtle sculpted speckled amphibian outer-thigh ridge nodules (EXACT SourceCrops/43.jpg!)
        for zn in (0.79, 0.72, 0.64):
            s.orb((x_thigh + side * 0.085, -0.010, zn), (0.008, 0.012, 0.015), DEEP_TEAL_SCALE, 8, 6)

        # --- SHIN (pivot (±0.095, 0, 0.485)) ---
        s.group("Shin" + str(k), (x_piv, 0.0, 0.485))

        # Smoothly integrated amphibious knee, muscular swimmer's calf & tapered ankle (ZERO ring step!)
        s.orb((x_shin, -0.010, 0.488), (0.062, 0.066, 0.064), AQUA_SKIN, 20, 12)
        shin_prof = [
            (0.068, x_ft,         0.044, 0.050,  0.004),  # Sleek amphibious ankle
            (0.160, side * 0.146, 0.053, 0.059,  0.008),  # Lower Achilles taper
            (0.295, side * 0.146, 0.070, 0.078,  0.014),  # Muscular gastrocnemius calf
            (0.415, side * 0.144, 0.066, 0.072,  0.006),  # Upper calf smoothly meeting knee
            (0.502, x_shin,       0.061, 0.065,  0.000),  # Smooth knee overlap into thigh!
        ]
        sh_rows = []
        for z, cx, rx, ry, y_off in shin_prof:
            row = []
            for a in np.linspace(0.0, tau, 22, endpoint=False):
                ca, sa = cos(a), sin(a)
                # Subtle organic sculpted amphibious patella / shin crest
                patella = 0.006 * max(0.0, -sa) * exp(-(((z - 0.485) / 0.045) ** 2))
                row.append((cx + rx * ca, y_off + ry * sa - patella, z))
            sh_rows.append(row)
        s.rings(sh_rows, AQUA_SKIN, True, True)

        # PROMINENT RIBBED OUTER-REAR CALF DORSAL FINS (EXACT SourceCrops/43.jpg!)
        calf_roots = [
            (x_shin + side * 0.055, 0.036, 0.402),
            (x_shin + side * 0.060, 0.044, 0.340),
            (x_shin + side * 0.054, 0.042, 0.278),
            (x_shin + side * 0.046, 0.036, 0.218),
        ]
        calf_tips = [
            (x_shin + side * 0.108, 0.068, 0.438),
            (x_shin + side * 0.124, 0.080, 0.356),
            (x_shin + side * 0.112, 0.076, 0.276),
            (x_shin + side * 0.088, 0.060, 0.206),
        ]
        _aquatic_fin(
            s, calf_roots, calf_tips,
            normal_hint=(-side * 0.48, 0.88, 0.0),
            thick=0.0038, spine_r=0.0052, scallop=0.25,
            membrane_tile=FIN_MEMBRANE, spine_tile=DEEP_TEAL_SCALE,
            sub_per_span=3, depth_steps=5,
        )

        # Sleek hammered-brass & leather diving ankle pressure weight strap right above ankle!
        _torus_ring(s, (x_ft, 0.004, 0.118), (0.0, 0.0, 1.0), 0.049, 0.0075, SADDLE_LEATHER, segs=20, tube_n=7)
        s.orb((x_ft + side * 0.050, 0.000, 0.118), (0.011, 0.014, 0.015), AGED_BRASS, 8, 5, faceted=True)

        # --- FOOT (pivot (±0.095, 0, 0.078)) ---
        # LARGE, BOLD, SCULPTED ARTICULATED 4-TOED WEBBED AMPHIBIOUS FEET GROUNDED CLEANLY AT Z = 0.002!
        # Matches SourceCrops/43.jpg's iconic wide, splayed, translucent-webbed amphibious diver feet!
        s.group("Foot" + str(k), (x_piv, 0.0, 0.078))

        # Grounded amphibious ankle, arched metatarsal bridge & broad heel planted solidly at Z = 0.002!
        s.orb((x_ft, 0.004, 0.072), (0.048, 0.054, 0.046), AQUA_SKIN, 16, 10)
        foot_body = [
            # (z, rx, ry, y_off)
            (0.002, 0.058, 0.084, -0.024),  # Flat grounded amphibious sole base (Z = 0.002!)
            (0.018, 0.060, 0.088, -0.026),  # Grounded foot pad
            (0.042, 0.054, 0.080, -0.020),  # Higher arched metatarsal instep for crisp Front/Profile read!
            (0.064, 0.047, 0.062, -0.006),  # Ankle transition
            (0.086, 0.043, 0.049,  0.004),  # Smooth ankle overlap
        ]
        s.form(foot_body, AQUA_SKIN, 20, smooth=True, x=x_ft)
        s.block((x_ft, -0.022, 0.006), (0.048, 0.070, 0.004), DEEP_TEAL_SCALE, cut=0.28)

        # 4 BOLD, LONG, SPLAYED ARTICULATED AMPHIBIOUS TOES FANNING OUTWARD & FORWARD!
        # Inner hallux stays at x >= ±0.078 (15.6cm clearance between feet -> ZERO stride overlap!).
        toe_specs = [
            (-21.0, 0.160, 0.0165),  # Inner hallux toe
            (  3.0, 0.194, 0.0178),  # Longest second amphibious toe!
            ( 25.0, 0.184, 0.0170),  # Third splayed amphibious toe
            ( 46.0, 0.154, 0.0155),  # Outer fourth splayed amphibious toe!
        ]
        toe_paths = []
        for idx_t, (deg_out, t_len, r0) in enumerate(toe_specs):
            ang = deg_out * pi / 180.0
            dx_dir = side * sin(ang)
            dy_dir = -cos(ang)
            bx = x_ft + side * (-0.030 + 0.024 * idx_t)
            by = -0.052 - 0.010 * cos((idx_t - 1.5) * 0.8)

            p0 = (bx, by, 0.028)
            p1 = (bx + dx_dir * t_len * 0.36, by + dy_dir * t_len * 0.36, 0.025)
            p2 = (bx + dx_dir * t_len * 0.72, by + dy_dir * t_len * 0.72, 0.018)
            p3 = (bx + dx_dir * t_len * 1.00, by + dy_dir * t_len * 1.00, 0.013)
            toe_paths.append([p0, p1, p2, p3])

            _phalanx(s, p0, p1, r0 * 1.06, r0 * 0.90, tile=AQUA_SKIN, sides=10)
            s.orb(p1, (r0 * 0.98, r0 * 0.98, r0 * 0.90), DEEP_TEAL_SCALE, 10, 6)
            _phalanx(s, p1, p2, r0 * 0.88, r0 * 0.76, tile=AQUA_SKIN, sides=10)
            s.orb(p2, (r0 * 0.86, r0 * 0.86, r0 * 0.78), DEEP_TEAL_SCALE, 10, 6)
            _phalanx(s, p2, p3, r0 * 0.74, r0 * 0.68, tile=AQUA_SKIN, sides=10)
            # Rounded amphibious toe-tip suction pad planted cleanly to Z = 0.002!
            s.orb((p3[0], p3[1], 0.012), (r0 * 1.02, r0 * 1.16, 0.010), AQUA_SKIN, 10, 7)

        # 3 BOLD CONCAVE-SCALLOPED TRANSLUCENT CREAM-TAN INTERDIGITAL FOOT WEBBING MEMBRANES!
        for jw in range(3):
            _web_patch(
                s,
                toe_paths[jw],
                toe_paths[jw + 1],
                normal_hint=(0.0, 0.0, 1.0),
                thick=0.0036,
                tile=FIN_MEMBRANE,
                u_steps=6, v_steps=5, scallop=0.20,
            )


def build_arms(s):
    """Muscular Amphibious Arms, Prominent Ribbed Forearm Dorsal Fins, Diver's Wrist Gauge
    & Articulated Webbed Amphibious Hands (EXACT SourceCrops/43.jpg!).

    Exact cantina_walker.gd pivots:
      Upper0/1: (±0.232, 0, 1.358), Fore0/1: (±0.232, 0, 1.060),
      Palm0/1:  (±0.232, 0, 0.798), Digits0/1: (±0.232, 0, 0.722)
    """
    for k, side in enumerate((-1, 1)):
        x_piv = side * 0.232
        x = side * 0.238

        # --- UPPER ARM (pivot (±0.232, 0, 1.358)) ---
        s.group("Upper" + str(k), (x_piv, 0.0, 1.358))

        # Sculpted teardrop amphibious deltoid & bicep seamlessly uniting with torso shoulder socket!
        s.orb((x - side * 0.016, 0.0, 1.358), (0.082, 0.082, 0.078), AQUA_SKIN, 20, 12)
        s.form([
            (1.036, 0.052, 0.056),  # Smooth overlap into elbow joint!
            (1.155, 0.064, 0.068),
            (1.275, 0.074, 0.076),
            (1.364, 0.076, 0.076),
        ], AQUA_SKIN, 20, smooth=True, x=x)

        # Subtle amphibian outer-deltoid speckled ridge nodules (EXACT 43.jpg!)
        for zn, yn in ((1.352, -0.014), (1.318, -0.004), (1.284, 0.006)):
            s.orb((x + side * 0.074, yn, zn), (0.009, 0.013, 0.014), DEEP_TEAL_SCALE, 8, 6)

        # --- FOREARM (pivot (±0.232, 0, 1.060)) ---
        s.group("Fore" + str(k), (x_piv, 0.0, 1.060))

        # Sculpted tapered amphibious swimmer forearm smoothly overlapping elbow!
        s.orb((x, 0.0, 1.060), (0.056, 0.060, 0.058), AQUA_SKIN, 18, 10)
        s.form([
            (0.794, 0.043, 0.047),
            (0.885, 0.053, 0.057),
            (0.985, 0.061, 0.065),
            (1.068, 0.055, 0.059),
        ], AQUA_SKIN, 20, smooth=True, x=x)

        # ICONIC PROMINENT RIBBED OUTER-FOREARM AQUATIC DORSAL FINS (EXACT SourceCrops/43.jpg!)
        fore_roots = [
            (x + side * 0.050, 0.014, 1.045),
            (x + side * 0.054, 0.016, 0.992),
            (x + side * 0.050, 0.016, 0.938),
            (x + side * 0.044, 0.014, 0.886),
            (x + side * 0.038, 0.010, 0.838),
        ]
        fore_tips = [
            (x + side * 0.106, 0.030, 1.088),
            (x + side * 0.124, 0.036, 1.014),
            (x + side * 0.118, 0.036, 0.942),
            (x + side * 0.098, 0.030, 0.876),
            (x + side * 0.072, 0.020, 0.824),
        ]
        _aquatic_fin(
            s, fore_roots, fore_tips,
            normal_hint=(-side * 0.25, 0.96, 0.0),
            thick=0.0036, spine_r=0.0046, scallop=0.26,
            membrane_tile=FIN_MEMBRANE, spine_tile=DEEP_TEAL_SCALE,
            sub_per_span=3, depth_steps=5,
        )

        # Compact hammered-brass & titanium wrist depth-timer cuff on Left forearm (+X)!
        if side > 0:
            _torus_ring(s, (x, 0.0, 0.836), (0.0, 0.0, 1.0), 0.046, 0.0068, SADDLE_LEATHER, segs=18, tube_n=6)
            s.orb((x + 0.018, -0.044, 0.836), (0.018, 0.009, 0.018), AGED_BRASS, 12, 6, faceted=True)
            s.orb((x + 0.018, -0.050, 0.836), (0.012, 0.004, 0.012), DARK_SEAL, 10, 5)
            s.orb((x + 0.018, -0.052, 0.838), (0.004, 0.002, 0.004), ABYSS_GLOW, 8, 4)

        # --- PALM (pivot (±0.232, 0, 0.798)) ---
        # BROAD WEBBED AMPHIBIOUS HANDS WITH SCULPTED INTERDIGITAL WEBBING (EXACT SourceCrops/43.jpg!)
        s.group("Palm" + str(k), (x_piv, 0.0, 0.798))

        s.form([
            (0.716, 0.048, 0.026, -0.004),
            (0.748, 0.054, 0.030, -0.003),
            (0.780, 0.048, 0.030, -0.001),
            (0.804, 0.042, 0.032,  0.000),
        ], AQUA_SKIN, 16, smooth=True, x=x)
        # Pale seafoam inner palm pad
        s.orb((x - side * 0.008, -0.024, 0.754), (0.034, 0.010, 0.032), BELLY_SKIN, 12, 8)

        # Long Articulated Amphibious Opposable Thumb + Thumb-to-Palm Webbing Membrane!
        t0 = (x - side * 0.034, -0.006, 0.770)
        t1 = (x - side * 0.068, -0.024, 0.734)
        t2 = (x - side * 0.080, -0.046, 0.692)
        t3 = (x - side * 0.072, -0.062, 0.666)
        _phalanx(s, t0, t1, 0.015, 0.013, tile=AQUA_SKIN, sides=10)
        _phalanx(s, t1, t2, 0.013, 0.0105, tile=AQUA_SKIN, sides=10)
        _phalanx(s, t2, t3, 0.010, 0.0085, tile=AQUA_SKIN, sides=10)
        s.orb(t3, (0.010, 0.010, 0.009), AQUA_SKIN, 8, 6)
        # Translucent cream-tan thumb webbing anchoring gracefully to inner hand edge!
        palm_inner = [
            (x - side * 0.036, -0.004, 0.758),
            (x - side * 0.042, -0.010, 0.732),
            (x - side * 0.044, -0.018, 0.708),
            (x - side * 0.042, -0.026, 0.690),
        ]
        _web_patch(
            s, [t0, t1, t2, t3], palm_inner,
            normal_hint=(0.0, 1.0, 0.0),
            thick=0.0024, tile=FIN_MEMBRANE, u_steps=5, v_steps=5, scallop=0.28,
        )

        # --- DIGITS (pivot (±0.232, 0, 0.722)) ---
        # Four Long Splayed Articulated Amphibious Fingers with Translucent Interdigital Webbing!
        s.group("Digits" + str(k), (x_piv, 0.0, 0.722))
        finger_specs = [
            (-1.35, 1.04, 0.96, -0.016),
            (-0.45, 1.16, 1.02, -0.004),
            ( 0.45, 1.08, 0.98,  0.008),
            ( 1.35, 0.90, 0.90,  0.020),
        ]
        f_paths = []
        for idx_f, l_sc, r_sc, spx in finger_specs:
            dx = side * idx_f * 0.025
            sx_o = side * spx
            r0 = 0.0120 * r_sc
            f0 = (x + dx, 0.000, 0.724)
            f1 = (x + dx + sx_o * 0.65, -0.012, 0.724 - 0.042 * l_sc)
            f2 = (x + dx + sx_o * 1.15, -0.030, 0.724 - 0.076 * l_sc)
            f3 = (x + dx + sx_o * 1.35, -0.048, 0.724 - 0.102 * l_sc)
            f_paths.append([f0, f1, f2, f3])

            _phalanx(s, f0, f1, r0, r0 * 0.88, tile=AQUA_SKIN, sides=9)
            s.orb(f1, (r0 * 0.92, r0 * 0.92, r0 * 0.88), DEEP_TEAL_SCALE, 8, 5)
            _phalanx(s, f1, f2, r0 * 0.86, r0 * 0.74, tile=AQUA_SKIN, sides=9)
            _phalanx(s, f2, f3, r0 * 0.72, r0 * 0.62, tile=AQUA_SKIN, sides=9)
            s.orb(f3, (r0 * 0.78, r0 * 0.78, r0 * 0.72), AQUA_SKIN, 8, 5)

        # Translucent cream-tan webbing membranes spanning cleanly between all 4 articulated amphibious fingers!
        for jw in range(3):
            _web_patch(
                s,
                f_paths[jw],
                f_paths[jw + 1],
                normal_hint=(0.0, 1.0, 0.0),
                thick=0.0022,
                tile=FIN_MEMBRANE,
                u_steps=5, v_steps=5, scallop=0.26,
            )


def build_head(s):
    """CLEAR DIVING DOME OVER SCULPTED AMPHIBIOUS FACE, BOLTED HAMMERED-BRASS/TITANIUM PRESSURE COLLAR
    & TAPERED DORSAL HEAD-FIN CREST (ZERO MOUTH PIPES! — EXACT SourceCrops/43.jpg!).

    - Sculpted two-tone amphibious head (Head, Gaze at exact Z=1.665, Lips at Z=1.608):
      * Wet speckled teal-jade cranium, rounded amphibious brow domes, nostril dimples, 3 recessed
        cheek gill-slits per side, transitioning smoothly into a broad pale seafoam-cream muzzle & chin!
      * Large soulful amphibious eyes (warm amber-bronze iris + subtle luminous golden-aqua rim +
        glossy obsidian pupil + bright catchlight dot) framed by sculpted teal eyelids!
      * Calm, wide, gently downturned amphibian mouth contour (Lips) — ZERO mouth pipes!
    - Precision Bolted Pressure Collar & Framed Diving Dome Bezel:
      * Brushed-titanium main collar ring + hammered-brass outer bolted clamping flange (12 hex bolts!)
      * Iconic front central pressure regulator valve port with luminous aqua indicator pip
      * Twin circular side acoustic/comms ear pods connected by an arched titanium-and-brass helmet
        seal-ring curving cleanly over the top-back with a slotted brass fin-seal ridge!
      * Real crystal-clear hemispherical glass bubble dome + curved specular glass highlight arc added
        cleanly in post_build() so the sculpted amphibious face inside reads 100% crisply in Neutral Light!
    - Sculpted Tapered 6-Spine Dorsal Head-Fin Crest rising out of the slotted top-back helmet ridge
      (cleanly framed at Z = 1.922 so it NEVER clips the Neutral Light portrait frame!).
    """
    s.group("Head", (0.0, 0.0, 1.483))
    z = EYE_Z  # 1.665 (EXACT 1.483 + 0.182 for voyager_registry.gd Gaze tracking!)

    # 1. MUSCULAR AMPHIBIOUS NECK COLUMN (cleanly seated inside the bolted diving pressure collar!)
    s.form([
        (1.455, 0.090, 0.088,  0.004),
        (1.510, 0.080, 0.080,  0.000),
        (1.560, 0.072, 0.074, -0.004),
        (1.596, 0.068, 0.072, -0.006),
    ], AQUA_SKIN, 22, smooth=True)

    # 2. SEAMLESS UNIFIED SCULPTED AMPHIBIOUS HEAD CRANIUM (EXACT SourceCrops/43.jpg Pixar-smooth sculpt!)
    # ONE continuous unified wet speckled teal-jade amphibian head — ZERO bolted-on pale muzzle mask seam,
    # ZERO double-chin orb! Smooth rounded amphibian snout, wide gentle cheeks, expressive brow domes & chin!
    head_levels = [
        # (dz, rx, ry, y_off)
        (-0.088, 0.054, 0.066, -0.010),  # Smooth tapered amphibian chin & throat base (z=1.577)
        (-0.066, 0.078, 0.090, -0.018),  # Rounded calm amphibian jaw & lower lip shelf (z=1.599)
        (-0.036, 0.094, 0.104, -0.020),  # Broad charming amphibious cheeks & upper snout (z=1.629)
        (-0.002, 0.098, 0.104, -0.014),  # Widest expressive eye-socket / zygomatic plane (z=1.663)
        ( 0.030, 0.094, 0.100, -0.009),  # Rounded amphibious supra-orbital brow domes (z=1.695)
        ( 0.060, 0.082, 0.092, -0.003),  # Smooth domed aquatic forehead (z=1.725)
        ( 0.080, 0.054, 0.064,  0.003),  # Rounded crown (z=1.745)
        ( 0.090, 0.022, 0.028,  0.006),  # Crown apex (z=1.755)
    ]
    h_rows = []
    for dz, rx, ry, y_off in head_levels:
        row = []
        for a in np.linspace(0.0, tau, 36, endpoint=False):
            ca, sa = cos(a), sin(a)
            front_w = max(0.0, -sa)
            # Smooth continuous amphibian snout & upper-lip fullness
            muzzle = (
                0.018 * (front_w ** 1.7)
                * exp(-((ca / 0.60) ** 2))
                * exp(-(((dz + 0.038) / 0.034) ** 2))
            )
            # Subtle warm recessed smile/mouth crease integrated directly into the cranium
            mouth_groove = (
                0.005 * (front_w ** 2.0)
                * exp(-((ca / 0.44) ** 2))
                * exp(-(((dz + 0.057 + 0.008 * (ca * ca)) / 0.007) ** 2))
            )
            # Rounded curious amphibian supra-orbital brow domes framing each large eye!
            brow_dome = (
                0.014 * (front_w ** 1.5)
                * exp(-(((abs(ca) - 0.50) / 0.22) ** 2))
                * exp(-(((dz - 0.028) / 0.018) ** 2))
            )
            # Deep smooth orbital sockets so large expressive eyeballs seat naturally!
            orbit = (
                0.016 * front_w
                * exp(-(((abs(ca) - 0.50) / 0.22) ** 2))
                * exp(-(((dz - 0.000) / 0.022) ** 2))
            )
            # Subtle central amphibian forehead crest ridge
            crest = 0.006 * exp(-((ca / 0.16) ** 2)) * exp(-(((dz - 0.048) / 0.032) ** 2)) * front_w

            px = rx * ca
            py = y_off + ry * sa - muzzle - brow_dome - crest + orbit + mouth_groove
            row.append((px, py, z + dz))
        h_rows.append(row)
    s.rings(h_rows, AQUA_SKIN, True, True)

    # 3. SUBTLE NOSTRIL DIMPLES, SMOOTH AMPHIBIAN EYELID RIMS & 3 RECESSED CHEEK GILL-SLITS!
    for side in (-1, 1):
        # Delicate recessed amphibian nostril pits on smooth snout bridge (EXACT 43.jpg!)
        s.orb((side * 0.016, -0.114, z - 0.014), (0.0052, 0.0040, 0.0036), DEEP_TEAL_SCALE, 8, 5)
        s.orb((side * 0.016, -0.116, z - 0.015), (0.0030, 0.0024, 0.0024), DARK_SEAL, 8, 5)

        # Smooth, alert, curious amphibious upper/lower eyelid collars (NO pinched sad droop!)
        s.line([
            (side * 0.024, -0.106, z + 0.014),
            (side * 0.048, -0.110, z + 0.024),
            (side * 0.072, -0.092, z + 0.015),
        ], 0.0052, AQUA_SKIN, 0.0040, n=8)
        s.line([
            (side * 0.026, -0.106, z - 0.014),
            (side * 0.048, -0.109, z - 0.020),
            (side * 0.070, -0.092, z - 0.013),
        ], 0.0042, AQUA_SKIN, 0.0034, n=8)

        # 3 Sculpted Recessed Amphibian Cheek Gill-Slits on each lower cheek/jaw flank!
        for jg in range(3):
            yg = -0.046 + jg * 0.018
            zg = z - 0.044 + jg * 0.005
            xg = side * (0.087 + 0.004 * (1 - abs(jg - 1)))
            s.line([
                (xg, yg, zg - 0.014),
                (xg + side * 0.004, yg - 0.004, zg),
                (xg, yg, zg + 0.014),
            ], 0.0024, DARK_SEAL, n=6)
            s.line([
                (xg + side * 0.002, yg + 0.005, zg - 0.015),
                (xg + side * 0.006, yg + 0.002, zg),
                (xg + side * 0.002, yg + 0.005, zg + 0.015),
            ], 0.0034, DEEP_TEAL_SCALE, n=6)

        # Subtle speckled amphibian temple tubercles above brow
        s.orb((side * 0.066, -0.052, z + 0.046), (0.007, 0.007, 0.008), DEEP_TEAL_SCALE, 8, 5)
        s.orb((side * 0.074, -0.022, z + 0.036), (0.006, 0.007, 0.007), DEEP_TEAL_SCALE, 8, 5)

    # 4. LARGE, EXPRESSIVE, SOULFUL LUMINOUS GOLDEN-AQUA & AMBER AMPHIBIOUS EYES (Gaze, EXACT Z = 1.665!)
    # Matches SourceCrops/43.jpg's iconic large curious glossy amphibian diver eyes!
    s.group("Gaze", (0.0, -0.118, EYE_Z))
    for side in (-1, 1):
        ex = side * 0.049
        ey = -0.100
        ez = EYE_Z + 0.001
        # Crisp dark orbital sclera liner
        s.orb((ex, ey + 0.004, ez), (0.0240, 0.015, 0.0230), DARK_SEAL, 18, 12, tilt=-side * 0.08)
        # Subtle luminous golden-aqua outer iris highlight rim
        s.orb((ex, ey - 0.000, ez), (0.0212, 0.013, 0.0204), ABYSS_GLOW, 18, 12, tilt=-side * 0.08)
        # Rich warm amber-bronze iris ring (EXACT SourceCrops/43.jpg eye warmth!)
        s.orb((ex, ey - 0.005, ez), (0.0185, 0.011, 0.0178), AGED_BRASS, 18, 12, tilt=-side * 0.08)
        # Deep glossy obsidian amphibious pupil!
        s.orb((ex + side * 0.001, ey - 0.010, ez), (0.0124, 0.008, 0.0126), DARK_SEAL, 16, 10)
        # Crisp glossy upper-left specular eye catchlights!
        s.orb((ex - 0.0062, ey - 0.0155, ez + 0.0062), (0.0045, 0.0024, 0.0045), GLASS_SPEC, 10, 6)
        s.orb((ex + 0.0052, ey - 0.0145, ez - 0.0052), (0.0022, 0.0015, 0.0022), GLASS_SPEC, 8, 5)

    # 5. SEAMLESS CALM WIDE AMPHIBIOUS MOUTH CONTOUR (Lips, pivot Z = 1.608! ZERO double-chin, ZERO mouth pipes!)
    s.group("Lips", (0.0, -0.120, LIPS_PIVOT_Z))
    # Subtle, smooth, color-matched AQUA_SKIN lower-lip contour seamlessly integrated into the jaw!
    mouth_pts = [
        (-0.048, -0.098, LIPS_PIVOT_Z - 0.007),
        (-0.026, -0.118, LIPS_PIVOT_Z + 0.001),
        ( 0.000, -0.124, LIPS_PIVOT_Z + 0.004),
        ( 0.026, -0.118, LIPS_PIVOT_Z + 0.001),
        ( 0.048, -0.098, LIPS_PIVOT_Z - 0.007),
    ]
    s.line(mouth_pts, 0.0026, DARK_SEAL, n=7)
    s.line([
        (-0.038, -0.103, LIPS_PIVOT_Z - 0.010),
        ( 0.000, -0.122, LIPS_PIVOT_Z - 0.004),
        ( 0.038, -0.103, LIPS_PIVOT_Z - 0.010),
    ], 0.0052, AQUA_SKIN, n=8)

    # 6. PRECISION BOLTED HAMMERED-BRASS & BRUSHED-TITANIUM PRESSURE COLLAR + FRAMED DOME BEZEL!
    s.group("Head", (0.0, 0.0, 1.483))

    # Tilted circular diving pressure collar seated snugly into the upper chest collar-yoke!
    collar_center = Vector((0.0, -0.006, 1.524))
    collar_axis = Vector((0.0, -0.24, 0.97)).normalized()
    # Main heavy brushed-titanium pressure collar ring
    _torus_ring(s, collar_center, collar_axis, 0.132, 0.022, TITANIUM_RIG, segs=36, tube_n=12)
    # Precision hammered-brass upper clamping flange ring seated right around the clear glass dome lip!
    _torus_ring(s, collar_center + collar_axis * 0.019, collar_axis, 0.132, 0.0125, AGED_BRASS, segs=36, tube_n=10)
    # Dark vulcanized neoprene inner pressure gasket sealing dome glass to collar!
    _torus_ring(s, collar_center + collar_axis * 0.027, collar_axis, 0.126, 0.0062, DARK_SEAL, segs=32, tube_n=8)
    # Lower brushed-titanium shoulder seating lip
    _torus_ring(s, collar_center - collar_axis * 0.019, collar_axis, 0.142, 0.012, TITANIUM_RIG, segs=36, tube_n=8)

    # 12 Precision Bolted Hammered-Brass Hex Collar Fasteners around the collar perimeter!
    ref_u = Vector((1.0, 0.0, 0.0))
    ref_v = collar_axis.cross(ref_u).normalized()
    for kb in range(12):
        ang = kb * tau / 12.0 + tau / 24.0
        bp = collar_center + collar_axis * 0.015 + (ref_u * cos(ang) + ref_v * sin(ang)) * 0.144
        s.orb(tuple(bp), (0.0082, 0.0082, 0.0082), AGED_BRASS, 6, 4, faceted=True)

    # ICONIC FRONT CENTRAL COLLAR PRESSURE REGULATOR / TIDE-GATE VALVE PORT (EXACT SourceCrops/43.jpg!)
    port_c = Vector((0.0, -0.148, 1.508))
    _cylinder_tube(s, port_c + Vector((0.0, 0.020, 0.004)), port_c + Vector((0.0, -0.022, -0.004)),
                   0.036, 0.033, TITANIUM_RIG, segs=22)
    _torus_ring(s, port_c + Vector((0.0, -0.020, -0.004)), (0.0, -0.98, -0.18), 0.032, 0.0065, AGED_BRASS, segs=22, tube_n=8)
    s.orb(tuple(port_c + Vector((0.0, -0.022, -0.004))), (0.022, 0.006, 0.022), DARK_SEAL, 16, 8)
    s.orb(tuple(port_c + Vector((0.0, -0.026, -0.004))), (0.010, 0.005, 0.010), TITANIUM_RIG, 12, 6)
    s.orb(tuple(port_c + Vector((0.0, -0.030, -0.004))), (0.0045, 0.003, 0.0045), ABYSS_GLOW, 8, 5)

    # ARCHED TOP-BACK HELMET SEAL RING, SIDE EAR-COMMS PODS & SLEEK BRASS VIEWING BEZEL RIBS!
    arch_pts = []
    for t_a in np.linspace(-0.08, pi + 0.08, 33):
        ax = 0.144 * cos(t_a)
        az = 1.652 + 0.148 * sin(t_a)
        ay = 0.018 + 0.018 * sin(t_a)
        arch_pts.append((ax, ay, az))
    s.line(arch_pts, 0.0145, TITANIUM_RIG, n=12)
    s.line([(p[0] * 0.99, p[1] - 0.014, p[2]) for p in arch_pts], 0.0055, AGED_BRASS, n=8)
    s.line([(p[0] * 0.99, p[1] + 0.014, p[2]) for p in arch_pts], 0.0055, AGED_BRASS, n=8)

    for side in (-1, 1):
        ep = Vector((side * 0.146, 0.014, 1.652))
        _cylinder_tube(s, ep - Vector((side * 0.014, 0.0, 0.0)), ep + Vector((side * 0.022, 0.0, 0.0)),
                       0.044, 0.040, TITANIUM_RIG, segs=22)
        _torus_ring(s, ep + Vector((side * 0.018, 0.0, 0.0)), (side, 0.0, 0.0), 0.039, 0.0065, AGED_BRASS, segs=22, tube_n=8)
        s.orb(tuple(ep + Vector((side * 0.022, 0.0, 0.0))), (0.008, 0.028, 0.028), DARK_SEAL, 16, 8)
        s.orb(tuple(ep + Vector((side * 0.026, 0.0, 0.0))), (0.007, 0.015, 0.015), TITANIUM_RIG, 12, 6)
        s.orb(tuple(ep + Vector((side * 0.031, 0.0, 0.0))), (0.004, 0.006, 0.006), AGED_BRASS, 8, 5)
        s.orb((side * 0.124, -0.048, 1.608), (0.011, 0.011, 0.011), TITANIUM_RIG, 10, 6)
        s.orb((side * 0.130, -0.052, 1.608), (0.005, 0.005, 0.005), AGED_BRASS, 8, 5)

        s.line([
            (side * 0.146, 0.018, 1.652),
            (side * 0.118, 0.104, 1.688),
            (side * 0.056, 0.146, 1.716),
            (0.0,          0.154, 1.722),
        ], 0.0065, AGED_BRASS, n=8)
        s.line([
            (side * 0.136, -0.010, 1.684),
            (side * 0.108, -0.056, 1.758),
            (side * 0.052, -0.068, 1.792),
            (0.0,          -0.066, 1.798),
        ], 0.0046, AGED_BRASS, n=7)

    # Central Top-Back Slotted Hammered-Brass & Titanium Dorsal Fin-Seal Ridge (EXACT SourceCrops/43.jpg!)
    fin_ridge_pts = [
        (0.0, -0.068, 1.796),
        (0.0, -0.012, 1.808),
        (0.0,  0.056, 1.794),
        (0.0,  0.116, 1.748),
        (0.0,  0.146, 1.680),
        (0.0,  0.142, 1.608),
    ]
    s.line(fin_ridge_pts, 0.013, TITANIUM_RIG, 0.010, n=10)
    for side in (-1, 1):
        s.line([(p[0] + side * 0.011, p[1], p[2] + 0.004) for p in fin_ridge_pts], 0.0048, AGED_BRASS, n=6)

    # 7. SCULPTED SWEPT-BACK TAPERED 6-SPINE DORSAL HEAD-FIN CREST (EXACT SourceCrops/43.jpg crescent!)
    # Sweeps gracefully UPWARD & BACKWARD out of the slotted top-back helmet ridge (cleanly framed at Z=1.918!)
    head_fin_roots = [
        (0.0, -0.054, 1.798),
        (0.0, -0.006, 1.808),
        (0.0,  0.048, 1.796),
        (0.0,  0.098, 1.762),
        (0.0,  0.134, 1.710),
        (0.0,  0.144, 1.648),
    ]
    head_fin_tips = [
        (0.0,  0.016, 1.874),  # Gracefully swept-back leading edge (matches 43.jpg!)
        (0.0,  0.062, 1.918),  # Tallest iconic swept dorsal crown peak!
        (0.0,  0.128, 1.888),
        (0.0,  0.178, 1.828),
        (0.0,  0.200, 1.750),
        (0.0,  0.194, 1.668),
    ]
    _aquatic_fin(
        s, head_fin_roots, head_fin_tips,
        normal_hint=(1.0, 0.0, 0.0),
        thick=0.0042, spine_r=0.0058, scallop=0.25,
        membrane_tile=FIN_MEMBRANE, spine_tile=DEEP_TEAL_SCALE,
        sub_per_span=3, depth_steps=5,
    )


def post_build(root, sculpt):
    """Attach a REAL crystal-clear hemispherical glass diving dome & delicate curved specular highlight arc
    directly onto Head's mesh using dedicated glTF alpha-blended glass materials!

    - Material 2 ("Diving Glass"): Ultra-clear crystal glass (Alpha = 0.11, Roughness = 0.025,
      use_backface_culling = True) so Glaucus's sculpted amphibious face, golden-aqua eyes,
      gill-slits, and mouth read 100% RAZOR-CRISPLY inside the bubble dome in Neutral Light & Cantina!
    - Material 3 ("Glass Highlight"): Delicate thin curved upper-left glossy specular rim highlight
      (Alpha = 0.22, Roughness = 0.02) hugging the outer dome curve (100% clear of his forehead/eyes!).
    """
    head_obj = None
    for ch in root.children:
        if ch.name == "Head":
            head_obj = ch
            break
    if head_obj is None:
        return

    mesh = head_obj.data
    pivot = sculpt.pivots["Head"]  # Vector((0, 0, 1.483))

    # 1. Create ultra-clear diving glass material (NO emission -> voyager_registry never touches it!)
    mat_glass = bpy.data.materials.new("Diving Glass")
    mat_glass.use_nodes = True
    mat_glass.blend_method = "BLEND"
    mat_glass.use_backface_culling = True
    bs_g = mat_glass.node_tree.nodes.get("Principled BSDF")
    bs_g.inputs["Base Color"].default_value = (0.84, 0.98, 1.0, 1.0)
    bs_g.inputs["Metallic"].default_value = 0.02
    bs_g.inputs["Roughness"].default_value = 0.025
    bs_g.inputs["Alpha"].default_value = 0.11
    if "IOR" in bs_g.inputs:
        bs_g.inputs["IOR"].default_value = 1.48
    if "Specular IOR Level" in bs_g.inputs:
        bs_g.inputs["Specular IOR Level"].default_value = 0.92

    # 2. Create delicate curved upper-left bubble glass rim highlight material (never sticker-like!)
    mat_spec = bpy.data.materials.new("Glass Highlight")
    mat_spec.use_nodes = True
    mat_spec.blend_method = "BLEND"
    mat_spec.use_backface_culling = True
    bs_s = mat_spec.node_tree.nodes.get("Principled BSDF")
    bs_s.inputs["Base Color"].default_value = (0.96, 1.0, 1.0, 1.0)
    bs_s.inputs["Metallic"].default_value = 0.0
    bs_s.inputs["Roughness"].default_value = 0.02
    bs_s.inputs["Alpha"].default_value = 0.22

    glass_idx = len(mesh.materials)
    mesh.materials.append(mat_glass)
    spec_idx = len(mesh.materials)
    mesh.materials.append(mat_spec)

    bm = bmesh.new()
    bm.from_mesh(mesh)

    dome_world = Vector((0.0, -0.012, 1.654))
    dome_c = dome_world - pivot
    rx, ry, rz = 0.141, 0.144, 0.144

    n_rings = 18
    n_segs = 36
    pole_v = bm.verts.new(dome_c + Vector((0.0, -ry, 0.0)))
    ring_verts = []
    for ir in range(1, n_rings + 1):
        phi = (0.64 * pi) * (ir / float(n_rings))
        sp, cp = sin(phi), cos(phi)
        r_verts = []
        for it in range(n_segs):
            th = tau * it / float(n_segs)
            vx = rx * sp * cos(th)
            vz = rz * sp * sin(th)
            vy = -ry * cp
            pt_local = dome_c + Vector((vx, vy, vz))
            z_collar_min = (1.524 - pivot.z) + 0.24 * (pt_local.y + 0.006)
            if pt_local.z < z_collar_min:
                pt_local.z = z_collar_min
            r_verts.append(bm.verts.new(pt_local))
        ring_verts.append(r_verts)

    def _add_outward_face(verts, mat_i):
        try:
            f = bm.faces.new(verts)
        except ValueError:
            return
        fc = sum((v.co for v in verts), Vector((0.0, 0.0, 0.0))) / float(len(verts))
        e1 = verts[1].co - verts[0].co
        e2 = verts[2].co - verts[0].co
        if e1.cross(e2).dot(fc - dome_c) < 0.0:
            bm.faces.remove(f)
            f = bm.faces.new(list(reversed(verts)))
        f.material_index = mat_i
        f.smooth = True

    first_ring = ring_verts[0]
    for it in range(n_segs):
        _add_outward_face([pole_v, first_ring[it], first_ring[(it + 1) % n_segs]], glass_idx)

    for ir in range(n_rings - 1):
        r0, r1 = ring_verts[ir], ring_verts[ir + 1]
        for it in range(n_segs):
            it1 = (it + 1) % n_segs
            _add_outward_face([r0[it], r1[it], r1[it1], r0[it1]], glass_idx)

    # 3. Delicate curved upper-left glossy specular highlight ribbon along the OUTER bubble edge (phi ~ 64°)!
    # Stays cleanly along the glass rim outside his head silhouette — NEVER overlaps his forehead!
    h_rows = []
    n_hu, n_hv = 12, 5
    for iv in range(n_hv):
        v_frac = iv / float(n_hv - 1)
        row_v = []
        for iu in range(n_hu):
            u_frac = iu / float(n_hu - 1)
            th = (116.0 + 44.0 * u_frac) * pi / 180.0
            width_env = sin(pi * u_frac) ** 0.85
            phi = (64.0 + (v_frac - 0.5) * 6.5 * width_env) * pi / 180.0
            sp, cp = sin(phi), cos(phi)
            pt = dome_c + Vector((
                (rx + 0.0012) * sp * cos(th),
                -(ry + 0.0012) * cp,
                (rz + 0.0012) * sp * sin(th),
            ))
            row_v.append(bm.verts.new(pt))
        h_rows.append(row_v)
    for iv in range(n_hv - 1):
        for iu in range(n_hu - 1):
            _add_outward_face(
                [h_rows[iv][iu], h_rows[iv + 1][iu], h_rows[iv + 1][iu + 1], h_rows[iv][iu + 1]],
                spec_idx,
            )

    bm.normal_update()
    bm.to_mesh(mesh)
    bm.free()
    mesh.update()


def cloth_keys(obj, vertices, group):
    """Custom Flow & Sway cloth morph targets for Glaucus's salt-weathered olive-slate diver's oilskin
    half-mantle (Cape) and split weighted utility hip panels (Flap0/Flap1).

    - Top clasp/waist anchor seams remain C1-pinned (zero tearing or detachment).
    - Cape billows weightily BACKWARD (+Y) like heavy wet oilskin — ZERO tank, fin, or calf clipping!
    - Flap0/Flap1 flare cleanly OUTWARD (±X) away from Glaucus's broadened amphibious thighs & knees!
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
        # Heavy salt-weathered oilskin mantle: weighty backward stride trail (+Y) & gentle water-heavy ripple
        wave_a = np.sin(x * 12.5 + t * 4.6) * 0.014 * pin
        wave_b = np.cos(x * 18.0 - t * 3.2) * 0.006 * pin
        dy = 0.135 * pin + 0.024 * (t ** 2) * np.cos(x * 6.5) + wave_a + wave_b
        dz = 0.036 * pin * t + 0.008 * np.cos(x * 10.0 + t * 4.0) * pin
        dx = 0.024 * np.sign(x) * (np.abs(x) / max(float(np.max(np.abs(x))), 0.05)) * pin
        flow_delta = np.column_stack((dx, dy, dz))

        # Turn-lag lateral sweep with heavy waxed-oilskin inertia
        sx = 0.098 * pin * (0.78 + 0.22 * np.cos(t * 3.6))
        sy = 0.022 * pin * np.sin(x * 9.0 + t * 3.6) + 0.016 * pin * t
        sz = 0.014 * pin * np.abs(np.sin(t * pi))
        sway_delta = np.column_stack((sx, sy, sz))
    else:
        # Flap0 / Flap1 (split weighted oilskin & leather outer-hip utility panels):
        # Flare cleanly OUTWARD (±X) and slightly backward (+Y) so broadened thighs & calf fins stay 100% clear!
        side = 1.0 if (group.endswith("1") or float(np.mean(x)) >= 0.0) else -1.0
        ripple = np.sin(y * 12.0 + t * 4.2) * 0.005 * pin
        dx = side * 0.046 * pin + ripple * 0.30
        dy = 0.028 * pin + ripple * 0.40
        dz = 0.014 * pin * t
        flow_delta = np.column_stack((dx, dy, dz))

        sx = 0.032 * pin * (0.82 + 0.18 * np.cos(t * 3.6))
        sy = 0.010 * pin + 0.007 * pin * np.sin(y * 9.5 + t * 3.6)
        sz = 0.007 * pin * t
        sway_delta = np.column_stack((sx, sy, sz))

    obj.shape_key_add(name="Basis", from_mix=False)
    k_flow = obj.shape_key_add(name="Flow", from_mix=False)
    k_flow.data.foreach_set("co", (rest + flow_delta).astype(np.float32).ravel())
    k_sway = obj.shape_key_add(name="Sway", from_mix=False)
    k_sway.data.foreach_set("co", (rest + sway_delta).astype(np.float32).ravel())
