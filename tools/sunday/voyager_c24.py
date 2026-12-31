"""24 · Jax Mercer ("The Cyber-Drifter Pilot") — Photorealistic Portrait, Tousled Hair,
Layered Weathered Saddle-Leather Pilot Jacket, Flowing Aviator Scarf & Split Coat Tails.

"Jax ferries replacement pilots between watches and signs every manifest in ink."

Team 2 — Forge Meridian (Wave 4 Nano Banana Pro Rebuild):
- High-resolution Orbital face mesh registered sub-pixel to outrider_eyes.gdshader
  (p=(+-0.1394, -0.0212) eyes, (0.0, 0.260) mouth) with extra-softened eyelid & cheek
  anatomical transitions so speech & blinking stay completely natural
- Sculpted natural tousled swept-back dark pilot hair (multi-strand 3D locks + sideburns,
  zero helmet block) with asymmetrical cybernetic temple/ear comms transceiver & slim boom mic
- Layered distressed brown saddle-leather pilot jacket over dark charcoal quilted flight vest,
  popped leather flight collar, diagonal harness strap, titanium shoulder anchors, manifest
  fountain ink-pen clipped to left lapel, compact brushed-titanium back flight canister, and
  asymmetric flowing weathered aviator neck scarf (Cape, pivot (0, 0.13, 1.38))
- Open-front flowing split saddle-leather jacket coat tails (Flap0/Flap1, pivots (+-0.095, 0, 0.913))
  with generous thigh/knee clearance & custom Flow/Sway cloth_keys() — zero clipping across all poses
- Matte brushed-titanium cybernetic forearm/wrist nav-braces (Fore0 & Fore1) with glowing sky-cyan
  display bars, articulated fingerless leather flight gloves (Palm0/1 + Digits0/1), distressed
  olive-umber flight trousers with hip holster/pouches, polygonal metallic knee guards, and
  scuffed buckled pilot boots (Thigh0/1, Shin0/1, Foot0/1)
- Paired with 2048x1536 Nano Banana Pro + GIMP 3.2 PBR atlases (v24_albedo/normal/orm.png).
"""
from math import cos, exp, pi, sin, sqrt, tau

try:
    from mathutils import Vector
except ImportError:  # Local texture-painting Python (sunday-render) without bpy/mathutils
    Vector = None
import numpy as np


PALETTE = "6e472d 383d44 b89358 c89476 38d8ff"
FINISH = ["8a929b", "25292f", "452b1c", "241913", "163344", "54473a", "c89476"]
SURFACE_KINDS = {
    0: "leather",
    1: "cloth",
    2: "brass",
    3: "skin",
    4: "signal",
    5: "metal",
    6: "rubber",
    7: "leather",
    8: "cloth",
    9: "glass",
    10: "cloth",
    11: "skin",
}

# Tile indices matching paint_v24.py (4x3 atlas, 2048x1536)
JACKET = 0       # Distressed warm saddle-brown pilot jacket leather (pbr_saddle_leather)
VEST = 1         # Dark charcoal quilted flight vest & inner jacket lining (pbr_wool_twill)
BRASS = 2        # Aged pilot brass zippers, buckles, rivets & manifest ink-pen clip
SKIN = 3         # Photorealistic Nano Banana Pro neutral portrait (v24_face.png)
SIGNAL = 4       # Emissive sky-cyan HUD nav-brace bars & right shoulder comm LED
TITANIUM = 5     # Matte brushed cybernetic titanium (pbr_brushed_titanium)
RUBBER = 6       # Ribbed matte charcoal neoprene, soles, headset cushions & conduits
DARK_LEATHER = 7 # Deep espresso-mahogany boots, belt, holsters, straps & gloves
HAIR = 8         # Fine matte dark-espresso/walnut natural pilot hair strands
GLASS = 9        # Deep dark-cyan optical nav-display & comm lens glass
TROUSER = 10     # Distressed olive-umber woven pilot trousers & weathered aviator scarf
SPEAKING = 11    # Synthesized blinked eyelids + soft parted speaking mouth

HEAD = (0.0, 0.0, 1.483)
BRIDGE = 1.658
UV_SPAN = 0.307


# Shared facial landmark curves (mm, positive down from nose bridge) for paint_v24.py registration.
def lids(x):
    t = (abs(x) - 46.0) / 26.0
    opening = max(0.0, 1.0 - t * t)
    mid = -6.7 - 1.1 * t
    return mid - 6.8 * opening * (1.0 - 0.12 * t), mid + 5.7 * opening


def brow(x):
    a = abs(x)
    return -24.0 - 0.20 * (a - 16.0) + 0.54 * max(a - 56.0, 0.0)


def mouth(x):
    return 85.8 + 1.6 * (x / 38.0) ** 2 - 1.1 * exp(-((abs(x) - 13.0) / 9.0) ** 2)


# Rugged masculine pilot skull profile (chiseled jawline, height from bridge, half width, half depth, sagittal centre in mm).
_SKULL = (
    (-156, 28, 36, -72), (-148, 43, 52, -66), (-136, 60, 73, -55),
    (-117, 81, 93, -38), (-101, 92, 106, -25), (-66, 101, 121, -15),
    (-36, 108, 129, -9), (-17, 111, 133, -6), (7, 109, 135, -5),
    (35, 111, 136, -4), (65, 110, 134, -1), (94, 104, 127, 3),
    (119, 91, 110, 7), (141, 69, 89, 9), (152, 51, 68, 10),
    (163, 30, 40, 12), (171, 2, 3, 12),
)


def _section(profile, z):
    for a, b in zip(profile, profile[1:]):
        if z <= b[0]:
            t = (z - a[0]) / (b[0] - a[0])
            return tuple(p + (q - p) * t for p, q in zip(a[1:], b[1:]))
    return profile[-1][1:]


def _skin_patch(s):
    """Map the last appended mesh in the current group to pure seamless perimeter skin on Tile 3."""
    verts, faces, uv, tile, soft = s.groups[s.part][-1]
    uv[:] = [(0.05 + 0.06 * u, 0.44 + 0.08 * v) for u, v in uv]


def _add_sheet(s, outer_rows, inner_rows, outer_tile, inner_tile=VEST, edge_tile=None, edge_radius=0.0032):
    """Double-sided layered garment/cloth sheet with real thickness and optional stitched trim."""
    s.rings(outer_rows, outer_tile, True, False)
    s.rings([row[::-1] for row in inner_rows], inner_tile, True, False)
    if edge_tile is not None:
        s.line(outer_rows[0], edge_radius, edge_tile, n=7)


def _flat_strap(s, path, half_w, half_t, tile, stitch_tile=None):
    """Crisp flat beveled leather strap hugging the torso smoothly (no sausage tubes)."""
    pts = [Vector(p) for p in path]
    rows = []
    profile = (
        (-1.0, -0.58), (-0.82, -1.0), (0.82, -1.0), (1.0, -0.58),
        (1.0, 0.58), (0.82, 1.0), (-0.82, 1.0), (-1.0, 0.58),
    )
    for j, p in enumerate(pts):
        axis = (pts[min(j + 1, len(pts) - 1)] - pts[max(0, j - 1)]).normalized()
        out = Vector((p.x, p.y, 0.0))
        if out.length < 1e-4:
            out = Vector((0.0, -1.0, 0.0))
        else:
            out = out.normalized()
        out = (out - axis * out.dot(axis)).normalized()
        side = axis.cross(out).normalized()
        rows.append([tuple(p + side * (u * half_w) + out * (v * half_t)) for u, v in profile])
    s.rings(rows, tile, True, True)
    if stitch_tile is not None:
        for idx in (1, 2):
            s.line([r[idx] for r in rows], 0.0014, stitch_tile, n=5)


def _relief(x, y):
    """Anatomical masculine face relief with extra-softened eyelid & cheek transitions for smooth speech."""
    a = abs(x)

    def pad(u, v, w, h):
        return exp(-((a - u) / w) ** 2 - ((y - v) / h) ** 2)

    upper, lower = lids(x)
    corner = exp(-((a - 46.0) / 26.0) ** 4)
    # Soft orbital socket & gentle palpebral folds so blinking and speech stay completely smooth
    eye = (
        -10.8 * pad(45.0, -5.0, 36.0, 22.0)
        + 6.4 * pad(46.0, -7.0, 24.0, 15.0)
        + 8.8 * pad(44.0, brow(x), 42.0, 13.0)
        + 3.2 * pad(10.0, -23.0, 19.0, 20.0)
    )
    eye += corner * (
        1.55 * pad(46.0, upper - 2.0, 36.0, 3.6)
        - 1.05 * pad(46.0, upper - 6.5, 38.0, 3.2)
        + 1.15 * pad(46.0, lower + 1.5, 32.0, 3.8)
        - 0.70 * pad(43.0, lower + 7.5, 28.0, 4.2)
    )
    nose = (
        8.6 * pad(0.0, -5.0, 16.5, 29.0)
        + 25.0 * pad(0.0, 23.0, 13.0, 30.0)
        + 23.0 * pad(0.0, 39.0, 15.8, 12.5)
        + 12.2 * pad(16.5, 44.0, 9.0, 9.2)
        - 3.8 * pad(12.8, 49.0, 4.8, 3.2)
        + 6.0 * pad(0.0, 49.0, 6.0, 7.2)
    )
    # Softened cheek & nasolabial transitions (no sharp trench when jaw drops during speech!)
    fold = 25.0 + 0.42 * (y - 48.0) + 3.6 * sin((y - 48.0) * 0.064)
    cheeks = (
        12.4 * pad(64.0, 20.0, 36.0, 27.0)
        - 6.2 * pad(80.0, 64.0, 23.0, 33.0)
        - 1.15 * pad(fold, 68.0, 7.5, 25.0)
        + 2.4 * pad(fold + 10.0, 63.0, 18.0, 25.0)
    )
    lip = mouth(x)
    jaw = (
        11.2 * pad(0.0, 80.0, 52.0, 34.0)
        + 2.1 * pad(5.5, 64.0, 4.5, 11.5)
        + 4.0 * pad(11.0, lip - 5.0, 21.0, 5.4)
        + 5.6 * pad(0.0, lip + 6.0, 27.0, 6.4)
        - 1.35 * pad(0.0, lip, 33.0, 2.5)
        - 2.0 * pad(0.0, 105.0, 26.0, 5.8)
        + 11.6 * pad(0.0, 130.0, 38.0, 17.5)
        - 1.4 * pad(0.0, 130.0, 4.5, 7.5)
        + 6.4 * pad(66.0, 108.0, 24.0, 25.0)
    )
    return eye + nose + cheeks + jaw


def _depth(x, down):
    width, depth, offset = _section(_SKULL, -down)
    front = sqrt(max(0.0, 1.0 - (x / width) ** 2))
    return offset - depth * (front ** 0.73) - front * _relief(x, down)


def _hair_point(a, t, lift=0.0):
    """Sleek close-fitting cranial hair under-cap matching SourceCrops/24.jpg & v24_face.png.
    Hugs the skull cleanly (ZERO smooth clay forehead bump!), letting the layered 3D swept-back
    tousled locks create 100% of the natural textured pilot hair volume right from the hairline."""
    # Natural masculine hairline matching v24_face.png & 24.jpg: subtly squared forehead edge at ~82mm,
    # authentic temple recession at |a| ~ 0.62, tapering cleanly down the sides and nape.
    temple_recede = 10.5 * exp(-((abs(a) - 0.62) / 0.25) ** 2)
    right_trim = 6.5 * exp(-((a + 1.42) / 0.34) ** 2) * (1.0 - 0.75 * t)
    edge = (
        82.0
        + temple_recede
        + right_trim
        - 52.0 * (sin(a) ** 4)
        - 82.0 * (1.0 - cos(a))
        + 1.0 * sin(10.0 * a + 0.5)
    )
    h = edge + (170.0 - edge) * sin(t * pi * 0.5)
    w, d, offset = _section(_SKULL, h)

    top_zone = sin(t * pi * 0.5) ** 1.15
    side_tight = 1.0 - 0.55 * exp(-((abs(a) - 1.50) / 0.50) ** 2) * (1.0 - 0.70 * top_zone)
    # Sleek, subtle cranial base volume (3..7mm) — zero forehead balloon!
    wave = 0.8 * sin(18.0 * a - 4.0 * t + 0.4) * top_zone
    rad_out = (2.6 + 3.6 * top_zone) * side_tight + wave + lift * (0.55 + 0.45 * top_zone)
    z_lift = 4.5 * top_zone + 0.65 * lift * top_zone + 2.0 * t

    front = (cos(a) ** 0.73) if cos(a) > 0.0 else cos(a)
    px = (w + rad_out) * sin(a) * 0.001
    py = (offset - (d + rad_out * (0.72 if cos(a) > 0 else 0.92)) * front) * 0.001
    pz = BRIDGE + (h + z_lift) * 0.001
    return (px, py, pz)


def build_head_and_hair(s):
    """High-resolution Orbital face, bare pilot neck, tousled multi-strand swept-back hair,
    and asymmetrical cybernetic temple/ear comms transceiver."""
    s.group("Orbital", HEAD)
    heights = (
        list(range(-156, -112, 4))
        + list(range(-112, -66, 2))
        + list(range(-66, -24, 3))
        + list(range(-24, 27, 2))
        + list(range(28, 153, 4))
    )
    angles = [pi * i / 42.0 for i in range(-42, -21)]
    angles += [pi * i / 192.0 for i in range(-96, 96, 2)]
    angles += [pi * i / 42.0 for i in range(21, 42)]
    rows = []
    for h in heights:
        w, depth, offset = _section(_SKULL, h)
        row = []
        for a in angles:
            x = w * sin(a)
            y = _depth(x, -h) if cos(a) >= 0.0 else offset - depth * cos(a)
            row.append((x * 0.001, y * 0.001, BRIDGE + h * 0.001))
        rows.append(row)
    s.rings(rows, SKIN)
    verts, faces, uv, _, _ = s.groups["Orbital"][-1]
    # Exact outrider_eyes.gdshader UV registration:
    #   Eyes land at p=(+-0.13935, -0.02121), lips at (0.0, 0.2600). Rear/nape parked on pure skin!
    uv.clear()
    n_ang = len(angles)
    for face in faces:
        side = 1.0 if sum(verts[i][0] for i in face) > 0.0 else -1.0
        for i in face:
            x, _, h = verts[i]
            rear = max(0.0, -cos(angles[i % n_ang]))
            x += (side * 0.144 - x) * min(1.0, 4.0 * rear)
            uv.append((0.5 + x / UV_SPAN, 0.5 + (h - 0.175) / UV_SPAN))

    s.group("Head", HEAD)

    # Natural muscular bare tanned pilot neck rising seamlessly into the lower jaw shadow!
    s.form([
        (1.425, 0.068, 0.070, -0.006),
        (1.472, 0.063, 0.065, -0.009),
        (1.520, 0.061, 0.063, -0.013),
        (1.568, 0.059, 0.062, -0.018),
    ], SKIN, 32)
    _skin_patch(s)

    # Sculpted human outer ears (clean Tile 3 perimeter skin, framed neatly by hair & comms)
    for side in (-1, 1):
        s.orb((side * 0.107, -0.004, BRIDGE - 0.008), (0.015, 0.022, 0.035), SKIN, 16, 10, side * 0.14)
        _skin_patch(s)
        s.orb((side * 0.112, 0.002, BRIDGE - 0.004), (0.009, 0.014, 0.023), SKIN, 12, 8, side * 0.14)
        _skin_patch(s)

    # --- Natural Tousled Swept-Back Dark Textured Pilot Hair (closed seamless loop, NO bowl bangs!) ---
    h_angles = [i * tau / 112.0 - pi for i in range(112)]
    cap = [[_hair_point(a, t / 30.0) for a in h_angles] for t in range(31)]
    s.rings(cap, HAIR, True, True)  # closed=True eliminates back-center vertical seam!
    # Close crown apex seamlessly
    apex = cap[-1]
    cx = sum(p[0] for p in apex) / len(apex)
    cy = sum(p[1] for p in apex) / len(apex)
    cz = max(p[2] for p in apex) + 0.0005
    s.rings([apex, [(cx + (p[0] - cx) * 0.15, cy + (p[1] - cy) * 0.15, cz) for p in apex]], HAIR, True, True)

    # Sculpted Swept-Back Asymmetric Pilot Quiff & Tousled Multi-Strand Locks starting RIGHT AT THE HAIRLINE!
    # 1) 34 richly overlapping swept-back locks across the entire forehead/crown (anchored directly on _hair_point
    #    at t=0.02..0.92 and sweeping diagonally up-and-back toward +X — ZERO smooth cap band, ZERO spiky mohawk!)
    for j in range(34):
        frac = j / 33.0
        root_a = -1.18 + 2.36 * frac + 0.03 * sin(7.0 * j)
        # Asymmetric pilot side-part sweep: locks from right-of-center sweep gracefully up and toward +X!
        part_sweep = 0.28 + 0.14 * cos(root_a) + 0.06 * sin(5.0 * j)
        rows_q = []
        for k in range(14):
            t = k / 13.0  # 0 = hairline root -> 1 = swept back behind crown
            a = root_a + part_sweep * sin(t * 1.45) * (0.75 + 0.25 * (1.0 - abs(root_a) / 1.25))
            ht = 0.015 + (0.90 + 0.05 * sin(9.0 * j)) * (t ** 0.88)
            # Natural rounded lock width & sculpted tousled height peaking gracefully over upper forehead/front crown
            quiff_env = exp(-((root_a - 0.10) / 0.88) ** 2)
            fan = (0.072 + 0.016 * cos(j * 5.0)) * (0.28 + 0.72 * (sin(pi * t) ** 0.55))
            lift_mm = (
                (4.2 + 5.8 * quiff_env + 1.8 * sin(j * 3.7)) * (sin(pi * (t ** 0.78)) ** 0.85)
                + 1.6 * cos(j * 6.1 + t * 5.0) * sin(pi * t)
            )
            rows_q.append([
                _hair_point(a + u * fan, min(0.97, ht), lift_mm * (1.0 - 0.78 * u * u) - 0.6)
                for u in (-1.0, -0.50, 0.0, 0.50, 1.0)
            ])
        s.rings(rows_q, HAIR, True, False)

    # 2) Swept-back side-temple & occiput feather locks tapering tightly along sides & back toward nape
    for side in (-1, 1):
        for j in range(12):
            f = j / 11.0
            rows_s = []
            for k in range(10):
                t = k / 9.0
                a = side * (0.86 + 0.62 * f + 0.78 * t)
                if abs(a) > pi - 0.06:
                    a = side * (pi - 0.06)
                ht = 0.06 + 0.58 * (1.0 - 0.75 * f) * (1.0 - 0.45 * t) + 0.10 * sin(pi * t)
                fan = 0.056 * (0.25 + 0.75 * sin(pi * t))
                lift_mm = (2.6 + 1.1 * sin(j * 3.1)) * sin(pi * t)
                rows_s.append([
                    _hair_point(a + u * fan, min(0.94, max(0.03, ht)), lift_mm * (1.0 - 0.82 * u * u) - 0.4)
                    for u in (-1.0, -0.45, 0.0, 0.45, 1.0)
                ])
            s.rings(rows_s, HAIR, True, False)

    # 3) Groomed tapered dark sideburns framing temples cleanly into stubble
    for side in (-1, 1):
        for j in range(5):
            a_sb = side * (1.06 + 0.036 * j)
            p0 = _hair_point(a_sb, 0.08, 0.5)
            s.line([
                p0,
                (side * (0.099 + 0.0012 * j), -0.054 + 0.005 * j, BRIDGE + 0.018),
                (side * (0.095 + 0.0010 * j), -0.056 + 0.005 * j, BRIDGE - 0.028 - 0.003 * j),
            ], 0.0034, HAIR, 0.0010, n=6)

    # --- Asymmetrical Cybernetic Temple / Ear Comms Transceiver (iconic detail from SourceCrops/24.jpg!) ---
    # Right side (-X, viewer-left in Front): sleek brushed-titanium temple trim + circular ear-pod + whip antenna + slim boom mic
    rx = -0.112
    s.bar((rx, -0.004, BRIDGE - 0.005), (rx - 0.016, -0.004, BRIDGE - 0.005), 0.031, RUBBER, n=24)
    s.bar((rx - 0.014, -0.004, BRIDGE - 0.005), (rx - 0.023, -0.004, BRIDGE - 0.005), 0.025, TITANIUM, n=24)
    s.bar((rx - 0.022, -0.004, BRIDGE - 0.005), (rx - 0.026, -0.004, BRIDGE - 0.005), 0.015, RUBBER, n=20)
    s.orb((rx - 0.026, -0.004, BRIDGE - 0.005), (0.0028, 0.0065, 0.0065), SIGNAL, 12, 8)
    # Sleek cybernetic shaved-temple brushed-titanium arch hugging snug against right temple (24.jpg)
    s.line([
        (-0.122, -0.006, BRIDGE + 0.018),
        (-0.116, -0.022, BRIDGE + 0.052),
        (-0.100, -0.040, BRIDGE + 0.084),
        (-0.086, -0.026, BRIDGE + 0.100),
    ], 0.009, TITANIUM, 0.005, n=10)
    s.line([
        (-0.120, 0.008, BRIDGE + 0.016),
        (-0.112, 0.052, BRIDGE + 0.038),
        (-0.084, 0.094, BRIDGE + 0.028),
    ], 0.0055, RUBBER, 0.0040, n=8)
    # Crisp slender vertical pilot whip-antenna rising from right ear-pod (exact silhouette from 24.jpg!)
    s.bar((-0.128, 0.004, BRIDGE + 0.020), (-0.132, 0.008, BRIDGE + 0.108), 0.0030, TITANIUM, 0.0014, n=10)
    s.orb((-0.132, 0.008, BRIDGE + 0.110), (0.0026, 0.0026, 0.0040), BRASS, 8, 6)
    # Ultra-slim dark gunmetal/rubber boom microphone stopping cleanly beside right jaw corner
    s.line([
        (-0.125, -0.012, BRIDGE - 0.015),
        (-0.116, -0.066, BRIDGE - 0.050),
        (-0.088, -0.106, BRIDGE - 0.074),
        (-0.055, -0.130, BRIDGE - 0.083),
    ], 0.0025, RUBBER, 0.0020, n=10)
    s.orb((-0.052, -0.132, BRIDGE - 0.084), (0.0062, 0.0046, 0.0046), RUBBER, 12, 8)

    # Left side (+X, viewer-right in Front): minimal low-profile pilot receiver bud & thin ear-hook wire
    s.bar((0.111, -0.005, BRIDGE - 0.008), (0.121, -0.005, BRIDGE - 0.008), 0.013, TITANIUM, n=18)
    s.orb((0.122, -0.005, BRIDGE - 0.008), (0.0025, 0.0055, 0.0055), RUBBER, 10, 6)
    s.line([
        (0.118, -0.008, BRIDGE - 0.016),
        (0.114, -0.036, BRIDGE - 0.052),
        (0.108, -0.048, BRIDGE - 0.072),
    ], 0.0020, RUBBER, 0.0016, n=8)


def build_torso_and_jacket(s):
    """Layered distressed brown saddle-leather cyber-drifter jacket over dark charcoal quilted
    flight vest, popped leather collar, manifest ink-pen on lapel, diagonal chest harness,
    titanium shoulder brackets, utility belt, and compact back flight canister."""
    s.group("Chest", (0.0, 0.0, 0.913))

    # 1. Pelvis/Hip Flight Trousers Base (z=0.77..0.93 in TROUSER so thighs & waist connect seamlessly!)
    s.form([
        (0.770, 0.056, 0.076),
        (0.815, 0.108, 0.100),
        (0.865, 0.154, 0.116),
        (0.928, 0.167, 0.125),
    ], TROUSER, 40)

    # 1b. Inner Torso Layer: Dark Charcoal Quilted Flight Vest / Tactical Undershirt (tucked cleanly into belt!)
    vest_profile = (
        (0.918, 0.164, 0.123),
        (1.010, 0.156, 0.120),
        (1.115, 0.162, 0.127),
        (1.215, 0.180, 0.140),
        (1.300, 0.194, 0.146),
        (1.365, 0.192, 0.132),
        (1.410, 0.158, 0.106),
        (1.442, 0.088, 0.082),
    )
    s.form(vest_profile, VEST, 44)

    def _vest_front(x, z, pad=0.005):
        w, d = _section(vest_profile, z)
        return (x, -d * sqrt(max(0.02, 1.0 - (x / max(w, 0.01)) ** 2)) - pad, z)

    # Ribbed dark crew-neck undershirt trim around base of bare neck
    s.form([
        (1.425, 0.088, 0.086, -0.005),
        (1.444, 0.082, 0.080, -0.006),
        (1.456, 0.076, 0.074, -0.006),
    ], RUBBER, 36)
    # Subtle horizontal quilted vest baffle seams visible through the open leather jacket
    for z_q in (1.03, 1.11, 1.19, 1.27, 1.35):
        pts_q = [_vest_front(u * 0.095, z_q, 0.003) for u in np.linspace(-1.0, 1.0, 13)]
        s.line(pts_q, 0.0022, RUBBER, n=6)

    # Diagonal leather & titanium chest flight-harness strap crossing over the quilted vest (exact from 24.jpg!)
    harness_pts = [
        (-0.148, -0.072, 1.028),
        (-0.078, -0.136, 1.106),
        (0.005, -0.154, 1.196),
        (0.078, -0.148, 1.288),
        (0.136, -0.104, 1.362),
    ]
    _flat_strap(s, harness_pts, 0.021, 0.0065, DARK_LEATHER, stitch_tile=BRASS)
    # Brushed-titanium harness quick-release coupler & buckle plate on center-left chest
    s.block((0.028, -0.160, 1.224), (0.028, 0.010, 0.024), TITANIUM, 0.25)
    s.block((0.028, -0.169, 1.224), (0.014, 0.004, 0.012), RUBBER, 0.20)
    s.orb((0.068, -0.156, 1.276), (0.008, 0.005, 0.008), BRASS, 10, 6)

    # 2. Outer Layer: Layered Distressed Brown Saddle-Leather Pilot Jacket (true double-sided open-front shell!)
    # Wraps around back, ribs, shoulders, and front lapels, parting cleanly down center chest to reveal the quilted vest!
    n_u = 49
    n_v = 24
    j_outer = []
    j_inner = []
    for iv in range(n_v):
        v = iv / float(n_v - 1)  # 0 = waist hem (z=0.935), 1 = shoulder/collar top (z=1.402)
        z = 0.935 + 0.467 * v
        bw, bd = _section(vest_profile, z)
        # Jacket thickness & tailored leather puffiness (+16..+24mm over vest, slightly bloused at waist)
        blouse = 0.018 + 0.009 * sin(pi * v) + 0.005 * exp(-((v - 0.14) / 0.12) ** 2)
        rx = bw + blouse + 0.006 * (v ** 1.4)
        ry = bd + blouse + 0.004 * sin(pi * v)
        # Front open V-placket half-angle from -Y center (wider at upper chest/collar, slightly closer at waist)
        open_half = 0.40 + 0.22 * (v ** 1.35) + 0.05 * sin(pi * v)
        o_row = []
        i_row = []
        for iu in range(n_u):
            # Parameterize from character-right front lapel around back to character-left front lapel
            # angle = -pi/2 is front center (-Y); +pi/2 is back center (+Y)
            u = iu / float(n_u - 1)
            a = (-pi * 0.5 + open_half) + u * (tau - 2.0 * open_half)
            # Subtle organic leather horizontal drape creases around waist & sides
            crease = 0.0032 * sin(v * 22.0 + 3.0 * cos(a)) * sin(pi * v)
            ca, sa = cos(a), sin(a)
            # Slight lapel flare outward right at the front open edges (u near 0 or 1)
            edge_flare = 0.006 * (exp(-((u / 0.06) ** 2)) + exp(-(((1.0 - u) / 0.06) ** 2))) * (0.3 + 0.7 * v)
            ox = (rx + crease + edge_flare) * ca
            oy = (ry + crease + edge_flare) * sa
            # Slight tailored hem drop at back & curved open front cut
            z_mod = z - 0.016 * (1.0 - v) * max(0.0, sa)
            o_row.append((ox, oy, z_mod))
            i_row.append(((rx - 0.0085 + crease) * ca, (ry - 0.0085 + crease) * sa, z_mod))
        j_outer.append(o_row)
        j_inner.append(i_row)

    _add_sheet(s, j_outer, j_inner, outer_tile=JACKET, inner_tile=VEST, edge_tile=DARK_LEATHER, edge_radius=0.0052)

    # Crisp thick rolled saddle-leather front placket hems & antique brass zipper tracks along both front jacket edges!
    for edge_idx in (0, -1):
        edge_pts = [r[edge_idx] for r in j_outer]
        s.line(edge_pts, 0.0072, JACKET, n=10)
        # Recessed antique brass pilot zipper teeth running just inside the placket
        zip_pts = [(p[0] * 0.96, p[1] - 0.005, p[2]) for p in edge_pts[1:-2]]
        s.line(zip_pts, 0.0024, BRASS, n=7)
    # Tailored leather jacket waistband cuff trim wrapping cleanly above the utility belt
    s.line(j_outer[0], 0.0068, DARK_LEATHER, n=8)
    s.line(j_outer[2], 0.0032, BRASS, n=6)

    # 3. Iconic Popped Standing Saddle-Leather Pilot Collar (open flared V-lapels in front, sculpted nape collar!)
    col_outer = []
    col_inner = []
    for iv in range(11):
        v = iv / 10.0  # 0 = collar base (z=1.394), 1 = collar top rim (z=1.464)
        o_row = []
        i_row = []
        for iu in range(37):
            u = iu / 36.0
            a = (-pi * 0.5 + 0.58 + 0.18 * v) + u * (tau - 2.0 * (0.58 + 0.18 * v))
            ca, sa = cos(a), sin(a)
            # Graceful flared pilot-jacket lapel points in front, snug contoured curve at nape
            lapel_flare = 0.016 * (exp(-((u / 0.12) ** 2)) + exp(-(((1.0 - u) / 0.12) ** 2))) * v
            r_x = 0.108 + 0.014 * v + lapel_flare
            r_y = 0.102 + 0.012 * v + 0.008 * max(0.0, sa) * v + lapel_flare * 0.6
            h_top = 1.462 + 0.014 * max(0.0, sa) - 0.022 * max(0.0, -sa)
            z = 1.394 + (h_top - 1.394) * v
            o_row.append((r_x * ca, r_y * sa, z))
            i_row.append(((r_x - 0.0075) * ca, (r_y - 0.0075) * sa, z))
        col_outer.append(o_row)
        col_inner.append(i_row)
    _add_sheet(s, col_outer, col_inner, outer_tile=JACKET, inner_tile=VEST, edge_tile=DARK_LEATHER, edge_radius=0.0038)
    s.line(col_outer[-1], 0.0044, DARK_LEATHER, n=8)
    s.line([r[0] for r in col_outer], 0.0046, JACKET, n=8)
    s.line([r[-1] for r in col_outer], 0.0046, JACKET, n=8)

    # 4. Jacket Lapel Pockets, Stitched Seams, Titanium Shoulder Brackets & Manifest Ink-Pen!
    for side in (-1, 1):
        # Upper breast leather flap pocket on each jacket front panel (exact from 24.jpg!)
        s.block((side * 0.116, -0.142, 1.242), (0.032, 0.010, 0.036), JACKET, 0.28)
        s.block((side * 0.116, -0.151, 1.262), (0.034, 0.006, 0.012), DARK_LEATHER, 0.25)
        s.orb((side * 0.116, -0.157, 1.258), (0.005, 0.003, 0.005), BRASS, 8, 6)
        # Slanted zippered hand-warmer leather pocket on lower jacket front
        s.line([
            (side * 0.104, -0.136, 1.032),
            (side * 0.148, -0.102, 1.114),
        ], 0.0065, DARK_LEATHER, n=8)
        s.line([
            (side * 0.108, -0.139, 1.036),
            (side * 0.148, -0.107, 1.110),
        ], 0.0024, BRASS, n=6)
        # Sculpted ribbed brushed-titanium shoulder reinforcement brackets (signature of 24.jpg!)
        br_pts = [
            (side * 0.154, -0.106, 1.368),
            (side * 0.166, -0.042, 1.406),
            (side * 0.160, 0.036, 1.408),
            (side * 0.148, 0.098, 1.374),
        ]
        _flat_strap(s, br_pts, 0.022, 0.010, TITANIUM)
        for q in (0.20, 0.42, 0.64, 0.84):
            idx_a = min(len(br_pts) - 2, int(q * (len(br_pts) - 1)))
            frac = q * (len(br_pts) - 1) - idx_a
            pt = Vector(br_pts[idx_a]).lerp(Vector(br_pts[idx_a + 1]), frac)
            s.block((pt.x, pt.y, pt.z + 0.006), (0.024, 0.008, 0.006), RUBBER, 0.25)

    # Signature Manifest Fountain Ink-Pen clipped cleanly to Jax's left chest jacket lapel (+X)!
    # ("Jax ferries replacement pilots between watches and signs every manifest in ink.")
    pen_bot = (0.096, -0.158, 1.214)
    pen_top = (0.104, -0.156, 1.304)
    s.bar(pen_bot, pen_top, 0.0048, RUBBER, 0.0042, n=12)
    s.bar((0.102, -0.156, 1.268), (0.105, -0.156, 1.306), 0.0054, BRASS, 0.0044, n=12)
    s.bar((0.103, -0.163, 1.260), (0.105, -0.162, 1.302), 0.0018, BRASS, n=8)  # brass pocket clip!
    s.orb((0.105, -0.156, 1.308), (0.0038, 0.0038, 0.0042), BRASS, 8, 6)

    # 5. Compact Brushed-Titanium Back Flight Canister (from 24.jpg, cleanly seated on center-right upper back!)
    # Offset slightly toward -X (x_center = -0.020) so the asymmetric aviator scarf sweeps cleanly down +X back!
    px_c = -0.018
    s.block((px_c, 0.172, 1.242), (0.102, 0.048, 0.152), TITANIUM, 0.30)
    s.block((px_c, 0.214, 1.246), (0.082, 0.016, 0.128), RUBBER, 0.26)
    for j in range(5):
        s.block((px_c, 0.228, 1.186 + j * 0.028), (0.064, 0.005, 0.008), TITANIUM, 0.20)
    # Cylindrical pressure core top dome + classic arched titanium grab-handle (exact detail from 24.jpg!)
    s.bar((px_c, 0.176, 1.374), (px_c, 0.176, 1.428), 0.056, TITANIUM, 0.048, n=24)
    s.hoop((px_c, 0.176, 1.404), 0.057, 0.005, RUBBER, False, 24)
    s.line([
        (px_c - 0.036, 0.176, 1.426),
        (px_c - 0.032, 0.176, 1.464),
        (px_c, 0.176, 1.472),
        (px_c + 0.032, 0.176, 1.464),
        (px_c + 0.036, 0.176, 1.426),
    ], 0.0065, TITANIUM, n=10)
    # Compact cyan charge indicator strip on lower canister face
    s.block((px_c, 0.229, 1.132), (0.034, 0.004, 0.009), GLASS, 0.15)
    s.block((px_c, 0.232, 1.132), (0.026, 0.002, 0.005), SIGNAL)
    # Braided dark rubber & cyan-accent power conduit curving from pack right-side to right shoulder anchor (stays on Chest!)
    s.line([
        (px_c - 0.096, 0.178, 1.298),
        (-0.158, 0.156, 1.326),
        (-0.184, 0.098, 1.356),
        (-0.168, 0.042, 1.384),
    ], 0.0085, RUBBER, n=10)
    s.line([
        (px_c - 0.096, 0.178, 1.298),
        (-0.162, 0.158, 1.326),
        (-0.188, 0.098, 1.356),
    ], 0.0032, SIGNAL, n=8)

    # 6. Heavy Espresso-Leather Pilot Utility Belt, Titanium Quick-Release Buckle & Hip Pouches (24.jpg)
    s.form([(0.902, 0.172, 0.132), (0.972, 0.168, 0.130)], DARK_LEATHER, 38)
    s.line([(0.173 * cos(a), 0.133 * sin(a), 0.937) for a in np.linspace(0.0, tau, 39)], 0.0032, BRASS, n=6)
    # Machined matte titanium quick-release pilot buckle
    s.block((0.0, -0.138, 0.937), (0.048, 0.015, 0.032), TITANIUM, 0.20)
    s.block((0.0, -0.153, 0.937), (0.024, 0.006, 0.018), RUBBER, 0.18)
    s.bar((0.0, -0.157, 0.922), (0.0, -0.157, 0.952), 0.0042, BRASS, n=8)
    # Side leather utility pouches & rear belt keepers
    for side in (-1, 1):
        for dx_p, dy_p, pw, pd in ((0.118, -0.112, 0.032, 0.026), (0.162, -0.056, 0.028, 0.038)):
            s.block((side * dx_p, dy_p, 0.936), (pw, pd, 0.044), DARK_LEATHER, 0.28)
            s.block((side * dx_p, dy_p - 0.012 if dy_p < -0.08 else dy_p, 0.960), (pw + 0.003, pd + 0.004, 0.014), JACKET, 0.25)
            s.orb((side * dx_p, dy_p - pd - 0.002 if dy_p < -0.08 else dy_p, 0.946), (0.006, 0.004, 0.006), BRASS, 8, 6)
        s.block((side * 0.072, 0.133, 0.937), (0.014, 0.010, 0.038), DARK_LEATHER, 0.22)


def build_aviator_scarf_cape(s):
    """Asymmetric flowing weathered aviator neck scarf / shoulder Cape (pivot (0, 0.13, 1.38)).

    Tucks organically inside & over the left side of the popped leather jacket collar with soft
    crossed cloth folds (NOT a rigid flat band!), draping a short weathered end across the left
    clavicle and sweeping a natural gravity-draped S-curved tail down the left-back beside the canister.
    """
    s.group("Cape", (0.0, 0.13, 1.38))

    # 1. Softly bunched, organically folded aviator scarf loop nested cleanly around the collar base
    ring_out = []
    ring_in = []
    for iv in range(10):
        v = iv / 9.0
        o_r, i_r = [], []
        for iu in range(44):
            a = iu * tau / 44.0
            ca, sa = cos(a), sin(a)
            # Soft rounded organic cloth cross-section (puffs gently at mid-height v=0.5, tucks at edges!)
            puff = 0.011 * sin(pi * v)
            fold = (0.006 * sin(3.0 * a + 4.0 * v) + 0.0035 * cos(6.0 * a - 3.5 * v)) * (0.4 + 0.6 * sin(pi * v))
            # Swoops lower in front so bare throat & jawline breathe naturally!
            front_dip = 0.026 * max(0.0, -sa)
            rx = 0.106 + puff + 0.010 * (1.0 - v) + fold
            ry = 0.100 + puff + 0.010 * (1.0 - v) + fold
            z = 1.394 + 0.048 * v - front_dip + 0.005 * sin(4.0 * a)
            o_r.append((rx * ca, ry * sa, z))
            i_r.append(((rx - 0.007) * ca, (ry - 0.007) * sa, z))
        ring_out.append(o_r)
        ring_in.append(i_r)
    s.rings(ring_out, TROUSER, True, True)
    s.rings([r[::-1] for r in ring_in], VEST, True, True)

    # 2. Short asymmetric tucked chest scarf end draping softly over left collarbone (+X, -Y)
    front_out = []
    front_in = []
    for iv in range(12):
        v = iv / 11.0
        q = 1.0 - v
        o_r, i_r = [], []
        for iu in range(13):
            u = (iu / 12.0) * 2.0 - 1.0
            w_half = 0.040 + 0.010 * q
            cx = 0.086 + 0.018 * q + 0.005 * sin(q * 3.5)
            cy = -0.156 - 0.014 * sin(pi * q) - 0.006 * q + 0.012 * (u * u)
            pleat = 0.0045 * sin(u * 6.5 + q * 3.0) * q
            z = 1.210 + 0.195 * v - 0.012 * u * q
            o_r.append((cx + w_half * u, cy - pleat, z))
            i_r.append((cx + w_half * u, cy - pleat + 0.006, z))
        front_out.append(o_r)
        front_in.append(i_r)
    _add_sheet(s, front_out, front_in, outer_tile=TROUSER, inner_tile=VEST, edge_tile=DARK_LEATHER, edge_radius=0.0030)

    # 3. Natural Gravity-Draped S-Curved Back-Left Aviator Scarf Tail (hugs upper back & cascades softly!)
    tail_out = []
    tail_in = []
    n_tv = 24
    n_tu = 19
    for iv in range(n_tv):
        v = iv / float(n_tv - 1)  # 0 = lower hem (z=0.80), 1 = left shoulder crown (z=1.425)
        q = 1.0 - v
        o_r, i_r = [], []
        for iu in range(n_tu):
            u = (iu / float(n_tu - 1)) * 2.0 - 1.0
            half_w = 0.052 + 0.036 * (q ** 1.15)
            cx = 0.128 + 0.036 * sin(pi * (q ** 0.85)) + 0.012 * (q ** 1.4)
            # Smooth gravity-draped S-curve: arcs over shoulder, hugs cleanly along back (y ~ 0.18..0.21),
            # then drifts gently back only at the very bottom hem (NO stiff angled board sticking out!)
            cy = 0.030 + 0.155 * sin(min(1.0, q * 1.45) * pi * 0.5) + 0.022 * (q ** 2.2) + 0.010 * sin(q * pi * 2.0)
            pleat = (0.010 * sin(u * 4.8 + q * 3.4) + 0.005 * cos(u * 8.5 - q * 4.2)) * (0.20 + 0.80 * q)
            hem_z = 0.805 + 0.048 * u + 0.012 * sin(u * 5.0)
            z = hem_z + (1.425 - hem_z) * (v ** 0.92) - 0.016 * (u * u) * v
            px = cx + half_w * u * 0.93
            py = cy + half_w * u * (-0.26) + pleat
            o_r.append((px, py, z))
            i_r.append((px - 0.002, py - 0.0070, z + 0.002 * q))
        tail_out.append(o_r)
        tail_in.append(i_r)
    _add_sheet(s, tail_out, tail_in, outer_tile=TROUSER, inner_tile=VEST, edge_tile=DARK_LEATHER, edge_radius=0.0034)
    s.line([r[0] for r in tail_out], 0.0024, DARK_LEATHER, n=6)
    s.line([r[-1] for r in tail_out], 0.0024, DARK_LEATHER, n=6)


def build_jacket_flaps(s):
    """Flowing open-front split weathered saddle-leather jacket tails (Flap0/Flap1, pivots (+-0.095, 0, 0.913)).

    Sleek tailored drape hugging the outer hips without stiff wing-tips poking sideways, while
    maintaining generous thigh/knee clearance & smooth Flow/Sway cloth_keys() — ZERO clipping!
    """
    for k, side in enumerate((-1, 1)):
        s.group(f"Flap{k}", (side * 0.095, 0.0, 0.913))
        n_v = 18
        n_u = 25
        outer_rows = []
        inner_rows = []
        for iv in range(n_v):
            v = iv / float(n_v - 1)  # 0 = coat-tail hem (z ~ 0.63), 1 = waist anchor (z = 0.938)
            q = 1.0 - v
            o_row = []
            i_row = []
            for iu in range(n_u):
                u = iu / float(n_u - 1)  # 0 = front-open split edge -> 1 = rear center vent
                ang = (-0.90 + 0.14 * q) + u * (2.36 - 0.10 * q)
                ca, sa = cos(ang), sin(ang)
                pleat = (0.006 * sin(3.5 * ang + 0.8 * q) + 0.0035 * cos(7.0 * ang - 1.6 * q)) * (0.18 + 0.82 * q)
                # Sleek tailored leather coat drape (no flared side wing-tips in Front!)
                r_x = 0.106 + 0.036 * (q ** 1.15) + pleat
                r_y = 0.140 + 0.044 * (q ** 1.15) + pleat * 0.85
                cx = side * (0.086 + 0.012 * q)
                cy = 0.008 + 0.024 * (q ** 1.3)
                hem_z = 0.632 + 0.078 * ((1.0 - u) ** 1.85) + 0.020 * (u ** 3.2) + 0.005 * sin(4.0 * ang)
                z = hem_z + (0.938 - hem_z) * v
                ox = cx + side * r_x * ca
                oy = cy + r_y * sa
                o_row.append((ox, oy, z))
                i_row.append((cx + side * (r_x - 0.0070) * ca, cy + (r_y - 0.0070) * sa, z + 0.002 * q))
            outer_rows.append(o_row if side > 0 else o_row[::-1])
            inner_rows.append(i_row if side > 0 else i_row[::-1])

        _add_sheet(s, outer_rows, inner_rows, outer_tile=JACKET, inner_tile=VEST, edge_tile=DARK_LEATHER, edge_radius=0.0040)
        lead = 0 if side > 0 else -1
        rear = -1 if side > 0 else 0
        s.line([r[lead] for r in outer_rows], 0.0042, DARK_LEATHER, n=7)
        s.line([r[rear] for r in outer_rows], 0.0034, DARK_LEATHER, n=6)
        s.line(outer_rows[2], 0.0020, BRASS, n=5)

    s.group("Chest", (0.0, 0.0, 0.913))


def _draped_tube(s, x, profile, tension, tile, fold_amp=0.075, n_rings=26, n_seg=28):
    """Tailored fabric/leather sleeve or trouser leg with organic tension gathers."""
    rows = []
    for j in range(n_rings):
        t = j / float(n_rings - 1)
        z = profile[0][0] + t * (profile[-1][0] - profile[0][0])
        w, d = _section(profile, z)
        row = []
        for k in range(n_seg):
            a = k * tau / n_seg
            pull = exp(-((t - tension) / 0.36) ** 2)
            wave = sin(8.5 * pi * t + 2.0 * sin(a + 2.8 * t) + 1.2 * cos(2.0 * a + x * 9.0))
            fold = 1.0 + fold_amp * (wave ** 3) * pull + 0.024 * sin(4.0 * a - 5.0 * t + x * 11.0) * sin(t * pi)
            row.append((x + w * fold * cos(a), d * fold * sin(a), z + 0.006 * cos(a * 2.0 + t * 4.5) * sin(pi * t)))
        rows.append(row)
    s.rings(rows, tile, True, True)
    return rows


def build_legs(s):
    """Distressed olive-umber flight trousers, thigh holster/pouches, polygonal brushed-titanium
    knee guards, and scuffed buckled espresso-leather pilot boots (Thigh0/1, Shin0/1, Foot0/1)."""
    for k, side in enumerate((-1, 1)):
        x = side * 0.095

        # --- Thigh ---
        s.group(f"Thigh{k}", (x, 0.0, 0.913))
        t_rows = _draped_tube(s, x, (
            (0.460, 0.064, 0.070),
            (0.518, 0.076, 0.084),
            (0.605, 0.080, 0.088),
            (0.715, 0.088, 0.100),
            (0.822, 0.094, 0.110),
            (0.918, 0.088, 0.102),
        ), tension=0.32, tile=TROUSER, fold_amp=0.065)
        # Outer trouser seam piping
        s.line([r[0 if side > 0 else 14] for r in t_rows], 0.0024, DARK_LEATHER, n=5)

        # Angled thigh leather harness retention strap wrapping mid-thigh (exact detail from 24.jpg!)
        strap_rows = []
        for h_s in (0.688, 0.722):
            strap_rows.append([
                (x + 0.091 * cos(a), 0.103 * sin(a), h_s - 0.015 * side * cos(a))
                for a in np.linspace(0.0, tau, 30, endpoint=False)
            ])
        s.rings(strap_rows, DARK_LEATHER, True, True)
        s.block((x + side * 0.048, -0.096, 0.705), (0.012, 0.008, 0.022), TITANIUM, 0.25)

        if side < 0:
            # Right thigh (-X): low-profile cyber-pilot sidearm/tool holster (snug on outer thigh, clears Flap0!)
            s.block((x - 0.084, -0.010, 0.704), (0.018, 0.044, 0.076), DARK_LEATHER, 0.30)
            s.block((x - 0.100, -0.010, 0.716), (0.006, 0.034, 0.052), JACKET, 0.28)
            s.block((x - 0.088, -0.012, 0.790), (0.012, 0.022, 0.024), TITANIUM, 0.24)
            s.orb((x - 0.105, -0.010, 0.750), (0.004, 0.008, 0.008), BRASS, 8, 6)
        else:
            # Left thigh (+X): slim tactical manifest/chart thigh case (snug on outer thigh, clears Flap1!)
            s.block((x + 0.082, -0.014, 0.708), (0.018, 0.042, 0.068), DARK_LEATHER, 0.30)
            s.block((x + 0.098, -0.014, 0.742), (0.005, 0.040, 0.018), JACKET, 0.26)
            s.orb((x + 0.102, -0.014, 0.732), (0.004, 0.008, 0.008), BRASS, 8, 6)

        # --- Shin, Polygonal Brushed-Titanium Knee Guard & Tall Buckled Pilot Boot Shaft ---
        s.group(f"Shin{k}", (x, 0.0, 0.485))
        # Upper shin distressed flight trouser tucked cleanly into the tall pilot boot cuff!
        _draped_tube(s, x, (
            (0.285, 0.072, 0.080),
            (0.335, 0.082, 0.091),
            (0.405, 0.075, 0.081),
            (0.478, 0.072, 0.077),
            (0.512, 0.066, 0.073),
        ), tension=0.22, tile=TROUSER, fold_amp=0.060, n_rings=18)

        # Sculpted Polygonal Brushed-Titanium Knee Guard over dark neoprene pad (exact from 24.jpg!)
        s.orb((x, -0.056, 0.472), (0.070, 0.044, 0.078), RUBBER, 20, 12)
        s.form([(0.448, 0.077, 0.083), (0.490, 0.079, 0.086)], DARK_LEATHER, 26, x=x)
        kp_outline = (
            (0.0, 1.00), (0.86, 0.56), (0.78, -0.54),
            (0.0, -1.00), (-0.78, -0.54), (-0.86, 0.56),
        )
        kp_rows = []
        for rad_s, y_off in ((1.00, -0.074), (1.03, -0.092), (0.80, -0.106), (0.38, -0.111)):
            kp_rows.append([
                (x + 0.054 * rad_s * ux, y_off + 0.015 * (ux * ux), 0.472 + 0.064 * rad_s * uz)
                for ux, uz in kp_outline
            ])
        s.rings(kp_rows, TITANIUM, False, True)
        s.line(kp_rows[1] + kp_rows[1][:1], 0.0036, RUBBER, n=6)
        for sx in (-1, 1):
            s.orb((x + sx * 0.036, -0.096, 0.502), (0.004, 0.003, 0.004), BRASS, 8, 5)
            s.orb((x + sx * 0.034, -0.096, 0.442), (0.004, 0.003, 0.004), BRASS, 8, 5)

        # Tall scuffed espresso-leather pilot boot shaft with rolled collar, shin guard & buckled straps!
        s.form([
            (0.058, 0.062, 0.068),
            (0.118, 0.068, 0.074),
            (0.172, 0.066, 0.076),
            (0.242, 0.076, 0.085, 0.004),
            (0.298, 0.079, 0.089, 0.004),
            (0.318, 0.076, 0.086, 0.003),
        ], DARK_LEATHER, 30, x=x)
        # Reinforced front leather shin plate + subtle ankle creases
        s.block((x, -0.082, 0.214), (0.042, 0.014, 0.082), JACKET, 0.34)
        # Dual buckled calf/ankle leather straps with aged brass buckles (exact match to 24.jpg!)
        for h_b, rad_b in ((0.146, 0.075), (0.282, 0.086)):
            s.form([(h_b, rad_b, rad_b + 0.011, 0.004), (h_b + 0.022, rad_b, rad_b + 0.011, 0.004)], RUBBER, 26, x=x)
            s.block((x + side * (rad_b + 0.003), -0.008, h_b + 0.011), (0.009, 0.022, 0.016), BRASS, 0.22)
            s.block((x + side * (rad_b + 0.009), -0.008, h_b + 0.011), (0.004, 0.012, 0.008), DARK_LEATHER, 0.20)

        # --- Foot (Rugged Scuffed Pilot Boot with Thick Treaded Lug Sole) ---
        s.group(f"Foot{k}", (x, 0.0, 0.078))
        for tile_f, prof_f in (
            (RUBBER, ((0.007, 0.075, 0.141, -0.059), (0.019, 0.082, 0.149, -0.059), (0.041, 0.081, 0.146, -0.059))),
            (DARK_LEATHER, (
                (0.038, 0.079, 0.145, -0.059),
                (0.068, 0.078, 0.138, -0.056),
                (0.092, 0.073, 0.116, -0.038),
                (0.118, 0.068, 0.089, -0.016),
                (0.144, 0.063, 0.074, -0.004),
            )),
        ):
            f_rows = []
            for hf, wf, df, off_f in prof_f:
                f_row = []
                for j in range(32):
                    a = tau * j / 32.0
                    f_row.append((
                        x + wf * cos(a) * (max(0.01, abs(cos(a))) ** -0.31),
                        off_f + df * sin(a) * (max(0.01, abs(sin(a))) ** -0.31),
                        hf,
                    ))
                f_rows.append(f_row)
            s.rings(f_rows, tile_f, True, True)
        # Rugged tread lugs along boot sole
        for j in range(7):
            s.block((x, -0.175 + 0.040 * j, 0.007), (0.068 if j in (0, 6) else 0.075, 0.013, 0.007), RUBBER)
        # Scuffed reinforced leather toe-cap & instep retention strap + brass buckle
        s.block((x, -0.190, 0.048), (0.054, 0.018, 0.022), JACKET, 0.44)
        for y_st, z_st in ((-0.122, 0.110), (-0.064, 0.136)):
            s.line([
                (x - 0.072, y_st, 0.062),
                (x - 0.058, y_st - 0.002, z_st - 0.012),
                (x - 0.032, y_st, z_st - 0.004),
                (x + 0.032, y_st, z_st - 0.004),
                (x + 0.058, y_st + 0.002, z_st - 0.012),
                (x + 0.072, y_st, 0.062),
            ], 0.010, DARK_LEATHER, n=8)
            s.block((x + side * 0.058, y_st, z_st - 0.010), (0.009, 0.014, 0.010), BRASS, 0.22)


def build_arms(s):
    """Layered distressed leather jacket sleeves, right shoulder comm node, matte brushed-titanium
    cybernetic forearm/wrist nav-braces (Fore0 & Fore1), and articulated fingerless leather gloves."""
    for k, side in enumerate((-1, 1)):
        x = side * 0.232

        # --- Upper Arm (Tailored Weathered Saddle-Leather Pilot Jacket Sleeve — sleek sloped shoulders!) ---
        s.group(f"Upper{k}", (x, 0.0, 1.358))
        u_rows = _draped_tube(s, x, (
            (1.046, 0.056, 0.060),
            (1.135, 0.064, 0.069),
            (1.240, 0.071, 0.076),
            (1.328, 0.076, 0.081),
            (1.385, 0.065, 0.069),
            (1.418, 0.036, 0.038),
        ), tension=0.35, tile=JACKET, fold_amp=0.034, n_rings=24)
        # Gracefully sloped leather moto-jacket shoulder cap (no boxy football-pad corners!)
        s.form([
            (1.294, 0.076, 0.081),
            (1.334, 0.080, 0.085),
            (1.376, 0.070, 0.074),
            (1.406, 0.046, 0.049),
            (1.422, 0.022, 0.024),
        ], JACKET, 28, x=x, flare=0.002)
        s.hoop((x, 0.0, 1.296), 0.078, 0.0034, DARK_LEATHER, False, 26)
        s.line([r[0 if side > 0 else 14] for r in u_rows], 0.0024, DARK_LEATHER, n=5)

        if side < 0:
            # Right upper arm (-X): iconic glowing sky-cyan circular shoulder comm transponder (from 24.jpg!)
            s.bar((x - 0.070, -0.008, 1.278), (x - 0.084, -0.008, 1.278), 0.024, TITANIUM, n=22)
            s.bar((x - 0.082, -0.008, 1.278), (x - 0.087, -0.008, 1.278), 0.017, GLASS, n=20)
            s.bar((x - 0.086, -0.008, 1.278), (x - 0.090, -0.008, 1.278), 0.010, SIGNAL, n=18)
            s.hoop((x - 0.085, -0.008, 1.278), 0.021, 0.0028, RUBBER, True, 20)
        else:
            # Left upper arm (+X): subtle stitched leather flight-squadron patch
            s.block((x + 0.074, -0.006, 1.276), (0.007, 0.022, 0.026), DARK_LEATHER, 0.25)
            s.block((x + 0.079, -0.006, 1.276), (0.003, 0.015, 0.018), BRASS, 0.20)

        # --- Forearm & Matte Cybernetic Forearm/Wrist Nav-Brace ---
        s.group(f"Fore{k}", (x, 0.0, 1.06))
        # Dark elbow flex pad + sleek tapered leather jacket lower sleeve ending in dark ribbed flight cuff
        s.orb((x, 0.0, 1.055), (0.056, 0.060, 0.056), DARK_LEATHER, 20, 12)
        _draped_tube(s, x, (
            (0.808, 0.043, 0.047),
            (0.865, 0.050, 0.054),
            (0.955, 0.059, 0.063),
            (1.045, 0.060, 0.064),
        ), tension=0.65, tile=JACKET, fold_amp=0.028, n_rings=20)
        s.form([
            (0.790, 0.042, 0.046),
            (0.818, 0.048, 0.052),
            (0.838, 0.050, 0.054),
        ], RUBBER, 24, x=x)

        if side > 0:
            # Fore1 (+X, Left Wrist): Matte Brushed-Titanium Cybernetic Forearm/Wrist Nav-Brace!
            # Sculpted multi-band tactical wrist housing + recessed front/outer holo-nav display bars
            s.form([
                (0.822, 0.051, 0.055),
                (0.858, 0.060, 0.064),
                (0.946, 0.066, 0.070),
                (0.972, 0.062, 0.066),
            ], TITANIUM, 28, x=x)
            for h_r, rad_r in ((0.836, 0.057), (0.958, 0.066)):
                s.hoop((x, 0.0, h_r), rad_r, 0.0040, RUBBER, False, 24)
            # Matte titanium dorsal/front nav-display chassis + dark cyan glass + glowing sky-cyan readout bars
            s.block((x + 0.014, -0.066, 0.902), (0.036, 0.012, 0.054), TITANIUM, 0.24)
            s.block((x + 0.014, -0.077, 0.902), (0.028, 0.005, 0.044), GLASS, 0.16)
            for j in range(4):
                s.block((x + 0.014, -0.082, 0.878 + j * 0.015), (0.021 - 0.0025 * j, 0.0025, 0.0034), SIGNAL)
            # Side ribbed tactical strap clips & brass calibration dial
            for j in range(3):
                s.block((x + 0.066, -0.008, 0.862 + j * 0.036), (0.008, 0.024, 0.010), RUBBER, 0.22)
            s.orb((x + 0.052, -0.052, 0.946), (0.006, 0.006, 0.006), BRASS, 10, 6)
        else:
            # Fore0 (-X, Right Wrist): Iconic Chunky Matte-Titanium Cybernetic Nav-Gauntlet (from SourceCrops/24.jpg!)
            s.form([
                (0.824, 0.053, 0.058),
                (0.864, 0.063, 0.068),
                (0.958, 0.069, 0.074),
                (0.986, 0.064, 0.069),
            ], TITANIUM, 28, x=x)
            for h_r, rad_r in ((0.838, 0.059), (0.970, 0.069)):
                s.hoop((x, 0.0, h_r), rad_r, 0.0042, RUBBER, False, 24)
            # Outer-side glowing dual cyan power-telemetry core (signature of 24.jpg right arm!)
            s.block((x - 0.068, -0.010, 0.908), (0.013, 0.032, 0.062), TITANIUM, 0.25)
            s.block((x - 0.079, -0.010, 0.908), (0.005, 0.022, 0.050), GLASS, 0.18)
            s.block((x - 0.083, -0.010, 0.924), (0.003, 0.014, 0.016), SIGNAL)
            s.block((x - 0.083, -0.010, 0.892), (0.003, 0.014, 0.012), SIGNAL)
            # Front wrist stabilizer plate + brass rivet
            s.block((x - 0.012, -0.068, 0.906), (0.030, 0.010, 0.048), RUBBER, 0.24)
            s.orb((x - 0.012, -0.077, 0.934), (0.005, 0.003, 0.005), BRASS, 8, 6)

        # --- Articulated Fingerless Leather Flight Gloves (Palm0/1 + Digits0/1) ---
        s.group(f"Palm{k}", (x, 0.0, 0.798))
        # Espresso-leather flight glove palm with wrist tab & titanium dorsal knuckle guard
        s.form([
            (0.708, 0.040, 0.021),
            (0.734, 0.050, 0.027),
            (0.768, 0.046, 0.029, -0.002),
            (0.804, 0.036, 0.026),
        ], DARK_LEATHER, 24, x=x)
        s.block((x + side * 0.004, 0.024, 0.744), (0.036, 0.008, 0.020), TITANIUM, 0.30)
        s.block((x + side * 0.004, 0.027, 0.778), (0.026, 0.005, 0.010), JACKET, 0.25)
        # Opposable thumb: leather base + warm bare tanned skin tip!
        s.orb((x - side * 0.026, -0.008, 0.766), (0.020, 0.020, 0.028), DARK_LEATHER, 14, 10, -0.32 * side)
        s.line([
            (x - side * 0.028, -0.008, 0.770),
            (x - side * 0.054, -0.020, 0.744),
            (x - side * 0.061, -0.035, 0.720),
        ], 0.0155, DARK_LEATHER, 0.0115, n=10)
        s.orb((x - side * 0.060, -0.041, 0.707), (0.0105, 0.0105, 0.014), SKIN, 12, 8)
        _skin_patch(s)

        # Articulated fingerless flight-glove fingers (Digits0/1)
        s.group(f"Digits{k}", (x, 0.0, 0.722))
        for j in range(4):
            dx = side * (j - 1.5) * 0.023
            lift = 0.008 * abs(j - 1.2)
            # Gloved upper phalanx + dark knuckle stud
            s.orb((x + dx, 0.013, 0.724), (0.010, 0.010, 0.011), RUBBER, 10, 6)
            s.line([
                (x + dx, -0.001, 0.724),
                (x + dx * 1.07, -0.009, 0.692),
            ], 0.0120, DARK_LEATHER, 0.0105, n=8)
            # Bare warm tanned-skin fingertips (fingerless pilot gloves!)
            s.line([
                (x + dx * 1.07, -0.009, 0.692),
                (x + dx * 1.06, -0.022, 0.664 + lift),
                (x + dx * 1.00, -0.036, 0.644 + lift),
            ], 0.0102, SKIN, 0.0078, n=8)
            _skin_patch(s)


def build(s):
    build_torso_and_jacket(s)
    build_aviator_scarf_cape(s)
    build_jacket_flaps(s)
    build_legs(s)
    build_arms(s)
    build_head_and_hair(s)


def cloth_keys(obj, vertices, group):
    """Custom silky Flow & Sway cloth morph targets for Cape (aviator scarf) and Flap0/Flap1 (jacket tails).

    - On Cape: pins the collar wrap & tucked front chest end rigidly (ZERO neck/chest clipping!)
      while billowing the flowing back-left aviator scarf tail backward (+Y) and laterally (+X)!
    - On Flap0/Flap1: pins the waist seam strictly and flares split saddle-leather jacket tails
      outward & backward during stride so thigh/knee clearance stays 100% airtight across all poses!
    """
    rest = np.asarray(vertices, dtype=np.float64)
    x = rest[:, 0]
    y = rest[:, 1]
    z = rest[:, 2]
    z_top = float(np.max(z))
    z_bot = float(np.min(z))
    span = max(z_top - z_bot, 0.05)

    if group == "Cape":
        # Note: vertices are in Cape-local coordinates relative to pivot (0, 0.13, 1.38)!
        # Collar ring sits at z_local > -0.02 and y_local < 0.04; front chest end sits at y_local < -0.10.
        # Back-left flowing scarf tail sits at y_local > 0.03 and drops down to z_local ~ -0.59!
        back_mask = np.clip((y - 0.01) / 0.07, 0.0, 1.0)
        drop_t = np.clip((-z - 0.01) / max(-z_bot - 0.01, 0.10), 0.0, 1.0)
        pin = back_mask * (drop_t ** 2) * (3.0 - 2.0 * drop_t)

        wave_a = np.sin(x * 16.0 + drop_t * 5.8) * 0.018 * pin
        wave_b = np.cos(x * 24.0 - drop_t * 4.2) * 0.008 * pin
        dy = 0.165 * pin + 0.028 * (drop_t ** 2) * np.cos(x * 10.0) + wave_a + wave_b
        dz = 0.048 * pin * drop_t + 0.010 * np.cos(x * 14.0 + drop_t * 4.5) * pin
        dx = 0.032 * pin + 0.008 * wave_a
        flow_delta = np.column_stack((dx, dy, dz))

        sx = 0.135 * pin * (0.76 + 0.24 * np.cos(drop_t * 4.0))
        sy = 0.028 * pin * np.sin(x * 11.0 + drop_t * 4.6) + 0.015 * pin * drop_t
        sz = 0.018 * pin * np.abs(np.sin(drop_t * pi))
        sway_delta = np.column_stack((sx, sy, sz))
    else:
        # Flap0 / Flap1: open-front split saddle-leather jacket tails (Flap-local coords relative to (+-0.095, 0, 0.913))
        t = np.clip((z_top - z) / span, 0.0, 1.0)
        pin = (t ** 2) * (3.0 - 2.0 * t)
        side = 1.0 if (group.endswith("1") or float(np.mean(x)) >= 0.0) else -1.0
        # Front-open leading edge flares gently outward; side & rear leather tail flares outward & backward!
        is_front = np.clip((-y - 0.06) / 0.06, 0.0, 1.0)
        ripple = np.sin(y * 16.0 + t * 4.5) * 0.006 * pin

        dx = side * (0.040 * (1.0 - is_front) + 0.024 * is_front) * pin + ripple * 0.45
        dy = (0.046 * (1.0 - is_front) - 0.018 * is_front) * pin + ripple * 0.55
        dz = (0.020 * (1.0 - is_front) + 0.012 * is_front) * pin * t
        flow_delta = np.column_stack((dx, dy, dz))

        sx = 0.042 * pin * (0.80 + 0.20 * np.cos(t * 3.8))
        sy = 0.014 * pin * np.sin(x * 11.0 + t * 4.0) * (1.0 - 0.65 * is_front)
        sz = 0.009 * pin * t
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
