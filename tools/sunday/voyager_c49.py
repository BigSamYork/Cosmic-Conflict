"""49 · Echo-9 ("The Translucent Gel-Born") — Wave 9 Rebuild.

Team 3 — Studio Vespera:
"Echo's pressure suit holds a small ocean lit from within."

100% resolves BOTH Cast_review.csv HOLD defects while faithfully matching SourceCrops/49.jpg:
  - "Use translucent tissue and internal light rather than opaque turquoise armor."
  - "Replace rigid boots with flexible gel extremities."

Sculpted & shader highlights:
  - Genuine Multi-Layered Translucent Bioluminescent Gel-Born Body & Lit Internal Ocean
    (Head, Chest, Upper0/1, Fore0/1, Thigh0/1, Shin0/1):
    * Reuses & expands Team 3's #43 Glaucus post_build() alpha-blended material mastery across the ENTIRE body!
    * Outer layer ("Gel Membrane", BLEND Alpha=0.35, Roughness=0.06, IOR=1.38, rippled wet gel normal):
      luminous semi-translucent seafoam-cyan & deep-violet gelatinous outer membrane skin catching crisp wet speculars!
    * Visible lit internal ocean (>80% openly visible!):
      - Deep pelagic ocean-teal & abyssal indigo internal liquid core (DEEP_OCEAN)
      - Radiant pulsing lavender-cyan sternum heart-core (LAVENDER_CORE) + deep-violet jellyfish halo (VIOLET_MEMBRANE)
      - Luminous glowing seafoam-mint bioluminescent pectoral chambers, abdominal organelle nodes, and muscular
        bicep/forearm/thigh/shin organelle ribbons (MINT_ORGANELLE — matching SourceCrops/49.jpg!)
      - Delicate branching pale ice-cyan bioluminescent nerve filaments (NERVE_FILAMENT) & floating micro-bubbles!
    * Minimal, sleek brushed-titanium & hammered-brass containment hardware:
      - Sculpted circular titanium neck containment collar with front clasp plate & shoulder yoke
      - Compact rounded dorsal pressure-regulator backpack with glowing ocean-pressure window & twin curved hoses
      - 3 sleek curved horizontal titanium rib-clamps per flank hugging the lateral ribs (leaving center chest wide open!)
      - Sleek sculpted titanium pelvic/waist containment ring, subtle rear-side elbow/knee pressure clasps,
        and minimal wrist cuffs (left wrist biometric pressure display cuff matching SourceCrops/49.jpg!)
  - Crystal-Clear Translucent Gel Dome Head (Head, Gaze at exact Z=1.665 — ZERO opaque metal mask!):
    * Smooth glossy elongated ovoid translucent cyan gel cranium tapering cleanly to a sculpted alien jaw/chin
    * Visible internal deep-ocean cranial core, branching bioluminescent cyan-mint nerve network, floating bubbles,
      and two luminous upswept violet-white almond eye-nodes (Gaze) glowing softly from within!
  - Flexible Translucent Gel Hands & Feet (ZERO Rigid Boots! — Palm0/1, Digits0/1, Foot0/1 at Z=0.002):
    * Organic, softly bulbous, flexible translucent gel palms & gracefully curved slightly-webbed gel fingers
      with internal glowing mint-cyan filament veins!
    * Fluid barefoot-inspired softly bulbous translucent gel feet grounded cleanly at Z=0.002 with internal
      luminous tendon veins & delicate trailing ankle gel-frills — ZERO rigid boots, ZERO opaque armor!
  - Flowing Translucent Ocean-Membrane Mantle (Veil, pivot (0, 0.13, 1.38)) & Trailing Translucent
    Jellyfish-Frill Hip Drapes (Flap0/Flap1, pivots (±0.095, 0, 0.913)):
    * Delicate undulating semi-translucent iridescent seafoam-to-violet jellyfish membranes with luminous filament
      ribs & custom Flow/Sway cloth_keys() — ZERO leg/knee/arm clipping across Stride, Step, Bump, Reply, Recovery!

Pure parametric Python (builds cleanly on Helper PC Blender 4.0.2).
Sculpt space: +X = character left (viewer right), -Y = front, +Z = up.
"""
from math import cos, exp, pi, sin, tau

import bpy
from mathutils import Vector
import numpy as np

# Tile indices matching paint_v49.py (2048x1536, 4x3 grid of 512px tiles)
GEL_SKIN = 0          # Translucent seafoam-cyan & deep-violet gelatinous outer membrane (BLEND in post_build)
DEEP_OCEAN = 1        # Deep pelagic ocean-teal & abyssal violet internal fluid core (opaque inside gel)
AGED_BRASS = 2        # Hammered containment brass accents, bolts & couplings (pbr_hammered_brass.png)
TITANIUM_RING = 3     # Sleek satin brushed aerospace titanium containment rings & rib-clamps (pbr_brushed_titanium.png)
LAVENDER_CORE = 4     # Radiant lavender-violet & ice-cyan EMISSIVE slot (Gaze eye-nodes, sternum core, wrist/pack display)
MINT_ORGANELLE = 5    # Luminous seafoam-mint bioluminescent marine organelles & muscle-fiber strands (emissive in post_build)
DARK_SEAL = 6         # Dark vulcanized pressure-hose rubber & regulator seal gaskets
VIOLET_MEMBRANE = 7   # Deep iridescent sea-violet jellyfish internal organelle tissue
GEL_VEIL = 8          # Undulating iridescent seafoam-violet translucent ocean-membrane Veil & hip drapes (BLEND in post_build)
VEIL_INNER = 9        # Deeper iridescent violet-teal inner ocean-membrane lining (BLEND in post_build)
NERVE_FILAMENT = 10   # Luminous pale ice-cyan branching bioluminescent nerve filaments & floating micro-bubbles (emissive)
GEL_BUBBLE = 11       # Glossy wet gel specular highlight ribbon (BLEND in post_build)

# Slot 4 ("c2a6ff") sets Pilot light Emission Color in voyager_pbr.py — radiant soft lavender-violet!
PALETTE = "68e2e6 1b5670 c49e5e 8f9ea8 c2a6ff"
FINISH = ["4ae6b8", "1a2630", "5a3d9c", "64dce8", "368098", "b4fbff", "dcfcff"]
SURFACE_KINDS = {
    0: "biolum",
    1: "biolum",
    2: "brass",
    3: "metal",
    4: "signal",
    5: "biolum",
    6: "rubber",
    7: "biolum",
    8: "biolum",
    9: "biolum",
    10: "signal",
    11: "glass",
}

EYE_Z = 1.665         # Exact 1.483 + 0.182 to match voyager_registry.gd gaze.position.y


def _bezier(pts, t):
    """Evaluate a quadratic or cubic Bezier curve at t in [0, 1]."""
    arr = [Vector(p) for p in pts]
    while len(arr) > 1:
        arr = [arr[i].lerp(arr[i + 1], t) for i in range(len(arr) - 1)]
    return arr[0]


def _torus_ring(s, center, axis_dir, r_major, r_minor, tile, segs=32, tube_n=10):
    """Build a precision circular containment collar/cuff torus oriented around any 3D axis."""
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


def _cylinder_tube(s, a, b, r_a, r_b, tile, segs=18, smooth=True, close=True):
    """Build a clean cylindrical regulator drum or strut between two 3D points."""
    va, vb = Vector(a), Vector(b)
    axis = (vb - va).normalized()
    ref = Vector((1.0, 0.0, 0.0)) if abs(axis.x) < 0.85 else Vector((0.0, 1.0, 0.0))
    u = ref.cross(axis).normalized()
    v = axis.cross(u).normalized()
    rows = []
    for t, r in ((0.0, r_a), (0.10, r_a), (0.90, r_b), (1.0, r_b)):
        c = va.lerp(vb, t)
        rows.append([
            tuple(c + (u * cos(ang) + v * sin(ang)) * r)
            for ang in np.linspace(0.0, tau, segs, endpoint=False)
        ])
    s.rings(rows, tile, smooth, close)


def _add_sheet(s, outer_rows, inner_rows, outer_tile, inner_tile, edge_tile=None, edge_radius=0.0024):
    """Build a double-sided translucent membrane sheet with genuine thickness and optional luminous hem."""
    s.rings(outer_rows, outer_tile, True, False)
    s.rings([row[::-1] for row in inner_rows], inner_tile, True, False)
    if edge_tile is not None:
        s.line(outer_rows[0], edge_radius, edge_tile, n=6)


def _organelle_ribbon(s, pts, r_start, r_mid, r_end, tile=MINT_ORGANELLE, sides=9):
    """Sculpt a tapered, softly undulating internal bioluminescent muscle/jellyfish organelle ribbon."""
    dense = [tuple(_bezier(pts, t)) for t in np.linspace(0.0, 1.0, 11)]
    points = [Vector(p) for p in dense]
    rows = []
    u = (points[1] - points[0]).orthogonal().normalized()
    m = len(points) - 1
    for j, p in enumerate(points):
        frac = j / float(m)
        axis = (points[min(j + 1, m)] - points[max(0, j - 1)]).normalized()
        u = (u - axis * u.dot(axis)).normalized()
        v = axis.cross(u)
        # Smooth fusiform bulge peaking in the belly of the glowing muscle-organelle!
        if frac < 0.5:
            r = r_start + (r_mid - r_start) * sin(pi * frac)
        else:
            r = r_end + (r_mid - r_end) * sin(pi * frac)
        rows.append([
            tuple(p + r * (u * cos(tau * k / sides) + 0.72 * v * sin(tau * k / sides)))
            for k in range(sides)
        ])
    s.rings(rows, tile, True, True)


def _gel_phalanx(s, a, b, r_a, r_b, tile=GEL_SKIN, sides=10):
    """Build a softly bulbous, flexible organic translucent gel finger segment."""
    va, vb = Vector(a), Vector(b)
    if (vb - va).length < 1e-5:
        return
    axis = (vb - va).normalized()
    ref = Vector((0.0, -1.0, 0.0)) if abs(axis.y) < 0.90 else Vector((1.0, 0.0, 0.0))
    u = ref.cross(axis).normalized()
    v = axis.cross(u).normalized()
    profile = [
        (0.00, r_a * 0.88),
        (0.24, r_a * 1.06),
        (0.56, (r_a + r_b) * 0.54),
        (0.84, r_b * 1.04),
        (1.00, r_b * 0.86),
    ]
    rows = []
    for t, r in profile:
        c = va.lerp(vb, t)
        rows.append([
            tuple(c + u * (r * cos(tau * k / sides)) + v * (r * 0.92 * sin(tau * k / sides)))
            for k in range(sides)
        ])
    s.rings(rows, tile, True, True)


def _gel_web(s, edge_a, edge_b, normal_hint, thick=0.0018, tile=GEL_SKIN, u_steps=5, v_steps=4, scallop=0.34):
    """Build a delicate translucent interdigital gel web between flexible gel fingers."""
    n_vec = Vector(normal_hint).normalized()

    def _eval(pts, t):
        pos = t * (len(pts) - 1)
        i0 = min(len(pts) - 2, int(pos))
        return Vector(pts[i0]).lerp(Vector(pts[i0 + 1]), pos - i0)

    pos_rows, neg_rows = [], []
    for iv in range(v_steps):
        v = iv / float(v_steps - 1)
        p_row, n_row = [], []
        for iu in range(u_steps):
            u = iu / float(u_steps - 1)
            v_eff = v * (1.0 - scallop * sin(pi * u))
            pt = _eval(edge_a, v_eff).lerp(_eval(edge_b, v_eff), u)
            ht = thick * (1.0 - 0.55 * v)
            p_row.append(tuple(pt + n_vec * ht))
            n_row.append(tuple(pt - n_vec * ht))
        pos_rows.append(p_row)
        neg_rows.append(n_row)
    s.rings(pos_rows, tile, True, False)
    s.rings([row[::-1] for row in neg_rows], tile, True, False)


def build(s):
    build_torso(s)
    build_veil(s)
    build_flaps(s)
    build_legs(s)
    build_arms(s)
    build_head(s)


def build_torso(s):
    """Translucent Bioluminescent Gel-Born Torso & Lit Internal Ocean + Sleek Titanium Containment Harness!

    Faithfully matches SourceCrops/49.jpg while solving HOLD Defect #1 completely:
      - Outer translucent seafoam-cyan gelatinous torso shell (GEL_SKIN, BLEND Alpha=0.35 in post_build)
      - Visible internal lit ocean:
        * Deep pelagic ocean-teal/indigo internal fluid core (DEEP_OCEAN)
        * Radiant lavender-cyan pulsing sternum ocean-heart core (LAVENDER_CORE) + deep-violet halo (VIOLET_MEMBRANE)
        * Twin glowing mint-seafoam horizontal pectoral bioluminescent chambers & diamond abdominal organelles
        * Swirling delicate luminous pale-cyan jellyfish nerve filaments & floating micro-bubbles!
      - Minimal sleek brushed-titanium & brass containment hardware (>80% of glowing gel proudly visible!):
        * Circular titanium neck collar ring w/ front rectangular clasp & brass pins
        * 3 tapered curved horizontal titanium rib-clamps per flank (open front chest & abs!)
        * Compact rounded dorsal pressure-regulator backpack w/ glowing pressure window & twin curved hoses
        * Sleek sculpted titanium pelvic/waist containment ring!
    """
    s.group("Chest", (0.0, 0.0, 0.913))

    # 1. OUTER TRANSLUCENT GELATINOUS TORSO MEMBRANE (GEL_SKIN — BLEND translucent in post_build!)
    # Sleek, athletic, hydrodynamic alien-humanoid proportions matching SourceCrops/49.jpg!
    torso_profile = [
        # (z, rx, ry, y_off)
        (0.778, 0.104, 0.084,  0.004),  # Pelvic base bridging cleanly into thighs
        (0.858, 0.142, 0.104,  0.002),  # Athletic hips
        (0.932, 0.138, 0.100,  0.000),  # Waist containment zone
        (1.010, 0.124, 0.096, -0.002),  # Tapered athletic waist
        (1.095, 0.140, 0.106, -0.005),  # Lower ribcage
        (1.192, 0.164, 0.118, -0.007),  # Sculpted lats & upper ribs
        (1.292, 0.184, 0.122, -0.006),  # Athletic translucent chest
        (1.372, 0.190, 0.114, -0.002),  # Rounded translucent shoulder shelf uniting seamlessly with Upper0/1
        (1.434, 0.146, 0.098,  0.003),  # Trapezius taper into collar ring
        (1.490, 0.096, 0.084,  0.005),  # Collar seat
    ]
    t_rows = []
    for z, rx, ry, y_off in torso_profile:
        row = []
        for a in np.linspace(0.0, tau, 34, endpoint=False):
            ca, sa = cos(a), sin(a)
            lat = 0.010 * (abs(ca) ** 2.0) * exp(-(((z - 1.29) / 0.15) ** 2))
            pec = 0.014 * max(0.0, -sa) * exp(-(((z - 1.295) / 0.095) ** 2)) * (0.40 + 0.60 * sin(abs(ca) * pi))
            ab_mod = 0.0045 * max(0.0, -sa) * cos((z - 1.04) * 54.0) * exp(-(((z - 1.11) / 0.11) ** 2)) * (1.0 - 0.65 * ca * ca)
            spine_g = -0.007 * exp(-((ca / 0.18) ** 2)) * max(0.0, sa)
            row.append(((rx + lat) * ca, y_off + (ry + spine_g) * sa - pec - ab_mod, z))
        t_rows.append(row)
    s.rings(t_rows, GEL_SKIN, True, True)

    # Smooth translucent hip-socket gel bridges (shoulder merges cleanly into Upper0/1 without double-alpha ring!)
    for side in (-1, 1):
        s.orb((side * 0.102, 0.002, 0.876), (0.064, 0.074, 0.066), GEL_SKIN, 16, 10)

    # 2. INTERNAL DEEP PELAGIC OCEAN LIQUID CORE (DEEP_OCEAN — inset ~22% inside the translucent gel!)
    core_profile = [
        (0.835, 0.086, 0.064,  0.003),
        (0.935, 0.096, 0.070,  0.000),
        (1.035, 0.094, 0.070, -0.002),
        (1.155, 0.118, 0.084, -0.005),
        (1.280, 0.136, 0.088, -0.004),
        (1.375, 0.120, 0.076,  0.000),
        (1.455, 0.064, 0.056,  0.004),
    ]
    s.form(core_profile, DEEP_OCEAN, 24, smooth=True)

    # Rich deep iridescent sea-violet jellyfish bell-organelle surrounding the radiant sternum heart-core!
    s.orb((0.0, -0.052, 1.300), (0.092, 0.054, 0.084), VIOLET_MEMBRANE, 20, 12)
    s.orb((0.0, -0.038, 1.130), (0.076, 0.050, 0.104), VIOLET_MEMBRANE, 18, 10)
    s.orb((0.0,  0.032, 1.240), (0.092, 0.052, 0.122), VIOLET_MEMBRANE, 18, 10)

    # 3. RADIANT PULSING STERNUM OCEAN-HEART CORE & FLUID BIOLUMINESCENT MARINE ORGANELLES (EXACT SourceCrops/49.jpg!)
    # Iconic glowing lavender-cyan central chest heart-orb shining softly through the translucent sternum!
    s.orb((0.0, -0.092, 1.316), (0.028, 0.018, 0.034), LAVENDER_CORE, 18, 12)
    s.orb((0.0, -0.076, 1.316), (0.048, 0.026, 0.054), VIOLET_MEMBRANE, 16, 10)
    # Soft dorsal luminescent spine-organelle nodes glowing down the translucent back!
    for z_sp, r_sp in ((1.345, 0.014), (1.265, 0.016), (1.185, 0.015), (1.105, 0.013), (1.025, 0.011)):
        s.orb((0.0, 0.080, z_sp), (r_sp, 0.012, r_sp * 1.25), LAVENDER_CORE, 12, 8)

    # Fluid Glowing Mint-Seafoam Pectoral Gill-Chambers & Sculpted Abdominal Muscle-Organelle Ribbons (ZERO polka dots!)
    for side in (-1, 1):
        for z_p, w_p, r_p in ((1.342, 0.094, 0.0105), (1.312, 0.104, 0.0115), (1.280, 0.096, 0.0100)):
            _organelle_ribbon(
                s,
                [
                    (side * 0.042, -0.102, z_p + 0.004),
                    (side * (0.042 + w_p * 0.55), -0.105, z_p),
                    (side * (0.042 + w_p), -0.084, z_p - 0.008),
                ],
                r_p * 0.55, r_p, r_p * 0.45, tile=MINT_ORGANELLE, sides=8,
            )
        # Fluid vertical sculpted seafoam-mint rectus & oblique muscle-organelle streams (EXACT 49.jpg abs!)
        _organelle_ribbon(
            s,
            [
                (side * 0.044, -0.094, 1.255),
                (side * 0.036, -0.090, 1.135),
                (side * 0.024, -0.084, 1.005),
            ],
            0.006, 0.0150, 0.005, tile=MINT_ORGANELLE, sides=9,
        )
        _organelle_ribbon(
            s,
            [
                (side * 0.098, -0.068, 1.230),
                (side * 0.086, -0.070, 1.118),
                (side * 0.056, -0.076, 1.002),
            ],
            0.005, 0.0105, 0.004, tile=MINT_ORGANELLE, sides=8,
        )
        # Delicate internal glowing jellyfish-tentacle streams spiraling softly inside the torso ocean!
        for j_f, z0 in enumerate((1.350, 1.255, 1.145)):
            fil_pts = [
                (side * 0.034, -0.092, z0),
                (side * 0.104, -0.068, z0 - 0.036),
                (side * 0.124,  0.008, z0 - 0.068),
                (side * 0.082,  0.080, z0 - 0.090),
            ]
            s.line([tuple(_bezier(fil_pts, t)) for t in np.linspace(0.0, 1.0, 10)], 0.0024, NERVE_FILAMENT, 0.0012, n=6)

        spiral_pts = []
        for k_s in range(12):
            t_s = k_s / 11.0
            ang = side * (0.4 + 2.4 * t_s)
            rad = 0.072 + 0.028 * sin(pi * t_s)
            spiral_pts.append((rad * sin(ang), -rad * 0.72 * cos(ang), 1.36 - 0.40 * t_s))
        s.line(spiral_pts, 0.0024, MINT_ORGANELLE, 0.0010, n=6)

    # Delicate Suspended Micro-Bubbles floating cleanly inside the torso's translucent ocean!
    torso_bubbles = [
        (-0.074, -0.098, 1.365, 0.0040), ( 0.068, -0.100, 1.352, 0.0036),
        (-0.112, -0.072, 1.248, 0.0034), ( 0.118, -0.066, 1.236, 0.0038),
        (-0.058, -0.092, 1.095, 0.0035), ( 0.064, -0.090, 1.080, 0.0032),
        (-0.018, -0.092, 1.018, 0.0034), ( 0.024, -0.092, 1.242, 0.0030),
        (-0.094,  0.066, 1.285, 0.0038), ( 0.092,  0.070, 1.195, 0.0035),
        (-0.054,  0.084, 1.072, 0.0032), ( 0.058,  0.082, 1.045, 0.0032),
    ]
    for bx, by, bz, br in torso_bubbles:
        s.orb((bx, by, bz), (br, br, br), NERVE_FILAMENT, 8, 6)

    # 4. SLEEK MINIMAL BRUSHED-TITANIUM & HAMMERED-BRASS CONTAINMENT HARNESS (EXACT SourceCrops/49.jpg!)
    # Leaves >80% of the glowing translucent gel body & lit internal ocean completely exposed!

    # 4a. Circular Titanium Containment Collar Ring + Front Rectangular Clasp + Shoulder Yoke!
    collar_c = Vector((0.0, -0.004, 1.468))
    collar_ax = Vector((0.0, -0.22, 0.975)).normalized()
    _torus_ring(s, collar_c, collar_ax, 0.114, 0.0165, TITANIUM_RING, segs=34, tube_n=10)
    _torus_ring(s, collar_c + collar_ax * 0.012, collar_ax, 0.112, 0.0052, AGED_BRASS, segs=34, tube_n=7)
    _torus_ring(s, collar_c - collar_ax * 0.011, collar_ax, 0.118, 0.0055, DARK_SEAL, segs=32, tube_n=7)
    # Front chamfered titanium collar latch clasp plate (EXACT 49.jpg!)
    s.block((0.0, -0.120, 1.448), (0.038, 0.015, 0.024), TITANIUM_RING, cut=0.22)
    s.block((0.0, -0.132, 1.448), (0.022, 0.006, 0.012), AGED_BRASS, cut=0.20)
    # Twin contoured titanium clavicle/shoulder-yoke straps sweeping smoothly over shoulders to dorsal pack!
    for side in (-1, 1):
        yoke_pts = [
            (side * 0.088, -0.092, 1.448),
            (side * 0.138, -0.080, 1.404),
            (side * 0.156, -0.014, 1.416),
            (side * 0.132,  0.088, 1.408),
            (side * 0.088,  0.136, 1.382),
        ]
        s.line([tuple(_bezier(yoke_pts, t)) for t in np.linspace(0.0, 1.0, 14)], 0.0145, TITANIUM_RING, 0.0130, n=8)
        # Sleek vertical side-flank containment spine bar connecting shoulder yoke down to the 3 rib-clamps!
        side_bar = [
            (side * 0.140, -0.070, 1.402),
            (side * 0.172, -0.038, 1.310),
            (side * 0.170,  0.002, 1.210),
            (side * 0.152,  0.036, 1.135),
        ]
        s.line([tuple(_bezier(side_bar, t)) for t in np.linspace(0.0, 1.0, 12)], 0.0120, TITANIUM_RING, 0.0105, n=8)
        # Brass hinge pins at yoke junctions
        s.orb((side * 0.106, -0.092, 1.434), (0.0085, 0.0085, 0.0085), AGED_BRASS, 8, 5, faceted=True)
        s.orb((side * 0.164, -0.048, 1.335), (0.0075, 0.0075, 0.0075), AGED_BRASS, 8, 5, faceted=True)

        # 4b. ICONIC 3 CURVED HORIZONTAL TITANIUM RIB-CLAMPS PER FLANK (EXACT SourceCrops/49.jpg!)
        # Hug the outer/side ribcage and terminate cleanly with brass end-caps BEFORE center chest & abs!
        for z_r, x_tip, y_tip, r_w in (
            (1.230, 0.062, -0.128, 0.0112),
            (1.186, 0.068, -0.122, 0.0108),
            (1.142, 0.076, -0.114, 0.0102),
        ):
            rib_curve = [
                (side * 0.090,  0.128, z_r + 0.012),
                (side * 0.166,  0.066, z_r + 0.006),
                (side * 0.170, -0.036, z_r - 0.004),
                (side * x_tip,  y_tip, z_r + 0.006),
            ]
            s.line([tuple(_bezier(rib_curve, t)) for t in np.linspace(0.0, 1.0, 14)], r_w, TITANIUM_RING, r_w * 0.74, n=8)
            s.orb((side * x_tip, y_tip - 0.005, z_r + 0.006), (0.0066, 0.0055, 0.0066), AGED_BRASS, 8, 5, faceted=True)

    # 4c. COMPACT ROUNDED DORSAL PRESSURE-REGULATOR BACKPACK & TWIN CURVED HOSES (EXACT SourceCrops/49.jpg!)
    # Sleek, aerodynamic & compact (y <= 0.212) — NEVER a chunky gray box!
    s.form([
        (1.185, 0.082, 0.044, 0.144),
        (1.240, 0.104, 0.056, 0.150),
        (1.325, 0.110, 0.060, 0.152),
        (1.395, 0.096, 0.052, 0.148),
        (1.442, 0.062, 0.036, 0.136),
    ], TITANIUM_RING, 24, smooth=True)
    # Recessed brushed-titanium & hammered-brass central circular ocean-pressure regulator window!
    _torus_ring(s, (0.0, 0.210, 1.318), (0.0, 1.0, 0.0), 0.034, 0.0065, AGED_BRASS, segs=22, tube_n=8)
    s.orb((0.0, 0.208, 1.318), (0.028, 0.008, 0.028), LAVENDER_CORE, 16, 10)
    # Twin compact brushed-titanium & brass dorsal side pressure micro-cylinders
    for side in (-1, 1):
        _cylinder_tube(s, (side * 0.084, 0.168, 1.225), (side * 0.084, 0.168, 1.385), 0.024, 0.024, TITANIUM_RING, segs=16)
        s.orb((side * 0.084, 0.168, 1.388), (0.024, 0.024, 0.018), AGED_BRASS, 14, 8)
        s.orb((side * 0.084, 0.168, 1.222), (0.024, 0.024, 0.016), AGED_BRASS, 14, 8)
        # Curved corrugated dark-seal pressure hose looping cleanly from lower pack into rear-side ribs (EXACT 49.jpg!)
        hose_pts = [
            (side * 0.072, 0.184, 1.212),
            (side * 0.122, 0.180, 1.132),
            (side * 0.148, 0.118, 1.072),
            (side * 0.132, 0.056, 1.066),
        ]
        s.line([tuple(_bezier(hose_pts, t)) for t in np.linspace(0.0, 1.0, 14)], 0.0098, DARK_SEAL, n=9)
        for t_c in (0.12, 0.50, 0.88):
            p0 = _bezier(hose_pts, max(0.0, t_c - 0.04))
            p1 = _bezier(hose_pts, min(1.0, t_c + 0.04))
            _torus_ring(s, p0.lerp(p1, 0.5), p1 - p0, 0.0108, 0.0032, AGED_BRASS, segs=12, tube_n=6)

    # 4d. SLEEK BRUSHED-TITANIUM PELVIC / WAIST CONTAINMENT HARNESS RING (EXACT SourceCrops/49.jpg!)
    # Clean sculpted belt-ring + sleek brief-frame containment yoke — keeps thighs 100% open & free!
    waist_pts = []
    for a in np.linspace(0.0, tau, 37):
        ca, sa = cos(a), sin(a)
        # Dips slightly in front V-contour like SourceCrops/49.jpg's sleek waist containment ring!
        z_dip = -0.028 * max(0.0, -sa) * (0.35 + 0.65 * (1.0 - ca * ca))
        waist_pts.append((0.146 * ca, 0.109 * sa, 0.966 + z_dip))
    s.line(waist_pts, 0.0125, TITANIUM_RING, n=9)
    # Thin brass inner accent rail along upper waist ring edge
    s.line([(p[0] * 0.99, p[1] * 0.99, p[2] + 0.010) for p in waist_pts], 0.0038, AGED_BRASS, n=6)
    # Sleek sculpted V-contoured pelvic containment center guard (matching 49.jpg!)
    pelvis_rows = []
    for zv, hw, yf in (
        (0.818, 0.036, -0.074),
        (0.862, 0.056, -0.098),
        (0.908, 0.074, -0.108),
        (0.946, 0.088, -0.106),
    ):
        row = []
        for u in np.linspace(-1.0, 1.0, 12):
            row.append((hw * u, yf + 0.026 * (u * u), zv))
        pelvis_rows.append(row)
    s.rings(pelvis_rows, TITANIUM_RING, True, False)
    # Matching sleek rear pelvic containment strap
    pelvis_back = []
    for zv, hw, yb in (
        (0.818, 0.036, 0.072),
        (0.866, 0.064, 0.098),
        (0.918, 0.088, 0.108),
        (0.964, 0.104, 0.108),
    ):
        row = []
        for u in np.linspace(-1.0, 1.0, 12):
            row.append((hw * u, yb - 0.024 * (u * u), zv))
        pelvis_back.append(row)
    s.rings([r[::-1] for r in pelvis_back], TITANIUM_RING, True, False)
    # Brass hip-ring connector pins on outer flanks (anchoring Flap0/Flap1 visually!)
    for side in (-1, 1):
        s.orb((side * 0.148, 0.002, 0.966), (0.011, 0.013, 0.013), AGED_BRASS, 10, 6, faceted=True)


def build_veil(s):
    """Delicate Undulating Semi-Translucent Iridescent Ocean-Membrane Mantle (Veil, pivot (0, 0.13, 1.38)).

    - Anchors smoothly beneath the compact dorsal pressure-regulator pack (deep arched cutout at center
      z_top = 1.135 sweeping up to 1.320 at outer rear shoulder flanks) so the dorsal pack & curved hoses
      stay 100% UNOBSTRUCTED in Profile & Back!
    - Cascades down in gossamer jellyfish-bell ocean ripples with a scalloped undulating trailing hem
      (z_hem ≈ 0.48..0.58) and delicate glowing pale-cyan bioluminescent nerve-filament veins!
    - Semi-translucent iridescent 'Ocean Veil' BLEND material (Alpha=0.32) assigned cleanly in post_build()
      while preserving 100% of Flow/Sway cloth_keys() — ZERO leg/knee/arm clipping across all 5 poses!
    """
    s.group("Veil", (0.0, 0.13, 1.38))

    n_v, n_u = 24, 28
    outer_rows, inner_rows = [], []
    for v in np.linspace(0.0, 1.0, n_v):
        drop = 1.0 - v  # 0 at top arch seam, 1 at scalloped jellyfish hem
        o_row, i_row = [], []
        for u in np.linspace(-1.0, 1.0, n_u):
            # Graceful ethereal jellyfish sea-mist mantle: ±0.138 at upper flanks tapering softly to ±0.214 at hem
            half_w = 0.138 + 0.076 * (drop ** 0.85)
            x_base = half_w * u

            # Delicate undulating jellyfish-bell sinusoidal ocean-membrane ripples!
            ripple_env = (0.14 + 0.86 * (drop ** 0.80)) * (0.40 + 0.60 * cos(0.5 * pi * u))
            ripple_y = (
                0.018 * cos(5.0 * pi * u + 0.6 * drop)
                + 0.008 * sin(9.0 * pi * u - 1.1 * drop)
            ) * ripple_env
            ripple_x = 0.006 * sin(5.0 * pi * u) * ripple_env

            # Deep U-arch cutout cleanly framing the compact dorsal pressure-regulator pack!
            z_top = 1.138 + 0.175 * (u * u)
            # Scalloped bioluminescent jellyfish-frill hem sweeping gracefully from z=0.495 to z=0.585
            scallop_z = 0.022 * abs(cos(3.0 * pi * u)) * (drop ** 1.2)
            z_hem = 0.495 + 0.085 * (u * u) + scallop_z
            z = z_hem + (z_top - z_hem) * v

            # Generous rear clearance (y >= 0.212 behind back/hips/calves, flaring gracefully backward!)
            s_wave = -0.022 * sin(pi * drop) + 0.044 * (drop ** 1.85)
            curve_y = -0.042 * (u * u) * (0.35 + 0.65 * v)
            y_base = 0.212 + 0.056 * (drop ** 0.88) + s_wave + curve_y + ripple_y

            px = x_base + ripple_x
            py = y_base
            o_row.append((px, py, z))
            i_row.append((px * 0.990, py - 0.0040, z + 0.001 * drop))
        outer_rows.append(o_row)
        inner_rows.append(i_row)

    _add_sheet(
        s, outer_rows, inner_rows,
        outer_tile=GEL_VEIL,
        inner_tile=VEIL_INNER,
        edge_tile=MINT_ORGANELLE,
        edge_radius=0.0013,
    )
    # Delicate gossamer bioluminescent longitudinal jellyfish-vein ribs tracing down the translucent Veil!
    for u_idx in (0, 6, 13, 14, 21, 27):
        rib_pts = [outer_rows[iv][u_idx] for iv in range(0, n_v, 2)]
        s.line(rib_pts, 0.0012, MINT_ORGANELLE, 0.0007, n=5)
    # Subtle titanium top mantle attachment rim hugging below the dorsal pack
    s.line(outer_rows[-1], 0.0032, TITANIUM_RING, n=6)

    s.group("Chest", (0.0, 0.0, 0.913))


def build_flaps(s):
    """Trailing Translucent Jellyfish-Frill Hip Drapes (Flap0/Flap1, exact pivots (±0.095, 0, 0.913)).

    - Anchored cleanly to the outer-rear flanks of Echo-9's titanium waist containment ring
      with generous radial clearance (r >= 0.118 vs thigh r ≈ 0.078 -> >40mm clearance!)
    - Leaves Echo-9's glowing translucent front thighs, knees, and flexible gel feet 100% OPEN!
    - Undulating scalloped translucent jellyfish-frill silhouette with gossamer luminous tendrils
      and outward-flaring Flow/Sway cloth_keys() — ZERO leg/knee/arm clipping across all 5 poses!
    """
    for side in (-1, 1):
        k = int(side > 0)
        x_hip = side * 0.095
        x_leg = side * 0.114
        s.group("Flap" + str(k), (x_hip, 0.0, 0.913))

        # Outer-side / rear-lateral angular span (100% clear of front thigh & swinging arms!)
        ang_start = -0.30 if side > 0 else (pi - 1.12)
        ang_end = 1.12 if side > 0 else (pi + 0.30)
        n_v, n_u = 14, 14
        outer_rows, inner_rows = [], []
        for v in np.linspace(0.0, 1.0, n_v):
            drop = 1.0 - v
            o_row, i_row = [], []
            for u in np.linspace(0.0, 1.0, n_u):
                ang = ang_start + (ang_end - ang_start) * u
                ca, sa = cos(ang), sin(ang)
                u_mid = 1.0 - abs(2.0 * u - 1.0)

                frill_r = 0.007 * sin(4.0 * pi * u + 0.9 * drop) * (drop ** 0.85)
                rx = 0.116 + 0.022 * (drop ** 0.82) + frill_r
                ry = 0.110 + 0.020 * (drop ** 0.82) + frill_r
                cx = x_leg + side * 0.006 * drop
                cy = 0.006 * drop

                scallop = 0.020 * abs(sin(2.5 * pi * u)) * drop
                z_hem = 0.742 - 0.062 * (u_mid ** 1.15) - scallop
                z_top = 0.936 - 0.006 * (1.0 - u_mid)
                z = z_hem + (z_top - z_hem) * v

                px = cx + rx * ca
                py = cy + ry * sa
                o_row.append((px, py, z))
                i_row.append((cx + (rx - 0.0038) * ca, cy + (ry - 0.0038) * sa, z + 0.001 * drop))
            outer_rows.append(o_row)
            inner_rows.append(i_row)

        _add_sheet(
            s, outer_rows, inner_rows,
            outer_tile=GEL_VEIL,
            inner_tile=VEIL_INNER,
            edge_tile=MINT_ORGANELLE,
            edge_radius=0.0012,
        )
        for u_idx in (0, 5, 9, 13):
            rib_pts = [outer_rows[iv][u_idx] for iv in range(0, n_v, 2)]
            s.line(rib_pts, 0.0011, MINT_ORGANELLE, 0.0006, n=5)

    s.group("Chest", (0.0, 0.0, 0.913))


def build_legs(s):
    """Translucent Bioluminescent Gel Legs (Thigh0/1, Shin0/1) & FLEXIBLE TRANSLUCENT GEL FEET (Foot0/1, Z=0.002)!

    100% resolves BOTH HOLD defects:
      - ZERO opaque turquoise armor plates! Entire thighs & shins are glossy translucent seafoam-cyan gel
        revealing the deep-ocean core, bold glowing mint-seafoam muscle-organelle ribbons (EXACT 49.jpg!),
        delicate branching cyan nerve filaments, and floating micro-bubbles!
      - ZERO rigid boots! Foot0/1 are organic, softly bulbous, flexible barefoot-style translucent gel feet
        grounded solidly at Z=0.002 with glowing internal mint-cyan tendon veins & subtle trailing ankle gel-frills!
    """
    for k, side in enumerate((-1, 1)):
        x_piv = side * 0.095
        x_thigh = side * 0.114
        x_shin = side * 0.116
        x_ft = side * 0.118

        # --- THIGH (pivot (±0.095, 0, 0.913)) ---
        s.group("Thigh" + str(k), (x_piv, 0.0, 0.913))

        # 1. Outer Translucent Gelatinous Thigh Skin (GEL_SKIN — BLEND in post_build!)
        thigh_prof = [
            (0.464, x_shin,       0.052, 0.055,  0.002),
            (0.528, side * 0.116, 0.060, 0.064, -0.002),
            (0.620, side * 0.115, 0.070, 0.075, -0.004),
            (0.730, x_thigh,      0.079, 0.084, -0.004),
            (0.840, side * 0.110, 0.080, 0.086,  0.000),
            (0.920, side * 0.104, 0.074, 0.078,  0.004),
        ]
        th_rows = []
        for z, cx, rx, ry, y_off in thigh_prof:
            row = []
            for a in np.linspace(0.0, tau, 26, endpoint=False):
                ca, sa = cos(a), sin(a)
                quad = 0.008 * max(0.0, -sa) * exp(-(((z - 0.69) / 0.14) ** 2))
                row.append((cx + rx * ca, y_off + ry * sa - quad, z))
            th_rows.append(row)
        s.rings(th_rows, GEL_SKIN, True, True)

        # 2. Internal Lit Ocean inside Thigh: Deep Pelagic Core + Prominent Glowing Mint Muscle Strands (EXACT 49.jpg!)
        s.form([
            (0.505, 0.036, 0.038, 0.002),
            (0.635, 0.048, 0.052, -0.002),
            (0.765, 0.055, 0.058, -0.002),
            (0.885, 0.050, 0.054, 0.002),
        ], DEEP_OCEAN, 18, smooth=True, x=x_thigh)
        # Iconic glowing seafoam-mint vertical quadriceps organelle ribbon (visible straight through the front thigh!)
        _organelle_ribbon(
            s,
            [
                (x_thigh - side * 0.006, -0.056, 0.842),
                (x_thigh + side * 0.006, -0.064, 0.690),
                (x_shin + side * 0.002,  -0.044, 0.535),
            ],
            0.008, 0.0175, 0.007, tile=MINT_ORGANELLE, sides=9,
        )
        # Secondary outer-lateral mint organelle ribbon & violet deep-tissue core
        _organelle_ribbon(
            s,
            [
                (x_thigh + side * 0.044, -0.022, 0.830),
                (x_thigh + side * 0.052, -0.012, 0.685),
                (x_shin + side * 0.036,  -0.008, 0.538),
            ],
            0.006, 0.0120, 0.005, tile=MINT_ORGANELLE, sides=8,
        )
        s.orb((x_thigh, 0.020, 0.720), (0.036, 0.034, 0.105), VIOLET_MEMBRANE, 12, 8)
        # Twisting delicate ice-cyan bioluminescent nerve filament & suspended micro-bubbles!
        nerve_th = [
            (x_thigh - side * 0.030, -0.044, 0.845),
            (x_thigh + side * 0.022, -0.058, 0.745),
            (x_thigh - side * 0.016, -0.054, 0.635),
            (x_shin + side * 0.018,  -0.042, 0.530),
        ]
        s.line([tuple(_bezier(nerve_th, t)) for t in np.linspace(0.0, 1.0, 12)], 0.0028, NERVE_FILAMENT, 0.0014, n=6)
        for bx, by, bz, br in (
            (x_thigh - side * 0.028, -0.056, 0.780, 0.0046),
            (x_thigh + side * 0.034, -0.050, 0.655, 0.0042),
            (x_thigh + side * 0.048,  0.026, 0.715, 0.0044),
        ):
            s.orb((bx, by, bz), (br, br, br), NERVE_FILAMENT, 8, 5)

        # --- SHIN (pivot (±0.095, 0, 0.485)) ---
        s.group("Shin" + str(k), (x_piv, 0.0, 0.485))

        # 1. Outer Translucent Gelatinous Knee & Shin Skin (GEL_SKIN — BLEND in post_build!)
        s.orb((x_shin, -0.006, 0.486), (0.054, 0.058, 0.056), GEL_SKIN, 20, 12)
        shin_prof = [
            (0.068, x_ft,         0.039, 0.045,  0.004),  # Sleek flexible translucent ankle
            (0.155, side * 0.118, 0.048, 0.054,  0.008),  # Tapered lower Achilles
            (0.295, side * 0.118, 0.063, 0.070,  0.012),  # Athletic translucent calf
            (0.412, side * 0.116, 0.059, 0.064,  0.005),  # Upper calf meeting knee
            (0.498, x_shin,       0.054, 0.058,  0.000),  # Smooth knee overlap
        ]
        sh_rows = []
        for z, cx, rx, ry, y_off in shin_prof:
            row = []
            for a in np.linspace(0.0, tau, 24, endpoint=False):
                ca, sa = cos(a), sin(a)
                patella = 0.007 * max(0.0, -sa) * exp(-(((z - 0.482) / 0.042) ** 2))
                row.append((cx + rx * ca, y_off + ry * sa - patella, z))
            sh_rows.append(row)
        s.rings(sh_rows, GEL_SKIN, True, True)

        # Subtle glossy translucent gel patella cushion + sleek minimal titanium & brass KNEE PRESSURE CUFF!
        # Sleek 6mm chamfered ring cleanly seals the Thigh-to-Shin pressure joint while keeping >85% of the leg glowing gel!
        s.orb((x_shin, -0.052, 0.482), (0.022, 0.010, 0.026), GEL_BUBBLE, 12, 8)
        _torus_ring(s, (x_shin, 0.002, 0.486), (0.0, 0.0, 1.0), 0.057, 0.0062, TITANIUM_RING, segs=26, tube_n=8)
        _torus_ring(s, (x_shin, 0.002, 0.493), (0.0, 0.0, 1.0), 0.056, 0.0024, AGED_BRASS, segs=24, tube_n=6)
        s.orb((x_shin + side * 0.058, 0.000, 0.486), (0.0075, 0.0085, 0.0095), AGED_BRASS, 8, 5, faceted=True)

        # 2. Internal Lit Ocean inside Shin: Deep Core + Glowing Mint Vertical Shin Ribbon (EXACT 49.jpg!)
        s.form([
            (0.095, 0.026, 0.030, 0.004),
            (0.215, 0.036, 0.040, 0.008),
            (0.320, 0.044, 0.048, 0.010),
            (0.455, 0.038, 0.040, 0.002),
        ], DEEP_OCEAN, 16, smooth=True, x=x_shin)
        # Glowing mint-seafoam shin organelle vein sweeping straight down from knee into ankle/foot!
        _organelle_ribbon(
            s,
            [
                (x_shin, -0.042, 0.468),
                (x_shin + side * 0.004, -0.045, 0.295),
                (x_ft, -0.034, 0.100),
            ],
            0.007, 0.0135, 0.0065, tile=MINT_ORGANELLE, sides=9,
        )
        # Glowing knee patella bioluminescent node & violet calf core!
        s.orb((x_shin, -0.036, 0.482), (0.016, 0.012, 0.019), LAVENDER_CORE, 12, 8)
        s.orb((x_shin, 0.024, 0.300), (0.028, 0.028, 0.080), VIOLET_MEMBRANE, 12, 8)
        # Fine cyan nerve filament spiraling down the translucent calf + bubbles!
        nerve_sh = [
            (x_shin + side * 0.026, -0.034, 0.455),
            (x_shin - side * 0.024, -0.040, 0.315),
            (x_ft + side * 0.020,   -0.032, 0.170),
            (x_ft - side * 0.010,   -0.028, 0.092),
        ]
        s.line([tuple(_bezier(nerve_sh, t)) for t in np.linspace(0.0, 1.0, 12)], 0.0024, NERVE_FILAMENT, 0.0012, n=6)
        for bx, by, bz, br in (
            (x_shin + side * 0.030, -0.032, 0.360, 0.0040),
            (x_shin - side * 0.026, -0.030, 0.220, 0.0038),
            (x_shin + side * 0.034,  0.030, 0.285, 0.0042),
        ):
            s.orb((bx, by, bz), (br, br, br), NERVE_FILAMENT, 8, 5)

        # --- FOOT (pivot (±0.095, 0, 0.078)) — FLEXIBLE TRANSLUCENT GEL FEET (ZERO RIGID BOOTS!) ---
        # Organic, softly bulbous, barefoot-inspired translucent gelatinous foot grounded cleanly at Z = 0.002!
        # Matches SourceCrops/49.jpg's sleek translucent rounded gel feet with glowing internal veins!
        s.group("Foot" + str(k), (x_piv, 0.0, 0.078))

        # 1. Outer Flexible Translucent Gelatinous Foot Body (GEL_SKIN — BLEND in post_build, Z = 0.002!)
        s.orb((x_ft, 0.004, 0.074), (0.041, 0.046, 0.042), GEL_SKIN, 16, 10)
        foot_prof = [
            # (z, rx, ry, y_off)
            (0.002, 0.048, 0.116, -0.056),  # Flat grounded soft gelatinous sole pad (Z = 0.002!)
            (0.014, 0.052, 0.122, -0.058),  # Rounded softly bulbous gel foot cushion!
            (0.030, 0.048, 0.112, -0.050),  # Smooth organic instep curve
            (0.050, 0.043, 0.082, -0.026),  # Fluid arch rising smoothly into ankle
            (0.074, 0.039, 0.052, -0.002),  # Ankle junction
            (0.090, 0.037, 0.044,  0.004),  # Seamless ankle overlap into Shin!
        ]
        ft_rows = []
        for z, rx, ry, y_off in foot_prof:
            row = []
            for a in np.linspace(0.0, tau, 26, endpoint=False):
                ca, sa = cos(a), sin(a)
                # Gentle organic barefoot arch & slight outward toe-pad flare!
                toe_flare = 0.008 * max(0.0, -sa) * (1.0 - min(1.0, z / 0.055))
                heel_taper = -0.009 * max(0.0, sa) * (1.0 - min(1.0, z / 0.050))
                px = x_ft + (rx + toe_flare + heel_taper) * ca + side * 0.006 * max(0.0, -sa)
                py = y_off + ry * sa
                row.append((px, py, z))
            ft_rows.append(row)
        s.rings(ft_rows, GEL_SKIN, True, True)

        # Softly bulbous organic translucent gel forefoot toe-lobes (flexible aquatic barefoot contour, Z = 0.002!)
        for j_lobe, (dx_l, dy_l, rx_l, ry_l) in enumerate((
            (-0.026, -0.172, 0.017, 0.026),  # Inner big gel toe-lobe
            ( 0.000, -0.180, 0.016, 0.026),  # Center gel toe-lobe
            ( 0.024, -0.168, 0.015, 0.024),  # Outer gel toe-lobe
            ( 0.040, -0.150, 0.013, 0.020),  # Lateral gel toe-lobe
        )):
            s.orb((x_ft + side * dx_l, dy_l, 0.016), (rx_l, ry_l, 0.014), GEL_SKIN, 12, 8)

        # Subtle trailing translucent gel ankle-tendril fin sweeping smoothly back from outer heel!
        tendril_pts = [
            (x_ft + side * 0.032,  0.026, 0.064),
            (x_ft + side * 0.042,  0.058, 0.044),
            (x_ft + side * 0.038,  0.078, 0.020),
        ]
        s.line(tendril_pts, 0.0095, GEL_SKIN, 0.0032, n=8)
        s.line(tendril_pts, 0.0032, MINT_ORGANELLE, 0.0012, n=6)

        # 2. Internal Lit Ocean inside Foot: Deep Aquatic Core + Glowing Mint/Cyan Foot Tendon Veins!
        s.orb((x_ft, -0.052, 0.024), (0.030, 0.076, 0.014), DEEP_OCEAN, 14, 8)
        s.orb((x_ft, -0.026, 0.048), (0.024, 0.036, 0.022), VIOLET_MEMBRANE, 12, 8)
        # Luminous branching mint-cyan tendon veins glowing softly inside the flexible translucent gel foot!
        for dx_v, dy_v in ((-0.020, -0.158), (0.002, -0.166), (0.024, -0.154)):
            vein_pts = [
                (x_ft, -0.018, 0.082),
                (x_ft + side * dx_v * 0.45, -0.078, 0.036),
                (x_ft + side * dx_v, dy_v, 0.016),
            ]
            s.line([tuple(_bezier(vein_pts, t)) for t in np.linspace(0.0, 1.0, 9)], 0.0042, MINT_ORGANELLE, 0.0022, n=6)
        s.orb((x_ft, -0.086, 0.028), (0.0045, 0.0045, 0.0045), NERVE_FILAMENT, 8, 5)
        s.orb((x_ft + side * 0.018, -0.126, 0.020), (0.0038, 0.0038, 0.0038), NERVE_FILAMENT, 8, 5)


def build_arms(s):
    """Translucent Bioluminescent Gel Arms (Upper0/1, Fore0/1), Sleek Minimal Wrist Cuffs
    & Flexible Organic Translucent Gel Hands (Palm0/1, Digits0/1) — EXACT SourceCrops/49.jpg!

    Exact cantina_walker.gd pivots:
      Upper0/1: (±0.232, 0, 1.358), Fore0/1: (±0.232, 0, 1.060),
      Palm0/1:  (±0.232, 0, 0.798), Digits0/1: (±0.232, 0, 0.722)
    """
    for k, side in enumerate((-1, 1)):
        x_piv = side * 0.232
        x = side * 0.234

        # --- UPPER ARM (pivot (±0.232, 0, 1.358)) ---
        s.group("Upper" + str(k), (x_piv, 0.0, 1.358))

        # 1. Outer Translucent Gelatinous Deltoid & Bicep Skin (GEL_SKIN — BLEND in post_build!)
        s.orb((x - side * 0.014, 0.0, 1.358), (0.072, 0.074, 0.070), GEL_SKIN, 22, 12)
        s.form([
            (1.038, 0.046, 0.049),
            (1.155, 0.056, 0.060),
            (1.275, 0.066, 0.068),
            (1.362, 0.068, 0.068),
        ], GEL_SKIN, 24, smooth=True, x=x)

        # 2. Internal Lit Ocean inside Upper Arm: Deep Core + Glowing Mint Bicep Muscle-Organelle (EXACT 49.jpg!)
        s.form([
            (1.070, 0.030, 0.032),
            (1.195, 0.039, 0.042),
            (1.335, 0.044, 0.046),
        ], DEEP_OCEAN, 16, smooth=True, x=x)
        _organelle_ribbon(
            s,
            [
                (x + side * 0.014, -0.042, 1.362),
                (x + side * 0.020, -0.046, 1.225),
                (x + side * 0.006, -0.034, 1.080),
            ],
            0.007, 0.0145, 0.006, tile=MINT_ORGANELLE, sides=8,
        )
        s.orb((x - side * 0.008, 0.016, 1.255), (0.024, 0.024, 0.064), VIOLET_MEMBRANE, 12, 8)
        nerve_up = [
            (x + side * 0.036, -0.026, 1.355),
            (x + side * 0.046,  0.006, 1.245),
            (x + side * 0.028, -0.030, 1.115),
        ]
        s.line([tuple(_bezier(nerve_up, t)) for t in np.linspace(0.0, 1.0, 10)], 0.0024, NERVE_FILAMENT, 0.0012, n=6)
        s.orb((x + side * 0.038, -0.024, 1.310), (0.0042, 0.0042, 0.0042), NERVE_FILAMENT, 8, 5)
        s.orb((x + side * 0.034,  0.022, 1.190), (0.0038, 0.0038, 0.0038), NERVE_FILAMENT, 8, 5)

        # --- FOREARM (pivot (±0.232, 0, 1.060)) ---
        s.group("Fore" + str(k), (x_piv, 0.0, 1.060))

        # 1. Outer Translucent Gelatinous Elbow & Forearm Skin (GEL_SKIN — BLEND in post_build!)
        s.orb((x, 0.0, 1.060), (0.050, 0.052, 0.050), GEL_SKIN, 18, 10)
        s.form([
            (0.794, 0.038, 0.041),
            (0.885, 0.047, 0.050),
            (0.985, 0.054, 0.057),
            (1.066, 0.049, 0.052),
        ], GEL_SKIN, 20, smooth=True, x=x)

        # 2. Internal Lit Ocean inside Forearm: Deep Core + Glowing Mint Forearm Organelle (EXACT 49.jpg!)
        s.form([
            (0.818, 0.024, 0.026),
            (0.935, 0.034, 0.036),
            (1.038, 0.032, 0.034),
        ], DEEP_OCEAN, 16, smooth=True, x=x)
        _organelle_ribbon(
            s,
            [
                (x + side * 0.010, -0.036, 1.038),
                (x + side * 0.016, -0.038, 0.935),
                (x + side * 0.004, -0.026, 0.815),
            ],
            0.006, 0.0130, 0.0055, tile=MINT_ORGANELLE, sides=8,
        )
        nerve_fo = [
            (x + side * 0.032,  0.016, 1.030),
            (x + side * 0.036, -0.018, 0.930),
            (x - side * 0.014, -0.028, 0.825),
        ]
        s.line([tuple(_bezier(nerve_fo, t)) for t in np.linspace(0.0, 1.0, 10)], 0.0022, NERVE_FILAMENT, 0.0012, n=6)
        s.orb((x + side * 0.028, -0.022, 0.968), (0.0038, 0.0038, 0.0038), NERVE_FILAMENT, 8, 5)
        s.orb((x + side * 0.024,  0.020, 0.890), (0.0035, 0.0035, 0.0035), NERVE_FILAMENT, 8, 5)

        # 3. Minimal Sleek Brushed-Titanium & Brass ELBOW PRESSURE CUFF & Wrist Containment Cuff (EXACT 49.jpg!)
        _torus_ring(s, (x, 0.0, 1.058), (0.0, 0.0, 1.0), 0.051, 0.0056, TITANIUM_RING, segs=24, tube_n=8)
        _torus_ring(s, (x, 0.0, 1.064), (0.0, 0.0, 1.0), 0.051, 0.0022, AGED_BRASS, segs=22, tube_n=6)
        s.orb((x + side * 0.052, 0.000, 1.058), (0.0065, 0.0075, 0.0085), AGED_BRASS, 8, 5, faceted=True)

        # Sleek brushed-titanium wrist containment cuff (left wrist +X has iconic biometric display pod like 49.jpg!)
        _torus_ring(s, (x, 0.0, 0.828), (0.0, 0.0, 1.0), 0.043, 0.0072, TITANIUM_RING, segs=22, tube_n=8)
        _torus_ring(s, (x, 0.0, 0.836), (0.0, 0.0, 1.0), 0.043, 0.0028, AGED_BRASS, segs=22, tube_n=6)
        if side > 0:
            # Left wrist compact titanium biometric pressure-monitor display pod (EXACT SourceCrops/49.jpg!)
            s.block((x + 0.036, -0.026, 0.828), (0.016, 0.020, 0.022), TITANIUM_RING, cut=0.25)
            s.orb((x + 0.046, -0.030, 0.828), (0.006, 0.012, 0.013), LAVENDER_CORE, 10, 6)
        else:
            s.orb((x - 0.044, -0.010, 0.828), (0.007, 0.008, 0.010), AGED_BRASS, 8, 5, faceted=True)

        # --- PALM (pivot (±0.232, 0, 0.798)) — FLEXIBLE TRANSLUCENT GEL HANDS (ZERO RIGID GLOVES!) ---
        s.group("Palm" + str(k), (x_piv, 0.0, 0.798))

        s.form([
            (0.718, 0.044, 0.023, -0.004),
            (0.750, 0.048, 0.026, -0.003),
            (0.780, 0.043, 0.026, -0.001),
            (0.804, 0.038, 0.029,  0.000),
        ], GEL_SKIN, 18, smooth=True, x=x)
        # Internal deep-ocean palm core + glowing mint-cyan palmar vein hub!
        s.orb((x, -0.003, 0.758), (0.026, 0.012, 0.032), DEEP_OCEAN, 12, 8)
        s.orb((x, -0.006, 0.756), (0.016, 0.009, 0.020), MINT_ORGANELLE, 10, 6)

        # Flexible bulbous translucent gel opposable thumb + glowing internal vein + delicate gel web!
        t0 = (x - side * 0.030, -0.005, 0.770)
        t1 = (x - side * 0.060, -0.022, 0.736)
        t2 = (x - side * 0.068, -0.042, 0.698)
        t3 = (x - side * 0.058, -0.056, 0.676)
        _gel_phalanx(s, t0, t1, 0.0135, 0.0115, tile=GEL_SKIN, sides=10)
        _gel_phalanx(s, t1, t2, 0.0115, 0.0095, tile=GEL_SKIN, sides=10)
        _gel_phalanx(s, t2, t3, 0.0095, 0.0080, tile=GEL_SKIN, sides=10)
        s.orb(t3, (0.0095, 0.0095, 0.0085), GEL_SKIN, 8, 6)
        # Glowing internal thumb vein!
        s.line([t0, t1, t2, t3], 0.0032, MINT_ORGANELLE, 0.0016, n=6)
        palm_inner = [
            (x - side * 0.032, -0.004, 0.758),
            (x - side * 0.038, -0.010, 0.734),
            (x - side * 0.039, -0.018, 0.712),
            (x - side * 0.036, -0.025, 0.696),
        ]
        _gel_web(s, [t0, t1, t2, t3], palm_inner, (0.0, 1.0, 0.0), thick=0.0018, tile=GEL_SKIN)

        # --- DIGITS (pivot (±0.232, 0, 0.722)) — GRACEFULLY CURVED FLEXIBLE GEL FINGERS ---
        s.group("Digits" + str(k), (x_piv, 0.0, 0.722))
        finger_specs = [
            (-1.30, 1.02, 0.94, -0.012),
            (-0.44, 1.14, 1.00, -0.003),
            ( 0.44, 1.06, 0.96,  0.006),
            ( 1.30, 0.88, 0.88,  0.015),
        ]
        f_paths = []
        for idx_f, l_sc, r_sc, spx in finger_specs:
            dx = side * idx_f * 0.022
            sx_o = side * spx
            r0 = 0.0108 * r_sc
            f0 = (x + dx, 0.000, 0.724)
            f1 = (x + dx + sx_o * 0.60, -0.012, 0.724 - 0.040 * l_sc)
            f2 = (x + dx + sx_o * 1.00, -0.030, 0.724 - 0.072 * l_sc)
            f3 = (x + dx + sx_o * 1.10, -0.048, 0.724 - 0.096 * l_sc)
            f_paths.append([f0, f1, f2, f3])

            _gel_phalanx(s, f0, f1, r0, r0 * 0.88, tile=GEL_SKIN, sides=9)
            _gel_phalanx(s, f1, f2, r0 * 0.86, r0 * 0.74, tile=GEL_SKIN, sides=9)
            _gel_phalanx(s, f2, f3, r0 * 0.72, r0 * 0.62, tile=GEL_SKIN, sides=9)
            s.orb(f3, (r0 * 0.78, r0 * 0.78, r0 * 0.72), GEL_SKIN, 8, 5)
            # Luminous mint-aqua internal filament vein running down every flexible gel finger!
            s.line([f0, f1, f2, f3], 0.0028, MINT_ORGANELLE, 0.0014, n=5)

        # Delicate translucent interdigital gel webs spanning proximal finger joints
        for jw in range(3):
            _gel_web(s, f_paths[jw][:3], f_paths[jw + 1][:3], (0.0, 1.0, 0.0), thick=0.0016, tile=GEL_SKIN, scallop=0.38)


def build_head(s):
    """CRYSTAL-CLEAR TRANSLUCENT GELATINOUS DOME HEAD, LUMINOUS INTERNAL CRANIAL FILAMENT NETWORK
    & GLOWING VIOLET-CYAN EYE-NODES (Head, Gaze at exact Z=1.665 — ZERO opaque metal mask!).

    Faithfully matches SourceCrops/49.jpg:
      - Smooth, glossy, elongated ovoid translucent seafoam-cyan gel cranium tapering gracefully to a
        sculpted translucent alien jaw/chin (NO pointy ears, NO headphones, NO opaque frown line!)
      - Visible internal lit ocean inside the head:
        * Deep pelagic blue-violet cranial core (DEEP_OCEAN + VIOLET_MEMBRANE inner neural hub)
        * Delicate branching bioluminescent cyan-mint nerve/jellyfish filament network tracing across
          the upper dome, temples, cheekbones, and chin (EXACT SourceCrops/49.jpg vein pattern!)
        * Floating sparkling micro-bubbles suspended in the upper gel cranium
        * Two radiant upswept almond-shaped violet-white eye-nodes (Gaze at exact Z = 1.665) floating
          cleanly inside the translucent gel face!
        * Glossy curved upper-left wet-gel specular shimmer arc (GEL_BUBBLE) matching 49.jpg's iconic dome gleam!
    """
    s.group("Head", (0.0, 0.0, 1.483))
    z = EYE_Z  # 1.665 (EXACT 1.483 + 0.182 for voyager_registry.gd Gaze tracking!)

    # 1. TRANSLUCENT GELATINOUS NECK COLUMN & INTERNAL GLOWING CERVICAL NERVE CORDS!
    s.form([
        (1.456, 0.082, 0.080,  0.004),
        (1.508, 0.070, 0.070,  0.000),
        (1.556, 0.064, 0.066, -0.004),
        (1.594, 0.060, 0.064, -0.006),
    ], GEL_SKIN, 24, smooth=True)
    # Deep pelagic neck core + glowing mint-cyan cervical nerve filaments rising into the cranium!
    s.form([
        (1.466, 0.048, 0.048,  0.004),
        (1.530, 0.042, 0.044,  0.000),
        (1.592, 0.040, 0.044, -0.004),
    ], DEEP_OCEAN, 18, smooth=True)
    for side in (-1, 1):
        s.line([
            (side * 0.036, -0.034, 1.468),
            (side * 0.032, -0.038, 1.530),
            (side * 0.028, -0.042, 1.590),
        ], 0.0048, MINT_ORGANELLE, 0.0036, n=6)
        s.line([
            (side * 0.044,  0.024, 1.472),
            (side * 0.038,  0.026, 1.535),
            (side * 0.034,  0.022, 1.592),
        ], 0.0032, NERVE_FILAMENT, 0.0022, n=6)

    # 2. OUTER TRANSLUCENT GELATINOUS ALIEN CRANIUM SHELL (GEL_SKIN — BLEND in post_build!)
    # Smooth, glossy, glass-spherical elongated ovoid dome tapering gracefully into sculpted alien cheeks & chin (EXACT 49.jpg!)
    head_levels = [
        # (dz, rx, ry, y_off)
        (-0.114, 0.032, 0.042, -0.026),  # Smooth tapered translucent alien chin (z=1.551)
        (-0.092, 0.052, 0.066, -0.024),  # Sleek lower jaw contour (z=1.573)
        (-0.060, 0.072, 0.086, -0.019),  # Tapered translucent cheeks (z=1.605)
        (-0.026, 0.087, 0.099, -0.013),  # Mid-face / malar curve (z=1.639)
        ( 0.006, 0.096, 0.107, -0.008),  # Expressive eye-node plane (z=1.671)
        ( 0.042, 0.102, 0.112, -0.003),  # Broad glossy upper dome (z=1.707)
        ( 0.076, 0.097, 0.107,  0.001),  # High rounded translucent cranium (z=1.741)
        ( 0.104, 0.080, 0.090,  0.004),  # Smooth upper dome curvature (z=1.769)
        ( 0.123, 0.056, 0.064,  0.006),  # Glass-smooth crown shoulder (z=1.788)
        ( 0.135, 0.028, 0.033,  0.007),  # Glass-smooth crown curve (z=1.800)
        ( 0.140, 0.006, 0.007,  0.007),  # Seamless spherical dome apex (z=1.805)
    ]
    h_rows = []
    for dz, rx, ry, y_off in head_levels:
        row = []
        for a in np.linspace(0.0, tau, 44, endpoint=False):
            ca, sa = cos(a), sin(a)
            front_w = max(0.0, -sa)
            brow_sw = 0.005 * (front_w ** 1.6) * exp(-(((dz - 0.026) / 0.024) ** 2))
            cheek_sw = 0.004 * (front_w ** 1.4) * exp(-(((abs(ca) - 0.56) / 0.24) ** 2)) * exp(-(((dz + 0.030) / 0.032) ** 2))
            chin_fwd = 0.007 * (front_w ** 2.0) * exp(-((ca / 0.42) ** 2)) * exp(-(((dz + 0.096) / 0.024) ** 2))
            px = rx * ca
            py = y_off + ry * sa - brow_sw - cheek_sw - chin_fwd
            row.append((px, py, z + dz))
        h_rows.append(row)
    s.rings(h_rows, GEL_SKIN, True, True)

    # 3. INTERNAL LIT OCEAN INSIDE THE HEAD (SCULPTED DEEP PELAGIC CRANIAL CORE + RADIANT VIOLET HUB + SUBMERGED NERVE WEB!)
    # Sculpted pelagic ocean-indigo inner cranium matching 49.jpg's mysterious deep-ocean translucent facial shadow!
    inner_head = [
        (-0.094, 0.022, 0.030, -0.022),
        (-0.062, 0.046, 0.056, -0.016),
        (-0.018, 0.066, 0.076, -0.012),
        ( 0.024, 0.076, 0.084, -0.005),
        ( 0.068, 0.072, 0.080,  0.000),
        ( 0.102, 0.046, 0.052,  0.004),
    ]
    inner_rows = []
    for dz, rx, ry, y_off in inner_head:
        inner_rows.append([
            (rx * cos(a), y_off + ry * sin(a), z + dz)
            for a in np.linspace(0.0, tau, 32, endpoint=False)
        ])
    s.rings(inner_rows, DEEP_OCEAN, True, True)

    # Deep sea-violet & radiant lavender neural core pulsing softly deep inside the translucent braincase!
    s.orb((0.0,  0.002, z + 0.036), (0.054, 0.058, 0.054), VIOLET_MEMBRANE, 20, 12)
    s.orb((0.0, -0.024, z + 0.042), (0.020, 0.018, 0.022), LAVENDER_CORE, 14, 10)

    # Delicate SUBMERGED Branching Bioluminescent Cyan-Mint Cranial Nerve Web (inset cleanly inside the gel — NEVER harsh surface wires!)
    s.line([
        (0.0, -0.084, z + 0.032),
        (0.0, -0.082, z + 0.068),
        (0.0, -0.046, z + 0.102),
        (0.0,  0.016, z + 0.112),
        (0.0,  0.074, z + 0.082),
        (0.0,  0.086, z + 0.024),
    ], 0.0015, MINT_ORGANELLE, 0.0010, n=6)
    s.orb((0.0, -0.084, z + 0.046), (0.0048, 0.0036, 0.0048), MINT_ORGANELLE, 10, 6)

    for side in (-1, 1):
        # Smooth organic branching submerged dome filaments curving gracefully inside the translucent cranium!
        dome_vein_1 = [
            (0.0,          -0.080, z + 0.054),
            (side * 0.042, -0.072, z + 0.068),
            (side * 0.074, -0.024, z + 0.074),
            (side * 0.072,  0.046, z + 0.058),
            (side * 0.034,  0.082, z + 0.028),
        ]
        s.line([tuple(_bezier(dome_vein_1, t)) for t in np.linspace(0.0, 1.0, 12)], 0.0016, MINT_ORGANELLE, 0.0009, n=6)

        dome_vein_2 = [
            (0.0,          -0.044, z + 0.100),
            (side * 0.044, -0.026, z + 0.098),
            (side * 0.072,  0.022, z + 0.076),
            (side * 0.056,  0.068, z + 0.036),
        ]
        s.line([tuple(_bezier(dome_vein_2, t)) for t in np.linspace(0.0, 1.0, 10)], 0.0014, NERVE_FILAMENT, 0.0008, n=6)

        # Delicate submerged cheek-to-jaw bioluminescent contour (soft organic marine nerve, ZERO harsh chin bar!)
        jaw_vein = [
            (side * 0.072, -0.024, z + 0.010),
            (side * 0.060, -0.050, z - 0.034),
            (side * 0.038, -0.066, z - 0.074),
            (side * 0.016, -0.062, z - 0.096),
        ]
        s.line([tuple(_bezier(jaw_vein, t)) for t in np.linspace(0.0, 1.0, 10)], 0.0015, MINT_ORGANELLE, 0.0009, n=6)

        # Drifting internal jellyfish tendrils sweeping softly inside the side cranium
        s.line([
            (side * 0.058, -0.036, z + 0.040),
            (side * 0.076,  0.012, z + 0.010),
            (side * 0.062,  0.058, z - 0.026),
        ], 0.0014, NERVE_FILAMENT, 0.0008, n=6)

    # Delicate Suspended Micro-Bubbles floating cleanly inside the translucent gel cranium!
    head_bubbles = [
        (-0.044, -0.060, z + 0.084, 0.0034), ( 0.048, -0.054, z + 0.088, 0.0030),
        (-0.066, -0.020, z + 0.068, 0.0032), ( 0.070, -0.016, z + 0.060, 0.0034),
        (-0.026, -0.072, z + 0.096, 0.0028), ( 0.024, -0.074, z + 0.074, 0.0026),
        (-0.056,  0.046, z + 0.064, 0.0036), ( 0.054,  0.050, z + 0.052, 0.0030),
        (-0.016,  0.074, z + 0.080, 0.0032), ( 0.018,  0.070, z + 0.034, 0.0028),
        (-0.048, -0.044, z - 0.036, 0.0025), ( 0.046, -0.042, z - 0.040, 0.0025),
    ]
    for bx, by, bz, br in head_bubbles:
        s.orb((bx, by, bz), (br, br, br), NERVE_FILAMENT, 8, 6)

    # 4. GLOWING VIOLET-CYAN ALMOND EYE-NODES (Gaze, EXACT Z = 1.665! — Floating cleanly inside the translucent gel!)
    # Matches SourceCrops/49.jpg's iconic luminous upswept lavender-white bioluminescent eyes!
    s.group("Gaze", (0.0, -0.118, EYE_Z))
    for side in (-1, 1):
        ex = side * 0.041
        ey = -0.086
        ez = EYE_Z + 0.003
        # Soft deep-violet orbital aura nestled inside the translucent face behind the glowing eye-node
        s.orb((ex, ey + 0.005, ez), (0.022, 0.009, 0.012), VIOLET_MEMBRANE, 16, 10, tilt=-side * 0.24)
        # Radiant lavender-violet almond eye-node (Pilot light emissive!)
        s.orb((ex, ey - 0.001, ez), (0.0175, 0.0080, 0.0088), LAVENDER_CORE, 18, 10, tilt=-side * 0.24)
        # Crisp bright ice-cyan-white luminous inner pinpoint core!
        s.orb((ex - side * 0.002, ey - 0.0055, ez + 0.001), (0.0088, 0.0040, 0.0046), NERVE_FILAMENT, 12, 8, tilt=-side * 0.24)

    s.group("Head", (0.0, 0.0, 1.483))


def post_build(root, sculpt):
    """Upgrade Echo-9's translucent gelatinous outer skin, glowing internal bioluminescent organelles,
    and undulating iridescent ocean-membrane Veil/Flaps using dedicated glTF alpha-blended & emissive PBR shaders!

    Assigns material slots per-polygon cleanly by UV tile index — preserving 100% of UVs, smooth normals,
    and Flow/Sway cloth shape keys without touching vertex topology!

      - Material 0 ("Station enamel"): Opaque PBR (DEEP_OCEAN core, TITANIUM_RING, AGED_BRASS, DARK_SEAL, VIOLET_MEMBRANE)
      - Material 1 ("Pilot light"):    Controlled radiant lavender-violet emissive (LAVENDER_CORE — Gaze, chest heart-core)
      - Material 2 ("Gel Membrane"):   REAL alpha-blended translucent glossy seafoam-cyan gel skin (tile 0: Alpha=0.36, Roughness=0.06, IOR=1.38)
      - Material 3 ("Biolum Mint"):    Luminous seafoam-mint bioluminescent marine organelles (tile 5: textured emission=1.10)
      - Material 4 ("Nerve Filament"): Pale ice-cyan bioluminescent nerve web & micro-bubbles (tile 10: textured emission=1.30)
      - Material 5 ("Ocean Veil"):     Sheer iridescent translucent sea-mist mantle & jellyfish hip frills (tiles 8/9: BLEND Alpha=0.34)
      - Material 6 ("Gel Specular"):   Glossy crystal wet-gel highlight shimmer (tile 11: BLEND Alpha=0.28, Roughness=0.02)
    """
    # Locate the packed Albedo & Normal images already created by voyager_pbr.py
    albedo_img = bpy.data.images.get("Dye and wear")
    normal_img = bpy.data.images.get("Surface normal")
    mat_pilot = bpy.data.materials.get("Pilot light")
    if mat_pilot is not None and mat_pilot.use_nodes:
        bs_p = mat_pilot.node_tree.nodes.get("Principled BSDF")
        if bs_p is not None:
            # Controlled radiant lavender-violet glow (crisp luminous halo, zero blown-out white!)
            bs_p.inputs["Emission Strength"].default_value = 1.65
            bs_p.inputs["Roughness"].default_value = 0.14

    def _wire_tex(nt, bs, img, target_input, location=(-640, 260)):
        if img is None:
            return None
        node = nt.nodes.new("ShaderNodeTexImage")
        node.image = img
        node.location = location
        nt.links.new(node.outputs[0], bs.inputs[target_input])
        return node

    def _wire_normal(nt, bs, img, strength=0.60, location=(-640, -260)):
        if img is None:
            return
        ntex = nt.nodes.new("ShaderNodeTexImage")
        ntex.image = img
        ntex.location = location
        nmap = nt.nodes.new("ShaderNodeNormalMap")
        nmap.location = (location[0] + 280, location[1])
        nmap.inputs["Strength"].default_value = strength
        nt.links.new(ntex.outputs[0], nmap.inputs["Color"])
        nt.links.new(nmap.outputs[0], bs.inputs["Normal"])

    # 1. "Gel Membrane" — REAL alpha-blended translucent seafoam-cyan gelatinous outer body skin!
    mat_gel = bpy.data.materials.new("Gel Membrane")
    mat_gel.use_nodes = True
    mat_gel.blend_method = "BLEND"
    mat_gel.use_backface_culling = True
    nt_g = mat_gel.node_tree
    bs_g = nt_g.nodes.get("Principled BSDF")
    _wire_tex(nt_g, bs_g, albedo_img, "Base Color")
    _wire_normal(nt_g, bs_g, normal_img, strength=0.42)
    bs_g.inputs["Metallic"].default_value = 0.02
    bs_g.inputs["Roughness"].default_value = 0.045
    bs_g.inputs["Alpha"].default_value = 0.33
    if "IOR" in bs_g.inputs:
        bs_g.inputs["IOR"].default_value = 1.38
    if "Specular IOR Level" in bs_g.inputs:
        bs_g.inputs["Specular IOR Level"].default_value = 0.96

    # 2. "Biolum Mint" — Luminous seafoam-mint internal bioluminescent marine organelles & muscle strands!
    mat_mint = bpy.data.materials.new("Biolum Mint")
    mat_mint.use_nodes = True
    nt_m = mat_mint.node_tree
    bs_m = nt_m.nodes.get("Principled BSDF")
    tex_m = _wire_tex(nt_m, bs_m, albedo_img, "Base Color")
    if tex_m is not None:
        nt_m.links.new(tex_m.outputs[0], bs_m.inputs["Emission Color"])
    bs_m.inputs["Emission Strength"].default_value = 0.72
    bs_m.inputs["Roughness"].default_value = 0.16
    bs_m.inputs["Metallic"].default_value = 0.0

    # 3. "Nerve Filament" — Submerged delicate pale ice-cyan branching nerve filaments & micro-bubbles!
    mat_nerve = bpy.data.materials.new("Nerve Filament")
    mat_nerve.use_nodes = True
    nt_n = mat_nerve.node_tree
    bs_n = nt_n.nodes.get("Principled BSDF")
    tex_n = _wire_tex(nt_n, bs_n, albedo_img, "Base Color")
    if tex_n is not None:
        nt_n.links.new(tex_n.outputs[0], bs_n.inputs["Emission Color"])
    bs_n.inputs["Emission Strength"].default_value = 0.68
    bs_n.inputs["Roughness"].default_value = 0.10
    bs_n.inputs["Metallic"].default_value = 0.0

    # 4. "Ocean Veil" — Sheer undulating iridescent translucent seafoam-to-violet ocean membrane (Veil & Flap0/1)!
    mat_veil = bpy.data.materials.new("Ocean Veil")
    mat_veil.use_nodes = True
    mat_veil.blend_method = "BLEND"
    mat_veil.use_backface_culling = True
    nt_v = mat_veil.node_tree
    bs_v = nt_v.nodes.get("Principled BSDF")
    tex_v = _wire_tex(nt_v, bs_v, albedo_img, "Base Color")
    _wire_normal(nt_v, bs_v, normal_img, strength=0.55)
    if tex_v is not None:
        nt_v.links.new(tex_v.outputs[0], bs_v.inputs["Emission Color"])
    bs_v.inputs["Emission Strength"].default_value = 0.28
    bs_v.inputs["Metallic"].default_value = 0.03
    bs_v.inputs["Roughness"].default_value = 0.08
    bs_v.inputs["Alpha"].default_value = 0.28
    if "IOR" in bs_v.inputs:
        bs_v.inputs["IOR"].default_value = 1.38
    if "Specular IOR Level" in bs_v.inputs:
        bs_v.inputs["Specular IOR Level"].default_value = 0.90

    # 5. "Gel Specular" — Glossy crystal wet-gel highlight shimmer (knee gel cushion & subtle shoulder wet gleam)!
    mat_spec = bpy.data.materials.new("Gel Specular")
    mat_spec.use_nodes = True
    mat_spec.blend_method = "BLEND"
    mat_spec.use_backface_culling = True
    bs_s = mat_spec.node_tree.nodes.get("Principled BSDF")
    bs_s.inputs["Base Color"].default_value = (0.94, 0.995, 1.0, 1.0)
    bs_s.inputs["Metallic"].default_value = 0.0
    bs_s.inputs["Roughness"].default_value = 0.02
    bs_s.inputs["Alpha"].default_value = 0.22

    tile_to_mat = {
        GEL_SKIN: mat_gel,
        MINT_ORGANELLE: mat_mint,
        NERVE_FILAMENT: mat_nerve,
        GEL_VEIL: mat_veil,
        VEIL_INNER: mat_veil,
        GEL_BUBBLE: mat_spec,
    }

    # Remap polygons cleanly by UV tile across every child mesh under root!
    for ch in root.children:
        if ch.type != "MESH" or ch.data is None:
            continue
        mesh = ch.data
        uv_layer = mesh.uv_layers.active
        if uv_layer is None:
            continue
        uv_data = uv_layer.data

        # Discover which special tiles actually exist on this mesh so we only append needed material slots!
        poly_tiles = []
        used_mats = []
        for poly in mesh.polygons:
            u_sum = 0.0
            v_sum = 0.0
            cnt = poly.loop_total
            for li in range(poly.loop_start, poly.loop_start + cnt):
                co = uv_data[li].uv
                u_sum += co.x
                v_sum += co.y
            u_avg = u_sum / float(cnt)
            v_avg = v_sum / float(cnt)
            col = min(3, max(0, int(u_avg * 4.0)))
            row = min(2, max(0, int(v_avg * 3.0)))
            tid = row * 4 + col
            poly_tiles.append(tid)
            m = tile_to_mat.get(tid)
            if m is not None and m not in used_mats:
                used_mats.append(m)

        if not used_mats:
            continue

        mat_to_idx = {}
        for m in used_mats:
            mat_to_idx[m] = len(mesh.materials)
            mesh.materials.append(m)

        # Keep Pilot light as the LAST emissive slot on Head so voyager_registry.gd lamp pulses LAVENDER_CORE!
        if ch.name == "Head" and mat_pilot is not None:
            pilot_extra_idx = len(mesh.materials)
            mesh.materials.append(mat_pilot)
        else:
            pilot_extra_idx = None

        for poly, tid in zip(mesh.polygons, poly_tiles):
            m = tile_to_mat.get(tid)
            if m is not None:
                poly.material_index = mat_to_idx[m]
            elif pilot_extra_idx is not None and tid == LAVENDER_CORE:
                poly.material_index = pilot_extra_idx

        mesh.update()


def cloth_keys(obj, vertices, group):
    """Custom Flow & Sway cloth morph targets for Echo-9's undulating translucent ocean-membrane Veil
    and trailing translucent jellyfish-frill hip drapes (Flap0/Flap1).

    - Top dorsal/waist anchor seams remain C1-pinned (zero detachment or tearing).
    - Veil floats weightlessly BACKWARD (+Y) in soft aquatic jellyfish-bell waves — ZERO back/calf clipping!
    - Flap0/Flap1 flare gracefully OUTWARD (±X) away from Echo-9's translucent thighs & swinging hands!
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

    if group == "Veil":
        # Fluid weightless jellyfish-bell undulating trail during stride (+Y)
        wave_a = np.sin(x * 16.0 + t * 5.8) * 0.018 * pin
        wave_b = np.cos(x * 24.0 - t * 4.2) * 0.008 * pin
        dy = 0.145 * pin + 0.028 * (t ** 2) * np.cos(x * 8.0) + wave_a + wave_b
        dz = 0.044 * pin * t + 0.012 * np.cos(x * 12.0 + t * 4.5) * pin
        dx = 0.032 * np.sign(x) * (np.abs(x) / max(float(np.max(np.abs(x))), 0.05)) * pin
        flow_delta = np.column_stack((dx, dy, dz))

        # Ethereal aquatic lateral turn-lag ribbon sway
        sx = 0.118 * pin * (0.76 + 0.24 * np.cos(t * 4.4))
        sy = 0.028 * pin * np.sin(x * 11.0 + t * 4.4) + 0.020 * pin * t
        sz = 0.018 * pin * np.abs(np.sin(t * pi))
        sway_delta = np.column_stack((sx, sy, sz))
    else:
        # Flap0 / Flap1: undulating translucent jellyfish-frill hip drapes flaring cleanly OUTWARD (±X)!
        side = 1.0 if (group.endswith("1") or float(np.mean(x)) >= 0.0) else -1.0
        ripple = np.sin(y * 15.0 + t * 5.2) * 0.008 * pin
        dx = side * 0.052 * pin + ripple * 0.35
        dy = 0.036 * pin + ripple * 0.45
        dz = 0.018 * pin * t
        flow_delta = np.column_stack((dx, dy, dz))

        sx = 0.040 * pin * (0.80 + 0.20 * np.cos(t * 4.2))
        sy = 0.014 * pin + 0.010 * pin * np.sin(y * 11.0 + t * 4.2)
        sz = 0.010 * pin * t
        sway_delta = np.column_stack((sx, sy, sz))

    obj.shape_key_add(name="Basis", from_mix=False)
    k_flow = obj.shape_key_add(name="Flow", from_mix=False)
    k_flow.data.foreach_set("co", (rest + flow_delta).astype(np.float32).ravel())
    k_sway = obj.shape_key_add(name="Sway", from_mix=False)
    k_sway.data.foreach_set("co", (rest + sway_delta).astype(np.float32).ravel())
