"""13 · Naia of the Azure Drift, The Abyssal Star-Swimmer.

"She follows pressure waves through flooded docks to find trapped crews."

100% original abyssal aquatic mermaid / manta-swimmer scratch rebuild
(completely distinct from both #11 Lyra and #15 Astraea):
- Sleek deep-azure / cerulean wet marine anatomy with pale pearlescent lavender-aqua
  ventral sternum/belly/inner-limb contrast, subtle organic lateral gill-contours,
  and glowing bioluminescent cyan pressure-sensor lateral-line dot clusters.
- ZERO heavy armor plating, ZERO claws, ZERO rigid straight spikes!
- Serene feminine abyssal face with radiant pure-cyan-white almond Gaze, calm sculpted
  Lips, sweeping scalloped webbed cranial dorsal fin crest, and broad fan-shaped
  betta/manta ear fins with curved fin-rays and translucent aqua-to-orchid webbing.
- Iconic sinuous floating aquamarine water-membrane collar ribbons looping gracefully
  from her clavicles past her neck & shoulders + sleek lightweight hydro-acoustic
  rescue transponder resonance clasp nestled neatly at her dorsal shoulder junction.
- Tapered translucent scalloped aquatic membrane fins trailing gracefully along her
  upper shoulders, outer forearms, and outer-rear lower calves/ankles, plus graceful
  5-fingered webbed marine hands (Palm0/1, Digits0/1) and sleek tapered webbed feet.
- Sweeping multi-ribbon double-sided trailing aquatic Veil (pivot (0, 0.13, 1.38)),
  drifting lower-dorsal Sash caudal streamers (pivot (0, 0.12, 0.94)), and broad
  dramatic split Flap0/Flap1 hip/thigh betta-fin skirts (pivots (±0.095, 0, 0.913))
  with custom Flow/Sway shape keys tuned for a fluid TRAILING UNDERWATER GLIDE —
  ZERO thigh/knee/shin clipping across Stride, Step, Bump, Reply, and Recovery!

Sculpt space: front is -Y, back is +Y, up is +Z.
"""
from math import cos, exp, pi, sin, sqrt, tau
from mathutils import Vector
import numpy as np

# Tile indices matching paint_v13.py (2048x1536 PBR atlas)
MANTLE_VEIL = 0       # Cerulean-turquoise gossamer sea-silk veil with orchid scalloped hem
FIN_MEMBRANE = 1      # Finely striated translucent aqua-cyan to pearl-orchid fin membrane
FIN_ORCHID = 2        # Iridescent translucent pearl-lavender / orchid inner scalloped fin web
MARINE_SKIN = 3       # Wet glistening deep-azure / cerulean marine skin + lateral-line dots
BIOLUM_CYAN = 4       # Emissive icy-cyan bioluminescence (material slot 1!)
WATER_RIBBON = 5      # Translucent frothy aquamarine-glass swirling collar water-ribbons
ABYSSAL_DEEP = 6      # Deep sapphire-teal organic gill-recess & dorsal spine marine tissue
TRANSPONDER_TRIM = 7  # Lightweight brushed titanium-pearl hydro-acoustic transponder clasp
PEARL_BELLY = 8       # Luminous pearlescent lavender-aqua ventral sternum/belly/inner-limb skin
EYE_CORNEA = 9        # Crystalline sea-ice cyan cornea halo framing Gaze
VEIL_INNER = 10       # Iridescent deep-azure / pearl-orchid inner lining for double-sided drapes
MARINE_LIPS = 11      # Smooth wet cerulean-orchid sculpted marine lips

PALETTE = "2a7aa0 68cee0 d2a8dc 4aa0c4 9cfcff"
FINISH = ["68dce8", "1e5a7e", "8ca4b8", "c8d4ea", "a6eef5", "2c6e98", "68a8ca"]
SURFACE_KINDS = {
    0: "cloth", 1: "biolum", 2: "biolum", 3: "biolum", 4: "signal",
    5: "glass", 6: "biolum", 7: "metal", 8: "biolum", 9: "glass",
    10: "cloth", 11: "skin",
}

HEAD_PIVOT = (0.0, 0.0, 1.483)
EYE_Z = 1.665        # Exact 1.483 + 0.182 to match voyager_registry.gd gaze.position.y
MOUTH_Z = 1.599      # Serene graceful marine facial proportion


def _bezier(pts, t):
    """Evaluate a Bezier curve of arbitrary degree at t in [0, 1]."""
    arr = [Vector(p) for p in pts]
    while len(arr) > 1:
        arr = [arr[i].lerp(arr[i + 1], t) for i in range(len(arr) - 1)]
    return arr[0]


def _panel(s, rows, tile, flip=False):
    """Emit an open smooth sheet with consistent outward winding."""
    s.rings([row[::-1] for row in rows] if flip else rows, tile, True, False)


def _webbed_fin_fan(s, ray_curves, normal_hint, thickness=0.0024, scallop_depth=0.22,
                    web_tile=FIN_ORCHID, back_tile=FIN_MEMBRANE, ray_tile=FIN_MEMBRANE,
                    ray_r0=0.0036, ray_r1=0.0009, glow_tips=True,
                    samples_along=14, sub_between=5, flip_front=False):
    """Sculpt a continuous double-sided scalloped webbed aquatic fin fan (like a betta/manta fin)
    spanned smoothly across an ordered sequence of curved Bezier fin-ray spines.
    Produces delicate translucent ribbed membranes with crisp scalloped notches between rays —
    ZERO blocky armor plates and ZERO isolated straight spikes!"""
    nhint = Vector(normal_hint).normalized()
    n_rays = len(ray_curves)
    # Sample each ray curve from root (t=0) to tip (t=1)
    sampled_rays = [
        [_bezier(rc, j / (samples_along - 1)) for j in range(samples_along)]
        for rc in ray_curves
    ]

    # Build continuous 2D grid: rows along v (root->outer scalloped edge), cols along u (ray 0 -> ray N-1)
    total_cols = (n_rays - 1) * sub_between + 1
    front_rows = [[] for _ in range(samples_along)]
    back_rows = [[] for _ in range(samples_along)]

    for ci in range(total_cols):
        seg = min(ci // sub_between, n_rays - 2)
        local_u = (ci - seg * sub_between) / float(sub_between)
        # Smooth Hermite interpolation between adjacent rays
        su = local_u * local_u * (3.0 - 2.0 * local_u)
        # Graceful betta-fin concave scallop notch between consecutive ray tips!
        scallop = sin(pi * local_u) ** 1.25
        # Subtle organic membrane camber between rays (bowing slightly toward normal_hint)
        camber = sin(pi * local_u)

        for vi in range(samples_along):
            v_frac = vi / float(samples_along - 1)
            # Pull outer trailing edge inward between rays to carve crisp scalloped webbing!
            t_eff = v_frac * (1.0 - scallop_depth * scallop * (v_frac ** 1.35))
            t_idx = t_eff * (samples_along - 1)
            i0 = min(int(t_idx), samples_along - 2)
            ft = t_idx - i0

            p_a = sampled_rays[seg][i0].lerp(sampled_rays[seg][i0 + 1], ft)
            p_b = sampled_rays[seg + 1][i0].lerp(sampled_rays[seg + 1][i0 + 1], ft)
            p = p_a.lerp(p_b, su)

            # Estimate local fin surface normal
            t_dir = (sampled_rays[seg][min(i0 + 1, samples_along - 1)] - sampled_rays[seg][max(i0 - 1, 0)])
            u_dir = p_b - p_a
            n_loc = t_dir.cross(u_dir)
            if n_loc.length < 1e-6:
                n_loc = nhint
            else:
                n_loc = n_loc.normalized()
                if n_loc.dot(nhint) < 0.0:
                    n_loc = -n_loc

            # Taper membrane thickness cleanly from root to delicate translucent scalloped edge
            half_th = thickness * (1.0 - 0.65 * v_frac) * (0.65 + 0.35 * (1.0 - camber))
            bow = thickness * 0.9 * camber * sin(pi * v_frac)
            front_rows[vi].append(tuple(p + n_loc * (half_th + bow)))
            back_rows[vi].append(tuple(p - n_loc * (half_th - bow)))

    _panel(s, front_rows, web_tile, flip=flip_front)
    _panel(s, back_rows, back_tile, flip=not flip_front)

    # Sculpted slender cartilaginous fin-rays reinforcing the translucent membrane
    for pts in sampled_rays:
        s.line([tuple(p) for p in pts], ray_r0, ray_tile, ray_r1, n=6)
        if glow_tips:
            s.orb(tuple(pts[-1]), (ray_r1 * 1.45,) * 3, BIOLUM_CYAN, 7, 5)

    # Delicate luminous scalloped trailing edge filament
    if glow_tips:
        s.line(front_rows[-1], max(ray_r1 * 0.85, 0.0008), FIN_MEMBRANE, max(ray_r1 * 0.85, 0.0008), n=5)


def _trailing_limb_fin(s, root_pts, span_pts, normal_hint,
                       tile_outer=FIN_MEMBRANE, tile_inner=FIN_ORCHID,
                       scallops=3.5, scallop_amp=0.22, thickness=0.0024,
                       n_rays=4, steps_u=26, steps_v=10, flip_outer=False, glow_edge=True):
    """Sculpt a sleek tapered double-sided aquatic membrane fin along a limb (shoulder, forearm, calf).
    `root_pts` traces the attachment ridge along the limb; `span_pts` traces the free trailing outer arc.
    Produces an ultra-graceful ribbed scalloped betta/manta membrane sweeping into a trailing glide!"""
    nhint = Vector(normal_hint).normalized()
    outer_rows = [[] for _ in range(steps_v)]
    inner_rows = [[] for _ in range(steps_v)]

    roots = [_bezier(root_pts, ui / float(steps_u - 1)) for ui in range(steps_u)]
    spans = [_bezier(span_pts, ui / float(steps_u - 1)) for ui in range(steps_u)]

    for ui in range(steps_u):
        u = ui / float(steps_u - 1)
        p_root = roots[ui]
        p_span = spans[ui]
        # Graceful scalloped trailing edge envelope (tapers cleanly to 0 at top & bottom roots!)
        env = sin(pi * (u ** 0.84)) ** 0.62
        notch = 1.0 - scallop_amp * (0.5 - 0.5 * cos(tau * scallops * u)) * sin(pi * u)
        reach = env * notch

        tang = roots[min(ui + 1, steps_u - 1)] - roots[max(ui - 1, 0)]
        out_v = p_span - p_root
        n_loc = tang.cross(out_v)
        if n_loc.length < 1e-6:
            n_loc = nhint
        else:
            n_loc = n_loc.normalized()
            if n_loc.dot(nhint) < 0.0:
                n_loc = -n_loc

        for vi in range(steps_v):
            v = vi / float(steps_v - 1)
            # Slight graceful hydrodynamic arch in the membrane
            p = p_root.lerp(p_span, v * reach)
            wave = 0.0045 * sin(pi * 2.2 * u + 1.2 * v) * (v ** 1.2) * env
            half_th = thickness * (1.0 - 0.68 * v) * (0.4 + 0.6 * env)
            outer_rows[vi].append(tuple(p + n_loc * (wave + half_th)))
            inner_rows[vi].append(tuple(p + n_loc * (wave - half_th)))

    _panel(s, outer_rows, tile_outer, flip=flip_outer)
    _panel(s, inner_rows, tile_inner, flip=not flip_outer)

    # Smooth fleshy leading fin-base ridge anchoring cleanly into the limb skin
    s.line([tuple(p) for p in roots], thickness * 1.45, MARINE_SKIN, thickness * 0.85, n=6)

    # Delicate radiating cartilaginous fin-rays sweeping diagonally from limb root toward trailing edge
    for ri in range(n_rays):
        u_start = 0.14 + 0.66 * (ri / max(n_rays - 1, 1))
        u_end = min(0.95, u_start + 0.16)
        ray_pts = []
        for k in range(8):
            f = k / 7.0
            uu = u_start + (u_end - u_start) * f
            idx = uu * (steps_u - 1)
            i0 = min(int(idx), steps_u - 2)
            ft = idx - i0
            pr = roots[i0].lerp(roots[i0 + 1], ft)
            ps = spans[i0].lerp(spans[i0 + 1], ft)
            env = sin(pi * (uu ** 0.84)) ** 0.62
            notch = 1.0 - scallop_amp * (0.5 - 0.5 * cos(tau * scallops * uu)) * sin(pi * uu)
            ray_pts.append(tuple(pr.lerp(ps, f * env * notch)))
        s.line(ray_pts, 0.0022, FIN_MEMBRANE, 0.0007, n=5)

    # Subtle glowing bioluminescent trailing edge filament
    if glow_edge:
        s.line(outer_rows[-1][2:-2], 0.0011, BIOLUM_CYAN, 0.0007, n=5)


def _water_ribbon(s, spine_pts, width_base, width_peak, thick_base, normal_hint,
                  tile=WATER_RIBBON, glow_core=True, twist=0.85, wave_amp=0.009,
                  steps=26, ring_n=10):
    """Sculpt a fluid, sinuous, translucent aquamarine water-membrane ribbon (for Naia's signature
    floating clavicle water-ribbons from SourceCrops/13.jpg!)."""
    nhint = Vector(normal_hint).normalized()
    pts = [_bezier(spine_pts, j / (steps - 1)) for j in range(steps)]
    rows = []
    core_pts = []

    for j, p in enumerate(pts):
        t = j / (steps - 1)
        p0 = pts[max(0, j - 1)]
        p1 = pts[min(steps - 1, j + 1)]
        tang = (p1 - p0).normalized()

        side_v = nhint - tang * nhint.dot(tang)
        if side_v.length < 1e-5:
            side_v = tang.orthogonal()
        side_v = side_v.normalized()
        norm_v = tang.cross(side_v).normalized()

        ang = twist * t + 0.30 * sin(pi * 2.5 * t)
        ca_t, sa_t = cos(ang), sin(ang)
        b_dir = side_v * ca_t + norm_v * sa_t
        n_dir = -side_v * sa_t + norm_v * ca_t

        env = sin(pi * (t ** 0.70)) ** 0.68
        w = (width_base * (1.0 - t) ** 1.15 + width_peak * env) * (1.0 - 0.88 * (t ** 2.6))
        w = max(w, 0.0010)
        th = max(thick_base * ((1.0 - t) ** 0.78) * (0.45 + 0.55 * env), 0.0009)

        p_wave = p + n_dir * (wave_amp * sin(pi * 2.4 * t) * (t ** 0.85))
        ring = []
        for k in range(ring_n):
            a = tau * k / ring_n
            ca, sa = cos(a), sin(a)
            u_off = w * ca
            v_off = th * (sa * (0.42 + 0.58 * (1.0 - ca * ca)))
            cup = 0.28 * w * (ca * ca) * sin(pi * t)
            ring.append(p_wave + b_dir * u_off + n_dir * (v_off + cup))
        rows.append(ring)
        core_pts.append(p_wave)

    tip_pt = pts[-1] + (pts[-1] - pts[-2]).normalized() * 0.005
    rows.append([tip_pt for _ in range(ring_n)])
    s.rings(rows, tile, True, True)
    if glow_core:
        s.line(core_pts[1:-1], max(thick_base * 0.38, 0.0012), BIOLUM_CYAN, 0.0005, n=5)


def _sensor_dots(s, pts, r=0.0024, tile=BIOLUM_CYAN):
    """Place delicate flush bioluminescent pressure-sensor lateral-line dots along a curve."""
    for idx, p in enumerate(pts):
        rad = r * (0.75 + 0.35 * sin(pi * (idx + 0.5) / max(len(pts), 1)))
        s.orb(p, (rad, rad * 0.75, rad), tile, 7, 5)


# =============================================================================
# 1. SERENE ABYSSAL HEAD, DORSAL CREST, BETTA EAR FANS, GAZE & LIPS
# =============================================================================

# Graceful heart-oval aquatic mermaid cranium (matching SourceCrops/13.jpg!)
# (dh_from_eye_mm, half_w_mm, front_depth_mm, side_y_mm, back_depth_mm)
_SKULL = (
    (-114,  9, 70, 22,  32),
    (-108, 25, 84, 17,  14),
    (-94,  40, 93, 12, -16),
    (-76,  52, 99,  7, -45),
    (-56,  64, 103, 4, -69),
    (-34,  76, 108, 2, -86),
    (-12,  85, 111, 1, -98),
    (10,   89, 111, 1, -104),
    (36,   90, 110, 2, -106),
    (64,   87, 107, 3, -104),
    (90,   80, 100, 5, -97),
    (112,  67, 87,  7, -85),
    (128,  48, 66,  9, -66),
    (138,  26, 38, 10, -42),
    (143,   8, 13, 10, -18),
)


def _skull_section(h_mm):
    for a, b in zip(_SKULL, _SKULL[1:]):
        if h_mm <= b[0]:
            t = (h_mm - a[0]) / (b[0] - a[0])
            return tuple(u + t * (v - u) for u, v in zip(a[1:], b[1:]))
    return _SKULL[-1][1:]


def _face_depth(x_mm, h_mm):
    """Smooth parametric abyssal mermaid craniofacial relief in mm (positive = forward -Y)."""
    w, front, side, _ = _skull_section(h_mm)
    ax = abs(x_mm)
    span = sqrt(max(0.0, 1.0 - min(1.0, (ax / max(w, 1e-3)) ** 2.4)))

    def pair(cx, ch, rx, rh):
        return exp(-((ax - cx) / rx) ** 2 - ((h_mm - ch) / rh) ** 2)

    def mid(ch, rx, rh):
        return exp(-(ax / rx) ** 2 - ((h_mm - ch) / rh) ** 2)

    # Gentle swept aquatic brow & serene almond orbital socket
    brow_h = 19.5 + 0.16 * min(ax, 42.0) - 0.10 * max(0.0, ax - 42.0)
    orbit = (
        8.2 * pair(33.0, brow_h, 26.0, 7.6)
        + 3.6 * pair(7.5, 16.0, 9.0, 11.0)
        - 10.6 * pair(34.5, 0.0, 19.5, 9.6)
        + 4.8 * pair(58.5, 4.5, 14.0, 18.0)
    )
    # Sleek central hydrodynamic forehead keel leading seamlessly into dorsal fin crest!
    forehead = (
        4.4 * mid(62.0, 12.5, 38.0)
        + 2.4 * pair(26.0, 56.0, 14.0, 22.0)
    )
    # Delicate refined aquatic nose bridge & soft tip
    nose = (
        10.8 * mid(-13.0, 9.2, 28.0)
        + 10.4 * mid(-32.5, 10.6, 8.2)
        + 5.6 * pair(10.2, -35.5, 5.4, 4.6)
        - 1.6 * pair(6.8, -39.5, 2.8, 1.8)
    )
    # Graceful high mermaid cheekbones & soft heart-shaped tapered chin
    cheeks = (
        12.4 * pair(44.5, -17.5, 22.5, 16.5)
        - 4.8 * pair(50.0, -54.0, 15.0, 20.0)
    )
    # Calm, serene mouth mound & soft graceful chin
    mouth_zone = (
        7.6 * mid(-64.5, 25.5, 17.0)
        + 2.0 * pair(4.0, -48.5, 2.6, 5.8)
        - 2.2 * mid(-65.5, 19.5, 4.0)
        - 1.2 * mid(-81.5, 17.5, 5.8)
        + 8.6 * mid(-97.0, 17.5, 13.5)
    )
    return side + span * (front - side + orbit + forehead + nose + cheeks + mouth_zone)


def _face_pt(x_mm, h_mm, lift_mm=0.0):
    return (x_mm * 0.001, -(_face_depth(x_mm, h_mm) + lift_mm) * 0.001, EYE_Z + h_mm * 0.001)


def _almond_eye_mesh(s, side, ex_mm, y_base, z_base, w_mm, h_mm, lift_mm, tile):
    """Build a crisp serene almond luminous marine eye surface."""
    ex = side * ex_mm * 0.001
    rows = []
    for frac in (1.0, 0.78, 0.52, 0.26, 0.02):
        row = []
        for k in range(28):
            a = tau * k / 28
            ca, sa = cos(a), sin(a)
            u = w_mm * frac * ca
            almond = max(0.0, 1.0 - 0.90 * (ca * ca)) ** 0.55
            tilt = 2.2 * (u / max(w_mm, 1e-3))
            v = h_mm * frac * sa * (0.42 + 0.58 * almond) + tilt
            dome = (1.0 - frac * frac) * 4.8 - 3.5 * ((u / max(w_mm, 1e-3)) ** 2)
            row.append((ex + side * u * 0.001, y_base - (lift_mm + dome) * 0.001, z_base + v * 0.001))
        rows.append(row)
    s.rings(rows, tile, True, True)


def _build_head(s):
    s.group("Head", HEAD_PIVOT)

    # Seamless sculpted marine neck overlapping torso trapezius smoothly
    s.form([
        (1.466, 0.063, 0.060,  0.008),
        (1.504, 0.058, 0.056,  0.005),
        (1.540, 0.055, 0.055, -0.003),
        (1.568, 0.057, 0.061, -0.011),
        (1.600, 0.059, 0.063, -0.008),
    ], MARINE_SKIN, 32)

    # High-res sculpted abyssal mermaid craniofacial mesh
    heights = (
        [-114, -110, -106, -100, -94]
        + list(range(-88, 98, 3))
        + [102, 108, 114, 120, 126, 132, 138, 143]
    )
    rows = []
    for h_mm in heights:
        w, _, side, back = _skull_section(h_mm)
        row = []
        for j in range(-38, 39):
            t = j / 38.0
            x_mm = w * t * (1.04 - 0.04 * t * t)
            row.append(_face_pt(x_mm, h_mm))
        for j in range(1, 24):
            a = pi * j / 24.0
            x_mm = w * cos(a)
            depth_mm = side + (back - side) * sin(a)
            if h_mm > 24:
                depth_mm -= 5.0 * sin(a) * exp(-((h_mm - 76.0) / 50.0) ** 2)
            row.append((x_mm * 0.001, -depth_mm * 0.001, EYE_Z + h_mm * 0.001))
        rows.append(row)
    s.rings(rows, MARINE_SKIN, True, True)

    # Subtle sculpted eyelids, delicate aquatic cheek/brow ridges & bioluminescent pressure-sensor dots
    for side in (-1, 1):
        ex = side * 34.5
        for upper in (True, False):
            lid_rows = [[] for _ in range(4)]
            for k in range(21):
                t = k / 10.0 - 1.0
                tilt = 2.2 * t + 0.7 * max(0.0, t) ** 2
                arch = (7.6 if upper else -6.0) * max(0.0, 1.0 - 0.98 * t * t) ** 0.72
                x_mm = ex + side * 18.6 * t
                h_edge = tilt + arch
                for ri, (dh, lift) in enumerate(
                    ((0.0, 2.0), (1.7, 3.3), (4.2, 2.2), (7.4, 0.1)) if upper
                    else ((0.0, 1.8), (-1.4, 2.8), (-3.6, 1.6), (-6.2, 0.0))
                ):
                    lid_rows[ri].append(_face_pt(x_mm, h_edge + dh, lift))
            _panel(s, lid_rows, ABYSSAL_DEEP if upper else MARINE_SKIN, flip=(side < 0) ^ upper)

        # Delicate aquatic gill-slit micro-contours & glowing pressure-sensor dots along temples & neck!
        temple_dots = [
            _face_pt(side * (56.0 + 18.0 * t), 22.0 + 26.0 * t + 5.0 * sin(pi * t), 1.4)
            for t in np.linspace(0.0, 1.0, 5)
        ]
        _sensor_dots(s, temple_dots, r=0.0022)
        cheek_dots = [
            _face_pt(side * (56.0 - 12.0 * t), -14.0 - 24.0 * t, 1.3)
            for t in np.linspace(0.0, 1.0, 4)
        ]
        _sensor_dots(s, cheek_dots, r=0.0019)

        # Subtle neck lateral gill ridges & glowing hydro-sensor line
        for gi in range(3):
            gz = 1.546 - 0.022 * gi
            s.line([
                (side * 0.044, -0.028, gz + 0.005),
                (side * 0.056, -0.006, gz),
                (side * 0.054,  0.018, gz - 0.004),
            ], 0.0022, ABYSSAL_DEEP, 0.0012, n=5)
        _sensor_dots(s, [
            (side * 0.036, -0.048, 1.538),
            (side * 0.042, -0.042, 1.514),
            (side * 0.048, -0.036, 1.490),
        ], r=0.0020)

    # Subtle recessed inner mouth pocket behind Lips
    s.orb(_face_pt(0.0, -65.5, -1.8), (0.019, 0.005, 0.0040), ABYSSAL_DEEP, 14, 6)

    # -------------------------------------------------------------------------
    # ICONIC SWEEPING CRANIAL DORSAL FIN CREST (EXACT SourceCrops/13.jpg!)
    # Continuous double-sided scalloped webbed dorsal fin arching from upper
    # forehead up over the crown and sweeping back down to the nape!
    # -------------------------------------------------------------------------
    dorsal_rays = [
        # Ray 0: Swept forward-rising brow crest apex (highest sweeping peak!)
        [(0.0, -0.088, EYE_Z + 0.072),
         (0.0, -0.064, EYE_Z + 0.145),
         (0.0, -0.028, EYE_Z + 0.214),
         (0.0,  0.006, EYE_Z + 0.258)],
        # Ray 1: Swept tall crown peak
        [(0.0, -0.042, EYE_Z + 0.118),
         (0.0,  0.004, EYE_Z + 0.184),
         (0.0,  0.058, EYE_Z + 0.236),
         (0.0,  0.098, EYE_Z + 0.264)],
        # Ray 2: Mid-crown dorsal sweep
        [(0.0,  0.022, EYE_Z + 0.128),
         (0.0,  0.072, EYE_Z + 0.172),
         (0.0,  0.122, EYE_Z + 0.204),
         (0.0,  0.158, EYE_Z + 0.218)],
        # Ray 3: Upper occipital sweep
        [(0.0,  0.078, EYE_Z + 0.096),
         (0.0,  0.126, EYE_Z + 0.120),
         (0.0,  0.168, EYE_Z + 0.138),
         (0.0,  0.194, EYE_Z + 0.144)],
        # Ray 4: Nape trailing dorsal fin root
        [(0.0,  0.098, EYE_Z + 0.032),
         (0.0,  0.136, EYE_Z + 0.042),
         (0.0,  0.168, EYE_Z + 0.046),
         (0.0,  0.184, EYE_Z + 0.042)],
        # Ray 5: Lower nape anchor tapering smoothly into neck spine
        [(0.0,  0.072, EYE_Z - 0.052),
         (0.0,  0.104, EYE_Z - 0.058),
         (0.0,  0.130, EYE_Z - 0.068),
         (0.0,  0.140, EYE_Z - 0.082)],
    ]
    _webbed_fin_fan(
        s, dorsal_rays, normal_hint=(1.0, 0.0, 0.0),
        thickness=0.0028, scallop_depth=0.26,
        web_tile=FIN_ORCHID, back_tile=FIN_ORCHID, ray_tile=FIN_MEMBRANE,
        ray_r0=0.0044, ray_r1=0.0010, glow_tips=True,
        samples_along=14, sub_between=6, flip_front=False,
    )
    # Smooth fleshy aqua dorsal crest base ridge along the scalp midline
    s.line([
        (0.0, -0.094, EYE_Z + 0.056),
        (0.0, -0.052, EYE_Z + 0.118),
        (0.0,  0.022, EYE_Z + 0.134),
        (0.0,  0.086, EYE_Z + 0.094),
        (0.0,  0.098, EYE_Z + 0.014),
        (0.0,  0.068, EYE_Z - 0.064),
    ], 0.0085, MARINE_SKIN, 0.0045, n=8)

    # -------------------------------------------------------------------------
    # ICONIC SWEPT BETTA / MANTA EAR FIN FANS (EXACT SourceCrops/13.jpg!)
    # Broad, luminous, scalloped translucent lavender-to-aqua fans flaring
    # gracefully from behind both temples — ZERO rigid separate spikes!
    # -------------------------------------------------------------------------
    for side in (-1, 1):
        ear_rays = [
            # Ray 0: Swept upper temple-ear apex fin spine
            [(side * 0.078,  0.002, EYE_Z + 0.048),
             (side * 0.128,  0.032, EYE_Z + 0.096),
             (side * 0.184,  0.068, EYE_Z + 0.146),
             (side * 0.222,  0.098, EYE_Z + 0.182)],
            # Ray 1: Upper-mid broad fan ray
            [(side * 0.085,  0.008, EYE_Z + 0.024),
             (side * 0.142,  0.040, EYE_Z + 0.054),
             (side * 0.204,  0.078, EYE_Z + 0.082),
             (side * 0.242,  0.106, EYE_Z + 0.102)],
            # Ray 2: Primary lateral betta ear ray
            [(side * 0.086,  0.012, EYE_Z - 0.002),
             (side * 0.140,  0.044, EYE_Z + 0.006),
             (side * 0.194,  0.078, EYE_Z + 0.014),
             (side * 0.224,  0.102, EYE_Z + 0.018)],
            # Ray 3: Lower-mid swept ear ray
            [(side * 0.080,  0.016, EYE_Z - 0.028),
             (side * 0.124,  0.046, EYE_Z - 0.036),
             (side * 0.166,  0.074, EYE_Z - 0.044),
             (side * 0.188,  0.094, EYE_Z - 0.050)],
            # Ray 4: Delicate lower jaw-line trailing ear finlet
            [(side * 0.068,  0.016, EYE_Z - 0.054),
             (side * 0.098,  0.040, EYE_Z - 0.074),
             (side * 0.124,  0.064, EYE_Z - 0.094),
             (side * 0.136,  0.078, EYE_Z - 0.110)],
        ]
        _webbed_fin_fan(
            s, ear_rays, normal_hint=(side * 0.32, -0.92, 0.20),
            thickness=0.0022, scallop_depth=0.25,
            web_tile=FIN_ORCHID, back_tile=FIN_MEMBRANE, ray_tile=FIN_MEMBRANE,
            ray_r0=0.0038, ray_r1=0.0009, glow_tips=True,
            samples_along=14, sub_between=5, flip_front=(side < 0),
        )
        # Smooth organic aqua ear-root collar blending ear fan seamlessly into skull
        s.line([
            (side * 0.078,  0.000, EYE_Z + 0.050),
            (side * 0.086,  0.008, EYE_Z + 0.010),
            (side * 0.081,  0.014, EYE_Z - 0.028),
            (side * 0.066,  0.014, EYE_Z - 0.058),
        ], 0.0078, MARINE_SKIN, 0.0046, n=8)

    # -------------------------------------------------------------------------
    # GAZE (Pivot MUST be at Z = 1.665 = 1.483 + 0.182 for voyager_registry.gd!)
    # Serene luminous deep-sea pure ice-cyan-white almond eyes (SourceCrops/13.jpg!)
    # -------------------------------------------------------------------------
    s.group("Gaze", (0.0, -0.106, EYE_Z))
    for side in (-1, 1):
        _almond_eye_mesh(s, side, 34.5, -0.101, EYE_Z, 17.2, 7.2, 0.0, EYE_CORNEA)
        _almond_eye_mesh(s, side, 34.5, -0.103, EYE_Z + 0.0004, 13.4, 5.7, 2.1, BIOLUM_CYAN)

    # -------------------------------------------------------------------------
    # LIPS (Pivot centered on mouth at MOUTH_Z = 1.599 for smooth speech scaling)
    # -------------------------------------------------------------------------
    s.group("Lips", (0.0, -0.108, MOUTH_Z))
    up_rows = [[] for _ in range(5)]
    lo_rows = [[] for _ in range(5)]
    for k in range(25):
        t = k / 12.0 - 1.0
        x_mm = 24.5 * t
        env = max(0.0, 1.0 - 0.96 * t * t) ** 0.65
        cupid = 1.9 * exp(-((abs(t) - 0.24) / 0.18) ** 2) - 0.8 * exp(-(t / 0.13) ** 2)
        serene = 1.5 * t * t
        seam_h = -65.5 + serene
        for ri, (dh, lift) in enumerate((
            (0.1, 1.7), (1.7, 4.1), (3.5 + cupid, 4.3), (5.4 + cupid, 2.6), (7.0 + cupid, 0.2)
        )):
            up_rows[ri].append(_face_pt(x_mm, seam_h + dh * env, lift * env + 0.3))
        for ri, (dh, lift) in enumerate((
            (-0.1, 1.5), (-2.1, 4.4), (-4.4, 4.6), (-6.7, 2.5), (-8.5, 0.1)
        )):
            lo_rows[ri].append(_face_pt(x_mm, seam_h + dh * env, lift * env + 0.3))
    _panel(s, up_rows, MARINE_LIPS, flip=False)
    _panel(s, lo_rows, MARINE_LIPS, flip=True)
    s.line(up_rows[0][3:-3], 0.0006, ABYSSAL_DEEP, 0.0003, n=5)

    s.group("Head", HEAD_PIVOT)


# =============================================================================
# 2. SLEEK ABYSSAL TORSO, WATER-RIBBON COLLAR & HYDRO-ACOUSTIC TRANSPONDER
# =============================================================================

# Slender, hydrodynamic swimmer's torso profile with graceful hourglass & seamless neck sweep
_TORSO_PROF = (
    (0.798, 0.086, 0.082,  0.006),
    (0.855, 0.136, 0.102,  0.004),
    (0.913, 0.160, 0.114,  0.002),  # sleek hip crest
    (0.975, 0.146, 0.106,  0.000),
    (1.048, 0.120, 0.095,  0.002),  # slender swimmer's waist
    (1.122, 0.131, 0.104,  0.000),  # lower ribcage
    (1.198, 0.156, 0.118, -0.004),  # mid ribcage
    (1.276, 0.184, 0.124, -0.006),  # graceful upper chest
    (1.348, 0.214, 0.112, -0.002),  # seamless deltoid shoulder transition
    (1.388, 0.192, 0.099,  0.002),  # smooth clavicle shelf
    (1.428, 0.130, 0.085,  0.006),  # trapezius slope
    (1.464, 0.083, 0.071,  0.007),  # lower neck
    (1.504, 0.061, 0.059,  0.007),  # mid neck
    (1.548, 0.055, 0.054,  0.005),  # upper neck overlapping Head seamlessly
)


def _torso_sec(z):
    for a, b in zip(_TORSO_PROF, _TORSO_PROF[1:]):
        if z <= b[0]:
            t = (z - a[0]) / (b[0] - a[0])
            return tuple(u + t * (v - u) for u, v in zip(a[1:], b[1:]))
    return _TORSO_PROF[-1][1:]


def _torso_surf(z, ang, ease=0.0):
    """Evaluate torso surface point at height z and azimuth ang (-pi/2 is front -Y, +pi/2 is back +Y)."""
    w, d, y0 = _torso_sec(min(max(z, 0.798), 1.548))
    ca, sa = cos(ang), sin(ang)
    x = (w + ease) * ca
    y = y0 + (d + ease) * sa
    front = max(0.0, -sa)
    back = max(0.0, sa)
    ax = abs(x)

    scm_x = 0.013 + 0.036 * max(0.0, min(1.0, (z - 1.392) / 0.135))
    clav_z = 1.378 + 0.014 * min(1.0, ax / 0.14)
    # Graceful feminine mermaid bust, clavicle, slender concave waist & soft abdominal contour
    chest_c = (
        0.029 * exp(-((ax - 0.070) / 0.050) ** 2 - ((z - 1.264) / 0.048) ** 2)
        + 0.011 * exp(-((ax - 0.088) / 0.064) ** 2 - ((z - clav_z) / 0.013) ** 2)
        - 0.007 * exp(-(ax / 0.022) ** 2 - ((z - 1.386) / 0.018) ** 2)
        - 0.011 * exp(-(ax / 0.026) ** 2 - ((z - 1.262) / 0.062) ** 2)
        + 0.006 * exp(-((ax - 0.032) / 0.028) ** 2 - ((z - 1.095) / 0.078) ** 2)
        - 0.004 * exp(-(ax / 0.014) ** 2 - ((z - 1.050) / 0.095) ** 2)
        + 0.005 * exp(-((ax - scm_x) / 0.011) ** 2 - ((z - 1.458) / 0.058) ** 2)
    ) * front
    back_c = (
        0.011 * exp(-((ax - 0.072) / 0.048) ** 2 - ((z - 1.305) / 0.062) ** 2)
        - 0.011 * exp(-(ax / 0.020) ** 2 - ((z - 1.180) / 0.190) ** 2)
        + 0.011 * exp(-((ax - 0.064) / 0.052) ** 2 - ((z - 0.905) / 0.065) ** 2)
    ) * back
    return (x, y - chest_c + back_c, z)


def _build_torso(s):
    s.group("Chest", (0.0, 0.0, 0.913))

    # 1. Continuous high-res sculpted glossy cerulean marine torso
    zs = np.linspace(0.798, 1.548, 58)
    n_ang = 56
    rows = [[_torso_surf(z, tau * j / n_ang, 0.0) for j in range(n_ang)] for z in zs]
    s.rings(rows, MARINE_SKIN, True, True)

    # 2. Flush Pearlescent Pale-Lavender Ventral Belly & Sternum Contour (EXACT SourceCrops/13.jpg!)
    # Gives Naia her iconic luminous pale-lavender/ice sternum, midriff, and smooth lower belly!
    belly_rows = []
    for vi, v in enumerate(np.linspace(0.0, 1.0, 26)):
        z = 0.875 + 0.510 * v
        # Narrow at lower pelvis, widens gracefully across midriff, splits smoothly between bust up to throat!
        mid_w = (
            0.34 * exp(-((z - 1.055) / 0.135) ** 2)
            + 0.22 * exp(-((z - 1.320) / 0.095) ** 2)
            + 0.14 * exp(-((z - 0.910) / 0.070) ** 2)
        )
        half_ang = 0.16 + mid_w
        row = []
        for ui, u in enumerate(np.linspace(-1.0, 1.0, 19)):
            ang = -pi * 0.5 + u * half_ang
            # Feather edge thickness smoothly to 0 so it merges organically into MARINE_SKIN!
            feather = (1.0 - u * u) ** 0.55 * sin(pi * v) ** 0.35
            row.append(_torso_surf(z, ang, 0.0024 * feather))
        belly_rows.append(row)
    _panel(s, belly_rows, PEARL_BELLY, flip=False)

    # 3. Glossy Organic Aquamarine Bio-Bust & Smooth Ribbed Flank Gill-Contours (ZERO heavy plating!)
    for side in (-1, 1):
        # Smooth teardrop-organic translucent aqua bio-shell contour (flush & supple, like 13.jpg!)
        bust_rows = []
        for vi, v in enumerate(np.linspace(0.0, 1.0, 12)):
            row = []
            for ui, u in enumerate(np.linspace(0.0, 1.0, 15)):
                a_s = -pi * 0.5 + side * (0.14 + 0.72 * u)
                z_lo = 1.216 + 0.022 * ((u - 0.42) ** 2) * 3.0
                z_hi = 1.318 - 0.018 * ((u - 0.46) ** 2) * 2.5
                z = z_lo + (z_hi - z_lo) * v
                env = sin(pi * u) ** 0.65 * sin(pi * v) ** 0.65
                row.append(_torso_surf(z, a_s, 0.0055 * env))
            bust_rows.append(row)
        _panel(s, bust_rows, FIN_MEMBRANE, flip=(side < 0))

        # 4 delicate curved organic lateral gill-ribs sweeping around waist/flanks (13.jpg!)
        for gi in range(4):
            z0 = 1.185 - 0.044 * gi
            rib_pts = [
                _torso_surf(z0 - 0.016 * t + 0.008 * sin(pi * t),
                            -pi * 0.5 + side * (0.52 + 0.86 * t),
                            0.0042 * sin(pi * t) + 0.0012)
                for t in np.linspace(0.0, 1.0, 12)
            ]
            s.line(rib_pts, 0.0038, FIN_MEMBRANE if gi % 2 == 0 else ABYSSAL_DEEP, 0.0018, n=6)

        # Glowing lateral-line pressure-sensor dot clusters along upper flank & clavicle
        flank_dots = [
            _torso_surf(1.225 - 0.240 * t, -pi * 0.5 + side * (0.98 + 0.14 * sin(pi * t)), 0.0032)
            for t in np.linspace(0.0, 1.0, 7)
        ]
        _sensor_dots(s, flank_dots, r=0.0028)

        # Smooth sculpted organic aqua hip-fin roll crest framing the pelvic transition into Flap0/1!
        hip_crest_pts = [
            _torso_surf(0.868 + 0.072 * (t ** 0.78) - 0.014 * (t ** 2.2),
                        -pi * 0.5 + side * (0.28 + 1.98 * t),
                        0.008 + 0.009 * sin(pi * t))
            for t in np.linspace(0.0, 1.0, 16)
        ]
        s.line(hip_crest_pts, 0.0065, FIN_MEMBRANE, 0.0055, n=8)
        # Subtle glowing edge line along the sculpted hip-fin crest
        s.line([
            _torso_surf(0.874 + 0.072 * (t ** 0.78) - 0.014 * (t ** 2.2),
                        -pi * 0.5 + side * (0.34 + 1.72 * t),
                        0.014 + 0.007 * sin(pi * t))
            for t in np.linspace(0.0, 1.0, 14)
        ], 0.0015, BIOLUM_CYAN, 0.0010, n=5)

    # -------------------------------------------------------------------------
    # 4. SIGNATURE FLOATING WATER-MEMBRANE COLLAR RIBBONS (EXACT SourceCrops/13.jpg!)
    # Two sinuous, translucent aquamarine sea-water ribbons rising from her
    # clavicles, looping gracefully outward & upward past her shoulders/neck!
    # -------------------------------------------------------------------------
    for side in (-1, 1):
        # Smooth organic clavicle crest launching the floating water-ribbon
        clav_root = [
            _torso_surf(1.335 + 0.044 * t, -pi * 0.5 + side * (0.14 + 0.78 * t), 0.007 + 0.005 * sin(pi * t))
            for t in np.linspace(0.0, 1.0, 12)
        ]
        s.line(clav_root, 0.0075, WATER_RIBBON, 0.0045, n=8)

        # Primary sweeping sinuous collar water-ribbon looping out, up, and back like drifting current!
        _water_ribbon(
            s,
            [(side * 0.072, -0.098, 1.362),
             (side * 0.175, -0.068, 1.430),
             (side * 0.268,  0.008, 1.488),
             (side * 0.214,  0.074, 1.542),
             (side * 0.132,  0.096, 1.530)],
            width_base=0.014, width_peak=0.025, thick_base=0.0068,
            normal_hint=(0.0, 0.88, -0.46),
            tile=WATER_RIBBON, glow_core=True, twist=1.05, wave_amp=0.010, steps=28,
        )
        # Delicate floating aqua water-droplet beads hovering softly near the collar ribbon (13.jpg!)
        for dx, dy, dz, dr in (
            (0.246,  0.024, 1.515, 0.0055),
            (0.202,  0.066, 1.568, 0.0042),
            (0.265, -0.014, 1.456, 0.0048),
        ):
            s.orb((side * dx, dy, dz), (dr, dr * 0.85, dr * 1.15), WATER_RIBBON, 10, 7)

    # -------------------------------------------------------------------------
    # 5. LIGHTWEIGHT RESCUE-SWIMMER PRESSURE-WAVE TRANSPONDER ACCENT (Lore!)
    # Ultra-sleek hydro-acoustic resonance clasp nestled cleanly between her
    # shoulder blades + tiny matching clavicle pressure-wave sensor node &
    # hair-thin hydro-filaments — ZERO bulky armor, 100% organic-biotech harmony!
    # -------------------------------------------------------------------------
    # Front sternum acoustic pressure-wave micro-sensor brooch (nested between clavicles)
    clav_c = _torso_surf(1.356, -pi * 0.5, 0.006)
    s.orb((0.0, clav_c[1], 1.356), (0.018, 0.006, 0.018), TRANSPONDER_TRIM, 16, 8)
    s.hoop((0.0, clav_c[1] - 0.005, 1.356), 0.014, 0.0020, BIOLUM_CYAN, True, 18)
    s.orb((0.0, clav_c[1] - 0.006, 1.356), (0.0065, 0.003, 0.0065), BIOLUM_CYAN, 10, 6)

    # Rear dorsal hydro-acoustic transponder housing (anchors the Veil cleanly!)
    s.orb((0.0, 0.114, 1.384), (0.044, 0.015, 0.032), TRANSPONDER_TRIM, 18, 10)
    s.hoop((0.0, 0.128, 1.384), 0.024, 0.0026, BIOLUM_CYAN, True, 20)
    s.orb((0.0, 0.130, 1.384), (0.010, 0.005, 0.010), BIOLUM_CYAN, 10, 6)
    # Slim streamlined hydro-cord tracing smoothly over the trapezius linking front & rear sensors
    for side in (-1, 1):
        cord_pts = [
            _torso_surf(1.356 + 0.048 * sin(pi * t), -pi * 0.5 + side * (0.14 + 2.86 * t), 0.0055)
            for t in np.linspace(0.0, 1.0, 16)
        ]
        s.line(cord_pts, 0.0026, TRANSPONDER_TRIM, 0.0024, n=6)

    # Graceful subtle dorsal spinal ridge down mid-back with glowing lateral-line sensor dots
    spine_pts = [_torso_surf(1.335 - 0.380 * t, pi * 0.5, 0.005) for t in np.linspace(0.0, 1.0, 10)]
    s.line(spine_pts, 0.0045, ABYSSAL_DEEP, 0.0030, n=6)
    _sensor_dots(s, [_torso_surf(1.310 - 0.330 * t, pi * 0.5, 0.008) for t in np.linspace(0.0, 1.0, 6)], r=0.0026)


# =============================================================================
# 3. TRAILING UNDERWATER-GLIDE AQUATIC VEIL (Veil, pivot (0, 0.13, 1.38))
# =============================================================================

def _build_veil(s):
    """Multi-ribbon double-sided trailing aquatic mantle / jellyfish-betta dorsal veil:
    - Primary broad scalloped translucent cerulean-to-orchid sea-silk veil sweeping
      cleanly backward (y >= +0.15..+0.39) in a weightless underwater glide arc!
    - Twin flanking translucent orchid-cyan ribbon streamers trailing on either side
      for a rich, unmistakably aquatic multi-ribbon silhouette in Front, Profile, Back & Cantina!
    - ZERO leg/calf/heel clipping across all animations!
    """
    s.group("Veil", (0.0, 0.13, 1.38))

    def veil_pt(u, v, thickness=0.0):
        # u in [-1, 1] left-to-right, v in [0, 1] trailing hem -> dorsal hydro-clasp
        q = 1.0 - v
        au = abs(u)
        # Graceful narrow anchor at dorsal hydro-clasp fanning into sweeping aquatic veil!
        yoke_taper = 0.088 * (v ** 2.4) * (au ** 1.3)
        half_w = 0.176 + 0.190 * (q ** 1.08) - yoke_taper
        x = half_w * u

        # Fluid hydrodynamic undulating wave flutes (like a manta / jellyfish trailing in current!)
        flute = (
            0.024 * cos(u * pi * 3.0 + 0.45 * q)
            + 0.011 * cos(u * pi * 6.0 - 0.85 * q)
            + 0.005 * sin(u * pi * 10.0 + 1.2 * q)
        ) * (0.08 + 0.92 * (q ** 0.78))

        # Sweeping rearward underwater-glide arc clearing waist, hips, calves & ankles cleanly!
        wrap = -0.044 * (au ** 2.0) * (0.80 * v + 0.20)
        glide_arc = 0.024 * sin(pi * q) + 0.215 * (q ** 1.38)
        y = 0.146 + glide_arc + wrap + flute + thickness

        # Deeply scalloped 5-lobe betta-fin / jellyfish trailing hem!
        lobes = (
            -0.095 * exp(-((au - 0.62) / 0.20) ** 2)
            - 0.078 * exp(-(au / 0.17) ** 2)
            + 0.032 * cos(u * pi * 5.0)
        )
        hem_z = 0.415 + lobes + 0.095 * (au ** 2.2)
        top_z = 1.400 - 0.046 * (au ** 1.7)
        z = hem_z + (top_z - hem_z) * v
        return (x, y, z)

    us = np.linspace(-1.0, 1.0, 41)
    vs = np.linspace(0.0, 1.0, 28)
    outer = [[veil_pt(u, v, 0.0) for u in us] for v in vs]
    inner = [[veil_pt(u, v, -0.0038) for u in us] for v in vs]

    # Outer face points +Y (back), inner translucent lining points -Y
    _panel(s, outer, MANTLE_VEIL, flip=True)
    _panel(s, inner, VEIL_INNER, flip=False)

    # Luminous cyan-orchid scalloped trailing edge filament + radiating cartilaginous veil rays!
    s.line(outer[0], 0.0024, BIOLUM_CYAN, 0.0024, n=6)
    s.line(outer[1][1:-1], 0.0022, FIN_ORCHID, 0.0022, n=5)
    for col in (0, -1):
        s.line([row[col] for row in outer], 0.0028, FIN_MEMBRANE, 0.0018, n=6)
    for u_ray in (-0.62, -0.30, 0.0, 0.30, 0.62):
        r_pts = [veil_pt(u_ray, v, 0.0022) for v in np.linspace(0.02, 0.98, 18)]
        s.line(r_pts, 0.0012, FIN_MEMBRANE, 0.0026, n=5)

    # Twin Secondary Floating Orchid-Aqua Betta Streamers flanking the main dorsal veil!
    for side in (-1, 1):
        _water_ribbon(
            s,
            [(side * 0.072, 0.142, 1.375),
             (side * 0.195, 0.210, 1.120),
             (side * 0.285, 0.295, 0.820),
             (side * 0.260, 0.365, 0.495)],
            width_base=0.014, width_peak=0.044, thick_base=0.0046,
            normal_hint=(side * 0.25, 0.95, 0.08),
            tile=FIN_ORCHID, glow_core=True, twist=0.62, wave_amp=0.015, steps=26,
        )

    s.group("Chest", (0.0, 0.0, 0.913))


# =============================================================================
# 4. LOWER-DORSAL CAUDAL GLIDE STREAMERS (Sash, pivot (0, 0.12, 0.94))
# =============================================================================

def _build_sash(s):
    """Twin translucent aquamarine caudal ribbons drifting gracefully from the lower back,
    enhancing the weightless underwater-glide silhouette behind her hips!"""
    s.group("Sash", (0.0, 0.12, 0.94))
    for side in (-1, 1):
        _water_ribbon(
            s,
            [(side * 0.032, 0.138, 0.940),
             (side * 0.105, 0.228, 0.760),
             (side * 0.155, 0.312, 0.560),
             (side * 0.138, 0.362, 0.360)],
            width_base=0.010, width_peak=0.028, thick_base=0.0038,
            normal_hint=(side * 0.30, 0.94, 0.06),
            tile=WATER_RIBBON, glow_core=True, twist=0.70, wave_amp=0.014, steps=22,
        )
    s.group("Chest", (0.0, 0.0, 0.913))


# =============================================================================
# 5. ICONIC SWEEPING SPLIT HIP/THIGH BETTA-FIN SKIRTS (Flap0/Flap1)
# Pivots: (±0.095, 0.0, 0.913) — mounted directly on legs -> ZERO clipping!
# =============================================================================

def _build_flap(s, k, side):
    """Directly recreates SourceCrops/13.jpg's signature sweeping split hip/thigh fin-skirts!
    - Smooth organic glossy aqua pelvic fin-root hugging the outer hip seamlessly (zero armor!).
    - Broad, graceful, sweeping double-sided scalloped betta-fin wing flaring diagonally
      OUTWARD, DOWNWARD, and REARWARD like a manta-mermaid tail drape:
        * Glossy cerulean-aqua outer leading membrane (FIN_MEMBRANE)
        * Luminous iridescent pearl-lavender / orchid inner scalloped web (FIN_ORCHID)
        * 5 delicate curved internal cartilaginous fin-rays & glowing cyan edge filament
    - Leaves the glossy front thighs cleanly visible (just like 13.jpg!) and clears thighs,
      knees, and shins with generous radial margin -> ZERO clipping in Stride/Step/Recovery!
    """
    s.group(f"Flap{k}", (side * 0.095, 0.0, 0.913))

    def fin_skirt_pt(u, v, loft=0.0):
        # u in [0, 1]: 0 = sleek front-lateral leading fin-edge (-0.36 rad),
        #              1 = sweeping rear-lateral trailing edge (+1.38 rad)
        # v in [0, 1]: 0 = deeply scalloped free trailing fin tip (z ~ 0.32..0.58),
        #              1 = smooth hip-crest root tucked into waist (z ~ 0.942)
        q = 1.0 - v
        a0 = -0.34 + 0.22 * q
        a1 = 1.36 - 0.14 * q
        a = a0 + u * (a1 - a0)
        ca, sa = cos(a), sin(a)

        # Undulating organic betta-fin membrane wave flutes!
        flute = (
            0.015 * sin(u * pi * 5.0 + side * 0.40 + 0.7 * q)
            + 0.007 * cos(u * pi * 10.0 - 0.9 * q)
        ) * (0.10 + 0.90 * (q ** 0.75))

        # Dramatic outward & rearward glide flare (iconic 13.jpg diagonal silhouette!)
        # Clears thigh (max rx ~ 0.086 around x=0.095 -> max outer x=0.181) cleanly at all heights!
        hip_r = 0.172 + 0.012 * sin(pi * u)
        flare_x = hip_r + 0.195 * (q ** 1.28) * (0.62 + 0.52 * exp(-((u - 0.34) / 0.34) ** 2))
        flare_y = 0.130 + 0.115 * (q ** 1.25)

        # Deeply scalloped dramatic betta-fin trailing contour (longest swept point at outer-side u~0.28!)
        main_sweep = -0.245 * exp(-((u - 0.26) / 0.24) ** 2)
        secondary_lobe = -0.140 * exp(-((u - 0.68) / 0.20) ** 2)
        rear_lift = 0.135 * (max(0.0, u - 0.78) / 0.22) ** 1.4
        scallop = 0.032 * sin(u * pi * 5.0 + 0.5) + 0.014 * cos(u * pi * 10.0)
        hem_z = 0.545 + main_sweep + secondary_lobe + rear_lift + scallop
        top_z = 0.944 - 0.030 * max(0.0, -sa) ** 1.5 - 0.016 * (u ** 1.8)

        x = side * (flare_x + flute + loft) * ca + side * 0.052 * (q ** 1.35) * max(0.0, ca)
        y = (flare_y + flute + loft) * sa + 0.072 * (q ** 1.35)
        z = hem_z + (top_z - hem_z) * v
        return (x, y, z)

    us = np.linspace(0.0, 1.0, 35)
    vs = np.linspace(0.0, 1.0, 24)
    outer = [[fin_skirt_pt(u, v, 0.0) for u in us] for v in vs]
    inner = [[fin_skirt_pt(u, v, -0.0038) for u in us] for v in vs]

    # Outer face in iridescent pearl-lavender orchid webbing (iconic 13.jpg color!), inner in aqua-orchid lining!
    _panel(s, outer, FIN_ORCHID, flip=(side < 0))
    _panel(s, inner, VEIL_INNER, flip=(side > 0))

    # Glossy cerulean-aqua sculpted leading fin-spine & upper hip-fin flare rim (13.jpg!)
    s.line([row[0] for row in outer], 0.0046, FIN_MEMBRANE, 0.0020, n=7)
    s.line([row[2] for row in outer], 0.0030, FIN_MEMBRANE, 0.0014, n=6)
    s.line(outer[-1], 0.0044, FIN_MEMBRANE, 0.0038, n=7)
    # Delicate radiating cartilaginous fin-rays fanning down the hip fin-skirt
    for u_ray in (0.14, 0.28, 0.45, 0.64, 0.82):
        r_pts = [fin_skirt_pt(u_ray, v, 0.0020) for v in np.linspace(0.02, 0.98, 16)]
        s.line(r_pts, 0.0012, FIN_MEMBRANE, 0.0030, n=5)
    # Glowing scalloped bioluminescent trailing edge filament!
    s.line(outer[0][1:-1], 0.0018, BIOLUM_CYAN, 0.0014, n=5)


# =============================================================================
# 6. CUSTOM TRAILING UNDERWATER-GLIDE SHAPE KEYS ('Flow' & 'Sway')
# =============================================================================

def cloth_keys(obj, vertices, group_name):
    """Hydrodynamic 'Flow' (trailing underwater glide S-wave!) and 'Sway' (silky current lag)
    shape keys for Veil, Sash, Flap0, and Flap1.
    Replaces any grounded stiff stride feel with a weightless, fluid trailing aquatic glide!"""
    if not vertices:
        return
    rest = np.asarray(vertices, dtype=np.float64)
    z = rest[:, 2]
    z_top = float(np.max(z))
    z_bot = float(np.min(z))
    span = max(z_top - z_bot, 0.05)
    t = np.clip((z_top - z) / span, 0.0, 1.0)

    # Strictly pin upper anchor seamlessly to shoulders/hips while lower fins glide freely!
    pin = np.clip((t - 0.05) / 0.95, 0.0, 1.0)
    pin = pin * pin * (3.0 - 2.0 * pin)

    x = rest[:, 0]
    y = rest[:, 1]

    obj.shape_key_add(name="Basis")

    flow_key = obj.shape_key_add(name="Flow", from_mix=False)
    flow_key.slider_min = -1.0
    flow_key.slider_max = 1.5

    if group_name == "Veil":
        # Sweeping trailing underwater glide: lifts slightly & undulates smoothly rearward!
        undulate = (0.022 * np.sin(t * 6.8 + x * 14.0) + 0.009 * np.cos(t * 11.0 - x * 22.0)) * pin
        dy = (0.210 * pin + 0.048 * (t ** 1.8) * np.cos(x * 8.5)) + undulate
        dz = 0.072 * pin * (t ** 1.2) + 0.015 * np.sin(t * 5.4 + x * 12.0) * pin
        dx = 0.042 * np.sign(x) * (np.abs(x) / max(float(np.max(np.abs(x))), 0.05)) * pin
    elif group_name == "Sash":
        undulate = 0.024 * np.sin(t * 8.2 + x * 11.0) * pin
        dy = 0.165 * pin + undulate
        dz = 0.058 * pin * t
        dx = 0.032 * np.sign(x) * pin + 0.016 * np.cos(t * 6.5) * pin
    else:  # Flap0 / Flap1 — trailing manta/betta hip fin-skirt glide!
        side = 1.0 if (group_name.endswith("1") or float(np.mean(x)) >= 0.0) else -1.0
        undulate = 0.018 * np.sin(t * 6.5 + y * 14.0) * pin
        # Flare cleanly OUTWARD & REARWARD with gentle upward hydrodynamic lift -> ZERO leg clipping!
        dx = side * (0.068 * pin + 0.014 * np.sin(t * 5.2 + y * 12.0) * pin)
        dy = 0.105 * pin + undulate
        dz = 0.042 * pin * (t ** 1.15)

    flow_co = rest + np.column_stack((dx, dy, dz))
    flow_key.data.foreach_set("co", flow_co.astype(np.float32).ravel())

    sway_key = obj.shape_key_add(name="Sway", from_mix=False)
    sway_key.slider_min = -1.5
    sway_key.slider_max = 1.5
    amp = 0.155 if group_name == "Veil" else (0.125 if group_name == "Sash" else 0.068)
    sx = amp * pin * (0.68 + 0.32 * np.cos(t * 5.2))
    sy = 0.036 * pin * np.sin(x * 11.0 + t * 5.8)
    sz = 0.022 * pin * np.abs(np.sin(t * pi))
    sway_co = rest + np.column_stack((sx, sy, sz))
    sway_key.data.foreach_set("co", sway_co.astype(np.float32).ravel())


# =============================================================================
# 7. SLEEK MARINE ARMS, SHOULDER & FOREARM FIN MEMBRANES & WEBBED HANDS
# =============================================================================

def _build_arm(s, k, side):
    x = side * 0.232
    s.group(f"Upper{k}", (x, 0.0, 1.358))

    # Seamless glossy rounded marine deltoid shoulder cap & slender swimmer's upper arm
    s.orb((side * 0.214, 0.001, 1.352), (0.068, 0.064, 0.064), MARINE_SKIN, 26, 14)

    u_prof = (
        (1.032, 0.028, 0.029,  0.002),
        (1.046, 0.040, 0.042,  0.002),
        (1.076, 0.045, 0.047,  0.002),
        (1.148, 0.050, 0.053, -0.002),
        (1.228, 0.055, 0.058, -0.002),
        (1.298, 0.060, 0.061,  0.000),
        (1.348, 0.062, 0.060,  0.001),
        (1.388, 0.045, 0.047,  0.002),
    )
    u_rows = []
    for z, rx, ry, y0 in u_prof:
        row = []
        for j in range(28):
            a = tau * j / 28
            ca, sa = cos(a), sin(a)
            muscle = 1.0 + 0.055 * max(0.0, -sa) * exp(-((z - 1.21) / 0.08) ** 2)
            row.append((x + rx * ca * muscle, y0 + ry * sa * muscle, z))
        u_rows.append(row)
    s.rings(u_rows, MARINE_SKIN, True, True)

    # Luminous pale pearlescent inner-arm highlight patch (matching SourceCrops/13.jpg!)
    in_arm = []
    for z, rx, ry, y0 in u_prof[2:6]:
        row = []
        for ui, u in enumerate(np.linspace(-1.0, 1.0, 9)):
            a = (pi if side > 0 else 0.0) - side * 0.52 + u * 0.58
            feather = (1.0 - u * u) ** 0.5
            row.append((x + (rx + 0.0018 * feather) * cos(a), y0 + (ry + 0.0018 * feather) * sin(a), z))
        in_arm.append(row)
    _panel(s, in_arm, PEARL_BELLY, flip=(side < 0))

    # Glowing lateral-line pressure-sensor dots along outer deltoid/upper-arm
    _sensor_dots(s, [
        (x + side * 0.060, -0.014, 1.330),
        (x + side * 0.056, -0.016, 1.280),
        (x + side * 0.052, -0.016, 1.230),
        (x + side * 0.048, -0.014, 1.180),
    ], r=0.0024)

    # Tapered Translucent Upper-Arm / Shoulder Trailing Aquatic Membrane Fin (13.jpg!)
    # Sweeps gracefully outward & backward off the outer deltoid — ZERO rigid armor pauldrons!
    _trailing_limb_fin(
        s,
        root_pts=[
            (x + side * 0.056,  0.014, 1.368),
            (x + side * 0.060,  0.016, 1.298),
            (x + side * 0.052,  0.018, 1.215),
            (x + side * 0.044,  0.016, 1.148),
        ],
        span_pts=[
            (x + side * 0.125,  0.048, 1.352),
            (x + side * 0.195,  0.088, 1.265),
            (x + side * 0.178,  0.105, 1.175),
            (x + side * 0.110,  0.072, 1.125),
        ],
        normal_hint=(side * 0.18, -0.96, 0.20),
        tile_outer=FIN_MEMBRANE, tile_inner=FIN_ORCHID,
        scallops=2.5, scallop_amp=0.26, thickness=0.0022,
        n_rays=4, steps_u=22, steps_v=9, flip_outer=(side < 0), glow_edge=True,
    )

    # -------------------------------------------------------------------------
    # FOREARM + ICONIC SWEEPING BETTA-FIN MEMBRANES (EXACT SourceCrops/13.jpg!)
    # -------------------------------------------------------------------------
    s.group(f"Fore{k}", (x, 0.0, 1.06))
    s.orb((x, 0.002, 1.06), (0.046, 0.048, 0.049), MARINE_SKIN, 22, 12)
    s.form([
        (0.790, 0.029, 0.026,  0.000),
        (0.835, 0.034, 0.031, -0.001),
        (0.902, 0.042, 0.041, -0.002),
        (0.978, 0.047, 0.048,  0.000),
        (1.038, 0.046, 0.047,  0.002),
        (1.066, 0.044, 0.046,  0.002),
        (1.084, 0.033, 0.035,  0.002),
    ], MARINE_SKIN, 28, x=x)

    # Subtle glowing lateral-line pressure-sensor dots down outer forearm
    _sensor_dots(s, [
        (x + side * 0.044, -0.014, 1.015),
        (x + side * 0.041, -0.015, 0.955),
        (x + side * 0.036, -0.014, 0.895),
        (x + side * 0.032, -0.012, 0.835),
    ], r=0.0022)

    # Iconic Dramatic Sweeping Forearm Betta-Fin Membrane (aqua leading web -> luminous orchid scalloped fin!)
    # Angled smoothly outward & slightly rearward so raised arms in Bump/Reply stay 100% clear of chest!
    _trailing_limb_fin(
        s,
        root_pts=[
            (x + side * 0.044,  0.012, 1.062),
            (x + side * 0.046,  0.014, 0.972),
            (x + side * 0.039,  0.014, 0.880),
            (x + side * 0.029,  0.010, 0.798),
        ],
        span_pts=[
            (x + side * 0.132,  0.050, 1.028),
            (x + side * 0.212,  0.095, 0.885),
            (x + side * 0.218,  0.118, 0.715),
            (x + side * 0.142,  0.112, 0.565),
        ],
        normal_hint=(side * 0.22, -0.95, 0.18),
        tile_outer=FIN_ORCHID, tile_inner=FIN_MEMBRANE,
        scallops=3.5, scallop_amp=0.25, thickness=0.0024,
        n_rays=5, steps_u=28, steps_v=10, flip_outer=(side < 0), glow_edge=True,
    )

    # -------------------------------------------------------------------------
    # GRACEFUL WEBBED AQUATIC HANDS (Palm0/1 + Digits0/1) — ZERO CLAWS!
    # -------------------------------------------------------------------------
    s.group(f"Palm{k}", (x, 0.0, 0.798))
    s.orb((x, 0.0, 0.798), (0.029, 0.025, 0.028), MARINE_SKIN, 18, 10)
    s.form([
        (0.714, 0.035, 0.014, -0.003),
        (0.728, 0.042, 0.018, -0.003),
        (0.752, 0.039, 0.021, -0.002),
        (0.778, 0.032, 0.022,  0.000),
        (0.802, 0.028, 0.023,  0.000),
    ], MARINE_SKIN, 24, x=x)

    # Slender marine thumb with soft rounded aqua pad (zero claw!)
    s.orb((x - side * 0.020, -0.014, 0.760), (0.015, 0.013, 0.023), MARINE_SKIN, 14, 8, side * 0.25)
    thumb_pts = [
        (x - side * 0.021, -0.008, 0.772),
        (x - side * 0.044, -0.020, 0.750),
        (x - side * 0.056, -0.038, 0.726),
        (x - side * 0.051, -0.049, 0.710),
    ]
    s.line(thumb_pts, 0.0108, MARINE_SKIN, 0.0062, n=10)
    s.orb(thumb_pts[-1], (0.0064, 0.0054, 0.0072), FIN_MEMBRANE, 10, 6)

    # Delicate translucent thumb-to-index aquatic hand web on Palm!
    t_web_a = [
        (x - side * 0.034, -0.014, 0.758),
        (x - side * 0.046, -0.028, 0.736),
        (x - side * 0.044, -0.036, 0.724),
    ]
    t_web_b = [
        (x - side * 0.028, -0.004, 0.742),
        (x - side * 0.031, -0.006, 0.728),
        (x - side * 0.032, -0.008, 0.716),
    ]
    _webbed_fin_fan(
        s, [t_web_a, t_web_b], normal_hint=(0.0, -1.0, 0.0),
        thickness=0.0014, scallop_depth=0.22,
        web_tile=FIN_MEMBRANE, back_tile=FIN_MEMBRANE, ray_tile=FIN_MEMBRANE,
        ray_r0=0.0012, ray_r1=0.0007, glow_tips=False,
        samples_along=6, sub_between=4, flip_front=(side < 0),
    )

    # Articulated slender webbed aquatic fingers on Digits0/1
    s.group(f"Digits{k}", (x, 0.0, 0.722))
    finger_specs = (
        (-1.45, 0.078, 0.017, 0.0082),  # index
        (-0.48, 0.088, 0.021, 0.0086),  # middle
        ( 0.48, 0.082, 0.024, 0.0080),  # ring
        ( 1.40, 0.066, 0.024, 0.0068),  # little
    )
    finger_paths = []
    for slot, length, curl, rad in finger_specs:
        dx = side * slot * 0.0205
        f_pts = [
            (x + dx,        -0.002,       0.729),
            (x + dx * 1.07, -0.006,       0.724 - 0.42 * length),
            (x + dx * 1.11, -0.45 * curl, 0.724 - 0.76 * length),
            (x + dx * 1.06, -curl,        0.724 - 0.96 * length),
        ]
        s.line(f_pts, rad, MARINE_SKIN, rad * 0.58, n=10)
        s.orb(f_pts[-1], (rad * 0.62, rad * 0.54, rad * 0.70), FIN_MEMBRANE, 10, 6)
        finger_paths.append(f_pts)

    # Delicate translucent interdigital webbing spanning the proximal 62% of the 4 fingers!
    web_rays = [
        [fp[0],
         tuple(Vector(fp[0]).lerp(Vector(fp[1]), 0.85)),
         tuple(Vector(fp[1]).lerp(Vector(fp[2]), 0.58))]
        for fp in finger_paths
    ]
    _webbed_fin_fan(
        s, web_rays, normal_hint=(0.0, -1.0, 0.0),
        thickness=0.0014, scallop_depth=0.28,
        web_tile=FIN_MEMBRANE, back_tile=FIN_ORCHID, ray_tile=FIN_MEMBRANE,
        ray_r0=0.0014, ray_r1=0.0007, glow_tips=False,
        samples_along=7, sub_between=4, flip_front=(side < 0),
    )


# =============================================================================
# 8. GLOSSY MARINE LEGS, TRAILING CALF CAUDAL FINS & SLEEK WEBBED FEET
# =============================================================================

def _build_leg(s, k, side):
    x = side * 0.095
    s.group(f"Thigh{k}", (x, 0.0, 0.913))
    s.orb((x, 0.002, 0.915), (0.076, 0.079, 0.077), MARINE_SKIN, 22, 12)

    # Continuous sculpted glossy marine thigh with smooth knee condyle overlap
    t_prof = (
        (0.440, 0.032, 0.034,  0.002),
        (0.456, 0.049, 0.052,  0.001),
        (0.478, 0.058, 0.061, -0.001),
        (0.512, 0.061, 0.065, -0.003),
        (0.578, 0.068, 0.074, -0.004),
        (0.668, 0.076, 0.084, -0.002),
        (0.768, 0.083, 0.092,  0.002),
        (0.858, 0.086, 0.094,  0.004),
        (0.920, 0.080, 0.085,  0.003),
    )
    t_rows = []
    for z, rx, ry, y0 in t_prof:
        row = []
        for j in range(28):
            a = tau * j / 28
            ca, sa = cos(a), sin(a)
            quad = 1.0 + 0.055 * max(0.0, -sa) * exp(-((z - 0.68) / 0.14) ** 2)
            row.append((x + rx * ca * quad, y0 + ry * sa * quad, z))
        t_rows.append(row)
    s.rings(t_rows, MARINE_SKIN, True, True)

    # Subtle pearlescent anterior-inner thigh highlight (EXACT 13.jpg glistening sheen!)
    th_hi = []
    for z, rx, ry, y0 in t_prof[3:8]:
        row = []
        for ui, u in enumerate(np.linspace(-1.0, 1.0, 11)):
            a = -pi * 0.5 - side * 0.25 + u * 0.52
            feather = (1.0 - u * u) ** 0.55
            row.append((x + (rx + 0.0022 * feather) * cos(a), y0 + (ry + 0.0022 * feather) * sin(a), z))
        th_hi.append(row)
    _panel(s, th_hi, PEARL_BELLY, flip=(side > 0))

    # Glowing lateral-line pressure-sensor dots along outer thigh
    _sensor_dots(s, [
        (x + side * 0.082, -0.014, 0.810),
        (x + side * 0.077, -0.016, 0.720),
        (x + side * 0.070, -0.016, 0.630),
        (x + side * 0.062, -0.014, 0.540),
    ], r=0.0026)

    # -------------------------------------------------------------------------
    # SHIN & GRACEFUL TRAILING CALF/ANKLE CAUDAL FIN MEMBRANES (13.jpg!)
    # Positioned on outer-rear calf so left & right fins NEVER collide in stride!
    # -------------------------------------------------------------------------
    s.group(f"Shin{k}", (x, 0.0, 0.485))
    s.orb((x, -0.001, 0.486), (0.058, 0.062, 0.063), MARINE_SKIN, 24, 14)

    sh_prof = (
        (0.060, 0.037, 0.043,  0.004),
        (0.115, 0.040, 0.046,  0.005),
        (0.195, 0.048, 0.057,  0.011),
        (0.292, 0.060, 0.071,  0.016),  # sleek swimmer's calf
        (0.368, 0.061, 0.070,  0.012),
        (0.436, 0.056, 0.060,  0.004),
        (0.478, 0.057, 0.061, -0.001),
        (0.506, 0.055, 0.059, -0.002),
        (0.526, 0.043, 0.046, -0.001),
        (0.538, 0.025, 0.027,  0.000),
    )
    sh_rows = []
    for z, rx, ry, y0 in sh_prof:
        row = []
        for j in range(28):
            a = tau * j / 28
            ca, sa = cos(a), sin(a)
            front = max(0.0, -sa)
            patella = 0.0065 * exp(-((z - 0.488) / 0.028) ** 2) * (front ** 2.0)
            row.append((x + rx * ca, y0 + ry * sa - patella, z))
        sh_rows.append(row)
    s.rings(sh_rows, MARINE_SKIN, True, True)

    # Glowing lateral-line pressure-sensor dots down outer shin
    _sensor_dots(s, [
        (x + side * 0.058, -0.008, 0.415),
        (x + side * 0.057, -0.004, 0.325),
        (x + side * 0.048,  0.000, 0.235),
        (x + side * 0.039,  0.002, 0.145),
    ], r=0.0024)

    # Dramatic Sweeping Trailing Calf/Ankle Caudal Fin (EXACT SourceCrops/13.jpg mermaid tail-glide feel!)
    # Sweeps gracefully OUTWARD and REARWARD from outer-rear calf down to ankle!
    _trailing_limb_fin(
        s,
        root_pts=[
            (x + side * 0.048,  0.044, 0.445),
            (x + side * 0.046,  0.068, 0.320),
            (x + side * 0.036,  0.058, 0.185),
            (x + side * 0.026,  0.042, 0.075),
        ],
        span_pts=[
            (x + side * 0.118,  0.095, 0.410),
            (x + side * 0.172,  0.168, 0.250),
            (x + side * 0.166,  0.195, 0.115),
            (x + side * 0.105,  0.178, 0.022),
        ],
        normal_hint=(side * 0.62, -0.78, 0.06),
        tile_outer=FIN_MEMBRANE, tile_inner=FIN_ORCHID,
        scallops=3.5, scallop_amp=0.25, thickness=0.0024,
        n_rays=5, steps_u=26, steps_v=10, flip_outer=(side < 0), glow_edge=True,
    )

    # -------------------------------------------------------------------------
    # SLEEK TAPERED WEBBED AQUATIC FEET (Foot0/1) — ZERO CLAWS, ZERO BOOTS!
    # -------------------------------------------------------------------------
    s.group(f"Foot{k}", (x, 0.0, 0.078))
    s.orb((x, 0.002, 0.088), (0.039, 0.043, 0.043), MARINE_SKIN, 20, 12)

    def foot_ring(z, w, d, y_off):
        row = []
        for j in range(28):
            a = tau * j / 28
            ca, sa = cos(a), sin(a)
            taper = 1.0 - 0.15 * max(0.0, sa) + 0.12 * max(0.0, -sa)
            arch_lift = 0.008 * exp(-((sa - 0.1) / 0.45) ** 2) * max(0.0, -side * ca)
            row.append((x + w * ca * taper, y_off + d * sa, z + arch_lift))
        return row

    sole = [
        foot_ring(0.006, 0.042, 0.096, -0.048),
        foot_ring(0.016, 0.048, 0.102, -0.050),
        foot_ring(0.028, 0.049, 0.102, -0.048),
    ]
    upper = [
        sole[-1],
        foot_ring(0.044, 0.047, 0.094, -0.042),
        foot_ring(0.064, 0.042, 0.072, -0.024),
        foot_ring(0.088, 0.038, 0.050, -0.004),
        foot_ring(0.112, 0.036, 0.042,  0.003),
    ]
    s.rings(sole, PEARL_BELLY, True, True)
    s.rings(upper, MARINE_SKIN, True, True)

    # 5 graceful tapered aquatic toes with delicate translucent interdigital webbing (ZERO claws!)
    toe_specs = (
        (-0.028, -0.172, 0.0138, 0.0094),
        (-0.012, -0.176, 0.0106, 0.0078),
        ( 0.004, -0.169, 0.0096, 0.0072),
        ( 0.018, -0.159, 0.0088, 0.0066),
        ( 0.031, -0.146, 0.0078, 0.0058),
    )
    toe_rays = []
    for tx_off, ty_tip, r0, r1 in toe_specs:
        tx = x + side * tx_off
        t_pts = [
            (tx, -0.110, 0.024),
            (tx + side * 0.003, (ty_tip - 0.110) * 0.52, 0.019),
            (tx + side * 0.005, ty_tip, 0.014),
        ]
        s.line(t_pts, r0, MARINE_SKIN, r1, n=9)
        s.orb(t_pts[-1], (r1 * 1.05, r1 * 1.15, r1 * 0.85), FIN_MEMBRANE, 9, 6)
        toe_rays.append([
            t_pts[0],
            t_pts[1],
            tuple(Vector(t_pts[1]).lerp(Vector(t_pts[2]), 0.72)),
        ])

    # Delicate translucent aqua toe-webbing spanning between the 5 tapered toes!
    _webbed_fin_fan(
        s, toe_rays, normal_hint=(0.0, 0.0, 1.0),
        thickness=0.0014, scallop_depth=0.20,
        web_tile=FIN_MEMBRANE, back_tile=FIN_ORCHID, ray_tile=FIN_MEMBRANE,
        ray_r0=0.0014, ray_r1=0.0007, glow_tips=False,
        samples_along=6, sub_between=3, flip_front=(side > 0),
    )

    # Graceful small scalloped rear heel caudal finlet (smoothly continues the calf caudal fin!)
    _webbed_fin_fan(
        s,
        [
            [(x + side * 0.016, 0.044, 0.068),
             (x + side * 0.048, 0.095, 0.056),
             (x + side * 0.072, 0.140, 0.036)],
            [(x + side * 0.010, 0.048, 0.042),
             (x + side * 0.038, 0.102, 0.026),
             (x + side * 0.056, 0.146, 0.012)],
            [(x + side * 0.004, 0.044, 0.018),
             (x + side * 0.022, 0.088, 0.010),
             (x + side * 0.034, 0.118, 0.008)],
        ],
        normal_hint=(side * 0.85, -0.52, 0.0),
        thickness=0.0018, scallop_depth=0.24,
        web_tile=FIN_ORCHID, back_tile=FIN_MEMBRANE, ray_tile=FIN_MEMBRANE,
        ray_r0=0.0022, ray_r1=0.0008, glow_tips=True,
        samples_along=8, sub_between=4, flip_front=(side < 0),
    )


# =============================================================================
# MAIN ENTRYPOINT
# =============================================================================

def build(s):
    _build_torso(s)
    _build_veil(s)
    _build_sash(s)
    _build_head(s)
    for k, side in enumerate((-1, 1)):
        _build_flap(s, k, side)
        _build_leg(s, k, side)
        _build_arm(s, k, side)
