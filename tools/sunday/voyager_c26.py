"""26 · Dr. Mira Vance, The Tech-Arborist.

Sculpt space: +X character-left (viewer-right in Front), -Y front, +Z up.
Preserves exact Astra Station Seat #3 pivots & proportions while upgrading
head/face anatomy, natural swept-back hair + braided chignon bun + pale streak,
precision arborist comms headset + bio-conduit, tailored slate-blue tunic &
flowing split long coat (Flap0/Flap1), leather cross-straps/pouches, wrist
holo-instruments, and field boots.
"""
from math import cos, exp, pi, sin, tau

from mathutils import Vector
import numpy as np

# Palette & finish match paint_v26.py tiles 0..11
PALETTE = "293446 4a5c73 c89a60 d8a688 5aeaff"
FINISH = ["707e8d", "271c17", "603d29", "d0beaa", "132735", "3f3a36", "d8a688"]

NAVY, COAT, BRASS, SKIN, SIGNAL = 0, 1, 2, 3, 4
STEEL, HAIR, LEATHER, TRIM, GLASS, TROUSER = 5, 6, 7, 8, 9, 10


def _skin_patch(sc):
    """Remap the last appended mesh in the current group to pure skin corner UVs of Tile 3."""
    verts, faces, uv, tile, soft = sc.groups[sc.part][-1]
    uv[:] = [(0.06 + 0.06 * u, 0.06 + 0.06 * v) for u, v in uv]


def _panel(sc, rows, tile, side):
    sc.rings(rows if side > 0 else [row[::-1] for row in rows], tile, True, False)


def _flat_strap(sc, pts, half_w, half_t, tile):
    """Build a tailored flat beveled leather strap hugging the torso smoothly (no sausage tubes!)."""
    points = [Vector(p) for p in pts]
    rows = []
    # Cross-section: flat beveled rectangle (u = width along torso tangent, v = thickness outward)
    profile = [
        (-1.0, -0.65), (-0.82, -1.0), (0.82, -1.0), (1.0, -0.65),
        ( 1.0,  0.65), ( 0.82,  1.0), (-0.82, 1.0), (-1.0,  0.65),
    ]
    for j, p in enumerate(points):
        axis = (points[min(j + 1, len(points) - 1)] - points[max(0, j - 1)]).normalized()
        # Outward radial direction from spine (0, 0, p.z)
        out = Vector((p.x, p.y, 0.0))
        if out.length < 1e-4:
            out = Vector((0.0, -1.0, 0.0))
        out = (out - axis * out.dot(axis)).normalized()
        side = axis.cross(out).normalized()
        rows.append([p + side * (u * half_w) + out * (v * half_t) for u, v in profile])
    sc.rings(rows, tile, True, True)


def _orbital_face(sc, z):
    """High-resolution smooth human face registered to outrider_eyes.gdshader."""
    sc.group("Orbital", (0, 0, 1.483))
    w = 0.111
    # Poised, sculpted feminine oval/heart jawline (slightly trimmer chin than iteration 1!)
    profile = [
        (-0.148, 0.18, 0.040, -0.060),
        (-0.132, 0.40, 0.070, -0.045),
        (-0.102, 0.60, 0.095, -0.027),
        (-0.064, 0.76, 0.116, -0.017),
        (-0.028, 0.91, 0.130, -0.008),
        ( 0.016, 0.96, 0.134, -0.005),
        ( 0.056, 0.99, 0.134, -0.005),
        ( 0.098, 0.93, 0.130,  0.002),
        ( 0.140, 0.72, 0.104,  0.006),
        ( 0.168, 0.28, 0.055,  0.006),
    ]
    heights, *curves = zip(*profile)
    rows = []
    for h in np.linspace(-0.148, 0.168, 57):
        size, d, dy = [np.interp(h, heights, curve) for curve in curves]
        row = []
        for a in np.linspace(0, tau, 84, endpoint=False):
            x = w * size * cos(a)

            def bump(cx, cy, rx, ry):
                return exp(-((abs(x) - cx) / rx) ** 2 - ((h - cy) / ry) ** 2)

            nose = 0.023 * bump(0.0, -0.020, 0.013, 0.052) + 0.017 * bump(0.0, -0.040, 0.019, 0.013)
            cheeks = (
                0.014 * bump(0.058, -0.024, 0.034, 0.032)
                + 0.008 * bump(0.048,  0.040, 0.040, 0.016)
                + 0.006 * bump(0.046,  0.007, 0.024, 0.012)
                + 0.004 * bump(0.046,  0.022, 0.029, 0.005)
            )
            hollow = 0.011 * bump(0.046, 0.007, 0.031, 0.017) + 0.008 * bump(0.072, -0.068, 0.020, 0.028)
            mouth_chin = (
                0.0075 * bump(0.0, -0.083, 0.035, 0.014)
                + 0.0050 * bump(0.0, -0.120, 0.022, 0.016)
                - 0.0038 * bump(0.0, -0.102, 0.024, 0.009)
            )
            y = dy + d * sin(a) - (nose + cheeks - hollow + mouth_chin) * max(0.0, -sin(a))
            row.append((x, y, z + h))
        rows.append(row)

    sc.rings(rows, SKIN, True, True)
    verts, faces, uv, _, _ = sc.groups["Orbital"][-1]
    uv[:] = [(0.5 + verts[v][0] / 0.307, 0.5 + (verts[v][2] - 0.175) / 0.307) for face in faces for v in face]
    sc.group("Head", (0, 0, 1.483))


def _build_head_and_hair(sc):
    sc.group("Head", (0, 0, 1.483))
    z = 1.658
    _orbital_face(sc, z)

    # Subtle human ear shells tucked naturally under/behind comms cups (clean Tile 3 corner skin)
    for s in (-1, 1):
        sc.orb((s * 0.108, 0.008, z - 0.006), (0.016, 0.022, 0.036), SKIN, 14, 10, s * 0.12)
        _skin_patch(sc)

    # --- Natural Smooth Swept-Back Cranial Hair with Soft Feathered Oval Hairline & Side-Part Wisps ---
    def _hair_surface(t, a, extra=0.0):
        phi = t * (pi * 0.5)
        cphi = cos(phi)
        sphi = sin(phi)
        front = max(0.0, -sin(a))
        back = max(0.0, sin(a))
        side_w = abs(cos(a))

        # Organic curved oval hairline: gracefully arched across the forehead with a gentle
        # side-part recess at a = -pi/2 + 0.22 and softly sculpted temporal bays -> ZERO straight bowl-cut edge!
        a_from_front = ((a + pi * 0.5 + pi) % tau) - pi  # 0 at dead-center forehead, +-pi/2 at temples
        arch_forehead = 0.022 * exp(-((a_from_front / 0.55) ** 2))
        part_notch = 0.010 * exp(-(((a_from_front - 0.22) / 0.14) ** 2))
        widow_soft = -0.005 * exp(-(((a_from_front + 0.04) / 0.16) ** 2))
        temple_bay = 0.011 * (
            exp(-(((a_from_front - 0.72) / 0.24) ** 2))
            + exp(-(((a_from_front + 0.72) / 0.24) ** 2))
        )
        temple_drop = -0.030 * (side_w ** 2.2) * (1.0 - 0.58 * front)
        nape_drop = -0.158 * (back ** 1.28)
        hairline = 0.072 + arch_forehead + part_notch + widow_soft + temple_bay + temple_drop + nape_drop

        # Feather the front root edge smoothly INTO the skull surface at t=0..0.11 so there is zero hard step
        root_taper = 1.0 - 0.72 * exp(-((t / 0.085) ** 2)) * (front ** 0.7)
        h = hairline + (0.197 - hairline) * (sphi ** 0.87) + extra * (0.35 + 0.65 * sphi)
        lock_relief = (
            0.0022 * cos(a * 18.0 + t * 2.6)
            + 0.0013 * sin(a * 32.0 - t * 3.2)
        ) * sin(pi * t) ** 0.85
        r_x = (0.119 + 0.010 * back + 0.007 * root_taper) * cphi + (extra + lock_relief) * cphi
        r_y = (0.136 + 0.017 * back + 0.010 * root_taper) * cphi + (extra + lock_relief) * cphi
        y_shift = 0.008 + 0.022 * t
        return (r_x * cos(a), y_shift + r_y * sin(a), z + h)

    rows = []
    for t in np.linspace(0.0, 1.0, 46):
        rows.append([_hair_surface(t, a) for a in np.linspace(0.0, tau, 96, endpoint=False)])
    sc.rings(rows, HAIR, True, True)

    # Fullness at back of occiput blending seamlessly into the nape & chignon bun
    sc.orb((0.0, 0.072, z + 0.014), (0.110, 0.090, 0.122), HAIR, 32, 20)

    # Delicate feathered front side-part & swept forehead/temple wisp locks (softens the hairline organically!)
    a_part = -pi * 0.5 + 0.22
    wisp_specs = [
        # (start_ang_offset, sweep_ang, t_start, t_end, width_ang, loft, tile)
        (-0.04, -0.34, -0.028, 0.34, 0.068, 0.0036, HAIR),   # sweeping left-of-part across brow curve
        (-0.18, -0.46, -0.020, 0.42, 0.062, 0.0032, HAIR),   # graceful left forehead sweep toward right temple
        (-0.42, -0.38, -0.014, 0.36, 0.056, 0.0028, HAIR),   # delicate right-temple feathered wisp
        (+0.10, +0.32, -0.024, 0.34, 0.062, 0.0034, HAIR),   # right-of-part lift curving toward left temple
        (+0.34, +0.38, -0.014, 0.36, 0.054, 0.0028, HAIR),   # delicate left-temple feathered wisp
        (-0.09, -0.22, -0.036, 0.24, 0.036, 0.0024, HAIR),   # fine baby-hair wisp softening center brow
    ]
    for a_off, sweep, t0, t1, half_w, loft_max, tile_w in wisp_specs:
        w_rows = []
        for k in range(14):
            u = k / 13.0
            t_v = max(0.0, t0 + (t1 - t0) * u)
            # Slight downward droop at the feathered root tip before sweeping gracefully back
            h_drop = min(0.0, t0 * (1.0 - u) ** 1.6) * 0.14
            a_c = a_part + a_off + sweep * (u ** 0.85)
            hw = half_w * (0.35 + 0.65 * sin(pi * (u ** 0.72)))
            row = []
            for m in range(5):
                sm = (m / 4.0) * 2.0 - 1.0
                loft = loft_max * (1.0 - sm * sm) * sin(pi * max(0.05, min(0.95, u)))
                px_h, py_h, pz_h = _hair_surface(t_v, a_c + sm * hw, extra=loft)
                row.append((px_h, py_h, pz_h + h_drop))
            w_rows.append(row)
        sc.rings(w_rows, tile_w, True, False)

    # Soft, sleek rear-swept temple hair wisps tucked cleanly BEHIND the comms band toward the bun
    for s in (-1, 1):
        for j in range(3):
            u = j / 2.0
            a_side = pi * 0.5 - s * (1.28 - 0.24 * u)
            pts = [
                _hair_surface(0.14 + 0.10 * u, a_side, extra=0.0015),
                _hair_surface(0.32 + 0.06 * u, pi * 0.5 - s * (0.72 - 0.14 * u), extra=0.0025),
                (s * (0.026 + 0.016 * u), 0.148, z + 0.056 - 0.016 * u),
            ]
            sc.line(pts, 0.0085, HAIR, 0.006, n=10)

    # Signature Sleek Tapered Pale Rose-Silver Hair Streak (feathered from curved side-part over crown!)
    a_streak = a_part + 0.03
    streak_rows = []
    for k in range(22):
        u = k / 21.0
        t_val = 0.018 + 0.72 * u
        a_c = a_streak + 0.04 * sin(pi * u) - 0.08 * u
        half_ang = 0.080 * (1.0 - 0.55 * (u ** 1.25)) * (0.45 + 0.55 * sin(pi * (u ** 0.72)))
        row = []
        for m in range(7):
            s_m = (m / 6.0) * 2.0 - 1.0
            taper_ends = (0.35 + 0.65 * min(1.0, u / 0.14)) * (1.0 - 0.78 * (u ** 2.3))
            loft = (0.0042 * (1.0 - s_m * s_m) + 0.0015) * taper_ends
            row.append(_hair_surface(t_val, a_c + s_m * half_ang, extra=loft))
        streak_rows.append(row)
    sc.rings(streak_rows, TRIM, True, False)

    # --- Sculpted Multi-Coil Twisted Chignon Bun ---
    bun_c = Vector((0.0, 0.156, z + 0.048))
    sc.orb(bun_c, (0.060, 0.052, 0.062), HAIR, 26, 16)
    for coil in range(3):
        phase = coil * tau / 3.0
        pts = []
        for k in range(37):
            th = tau * k / 36.0
            rad_xy = 0.052 + 0.010 * cos(3.0 * th + phase)
            depth = 0.024 * sin(3.0 * th + phase) - 0.006
            pts.append((
                bun_c.x + rad_xy * cos(th),
                bun_c.y + 0.018 + depth,
                bun_c.z + rad_xy * 1.04 * sin(th),
            ))
        sc.line(pts, 0.018, HAIR, 0.017, n=10)
    sc.hoop((0.0, 0.135, z + 0.048), 0.060, 0.0045, BRASS, vertical=True, n=26)

    # --- Sleek Precision Medical-Arborist Comms Headset & Refined Bio-Conduit ---
    for s in (-1, 1):
        sc.bar((s * 0.108, 0.004, z - 0.004), (s * 0.129, 0.004, z - 0.004), 0.033, STEEL, 0.030, n=22)
        sc.bar((s * 0.128, 0.004, z - 0.004), (s * 0.134, 0.004, z - 0.004), 0.024, BRASS, 0.022, n=20)
        sc.bar((s * 0.133, 0.004, z - 0.004), (s * 0.137, 0.004, z - 0.004), 0.016, NAVY, 0.015, n=18)
        sc.orb((s * 0.138, 0.004, z - 0.004), (0.003, 0.0065, 0.0065), SIGNAL, 10, 6)

        band = [
            (s * 0.126,  0.002, z + 0.010),
            (s * 0.125, -0.020, z + 0.052),
            (s * 0.114, -0.040, z + 0.090),
            (s * 0.096, -0.032, z + 0.118),
        ]
        sc.line(band, 0.0105, STEEL, 0.0068, n=10)
        arc = [(x + s * 0.0055, y - 0.0025, hz + 0.001) for x, y, hz in band[:3]]
        sc.line(arc, 0.0038, SIGNAL, 0.0028, n=8)

        sc.line([
            (s * 0.125, 0.016, z - 0.014),
            (s * 0.115, 0.068, z - 0.048),
            (s * 0.062, 0.114, z - 0.084),
            (0.0,       0.124, z - 0.092),
        ], 0.0052, STEEL, 0.0048, n=10)

    # Slim contoured comms boom mic on her right side (-X)
    boom = [
        (-0.125, -0.004, z - 0.014),
        (-0.119, -0.066, z - 0.052),
        (-0.094, -0.118, z - 0.076),
        (-0.056, -0.142, z - 0.084),
    ]
    sc.line(boom, 0.0034, STEEL, 0.0026, n=10)
    sc.orb((-0.054, -0.143, z - 0.084), (0.0085, 0.0052, 0.0052), NAVY, 12, 8)
    sc.orb((-0.050, -0.146, z - 0.084), (0.0022, 0.0022, 0.0022), SIGNAL, 8, 5)

    # Refined sleek dark-glass & brushed-steel bio-conduit curving discreetly behind right ear (no blazing neon!)
    conduit = [
        (-0.124, 0.024, z - 0.024),
        (-0.136, 0.042, z - 0.068),
        (-0.130, 0.036, z - 0.118),
        (-0.108, 0.014, z - 0.158),
    ]
    sc.line(conduit, 0.0058, GLASS, 0.0052, n=10)
    for k in range(1, 5):
        t = k / 5.0
        idx = min(int(t * (len(conduit) - 1)), len(conduit) - 2)
        lt = t * (len(conduit) - 1) - idx
        p0, p1 = Vector(conduit[idx]), Vector(conduit[idx + 1])
        c = p0.lerp(p1, lt)
        d = (p1 - p0).normalized()
        sc.bar(c - d * 0.003, c + d * 0.003, 0.0074, STEEL, n=12)
        if k in (2, 3):
            sc.bar(c - d * 0.0012, c + d * 0.0012, 0.0078, SIGNAL, n=12)


def _build_torso_and_coat(sc):
    sc.group("Chest", (0, 0, 0.913))

    # Warm human-skin neck rising cleanly out of the structured stand collar (no gap on head turns!)
    sc.bar((0.0, -0.004, 1.41), (0.0, -0.010, 1.595), 0.062, SKIN, 0.055, n=22)
    _skin_patch(sc)

    # Tailored feminine steel-blue tech-arborist tunic torso (smooth 40-ring profile)
    sc.form([
        (0.810, 0.122, 0.106),
        (0.905, 0.164, 0.132),
        (0.985, 0.146, 0.124),
        (1.080, 0.135, 0.114),
        (1.185, 0.156, 0.142, -0.006),
        (1.265, 0.172, 0.152, -0.008),
        (1.340, 0.188, 0.138, -0.002),
        (1.396, 0.186, 0.108),
        (1.438, 0.106, 0.084),
    ], COAT, 40)

    # Lower dark trouser pelvis connector inside coat flaps
    sc.form([(0.758, 0.148, 0.118), (0.835, 0.162, 0.130), (0.945, 0.158, 0.128)], TROUSER, 28)

    # Structured high stand-up arborist collar (deep slate-navy with flush warm-taupe trim, matching 26.jpg)
    sc.form([
        (1.355, 0.152, 0.132),
        (1.408, 0.148, 0.114),
        (1.448, 0.104, 0.092),
        (1.488, 0.102, 0.094),
        (1.500, 0.095, 0.088),
    ], NAVY, 36, flare=0.005)
    # Flush warm-taupe collar edge piping & subtle tailored seam
    sc.line([
        (0.098 * cos(a), 0.090 * sin(a), 1.496 + 0.005 * abs(cos(a)))
        for a in np.linspace(0.0, tau, 37)
    ], 0.0028, TRIM, n=8)
    # Clean flush V-collar base trim (sits snugly against collar seam, zero floating wires!)
    sc.line([
        (-0.088, -0.088, 1.418),
        (-0.045, -0.118, 1.384),
        ( 0.0,   -0.130, 1.368),
        ( 0.045, -0.118, 1.384),
        ( 0.088, -0.088, 1.418),
    ], 0.0028, TRIM, n=7)
    for s in (-1, 1):
        sc.line([
            (s * 0.056, -0.128, 0.985),
            (s * 0.072, -0.115, 1.115),
            (s * 0.098, -0.136, 1.265),
            (s * 0.114, -0.102, 1.368),
        ], 0.0024, NAVY, n=6)

    # Flush diagonal tailored front tunic placket with taupe border piping & brushed brass badge pin
    placket = [
        (-0.042, -0.127, 0.990),
        (-0.028, -0.138, 1.125),
        (-0.004, -0.153, 1.255),
        ( 0.038, -0.136, 1.352),
    ]
    sc.line(placket, 0.0026, TRIM, n=7)
    sc.gem(0.095, -0.136, 1.340, 0.012, BRASS)

    # Sleek tailored shoulder mantle yoke tabs (inside |x| <= 0.186 so Astra FlightShoulder clears cleanly!)
    for s in (-1, 1):
        rows = []
        for v in np.linspace(0.0, 1.0, 9):
            row = []
            for u in np.linspace(0.0, 1.0, 14):
                a = -0.82 + u * 1.64
                r_x = 0.102 + 0.080 * (1.0 - v)
                r_y = 0.114 + 0.032 * (1.0 - v)
                h = 1.368 + 0.076 * v - 0.016 * (1.0 - v) * cos(a)
                row.append((s * r_x * (0.45 + 0.55 * cos(a)), r_y * sin(a), h))
            rows.append(row)
        _panel(sc, rows, COAT, s)
        sc.line(rows[0], 0.0042, TRIM, n=7)
        sc.line([r[0] for r in rows], 0.0034, LEATHER, n=6)
        sc.line([r[-1] for r in rows], 0.0034, LEATHER, n=6)

    # Tailored FLAT beveled cognac leather cross-strap hugging torso closely (NO thick sausage tubes!)
    strap_main = [
        (-0.146, -0.094, 1.005),
        (-0.070, -0.140, 1.132),
        ( 0.034, -0.156, 1.268),
        ( 0.124, -0.122, 1.378),
        ( 0.144,  0.020, 1.422),
        ( 0.110,  0.132, 1.348),
        (-0.018,  0.146, 1.185),
        (-0.134,  0.112, 1.022),
    ]
    _flat_strap(sc, strap_main, 0.022, 0.0075, LEATHER)
    # Sleek lower diagonal chest retention strap crossing cleanly below bustline (26.jpg)
    strap_sub = [
        (-0.154, -0.056, 1.092),
        (-0.056, -0.136, 1.138),
        ( 0.054, -0.150, 1.215),
        ( 0.146, -0.092, 1.288),
    ]
    _flat_strap(sc, strap_sub, 0.014, 0.006, LEATHER)
    # Flush brushed steel & cyan comms coupler mounted neatly on the cross-strap
    sc.bar((0.058, -0.160, 1.298), (0.090, -0.146, 1.334), 0.019, STEEL, n=18)
    sc.bar((0.071, -0.154, 1.313), (0.078, -0.151, 1.321), 0.021, SIGNAL, n=18)
    sc.block((-0.022, -0.152, 1.192), (0.020, 0.008, 0.022), BRASS)

    # Structured utility waist belt with brushed steel buckle, cognac hip pouches & back belt keepers
    sc.form([(0.932, 0.172, 0.140), (1.004, 0.166, 0.136)], LEATHER, 36)
    sc.line([(0.173 * cos(a), 0.141 * sin(a), 0.968) for a in np.linspace(0.0, tau, 37)], 0.0028, TRIM, n=6)
    for bx in (-0.075, 0.075):
        sc.block((bx, 0.138, 0.968), (0.012, 0.009, 0.038), LEATHER, 0.20)
        sc.orb((bx, 0.148, 0.968), (0.006, 0.004, 0.006), BRASS, 8, 5)
    # Crisp rectangular brushed-steel buckle
    sc.block((0.0, -0.146, 0.968), (0.046, 0.014, 0.032), STEEL, 0.18)
    sc.block((0.0, -0.160, 0.968), (0.028, 0.006, 0.019), NAVY, 0.15)
    sc.bar((0.0, -0.164, 0.953), (0.0, -0.164, 0.983), 0.004, BRASS, n=8)
    # Angled secondary cross-hip leather straps (matches 26.jpg)
    for s in (-1, 1):
        sc.line([
            (s * 0.158, -0.074, 0.922),
            (s * 0.082, -0.144, 0.892),
            (0.0,       -0.154, 0.928),
        ], 0.012, LEATHER, n=9)
        # Tailored belt utility pouches (larger right pouch + neat left pouch)
        px_off = s * 0.128
        pw = 0.046 if s < 0 else 0.038
        ph = 0.056 if s < 0 else 0.048
        sc.block((px_off, -0.124, 0.954), (pw, 0.032, ph), LEATHER, 0.28)
        sc.block((px_off, -0.154, 0.978), (pw + 0.003, 0.009, 0.022), LEATHER, 0.24)
        sc.orb((px_off, -0.164, 0.965), (0.008, 0.005, 0.008), BRASS, 10, 6)

    # Tapered front center tunic apron tab with warm-taupe border trim (from 26.jpg!)
    apron = []
    for v in np.linspace(0.0, 1.0, 14):
        row = []
        for u in np.linspace(-1.0, 1.0, 15):
            w_tab = 0.095 - 0.018 * (1.0 - v)
            hem = 0.728 + 0.036 * u  # subtle asymmetric tailored angle like 26.jpg!
            h = hem + (0.945 - hem) * v
            y = -0.142 - 0.010 * (1.0 - v) + 0.018 * (u * u)
            row.append((w_tab * u, y, h))
        apron.append(row)
    sc.rings(apron, COAT, True, False)
    sc.line(apron[0], 0.0042, TRIM, n=7)
    sc.line([r[0] for r in apron], 0.0040, TRIM, n=7)
    sc.line([r[-1] for r in apron], 0.0040, TRIM, n=7)

    # --- Flowing Split Long Coat Panels (Flap0 & Flap1 -> automatic Flow/Sway morph targets!) ---
    for k, side in enumerate((-1, 1)):
        sc.group(f"Flap{k}", (side * 0.095, 0.0, 0.913))

        def _coat_pt(u, v, loft=0.0):
            q = 1.0 - v  # 0 at waist, 1 at hem
            # Front split opens cleanly around the front tab (-1.08), wraps around hip & back to rear vent (+1.48)
            a = (-1.10 + 0.14 * q) + u * (2.60 - 0.10 * q)
            # Crisp tailored folds (gentle box pleat at back, smooth drape over hip — NO lumpy waves!)
            pleat = 0.012 * exp(-((a - 0.78) / 0.18) ** 2) - 0.008 * exp(-((a - 1.02) / 0.16) ** 2)
            drape = (0.008 * sin(3.0 * a + 0.6 * v) + 0.004 * cos(7.0 * a - 1.5 * v) + pleat) * (0.20 + 0.80 * q)
            w = 0.162 + 0.108 * (q ** 1.45) + drape + loft
            d = 0.138 + 0.072 * (q ** 1.35) + drape * 0.85 + loft
            # Clean tailored hem curving slightly higher at front split & rear vent
            hem = 0.375 + 0.068 * ((1.0 - u) ** 2.2) + 0.028 * (u ** 4.0) + 0.008 * sin(4.0 * a)
            h = hem + (0.962 - hem) * v
            return (side * w * cos(a), d * sin(a) + 0.048 * q * q, h)

        us = [0.0, 0.028] + [0.028 + 0.972 * j / 28.0 for j in range(1, 29)]
        vs = [0.0, 0.055] + [0.055 + 0.945 * j / 20.0 for j in range(1, 21)]
        outer = [[_coat_pt(u, v, 0.0) for u in us] for v in vs]
        inner = [[_coat_pt(u, v, -0.0045) for u in us] for v in vs]

        # Dark navy inner coat lining
        _panel(sc, inner, NAVY, -side)
        # Warm-taupe tailored hem & front-split border trim (matches SourceCrops/26.jpg!)
        _panel(sc, outer[:2], TRIM, side)
        _panel(sc, [r[:2] for r in outer[1:]], TRIM, side)
        # Main steel-blue tailored twill coat panel
        _panel(sc, [r[1:] for r in outer[1:]], COAT, side)

        # Fine leather edge piping along hem, front split & rear vent
        sc.line(outer[0], 0.0042, LEATHER, n=7)
        sc.line([r[0] for r in outer], 0.0042, LEATHER, n=7)
        sc.line([r[-1] for r in outer], 0.0036, NAVY, n=6)

        # Angled arborist field holster/tool case on right hip flap (Flap0, matching 26.jpg!)
        if k == 0:
            sc.block((-0.186, -0.072, 0.778), (0.028, 0.054, 0.095), LEATHER, 0.30)
            sc.block((-0.214, -0.072, 0.818), (0.008, 0.056, 0.036), LEATHER, 0.25)
            sc.orb((-0.222, -0.072, 0.798), (0.004, 0.009, 0.009), BRASS, 10, 6)

    sc.group("Chest", (0, 0, 0.913))


def _build_limbs(sc):
    for k, s in enumerate((-1, 1)):
        # --- Legs & Field Boots (Thigh0/1, Shin0/1, Foot0/1) ---
        x = s * 0.095
        sc.group(f"Thigh{k}", (x, 0.0, 0.913))
        # Tailored warm charcoal-umber field trousers
        sc.form([
            (0.455, 0.068, 0.073),
            (0.530, 0.084, 0.087),
            (0.585, 0.079, 0.082),
            (0.645, 0.088, 0.097),
            (0.765, 0.095, 0.108),
            (0.915, 0.099, 0.116),
        ], TROUSER, 28, x=x)

        sc.group(f"Shin{k}", (x, 0.0, 0.485))
        # Tall structured cognac-espresso leather field boots with subtle ankle creases
        sc.form([
            (0.055, 0.058, 0.063),
            (0.132, 0.064, 0.072),
            (0.165, 0.068, 0.077),
            (0.195, 0.063, 0.072),
            (0.265, 0.072, 0.084, 0.006),
            (0.335, 0.083, 0.096, 0.015),
            (0.395, 0.076, 0.082),
            (0.422, 0.064, 0.070),
            (0.505, 0.070, 0.080),
        ], LEATHER, 32, x=x)
        # Sculpted faceted brushed-steel knee guard (matches 26.jpg!)
        sc.orb((x, -0.060, 0.468), (0.066, 0.042, 0.070), NAVY, 20, 12)
        sc.block((x, -0.092, 0.468), (0.048, 0.018, 0.052), STEEL, 0.36)
        sc.line([(x + 0.072 * cos(a), 0.082 * sin(a), 0.468) for a in np.linspace(0.0, tau, 25)], 0.006, LEATHER, n=7)
        # Front shin greave armor strip + boot retention straps & brass buckles
        sc.block((x, -0.084, 0.282), (0.040, 0.014, 0.096), TROUSER, 0.32)
        for h_s, r_s in ((0.145, 0.073), (0.368, 0.084)):
            sc.form([(h_s, r_s, r_s + 0.014, 0.004), (h_s + 0.022, r_s, r_s + 0.014, 0.004)], TROUSER, 24, x=x)
            sc.block((x + s * r_s, 0.0, h_s + 0.011), (0.009, 0.022, 0.015), BRASS)

        sc.group(f"Foot{k}", (x, 0.0, 0.078))
        sc.form([
            (0.020, 0.080, 0.132, -0.052),
            (0.060, 0.081, 0.131, -0.053),
            (0.088, 0.074, 0.108, -0.035),
            (0.136, 0.066, 0.078),
            (0.158, 0.063, 0.072),
        ], LEATHER, 26, x=x)
        # Dark treaded lug sole & reinforced instep strap
        sc.form([
            (0.002, 0.078, 0.136, -0.054),
            (0.015, 0.085, 0.141, -0.054),
            (0.032, 0.082, 0.138, -0.054),
        ], TROUSER, 26, x=x)
        sc.block((x, -0.104, 0.086), (0.062, 0.022, 0.016), TROUSER, 0.28)
        for j in range(7):
            sc.block((x, -0.155 + j * 0.031, 0.008), (0.064, 0.010, 0.008), TROUSER)

        # --- Arms & Wrist Holo-Instruments (EXACT Seat #3 pivots & lengths!) ---
        ax = 0.232 * s
        # Upper0/1: pivot (s*0.232, 0, 1.358), spans down to elbow z ~ 1.05
        sc.group(f"Upper{k}", (ax, 0.0, 1.358))
        rows = []
        for u in np.linspace(0.0, 1.0, 32):
            h = 1.040 + 0.402 * u
            radius = (0.055 + 0.030 * u) * min(1.0, (1.0 - u) ** 0.5 * 2.7) + 0.006
            row = []
            for a in np.linspace(0.0, tau, 32, endpoint=False):
                fold = 0.24 * sin(7.0 * pi * u + 1.5 * cos(2.0 * a + u) + 0.8 * sin(a + u * 5.0))
                r = radius * (1.0 + 0.075 * fold * (1.0 - u * 0.72))
                row.append((ax + r * cos(a), 1.06 * r * sin(a), h + 0.008 * cos(a + 0.6) * sin(pi * u)))
            rows.append(row)
        sc.rings(rows, COAT, True, True)
        sc.line([r[8] for r in rows], 0.0022, NAVY, n=6)

        # Natural gracefully sloped shoulder cap (no boxy football-pad corners; clears Astra FlightShoulder!)
        sc.form([
            (1.298, 0.082, 0.088),
            (1.326, 0.087, 0.092),
            (1.372, 0.075, 0.080),
            (1.406, 0.052, 0.056),
            (1.424, 0.026, 0.028),
        ], COAT, 26, x=ax, flare=0.002)
        sc.hoop((ax, 0.0, 1.310), 0.087, 0.0034, TRIM, vertical=False, n=28)
        # Circular cyan bio-arborist emblem on outer shoulder (26.jpg)
        sc.bar((ax + s * 0.080, 0.0, 1.346), (ax + s * 0.091, 0.0, 1.346), 0.020, STEEL, n=18)
        sc.bar((ax + s * 0.090, 0.0, 1.346), (ax + s * 0.093, 0.0, 1.346), 0.014, GLASS, n=16)
        sc.orb((ax + s * 0.094, 0.0, 1.346), (0.003, 0.010, 0.010), SIGNAL, 12, 8)

        # Fore0/1: pivot (s*0.232, 0, 1.06), spans down to wrist z ~ 0.798
        sc.group(f"Fore{k}", (ax, 0.0, 1.06))
        rows = []
        for u in np.linspace(0.0, 1.0, 30):
            h = 0.796 + 0.292 * u
            radius = (0.035 + 0.020 * u + 0.015 * sin(pi * u ** 1.4) ** 2) * min(1.0, (1.0 - u) ** 0.5 * 3.6) + 0.006
            row = []
            for a in np.linspace(0.0, tau, 28, endpoint=False):
                fold = 0.22 * sin(8.0 * pi * u + 1.4 * cos(2.0 * a + u))
                r = radius * (1.0 + 0.065 * fold * (1.0 - u * 0.65))
                row.append((ax + (0.86 + 0.18 * u) * r * cos(a), 1.06 * r * sin(a), h))
            rows.append(row)
        sc.rings(rows, NAVY, True, True)

        # Sculpted brushed-steel tech-arborist wrist instrument cuff (26.jpg + Astra counter compatible!)
        sc.form([
            (0.818, 0.048, 0.052),
            (0.848, 0.056, 0.060),
            (0.952, 0.064, 0.068),
            (0.978, 0.058, 0.062),
        ], STEEL, 28, x=ax)
        for hz, rad in ((0.836, 0.055), (0.962, 0.063)):
            sc.hoop((ax, 0.0, hz), rad, 0.0036, BRASS, vertical=False, n=24)
        # Front diagnostic wrist display bezel + glowing cyan readout bars
        sc.block((ax, -0.065, 0.905), (0.034, 0.010, 0.054), STEEL, 0.22)
        sc.block((ax, -0.075, 0.905), (0.027, 0.004, 0.045), GLASS, 0.15)
        for j in range(4):
            sc.block((ax, -0.080, 0.880 + j * 0.015), (0.020 - 0.003 * j, 0.002, 0.003), SIGNAL)
        # Signature slim cyan bio-signal holo-emitter strip on outer gauntlet (sleek, never blocks hands!)
        sc.block((ax + s * 0.065, -0.008, 0.905), (0.006, 0.028, 0.058), STEEL, 0.25)
        sc.block((ax + s * 0.071, -0.008, 0.905), (0.002, 0.022, 0.048), SIGNAL, 0.15)

        # --- Fingerless Field Gloves (Palm0/1 + Digits0/1 for full-body ortho views!) ---
        sc.group(f"Palm{k}", (ax, 0.0, 0.798))
        sc.form([
            (0.708, 0.040, 0.022),
            (0.735, 0.050, 0.028),
            (0.768, 0.046, 0.030),
            (0.802, 0.036, 0.026),
        ], LEATHER, 22, x=ax)
        # Brushed steel back-of-hand knuckle guard (26.jpg)
        sc.block((ax, 0.024, 0.742), (0.036, 0.008, 0.020), STEEL, 0.30)
        # Thumb (leather base + warm skin tip)
        sc.line([
            (ax - s * 0.030, -0.006, 0.774),
            (ax - s * 0.055, -0.020, 0.745),
            (ax - s * 0.060, -0.036, 0.718),
        ], 0.014, LEATHER, 0.011, n=10)
        sc.orb((ax - s * 0.060, -0.040, 0.706), (0.010, 0.010, 0.014), SKIN, 10, 8)
        _skin_patch(sc)

        sc.group(f"Digits{k}", (ax, 0.0, 0.722))
        for j in range(4):
            dx = (j - 1.5) * 0.022
            lift = 0.009 * abs(j - 1)
            # Gloved upper phalanx
            sc.line([
                (ax + dx,        -0.002, 0.722),
                (ax + dx * 1.06, -0.009, 0.692),
            ], 0.0115, LEATHER, 0.010, n=8)
            # Bare warm-skin fingertips (fingerless tech-arborist gloves from 26.jpg!)
            sc.line([
                (ax + dx * 1.06, -0.009, 0.692),
                (ax + dx * 1.04, -0.020, 0.664 + lift),
                (ax + dx * 0.98, -0.032, 0.642 + lift),
            ], 0.0098, SKIN, 0.0075, n=8)
            _skin_patch(sc)


def build(sc):
    _build_torso_and_coat(sc)
    _build_limbs(sc)
    _build_head_and_hair(sc)
