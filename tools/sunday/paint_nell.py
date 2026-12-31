"""Generate high-resolution (2048x1536, 512px/tile) photorealistic Mantis Chitin & Frontier Timekeeper
Workwear PBR atlas for Nell (Sunday Pay StoryCast).

Team 3A — Studio Vespera (Kenji Sato):
"Integrate the compound eyes and mandibles with textured chitin. Preserve antennae and eyes;
 give the timekeeper layered workwear."

Produces:
  tools/sunday/textures/nell_albedo.png  (sRGB base color with deep chitin/hex/weave AO, GIMP 3.2 GEGL polished)
  tools/sunday/textures/nell_normal.png  (OpenGL tangent-space normal map — crisp hexagonal ommatidia & chitin!)
  tools/sunday/textures/nell_orm.png     (R=AO, G=Roughness, B=Metallic)

Harmonizes every textile, leather, and brass surface with seamless Nano Banana Pro PBR tiles:
  - pbr_wool_twill.png        -> Weathered sage-slate woven wool work coat & charcoal-olive ribbed pressure collar
  - pbr_saddle_leather.png    -> Stitched mahogany saddle-leather cross-harness straps with waxed-thread topstitch
  - pbr_hammered_brass.png    -> Burnished hammered-brass gorget ring, triple harness buckles & chronometer casing
  - pbr_brushed_titanium.png  -> Gunmetal buckle prongs, timetable steel clip & pressure collar clamps

Atlas layout (4x3 grid, Blender bottom-to-top before PNG vertical flip):
  Row 0 (bottom of PNG, V = 0.00..0.33):
    0 = Primary iridescent teal-jade mantis chitin (organic growth ridges, cuticular micro-pitting, satin sheen)
    1 = Deep emerald-obsidian chitin (orbital eye sockets, oral cavity, neck scutes & shoulder chitin plates)
    2 = Pale-jade / seafoam calcified mandible & lateral crest-horn chitin (striated with subtle ivory wear)
    3 = HERO Deeply faceted hexagonal compound eye ommatidia (dark emerald perimeter -> warm amber-gold cluster -> obsidian pseudopupil!)
  Row 1 (middle of PNG, V = 0.33..0.67):
    4 = Luminous pale-mint bioluminescent ocelli forehead jewels & antenna sensory club tips (Mat 1 Emissive)
    5 = Weathered sage-slate woven wool-twill timekeeper work coat (Nano Banana pbr_wool_twill)
    6 = Ribbed dark-charcoal pressure collar & layered inner work vest (Nano Banana pbr_wool_twill + ribbed pleating)
    7 = Stitched frontier saddle-leather harness straps with twin cream waxed-thread stitching (Nano Banana pbr_saddle_leather)
  Row 2 (top of PNG, V = 0.67..1.00):
    8 = Burnished hammered antique brass (gorget ring, triple buckles, chronometer, rivets — Nano Banana pbr_hammered_brass)
    9 = Finely segmented amber-bronze sensory antennae & gold-bronze facial chevron ridge chitin
   10 = Brushed gunmetal / titanium hardware (dispatch clip, buckle tongues, collar latches — Nano Banana pbr_brushed_titanium)
   11 = Timekeeper Storytelling Tile: Left half = Printed Space-Rail Timetable Slip; Right half = Enamel Chronometer Face
"""
from math import cos, pi, sin, sqrt
import os
from pathlib import Path
import shutil
import subprocess

import cv2
import numpy as np
from PIL import Image

TILE = 512
OUT_DIR = Path(__file__).resolve().parent / "textures"
NANO_DIR = OUT_DIR / "nano_banana"
GIMP_CONSOLE = Path(r"C:\Users\lakdu\AppData\Local\Programs\GIMP 3\bin\gimp-console-3.2.exe")


def _rgb(hexcode: str) -> np.ndarray:
    return np.array([int(hexcode[i:i + 2], 16) / 255.0 for i in (0, 2, 4)], dtype=np.float64)


def _tile_noise(rng, n, octaves=(2, 4, 8, 16)):
    y, x = np.mgrid[0:n, 0:n] / float(n)
    acc = np.zeros((n, n), dtype=np.float64)
    amp = 1.0
    tot = 0.0
    for freq in octaves:
        for _ in range(3):
            kx = int(rng.integers(1, max(2, freq)))
            ky = int(rng.integers(0, max(2, freq)))
            if rng.random() < 0.5:
                kx, ky = ky, kx
            if kx == 0 and ky == 0:
                kx = 1
            phase = rng.uniform(-pi, pi)
            acc += amp * np.sin(2.0 * pi * (kx * x + ky * y) + phase)
            tot += amp
        amp *= 0.55
    return acc / max(tot, 1e-6)


def _blur_wrap(arr, sigma):
    pad = max(4, int(sigma * 3.0 + 1))
    padded = np.pad(arr.astype(np.float32), pad, mode="wrap")
    blurred = cv2.GaussianBlur(padded, (0, 0), sigmaX=sigma, sigmaY=sigma)
    return blurred[pad:-pad, pad:-pad].astype(np.float64)


def _height_to_normal(height, strength=3.0):
    """Convert bottom-up heightfield (row 0 = V=0) to OpenGL tangent-space normal map before vertical PNG flip."""
    dx = (np.roll(height, -1, axis=1) - np.roll(height, 1, axis=1)) * 0.5 * strength
    dy = (np.roll(height, -1, axis=0) - np.roll(height, 1, axis=0)) * 0.5 * strength
    nx, ny, nz = -dx, -dy, np.ones_like(height)
    inv = 1.0 / np.sqrt(nx * nx + ny * ny + nz * nz + 1e-8)
    return np.dstack((nx * inv * 0.5 + 0.5, ny * inv * 0.5 + 0.5, nz * inv * 0.5 + 0.5))


def _load_nano_tile(name, n=TILE):
    """Load seamless Nano Banana Pro PBR tile as (rgb_01, zero_mean_luma_detail in [-1, 1])."""
    p = NANO_DIR / name
    if not p.is_file():
        return None, None
    im = Image.open(p).convert("RGB").resize((n, n), Image.Resampling.LANCZOS)
    arr = np.asarray(im, dtype=np.float64) / 255.0
    # Flip vertically so row 0 corresponds to V=0 just like procedural tiles
    arr = arr[::-1, :, :].copy()
    luma = 0.299 * arr[:, :, 0] + 0.587 * arr[:, :, 1] + 0.114 * arr[:, :, 2]
    low = _blur_wrap(luma, 16.0)
    detail = luma - low
    std = float(np.std(detail))
    norm_detail = np.clip(detail / max(std * 2.4, 1e-5), -1.0, 1.0)
    return arr, norm_detail


def _hex_ommatidia_grid(u, v, scale_u=26.0):
    """Compute exact hexagonal lattice distance, cell center, and convex corneal dome height per ommatidium."""
    s3 = sqrt(3.0)
    px = u * scale_u
    py = v * scale_u

    # Standard axial hex grid rounding (pointy-top hex cells)
    q = (2.0 / 3.0) * px
    r = (-1.0 / 3.0) * px + (s3 / 3.0) * py
    s = -q - r

    rq = np.round(q)
    rr = np.round(r)
    rs = np.round(s)

    dq = np.abs(rq - q)
    dr = np.abs(rr - r)
    ds = np.abs(rs - s)

    cond1 = (dq > dr) & (dq > ds)
    cond2 = (~cond1) & (dr > ds)
    rq = np.where(cond1, -rr - rs, rq)
    rr = np.where(cond2, -rq - rs, rr)

    # Cell center in lattice coordinates
    cx = 1.5 * rq
    cy = s3 * (rr + 0.5 * rq)

    dx = px - cx
    dy = py - cy

    # Exact distance to hexagon border (apothem = sqrt(3)/2 ≈ 0.8660)
    adx = np.abs(dx)
    ady = np.abs(dy)
    hex_dist = np.maximum(ady, 0.5 * ady + (s3 * 0.5) * adx) / (s3 * 0.5)
    rad_dist = np.sqrt(dx * dx + dy * dy) / (s3 * 0.5)

    # Deterministic per-ommatidium hash in [0, 1] for subtle organic facet variation
    cell_hash = np.mod(np.sin(rq * 127.1 + rr * 311.7) * 43758.5453, 1.0)
    cu = cx / scale_u
    cv = cy / scale_u
    return hex_dist, rad_dist, cu, cv, cell_hash


def _make_compound_eye_tile(n=TILE):
    """Tile 3: Deeply faceted hexagonal compound eye ommatidia with emerald perimeter,
    warm amber-gold central optical cluster, and realistic biological obsidian pseudopupil."""
    rng = np.random.default_rng(7703)
    y, x = np.mgrid[0:n, 0:n]
    u = x / float(n)
    v = y / float(n)

    # 36 hexagonal facets across eye width -> ultra-crisp, fine macro-photographic mantis ommatidia!
    hex_d, rad_d, cu, cv, chash = _hex_ommatidia_grid(u, v, scale_u=36.0)

    # Smooth convex corneal lenslet dome inside each hex cell + crisp dark inter-ommatidial seam
    seam = np.clip((hex_d - 0.82) / 0.18, 0.0, 1.0)
    dome = np.sqrt(np.clip(1.0 - 0.82 * (rad_d ** 2), 0.0, 1.0)) * (1.0 - 0.55 * seam)

    # Center of forward-facing optical zone on the eye UV dome: (0.50, 0.51)
    # Using cell-center coordinates (cu, cv) makes color transitions step cleanly BY INDIVIDUAL HEX FACET!
    du = (cu - 0.50) / 0.29
    dv = (cv - 0.51) / 0.35
    ellip_r = np.sqrt(du * du + dv * dv)

    # Continuous distance for deep smooth optical pseudopupil + inner amber iris depth
    pu = (u - 0.50) / 0.145
    pv = (v - 0.51) / 0.165
    pupil_r = np.sqrt(pu * pu + pv * pv)

    # Subtle biological emerald-teal base palette (rich, deep, NOT cartoon neon)
    deep_em = _rgb("092f2d")
    mid_em = _rgb("14584f")
    irid_em = _rgb("258476")
    # Warm golden-amber cluster palette (honoring Nell's iconic golden facets!)
    amber_deep = _rgb("c87618")
    amber_mid = _rgb("f0a328")
    amber_bright = _rgb("ffd452")
    # Pseudopupil obsidian & warm bronze optical rim
    obs_dark = _rgb("03090a")
    iris_gold = _rgb("f4aa30")
    seam_col = _rgb("031010")

    # Organic radial blend into warm amber-gold ommatidia cluster (stepped by hex cell + organic jitter!)
    jitter = (chash - 0.5) * 0.24
    amber_mask = np.clip(1.0 - (ellip_r + jitter - 0.58) / 0.44, 0.0, 1.0)

    # Base per-facet emerald iridescence modulated by facet dome curvature & per-cell hash
    em_col = (
        deep_em * (1.0 - 0.55 * dome[..., None])
        + mid_em * (0.45 * dome[..., None])
        + irid_em * (0.28 * (chash * dome)[..., None])
    )
    # Warm amber facet color with rich crystalline center highlight
    amb_col = (
        amber_deep * (1.0 - 0.65 * dome[..., None])
        + amber_mid * (0.45 * dome[..., None])
        + amber_bright * (0.35 * (dome * dome * (0.6 + 0.4 * chash))[..., None])
    )

    color = em_col * (1.0 - amber_mask[..., None]) + amb_col * amber_mask[..., None]

    # Deep optical pseudopupil (the real mantis "dark spot" optical depth effect!)
    # Smoothly darkens the interior of central ommatidia while keeping the hex corneal grid subtly visible!
    pseudo_core = np.clip(1.0 - (pupil_r / 0.58) ** 3.2, 0.0, 1.0)
    # Delicate luminous golden-amber inner optical iris ring around the pseudopupil
    iris_ring = np.exp(-(((pupil_r - 0.72) / 0.14) ** 2)) * (0.72 + 0.28 * dome)
    # Outer dark optical halo around iris ring for soulful contrast & readability
    outer_halo = np.exp(-(((pupil_r - 0.96) / 0.16) ** 2)) * 0.48

    color = color * (1.0 - outer_halo[..., None]) + deep_em * (outer_halo[..., None] * 0.35)
    color = color * (1.0 - 0.72 * iris_ring[..., None]) + iris_gold * (0.85 * iris_ring[..., None])
    # Inside pseudopupil: deep glossy obsidian with faint emerald-gold sub-facet glint
    color = color * (1.0 - 0.92 * pseudo_core[..., None]) + obs_dark * (0.92 * pseudo_core[..., None])

    # Crisp micro-catchlight specular glint inside corneal dome (upper-right of pseudopupil, biological wet eye!)
    g1 = np.exp(-(((u - 0.455) / 0.022) ** 2 + ((v - 0.545) / 0.024) ** 2))
    g2 = np.exp(-(((u - 0.515) / 0.012) ** 2 + ((v - 0.475) / 0.013) ** 2)) * 0.45
    glint = np.clip(g1 + g2, 0.0, 1.0)
    color = np.clip(color + glint[..., None] * np.array([0.85, 0.92, 0.88]), 0.0, 1.0)

    # Darken inter-ommatidial hex grooves (slightly softer right over pseudopupil so pupil feels deep)
    seam_vis = seam * (1.0 - 0.45 * pseudo_core)
    color = color * (1.0 - 0.78 * seam_vis[..., None]) + seam_col * (0.78 * seam_vis[..., None])

    # Subtle outer orbital darkening near UV border so eyes blend organically into chitin eye-rim sockets
    edge_r = np.sqrt(((u - 0.5) / 0.49) ** 2 + ((v - 0.5) / 0.49) ** 2)
    rim_ao = np.clip(1.0 - 0.48 * np.clip((edge_r - 0.78) / 0.24, 0.0, 1.0), 0.46, 1.0)
    color = np.clip(color * rim_ao[..., None], 0.0, 1.0)

    # Heightfield: crisp convex hexagonal ommatidia domes (slightly smoothed over pseudopupil cornea)
    fine_n = _blur_wrap(rng.normal(0.0, 0.008, (n, n)), 0.6)
    height = np.clip(0.18 + 0.76 * dome * (1.0 - 0.35 * pseudo_core) + fine_n, 0.0, 1.0)

    ao = np.clip((0.98 - 0.42 * seam_vis) * rim_ao, 0.42, 1.0)
    # Glossy biological corneal facets (very low roughness on domes, rougher in inter-facet seams)
    rough = np.clip(0.10 + 0.28 * seam_vis - 0.04 * pseudo_core + 0.03 * chash, 0.06, 0.44)
    # Structural biological iridescence metallic component on emerald & amber facets
    metal = np.clip(0.24 + 0.16 * amber_mask - 0.14 * seam_vis - 0.12 * pseudo_core, 0.06, 0.46)

    orm = np.dstack((ao, rough, metal))
    nrm = _height_to_normal(height, strength=4.2)
    return color, orm, nrm


def _make_dial_and_timetable_tile(n=TILE):
    """Tile 11: Left half (u=0..0.5) = Stamped Space-Rail Timetable Slip;
    Right half (u=0.5..1.0) = Antique Enamel Timekeeper Chronometer Face."""
    rng = np.random.default_rng(7711)
    y, x = np.mgrid[0:n, 0:n]
    u = x / float(n)
    v = y / float(n)

    macro = _tile_noise(rng, n, (2, 4, 8))
    grain = _blur_wrap(rng.normal(0.0, 1.0, (n, n)), 0.65)

    # Cream parchment paper base (left) + aged ivory watch enamel (right)
    paper = _rgb("e8dcc2")
    enamel = _rgb("f3ead5")
    ink_dark = _rgb("23272c")
    ink_red = _rgb("8d3426")
    brass_ink = _rgb("9c6f32")

    is_dial = (u >= 0.5).astype(np.float64)
    col = paper[None, None, :] * (1.0 - is_dial[..., None]) + enamel[None, None, :] * is_dial[..., None]
    col *= (0.97 + 0.045 * macro[..., None] + 0.015 * grain[..., None])

    # Draw crisp graphics on top-down uint8 canvas then flip vertically to match row-0 = V=0
    ink_mask = np.zeros((n, n), dtype=np.uint8)
    red_mask = np.zeros((n, n), dtype=np.uint8)
    gold_mask = np.zeros((n, n), dtype=np.uint8)

    # --- LEFT HALF: Space-Rail Timetable Slip (x = 0 .. 255) ---
    cv2.rectangle(ink_mask, (18, 22), (238, 490), 230, 3, cv2.LINE_AA)
    cv2.rectangle(ink_mask, (24, 28), (232, 484), 140, 1, cv2.LINE_AA)
    # Header bar & "TIMETABLE" abstract typographic block lines
    cv2.line(ink_mask, (24, 86), (232, 86), 242, 3, cv2.LINE_AA)
    cv2.line(ink_mask, (24, 122), (232, 122), 190, 2, cv2.LINE_AA)
    cv2.putText(ink_mask, "SUNDAY PAY", (36, 68), cv2.FONT_HERSHEY_SIMPLEX, 0.72, 255, 2, cv2.LINE_AA)
    cv2.putText(ink_mask, "06 BOATS  DEP", (34, 112), cv2.FONT_HERSHEY_SIMPLEX, 0.52, 230, 1, cv2.LINE_AA)
    # Ruled schedule columns & rows
    for cx_col in (92, 162):
        cv2.line(ink_mask, (cx_col, 122), (cx_col, 468), 140, 1, cv2.LINE_AA)
    times = ["04:15  A1", "05:30  B2", "06:45  C1", "08:00  C2", "09:20  D1", "11:05  D2", "13:40  RET"]
    for idx, label in enumerate(times):
        ry = 158 + idx * 44
        cv2.line(ink_mask, (24, ry + 14), (232, ry + 14), 102, 1, cv2.LINE_AA)
        cv2.putText(ink_mask, label, (34, ry + 4), cv2.FONT_HERSHEY_SIMPLEX, 0.50, 224, 1, cv2.LINE_AA)
    # Red timekeeper verification stamp circle & check ticks
    cv2.circle(red_mask, (186, 412), 34, 218, 3, cv2.LINE_AA)
    cv2.circle(red_mask, (186, 412), 26, 166, 1, cv2.LINE_AA)
    cv2.putText(red_mask, "OK", (169, 420), cv2.FONT_HERSHEY_SIMPLEX, 0.65, 230, 2, cv2.LINE_AA)
    for idx in range(6):
        ry = 152 + idx * 44
        cv2.line(red_mask, (196, ry - 4), (204, ry + 5), 204, 2, cv2.LINE_AA)
        cv2.line(red_mask, (204, ry + 5), (220, ry - 11), 204, 2, cv2.LINE_AA)

    # --- RIGHT HALF: Antique Railway Chronometer Pocket-Watch Dial (center = (384, 256), r = 114) ---
    cx, cy = 384, 256
    r_outer = 114
    cv2.circle(gold_mask, (cx, cy), r_outer + 5, 242, 7, cv2.LINE_AA)
    cv2.circle(ink_mask, (cx, cy), r_outer - 4, 235, 2, cv2.LINE_AA)
    cv2.circle(ink_mask, (cx, cy), r_outer - 13, 184, 1, cv2.LINE_AA)
    # 60 railway minute ticks + 12 bold hour bars
    for k in range(60):
        ang = -pi / 2.0 + k * 2.0 * pi / 60.0
        major = (k % 5 == 0)
        r0 = r_outer - (24 if major else 12)
        r1 = r_outer - 5
        cv2.line(
            ink_mask,
            (int(cx + r0 * cos(ang)), int(cy + r0 * sin(ang))),
            (int(cx + r1 * cos(ang)), int(cy + r1 * sin(ang))),
            242 if major else 184,
            4 if major else 1,
            cv2.LINE_AA,
        )
    # Sub-seconds register at 6 o'clock
    sy = cy + 48
    cv2.circle(ink_mask, (cx, sy), 26, 210, 2, cv2.LINE_AA)
    for k in range(12):
        ang = k * 2.0 * pi / 12.0
        cv2.line(
            ink_mask,
            (int(cx + 19 * cos(ang)), int(sy + 19 * sin(ang))),
            (int(cx + 25 * cos(ang)), int(sy + 25 * sin(ang))),
            204, 1, cv2.LINE_AA,
        )
    # Sub-seconds red hand
    cv2.line(red_mask, (cx, sy), (cx + 14, sy - 14), 242, 2, cv2.LINE_AA)
    # Main Breguet-style chronometer hands (pointing to 10:10 — classic horology hero pose!)
    # Hour hand
    ang_h = -pi * 0.84
    cv2.line(ink_mask, (cx, cy), (int(cx + 56 * cos(ang_h)), int(cy + 56 * sin(ang_h))), 255, 6, cv2.LINE_AA)
    # Minute hand
    ang_m = -pi * 0.17
    cv2.line(ink_mask, (cx, cy), (int(cx + 84 * cos(ang_m)), int(cy + 84 * sin(ang_m))), 255, 4, cv2.LINE_AA)
    # Center brass arbor cap
    cv2.circle(gold_mask, (cx, cy), 8, 255, -1, cv2.LINE_AA)
    # Subtle red "12" railway marker dot
    cv2.circle(red_mask, (cx, cy - r_outer + 31), 5, 230, -1, cv2.LINE_AA)

    # Flip vertically so row 0 corresponds to V=0
    ink = ink_mask[::-1, :].astype(np.float64) / 255.0
    red = red_mask[::-1, :].astype(np.float64) / 255.0
    gld = gold_mask[::-1, :].astype(np.float64) / 255.0

    col = col * (1.0 - 0.86 * ink[..., None]) + ink_dark[None, None, :] * (0.86 * ink[..., None])
    col = col * (1.0 - 0.82 * red[..., None]) + ink_red[None, None, :] * (0.82 * red[..., None])
    col = col * (1.0 - 0.88 * gld[..., None]) + brass_ink[None, None, :] * (0.88 * gld[..., None])

    # Soft vignette on paper edges & subtle recessed bezel shadow on watch dial
    ao = np.clip(0.96 + 0.03 * macro - 0.05 * ink, 0.78, 1.0)
    col = np.clip(col * ao[..., None], 0.0, 1.0)

    # Paper is matte (rough ~0.88), enamel watch glass is glossy (rough ~0.14)!
    rough = np.clip(0.88 * (1.0 - is_dial) + 0.15 * is_dial + 0.03 * np.abs(grain), 0.10, 0.95)
    metal = np.clip(0.01 * (1.0 - is_dial) + 0.06 * is_dial + 0.75 * gld, 0.01, 0.88)
    height = np.clip(0.50 + 0.03 * grain * (1.0 - is_dial) + 0.08 * gld - 0.04 * ink, 0.0, 1.0)

    return col, np.dstack((ao, rough, metal)), _height_to_normal(height, strength=1.6)


def _make_tile(tile_id: int, nanos: dict, n: int = TILE):
    rng = np.random.default_rng(77000 + tile_id * 521 + 19)
    y, x = np.mgrid[0:n, 0:n]
    u = x / float(n)
    v = y / float(n)

    macro = _tile_noise(rng, n, (2, 4, 8))
    med = _tile_noise(rng, n, (8, 16, 32))
    fine = _blur_wrap(rng.normal(0.0, 1.0, (n, n)), 0.9)
    micro = _blur_wrap(rng.normal(0.0, 1.0, (n, n)), 0.45)

    ti_rgb, ti_det = nanos["titanium"]
    br_rgb, br_det = nanos["brass"]
    le_rgb, le_det = nanos["leather"]
    wo_rgb, wo_det = nanos["wool"]

    if tile_id == 0:
        # Tile 0: Primary Iridescent Teal-Jade Mantis Chitin (Head Carapace, Cheeks & Ventral Scutes)
        # Authentic biological insectoid cuticle: mottled jade-teal depth, microscopic polygonal cells,
        # fine sensory pore micro-pitting, and delicate organic growth contours — ZERO zebra stripes or plastic!
        teal_base = _rgb("2d9180")
        jade_deep = _rgb("175b53")
        seafoam_hi = _rgb("52bca4")
        bronze_irid = _rgb("588868")

        # Organic cellular mottling + ultra-fine biological cuticular micro-pitting (like real mantis pronotum)
        mottle = _tile_noise(rng, n, (3, 6, 12))
        micro_cell = _tile_noise(rng, n, (18, 36, 56))
        subtle_growth = np.sin(2.0 * pi * (v * 5.0 + 0.45 * macro + 0.25 * mottle)) * 0.32
        # Irregular organic sensory micro-pits via thresholded multi-octave noise
        pit_field = _tile_noise(rng, n, (28, 48, 72))
        pores = np.clip((-pit_field - 0.38) / 0.42, 0.0, 1.0) ** 1.8
        # Fine biological pebble grain from Nano Banana leather micro-relief (subtly blended at 22%!)
        bio_grain = le_det * 0.22 if le_det is not None else micro_cell * 0.25

        hi_w = np.clip(0.32 + 0.24 * mottle + 0.16 * subtle_growth + 0.14 * macro, 0.0, 0.65)
        deep_w = np.clip(0.34 * np.maximum(0.0, -mottle) + 0.22 * np.maximum(0.0, -macro) + 0.42 * pores, 0.0, 0.72)
        irid_w = np.clip(0.22 * np.maximum(0.0, macro) * (0.5 + 0.5 * mottle), 0.0, 0.30)

        color = teal_base * (1.0 - deep_w[..., None]) + jade_deep * deep_w[..., None]
        color = color * (1.0 - 0.28 * hi_w[..., None]) + seafoam_hi * (0.28 * hi_w[..., None])
        color = color * (1.0 - irid_w[..., None]) + bronze_irid * irid_w[..., None]
        color *= (0.97 + 0.05 * micro_cell[..., None] + 0.03 * bio_grain[..., None] + 0.02 * fine[..., None])

        height = np.clip(
            0.52 + 0.08 * subtle_growth + 0.11 * mottle + 0.10 * bio_grain + 0.07 * micro_cell - 0.22 * pores + 0.015 * micro,
            0.0, 1.0,
        )
        ao = np.clip(0.96 + 0.04 * mottle - 0.28 * pores - 0.08 * np.maximum(0.0, -macro), 0.58, 1.0)
        color = np.clip(color * ao[..., None], 0.0, 1.0)
        # Organic matte-satin chitin roughness (0.44..0.64 — tactile biological exoskeleton, ZERO plastic glare!)
        rough = np.clip(0.50 - 0.06 * hi_w + 0.14 * pores + 0.04 * np.abs(med) + 0.02 * fine, 0.38, 0.68)
        # Subtle biological structural iridescence metallic response
        metal = np.clip(0.08 + 0.08 * hi_w - 0.05 * pores, 0.03, 0.18)
        nstr = 2.8

    elif tile_id == 1:
        # Tile 1: Deep Emerald-Obsidian Chitin (Orbital Eye-Rim Sockets, Oral Cavity, Neck Scutes & Shoulder Plates)
        dark_base = _rgb("113c38")
        dark_crev = _rgb("061c1b")
        teal_rim = _rgb("24685f")

        mottle = _tile_noise(rng, n, (4, 8, 16))
        scute = np.sin(2.0 * pi * (v * 9.0 + 0.28 * macro)) * 0.55
        bio_grain = le_det * 0.26 if le_det is not None else med * 0.28
        pit_field = _tile_noise(rng, n, (26, 46, 68))
        pores = np.clip((-pit_field - 0.36) / 0.44, 0.0, 1.0) ** 1.7

        hi_w = np.clip(0.28 * np.maximum(0.0, scute) + 0.24 * np.maximum(0.0, mottle), 0.0, 0.46)
        crev_w = np.clip(0.32 * np.maximum(0.0, -scute) + 0.36 * pores + 0.18 * np.maximum(0.0, -mottle), 0.0, 0.76)

        color = dark_base * (1.0 - hi_w[..., None]) + teal_rim * hi_w[..., None]
        color = color * (1.0 - crev_w[..., None]) + dark_crev * crev_w[..., None]

        height = np.clip(0.52 + 0.12 * scute + 0.12 * bio_grain + 0.07 * mottle - 0.22 * pores + 0.018 * micro, 0.0, 1.0)
        ao = np.clip(0.95 - 0.18 * np.maximum(0.0, -scute) - 0.26 * pores + 0.04 * mottle, 0.48, 1.0)
        color = np.clip(color * ao[..., None], 0.0, 1.0)
        rough = np.clip(0.42 + 0.16 * pores + 0.08 * crev_w - 0.06 * hi_w, 0.28, 0.68)
        metal = np.clip(0.14 + 0.09 * hi_w - 0.07 * pores, 0.04, 0.26)
        nstr = 3.0

    elif tile_id == 2:
        # Tile 2: Calcified Pale-Jade / Seafoam Mandible & Lateral Crest-Horn Chitin
        pale_base = _rgb("98d6bc")
        jade_root = _rgb("42927d")
        ivory_edge = _rgb("d4efe2")
        groove_col = _rgb("2d6659")

        # Subtle organic keratin/chitin longitudinal fiber grain + calcified mottling (NOT uniform stripes!)
        fiber = _tile_noise(rng, n, (6, 14, 28)) * 0.45 + np.sin(2.0 * pi * (u * 11.0 + 0.42 * macro)) * 0.30
        mottle = _tile_noise(rng, n, (3, 7, 15))
        bio_grain = le_det * 0.18 if le_det is not None else med * 0.20
        root_grad = np.clip(1.0 - v * 1.12, 0.0, 1.0) ** 1.4
        tip_grad = np.clip((v - 0.35) / 0.65, 0.0, 1.0)

        color = pale_base * (1.0 - 0.60 * root_grad[..., None]) + jade_root * (0.60 * root_grad[..., None])
        color = color * (1.0 - 0.36 * tip_grad[..., None]) + ivory_edge * (0.36 * tip_grad[..., None])
        groove_w = np.clip(-fiber * 0.24 + 0.14 * np.maximum(0.0, -mottle), 0.0, 0.34)
        color = color * (1.0 - groove_w[..., None]) + groove_col * groove_w[..., None]
        color *= (0.97 + 0.045 * mottle[..., None] + 0.025 * bio_grain[..., None] + 0.02 * fine[..., None])

        height = np.clip(0.52 + 0.11 * fiber + 0.09 * bio_grain + 0.07 * mottle + 0.015 * micro, 0.0, 1.0)
        ao = np.clip(0.96 + 0.04 * fiber - 0.10 * root_grad, 0.66, 1.0)
        color = np.clip(color * ao[..., None], 0.0, 1.0)
        rough = np.clip(0.36 + 0.12 * root_grad - 0.08 * tip_grad + 0.04 * np.abs(med), 0.22, 0.56)
        metal = np.clip(0.08 + 0.06 * tip_grad, 0.03, 0.18)
        nstr = 2.3

    elif tile_id == 3:
        return _make_compound_eye_tile(n)

    elif tile_id == 4:
        # Tile 4: Luminous Pale-Mint Ocelli Forehead Jewels & Antenna Sensory Club Tips (Mat 1 Emissive)
        mint_core = _rgb("e6fff4")
        mint_mid = _rgb("98ecd0")
        mint_rim = _rgb("42ac8e")

        rr = np.sqrt((u - 0.5) ** 2 + (v - 0.5) ** 2) * 2.0
        glow_w = np.clip(1.0 - rr * 0.85, 0.0, 1.0)
        organic_var = _tile_noise(rng, n, (4, 8, 16))

        color = mint_rim * (1.0 - glow_w[..., None]) + mint_mid * glow_w[..., None]
        color = color * (1.0 - 0.55 * (glow_w * glow_w)[..., None]) + mint_core * (0.55 * (glow_w * glow_w)[..., None])
        color = np.clip(color * (0.98 + 0.035 * organic_var[..., None]), 0.0, 1.0)

        height = np.clip(0.50 + 0.16 * glow_w + 0.03 * organic_var, 0.0, 1.0)
        ao = np.clip(0.92 + 0.08 * glow_w, 0.78, 1.0)
        rough = np.clip(0.14 + 0.08 * (1.0 - glow_w), 0.08, 0.28)
        metal = np.full((n, n), 0.04, dtype=np.float64)
        nstr = 1.2

    elif tile_id == 5:
        # Tile 5: Weathered Sage-Slate Woven Wool-Twill Timekeeper Work Coat (Nano Banana pbr_wool_twill!)
        sage_base = _rgb("586c63")
        sage_light = _rgb("788c82")
        sage_fold = _rgb("36453f")
        stitch_col = _rgb("8f9b8c")

        twill = (
            0.50 * np.sin(2.0 * pi * (u * 62.0 + v * 16.0))
            + 0.50 * np.sin(2.0 * pi * (v * 62.0 - u * 16.0))
        )
        if wo_det is not None:
            twill = 0.26 * twill + 0.74 * wo_det

        drape = 0.45 * macro + 0.28 * np.sin(2.0 * pi * (u * 3.0 + 0.25 * macro) + 0.7 * v)
        # Subtle tailored panel topstitch seam near border (u ≈ 0.04, 0.96)
        seam_groove = np.exp(-(((u - 0.03) / 0.005) ** 2)) + np.exp(-(((u - 0.97) / 0.005) ** 2))
        stitch_dash = (np.sin(2.0 * pi * v * 46.0) > 0.15).astype(np.float64)
        stitch = (
            np.exp(-(((u - 0.052) / 0.004) ** 2)) + np.exp(-(((u - 0.948) / 0.004) ** 2))
        ) * stitch_dash

        if wo_rgb is not None:
            wo_luma = 0.299 * wo_rgb[:, :, 0] + 0.587 * wo_rgb[:, :, 1] + 0.114 * wo_rgb[:, :, 2]
            wo_norm = np.clip(wo_luma / max(float(np.mean(wo_luma)), 1e-4), 0.62, 1.38)
            color = np.clip(sage_base * wo_norm[..., None], 0.0, 1.0)
        else:
            color = np.broadcast_to(sage_base, (n, n, 3)).copy()

        fold_w = np.clip(-0.36 * drape, 0.0, 0.45)
        hi_w = np.clip(0.26 * np.maximum(0.0, drape) + 0.14 * np.maximum(0.0, twill), 0.0, 0.36)
        color = color * (1.0 - fold_w[..., None]) + sage_fold * fold_w[..., None]
        color = color * (1.0 - hi_w[..., None]) + sage_light * hi_w[..., None]
        color = color * (1.0 - 0.36 * seam_groove[..., None])
        color = color * (1.0 - 0.72 * stitch[..., None]) + stitch_col * (0.72 * stitch[..., None])

        height = np.clip(0.50 + 0.18 * twill + 0.10 * drape - 0.16 * seam_groove + 0.08 * stitch + 0.02 * fine, 0.0, 1.0)
        ao = np.clip(0.95 + 0.07 * drape + 0.04 * twill - 0.26 * seam_groove, 0.62, 1.0)
        color = np.clip(color * ao[..., None], 0.0, 1.0)
        rough = np.clip(0.87 - 0.04 * twill + 0.05 * np.abs(med) + 0.02 * fine, 0.76, 0.96)
        metal = np.full((n, n), 0.01, dtype=np.float64)
        nstr = 2.8

    elif tile_id == 6:
        # Tile 6: Ribbed Dark-Charcoal Pressure Collar & Layered Inner Work Vest (pbr_wool_twill + ribbed pleating)
        char_base = _rgb("252c31")
        char_hi = _rgb("3d4850")
        char_crev = _rgb("12171b")

        rib = np.sin(2.0 * pi * (v * 24.0 + 0.06 * macro))
        weave = wo_det if wo_det is not None else np.sin(2.0 * pi * u * 54.0) * np.cos(2.0 * pi * v * 54.0)

        hi_w = np.clip(0.38 * np.maximum(0.0, rib) + 0.14 * np.maximum(0.0, weave), 0.0, 0.48)
        crev_w = np.clip(-0.48 * rib, 0.0, 0.56)

        color = char_base * (1.0 - hi_w[..., None]) + char_hi * hi_w[..., None]
        color = color * (1.0 - crev_w[..., None]) + char_crev * crev_w[..., None]

        height = np.clip(0.50 + 0.20 * rib + 0.10 * weave + 0.05 * macro + 0.015 * micro, 0.0, 1.0)
        ao = np.clip(0.92 + 0.10 * rib + 0.03 * weave, 0.54, 1.0)
        color = np.clip(color * ao[..., None], 0.0, 1.0)
        rough = np.clip(0.66 - 0.10 * hi_w + 0.14 * crev_w + 0.03 * np.abs(fine), 0.46, 0.88)
        metal = np.clip(0.08 + 0.05 * hi_w, 0.03, 0.16)
        nstr = 3.2

    elif tile_id == 7:
        # Tile 7: Stitched Frontier Saddle-Leather Harness Straps (Nano Banana pbr_saddle_leather!)
        leath_base = _rgb("6b3c21")
        leath_burnish = _rgb("8d5430")
        leath_crease = _rgb("361c0e")
        thread_col = _rgb("d4be94")

        pebble = le_det if le_det is not None else np.sin(2.0 * pi * u * 36.0) * np.cos(2.0 * pi * v * 36.0)
        # Edge burnishing + twin waxed-thread saddle-stitch tracks at u = 0.13 and u = 0.87
        edge_dark = np.exp(-(((u - 0.03) / 0.045) ** 2)) + np.exp(-(((u - 0.97) / 0.045) ** 2))
        stitch_groove = np.exp(-(((u - 0.13) / 0.012) ** 2)) + np.exp(-(((u - 0.87) / 0.012) ** 2))
        stitch_dash = np.clip(np.sin(2.0 * pi * v * 28.0) * 1.8 - 0.25, 0.0, 1.0)
        stitch = stitch_groove * stitch_dash

        if le_rgb is not None:
            le_luma = 0.299 * le_rgb[:, :, 0] + 0.587 * le_rgb[:, :, 1] + 0.114 * le_rgb[:, :, 2]
            le_norm = np.clip(le_luma / max(float(np.mean(le_luma)), 1e-4), 0.55, 1.42)
            color = np.clip(leath_base * le_norm[..., None], 0.0, 1.0)
        else:
            color = np.broadcast_to(leath_base, (n, n, 3)).copy()

        burn_w = np.clip(0.24 * np.maximum(0.0, macro) + 0.14 * np.maximum(0.0, pebble), 0.0, 0.36)
        crease_w = np.clip(0.45 * edge_dark + 0.32 * stitch_groove * (1.0 - stitch_dash) + 0.18 * np.maximum(0.0, -pebble), 0.0, 0.65)
        color = color * (1.0 - burn_w[..., None]) + leath_burnish * burn_w[..., None]
        color = color * (1.0 - crease_w[..., None]) + leath_crease * crease_w[..., None]
        color = color * (1.0 - 0.86 * stitch[..., None]) + thread_col * (0.86 * stitch[..., None])

        height = np.clip(
            0.52 + 0.18 * pebble + 0.07 * macro - 0.14 * edge_dark - 0.14 * stitch_groove + 0.24 * stitch + 0.015 * micro,
            0.0, 1.0,
        )
        ao = np.clip(0.95 + 0.06 * pebble - 0.28 * edge_dark - 0.22 * stitch_groove + 0.14 * stitch, 0.50, 1.0)
        color = np.clip(color * ao[..., None], 0.0, 1.0)
        rough = np.clip(0.56 - 0.12 * burn_w + 0.16 * crease_w + 0.28 * stitch + 0.03 * np.abs(fine), 0.36, 0.88)
        metal = np.full((n, n), 0.02, dtype=np.float64)
        nstr = 3.1

    elif tile_id == 8:
        # Tile 8: Burnished Hammered Antique Brass (Gorget Ring, Triple Buckles, Chronometer, Rivets — pbr_hammered_brass!)
        brass_base = _rgb("c89143")
        brass_hi = _rgb("e6ba6c")
        brass_patina = _rgb("5c3f1c")

        ham = br_det if br_det is not None else _tile_noise(rng, n, (12, 24, 36))
        patina = np.clip(0.32 * np.maximum(0.0, -ham) + 0.22 * np.maximum(0.0, -macro), 0.0, 0.56)
        hi_w = np.clip(0.32 * np.maximum(0.0, ham) + 0.16 * np.maximum(0.0, macro), 0.0, 0.44)

        if br_rgb is not None:
            br_luma = 0.299 * br_rgb[:, :, 0] + 0.587 * br_rgb[:, :, 1] + 0.114 * br_rgb[:, :, 2]
            br_norm = np.clip(br_luma / max(float(np.mean(br_luma)), 1e-4), 0.60, 1.38)
            color = np.clip(brass_base * br_norm[..., None], 0.0, 1.0)
        else:
            color = np.broadcast_to(brass_base, (n, n, 3)).copy()

        color = color * (1.0 - patina[..., None]) + brass_patina * patina[..., None]
        color = color * (1.0 - hi_w[..., None]) + brass_hi * hi_w[..., None]

        height = np.clip(0.52 + 0.20 * ham + 0.06 * macro + 0.02 * micro, 0.0, 1.0)
        ao = np.clip(0.95 + 0.06 * ham - 0.18 * patina, 0.62, 1.0)
        color = np.clip(color * ao[..., None], 0.0, 1.0)
        rough = np.clip(0.28 + 0.22 * patina - 0.08 * hi_w + 0.03 * np.abs(fine), 0.16, 0.56)
        metal = np.clip(0.89 - 0.24 * patina + 0.05 * hi_w, 0.55, 0.96)
        nstr = 2.6

    elif tile_id == 9:
        # Tile 9: Segmented Amber-Bronze Sensory Antennae & Gold-Bronze Facial Chevron Chitin
        bronze_base = _rgb("bf7730")
        bronze_hi = _rgb("e5a44d")
        bronze_joint = _rgb("573110")

        # Fine insectoid flagellomere segmentation rings along V + subtle longitudinal striation
        seg_wave = np.sin(2.0 * pi * v * 28.0)
        joint_groove = np.exp(-(((np.sin(2.0 * pi * v * 14.0)) / 0.16) ** 2))
        stri = np.sin(2.0 * pi * (u * 20.0 + 0.15 * macro)) * 0.25

        hi_w = np.clip(0.32 * np.maximum(0.0, seg_wave) + 0.16 * np.maximum(0.0, stri), 0.0, 0.45)
        color = bronze_base * (1.0 - hi_w[..., None]) + bronze_hi * hi_w[..., None]
        color = color * (1.0 - 0.68 * joint_groove[..., None]) + bronze_joint * (0.68 * joint_groove[..., None])

        height = np.clip(0.54 + 0.18 * seg_wave - 0.30 * joint_groove + 0.06 * stri + 0.015 * micro, 0.0, 1.0)
        ao = np.clip(0.95 + 0.06 * seg_wave - 0.34 * joint_groove, 0.48, 1.0)
        color = np.clip(color * ao[..., None], 0.0, 1.0)
        rough = np.clip(0.32 + 0.20 * joint_groove - 0.06 * hi_w + 0.03 * np.abs(fine), 0.20, 0.60)
        metal = np.clip(0.46 - 0.22 * joint_groove + 0.12 * hi_w, 0.16, 0.66)
        nstr = 3.2

    elif tile_id == 10:
        # Tile 10: Brushed Gunmetal / Titanium Hardware (Dispatch Clip, Buckle Prongs, Collar Latches)
        ti_base = _rgb("6e7880")
        ti_hi = _rgb("9ba6af")
        ti_dark = _rgb("363d44")

        brush = ti_det if ti_det is not None else np.sin(2.0 * pi * v * 84.0) * 0.35
        dark_w = np.clip(0.28 * np.maximum(0.0, -macro) + 0.18 * np.maximum(0.0, -brush), 0.0, 0.46)
        hi_w = np.clip(0.24 * np.maximum(0.0, brush) + 0.14 * np.maximum(0.0, macro), 0.0, 0.36)

        if ti_rgb is not None:
            ti_luma = 0.299 * ti_rgb[:, :, 0] + 0.587 * ti_rgb[:, :, 1] + 0.114 * ti_rgb[:, :, 2]
            ti_norm = np.clip(ti_luma / max(float(np.mean(ti_luma)), 1e-4), 0.64, 1.36)
            color = np.clip(ti_base * ti_norm[..., None], 0.0, 1.0)
        else:
            color = np.broadcast_to(ti_base, (n, n, 3)).copy()

        color = color * (1.0 - dark_w[..., None]) + ti_dark * dark_w[..., None]
        color = color * (1.0 - hi_w[..., None]) + ti_hi * hi_w[..., None]

        height = np.clip(0.50 + 0.16 * brush + 0.05 * macro + 0.02 * micro, 0.0, 1.0)
        ao = np.clip(0.95 - 0.14 * dark_w + 0.04 * brush, 0.68, 1.0)
        color = np.clip(color * ao[..., None], 0.0, 1.0)
        rough = np.clip(0.30 + 0.14 * dark_w - 0.08 * hi_w + 0.03 * np.abs(fine), 0.18, 0.52)
        metal = np.clip(0.84 - 0.14 * dark_w + 0.06 * hi_w, 0.60, 0.94)
        nstr = 2.3

    else:  # tile_id == 11
        return _make_dial_and_timetable_tile(n)

    orm = np.dstack((ao, rough, metal))
    nrm = _height_to_normal(height, nstr)
    return color, orm, nrm


def _save_atlas(tiles, path: Path):
    grid = np.vstack([np.hstack(tiles[j:j + 4]) for j in (0, 4, 8)])
    rgb = np.clip(grid[::-1, :, :3] * 255.0 + 0.5, 0.0, 255.0).astype(np.uint8)
    Image.fromarray(rgb, mode="RGB").save(path, format="PNG", optimize=True)


def _gimp_lookdev_pass(path_albedo: Path) -> bool:
    """Run GIMP 3.2 non-interactive GEGL look-dev pass for crisp chitin pores, hex facets & wool weave."""
    if not GIMP_CONSOLE.is_file():
        print("GIMP_LOOKDEV skipped (gimp-console-3.2.exe not found)", flush=True)
        return False

    tmp_out = path_albedo.with_name("nell_albedo_gimp.png")
    p_in = str(path_albedo).replace("\\", "/")
    p_out = str(tmp_out).replace("\\", "/")

    clean_env = {k: v for k, v in os.environ.items() if not k.upper().startswith(("PYTHON", "VIRTUAL_ENV"))}
    if "PATH" in clean_env:
        clean_env["PATH"] = os.pathsep.join(
            p for p in clean_env["PATH"].split(os.pathsep) if "sunday-render" not in p.lower()
        )
    py_script = (
        "import gi\n"
        "gi.require_version('Gimp', '3.0')\n"
        "from gi.repository import Gimp, Gio\n"
        f"img = Gimp.file_load(Gimp.RunMode.NONINTERACTIVE, Gio.File.new_for_path('{p_in}'))\n"
        "drw = img.get_layers()[0]\n"
        "f1 = Gimp.DrawableFilter.new(drw, 'gegl:unsharp-mask', 'nell-chitin-ommatidia-clarity')\n"
        "c1 = f1.get_config()\n"
        "c1.set_property('std-dev', 1.15)\n"
        "c1.set_property('scale', 0.30)\n"
        "c1.set_property('threshold', 0.005)\n"
        "drw.merge_filter(f1)\n"
        f"Gimp.file_save(Gimp.RunMode.NONINTERACTIVE, img, Gio.File.new_for_path('{p_out}'))\n"
        "img.delete()\n"
    )
    try:
        res = subprocess.run(
            [
                str(GIMP_CONSOLE), "-i", "--no-data", "--no-fonts",
                "--batch-interpreter=python-fu-eval", "-b", py_script, "--quit",
            ],
            env=clean_env,
            stdin=subprocess.DEVNULL,
            capture_output=True,
            text=True,
            timeout=120,
        )
        if res.returncode == 0 and tmp_out.is_file():
            im = Image.open(tmp_out)
            size, mode = im.size, im.mode
            im.close()
            if size == (TILE * 4, TILE * 3):
                if mode != "RGB":
                    Image.open(tmp_out).convert("RGB").save(path_albedo, format="PNG", optimize=True)
                    tmp_out.unlink(missing_ok=True)
                else:
                    shutil.move(str(tmp_out), str(path_albedo))
                print("GIMP_LOOKDEV applied cleanly (gegl:unsharp-mask nell-chitin-ommatidia-clarity)", flush=True)
                return True
        print(f"GIMP_LOOKDEV fallback (rc={res.returncode}): {res.stderr.strip()[:200]}", flush=True)
    except Exception as exc:
        print(f"GIMP_LOOKDEV fallback ({exc})", flush=True)
    finally:
        try:
            tmp_out.unlink(missing_ok=True)
        except OSError:
            pass
    return False


def main():
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    nanos = {
        "titanium": _load_nano_tile("pbr_brushed_titanium.png", TILE),
        "brass": _load_nano_tile("pbr_hammered_brass.png", TILE),
        "leather": _load_nano_tile("pbr_saddle_leather.png", TILE),
        "wool": _load_nano_tile("pbr_wool_twill.png", TILE),
    }
    print("Nano Banana tiles loaded:", {k: (v[0] is not None) for k, v in nanos.items()}, flush=True)

    albedo_tiles, orm_tiles, nrm_tiles = [], [], []
    for tid in range(12):
        col, orm, nrm = _make_tile(tid, nanos, TILE)
        albedo_tiles.append(col)
        orm_tiles.append(orm)
        nrm_tiles.append(nrm)

    p_albedo = OUT_DIR / "nell_albedo.png"
    p_orm = OUT_DIR / "nell_orm.png"
    p_normal = OUT_DIR / "nell_normal.png"

    _save_atlas(albedo_tiles, p_albedo)
    _save_atlas(orm_tiles, p_orm)
    _save_atlas(nrm_tiles, p_normal)

    _gimp_lookdev_pass(p_albedo)
    print(f"PAINT_NELL_OK {p_albedo.name} {p_orm.name} {p_normal.name}", flush=True)


if __name__ == "__main__":
    main()
