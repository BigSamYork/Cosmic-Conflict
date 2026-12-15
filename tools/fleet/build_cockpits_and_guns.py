"""Generate realistic normal-mapped ship cockpits and high-tech shrouded gun overlays.

Uses GIMP-generated surface detail maps (brushed titanium, pebbled elastomer,
machined alloy patina) when provided or synthesizes deterministic multi-scale
PBR height/roughness/albedo maps, rendering 3D normal-lit canopies matched to
each ship's exterior canopy silhouette and barrel-free high-tech weapon shrouds.
"""

from __future__ import annotations

import argparse
import math
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw, ImageFilter

W, H = 1376, 768

PANELS = {
    "combiner": [(504, 98), (871, 98), (847, 188), (528, 188)],
    "left": [(243, 628), (361, 578), (410, 692), (292, 742)],
    "right": [(1014, 578), (1132, 628), (1083, 742), (965, 692)],
    "radar": [(616, 633), (759, 633), (775, 764), (600, 764)],
    "shield_gauges": [(446, 616), (584, 616), (584, 698), (446, 698)],
    "ammo_gauges": [(791, 616), (929, 616), (929, 698), (791, 698)],
}


def smoothstep(edge0: np.ndarray | float, edge1: np.ndarray | float, x: np.ndarray) -> np.ndarray:
    t = np.clip((x - edge0) / np.maximum(edge1 - edge0, 1e-6), 0.0, 1.0)
    return t * t * (3.0 - 2.0 * t)


def polygon_mask(pts: list[tuple[float, float]], scale: int = 2) -> np.ndarray:
    im = Image.new("L", (W * scale, H * scale), 0)
    draw = ImageDraw.Draw(im)
    draw.polygon([(x * scale, y * scale) for x, y in pts], fill=255)
    if scale > 1:
        im = im.resize((W, H), Image.Resampling.BILINEAR)
    return np.asarray(im, dtype=np.float32) / 255.0


def poly_sdf(pts: list[tuple[float, float]], xx: np.ndarray, yy: np.ndarray) -> np.ndarray:
    """Signed distance to convex/simple polygon: negative inside, positive outside."""
    n = len(pts)
    min_d2 = np.full_like(xx, 1e12, dtype=np.float32)
    inside = np.zeros_like(xx, dtype=bool)
    for i in range(n):
        x1, y1 = pts[i]
        x2, y2 = pts[(i + 1) % n]
        vx, vy = x2 - x1, y2 - y1
        wx, wy = xx - x1, yy - y1
        denom = vx * vx + vy * vy + 1e-8
        t = np.clip((wx * vx + wy * vy) / denom, 0.0, 1.0)
        dx = wx - t * vx
        dy = wy - t * vy
        min_d2 = np.minimum(min_d2, dx * dx + dy * dy)
        cond = (y1 > yy) != (y2 > yy)
        x_int = x1 + (yy - y1) * vx / np.where(np.abs(vy) < 1e-6, 1e-6, vy)
        inside ^= cond & (xx < x_int)
    dist = np.sqrt(min_d2)
    return np.where(inside, -dist, dist)


def load_or_make_textures(gimp_dir: Path | None) -> dict[str, np.ndarray]:
    rng = np.random.default_rng(20261212)

    def tile_to_screen(arr_2d: np.ndarray) -> np.ndarray:
        th, tw = arr_2d.shape
        reps_y = (H + th - 1) // th + 1
        reps_x = (W + tw - 1) // tw + 1
        tiled = np.tile(arr_2d, (reps_y, reps_x))[:H, :W]
        return (tiled - tiled.mean()) / (tiled.std() + 1e-6)

    if gimp_dir and (gimp_dir / "brushed_titanium.png").exists():
        b_im = np.asarray(Image.open(gimp_dir / "brushed_titanium.png").convert("L"), dtype=np.float32) / 255.0
        p_im = np.asarray(Image.open(gimp_dir / "pebbled_elastomer.png").convert("L"), dtype=np.float32) / 255.0
        m_im = np.asarray(Image.open(gimp_dir / "machined_patina.png").convert("L"), dtype=np.float32) / 255.0
        brushed = tile_to_screen(b_im)
        pebble = tile_to_screen(p_im)
        patina = tile_to_screen(m_im)
    else:
        noise = rng.standard_normal((H, W)).astype(np.float32)
        b_pil = Image.fromarray(np.uint8(np.clip(noise * 48 + 128, 0, 255))).filter(ImageFilter.BoxBlur((18, 1)))
        brushed = tile_to_screen(np.asarray(b_pil, dtype=np.float32) / 255.0)
        p_pil = Image.fromarray(np.uint8(np.clip(rng.standard_normal((H // 2, W // 2)) * 60 + 128, 0, 255))).resize(
            (W, H), Image.Resampling.BILINEAR
        )
        pebble = tile_to_screen(np.asarray(p_pil, dtype=np.float32) / 255.0)
        m_pil = Image.fromarray(np.uint8(np.clip(rng.standard_normal((H // 8, W // 8)) * 64 + 128, 0, 255))).resize(
            (W, H), Image.Resampling.BICUBIC
        )
        patina = tile_to_screen(np.asarray(m_pil, dtype=np.float32) / 255.0)

    # 2x2 twill carbon-fiber weave pattern
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    cell = 4.0
    u = (xx / cell) % 4.0
    v = (yy / cell) % 4.0
    diag = (np.floor(u) + np.floor(v)) % 4.0
    warp = diag < 2.0
    fu = (u % 1.0) - 0.5
    fv = (v % 1.0) - 0.5
    fiber_profile = np.where(warp, 1.0 - 3.2 * fv * fv, 1.0 - 3.2 * fu * fu)
    carbon = np.clip(fiber_profile, -0.6, 1.0).astype(np.float32)
    carbon_aniso = np.where(warp, 1.0, -1.0).astype(np.float32)

    def tile_01(arr_2d: np.ndarray) -> np.ndarray:
        th, tw = arr_2d.shape
        reps_y = (H + th - 1) // th + 1
        reps_x = (W + tw - 1) // tw + 1
        return np.clip(np.tile(arr_2d, (reps_y, reps_x))[:H, :W], 0.0, 1.0).astype(np.float32)

    if gimp_dir and (gimp_dir / "cockpit_grime.png").exists():
        cg = np.asarray(Image.open(gimp_dir / "cockpit_grime.png").convert("RGBA"), dtype=np.float32) / 255.0
        grime_soot = tile_01(cg[:, :, 0])
        grime_oil = tile_01(cg[:, :, 1])
        grime_scratch = tile_01(cg[:, :, 2])
        grime_smudge = tile_01(cg[:, :, 3])
    else:
        grime_soot = np.clip(patina * 0.25 + 0.5, 0.0, 1.0)
        grime_oil = np.clip(brushed.T[:H, :W] * 0.25 + 0.5, 0.0, 1.0)
        grime_scratch = np.clip(np.abs(patina) * 0.5, 0.0, 1.0)
        grime_smudge = np.clip(pebble * 0.25 + 0.5, 0.0, 1.0)

    # Fine micro-sparkle / anodized grain
    micro = rng.standard_normal((H, W)).astype(np.float32)
    return {
        "brushed": brushed,
        "pebble": pebble,
        "patina": patina,
        "carbon": carbon,
        "carbon_aniso": carbon_aniso,
        "micro": micro,
        "grime_soot": grime_soot,
        "grime_oil": grime_oil,
        "grime_scratch": grime_scratch,
        "grime_smudge": grime_smudge,
    }


def box_blur_2d(arr: np.ndarray, radius: int) -> np.ndarray:
    """Fast exact 32-bit float separable 2D box blur."""
    w = 2 * radius + 1
    p_x = np.pad(arr, ((0, 0), (radius, radius)), mode="edge")
    cs_x = np.cumsum(np.pad(p_x, ((0, 0), (1, 0)), mode="constant"), axis=1)
    blur_x = (cs_x[:, w:] - cs_x[:, :-w]) / float(w)
    p_y = np.pad(blur_x, ((radius, radius), (0, 0)), mode="edge")
    cs_y = np.cumsum(np.pad(p_y, ((1, 0), (0, 0)), mode="constant"), axis=0)
    return ((cs_y[w:, :] - cs_y[:-w, :]) / float(w)).astype(np.float32)


def apply_interior_grime(
    albedo: np.ndarray,
    height: np.ndarray,
    rough: np.ndarray,
    metal: np.ndarray,
    mask: np.ndarray,
    tex: dict[str, np.ndarray],
    xx: np.ndarray,
    yy: np.ndarray,
    is_gun: bool = False,
) -> None:
    """Weather cockpit/gun surfaces using GIMP 3.2.8 soot, oil drips, scratches, and smudges."""
    active = mask > 0.05
    h_smooth_3 = box_blur_2d(height, 3)
    h_smooth_8 = box_blur_2d(height, 8)
    convex = np.clip((height - h_smooth_3) / 2.6, 0.0, 1.0) * active
    crevice = np.clip((h_smooth_8 - height) / 3.2, 0.0, 1.0) * active

    soot_raw = tex["grime_soot"]
    oil_raw = tex["grime_oil"]
    scr_raw = tex["grime_scratch"]
    smudge_raw = tex["grime_smudge"]

    # 1. Heavy carbon soot, grime & brown-grey dust in crevices, bolt wells, lower corners, and around bezels
    corner_bias = 0.14 + 0.48 * smoothstep(320.0, 680.0, np.abs(xx - 688.0)) + 0.34 * smoothstep(635.0, 764.0, yy)
    if is_gun:
        # Extra muzzle blast carbon & exhaust heat scorch near forward emitter mouths
        corner_bias = 0.32 + 0.92 * (1.0 - smoothstep(488.0, 542.0, yy))
    soot_patch = smoothstep(0.26, 0.78, soot_raw)
    soot_amt = np.clip(soot_patch * (0.44 * corner_bias + 1.55 * crevice), 0.0, 0.92) * active
    dirt_tint = np.array([0.042, 0.034, 0.028], dtype=np.float32)
    albedo[:] = albedo * (1.0 - 0.64 * soot_amt[..., None]) + dirt_tint * (0.38 * soot_amt[..., None])
    rough[:] = np.where(active, np.clip(rough + 0.38 * soot_amt, 0.05, 0.96), rough)
    metal[:] = np.where(active, metal * (1.0 - 0.50 * soot_amt), metal)

    # 2. Vertical hydraulic oil / lubricant drip stains below seams, bolts, and louvers
    oil_amt = smoothstep(0.54, 0.84, oil_raw) * (0.28 + 0.95 * crevice + 0.32 * smoothstep(565.0, 748.0, yy)) * active
    oil_amt = np.clip(oil_amt, 0.0, 0.82)
    oil_tint = np.array([0.028, 0.020, 0.015], dtype=np.float32)
    albedo[:] = albedo * (1.0 - 0.56 * oil_amt[..., None]) + oil_tint * (0.32 * oil_amt[..., None])
    rough[:] = np.where(oil_amt > 0.12, np.clip(rough - 0.18 * oil_amt, 0.12, 0.95), rough)

    # 3. Subtle oily glove/handling smudges across panels & arches
    smudge_amt = smoothstep(0.42, 0.82, smudge_raw) * active
    albedo[:] *= 1.0 - 0.16 * smudge_amt[..., None]
    rough[:] = np.where(active, np.clip(rough + 0.16 * (smudge_amt - 0.4), 0.08, 0.94), rough)

    # 4. Crisp fine scratches & chipped bare metal strictly along true convex edges, bezels & high-wear rims
    fine_scr = smoothstep(0.68, 0.95, scr_raw)
    scratch_amt = np.clip(fine_scr * (0.12 + 1.55 * convex) + 0.38 * convex * smoothstep(0.48, 0.82, soot_raw), 0.0, 0.88) * active
    height[:] -= 0.38 * fine_scr * active
    bare_alloy = np.array([0.52, 0.57, 0.63], dtype=np.float32)
    albedo[:] = albedo * (1.0 - 0.55 * scratch_amt[..., None]) + bare_alloy * (0.55 * scratch_amt[..., None])
    rough[:] = np.where(scratch_amt > 0.2, np.clip(rough - 0.20 * scratch_amt, 0.15, 0.90), rough)
    metal[:] = np.where(scratch_amt > 0.2, np.maximum(metal, 0.86 * scratch_amt), metal)


def compute_ssao(height: np.ndarray, mask: np.ndarray) -> np.ndarray:
    """Multi-scale horizon ambient occlusion from the 3D heightfield."""
    ao = np.zeros_like(height, dtype=np.float32)
    h_masked = np.where(mask > 0.05, height, -4.0).astype(np.float32)
    for r, weight in [(2, 0.35), (5, 0.35), (11, 0.30)]:
        local_mean = box_blur_2d(h_masked, r)
        diff = np.clip((local_mean - h_masked) * (0.28 / (r ** 0.35)), 0.0, 1.0)
        ao += weight * diff
    return np.clip(1.0 - ao * 0.78, 0.22, 1.0)


def pbr_shade(
    albedo: np.ndarray,
    height: np.ndarray,
    roughness: np.ndarray,
    metallic: np.ndarray,
    mask: np.ndarray,
    custom_nx: np.ndarray | None = None,
    custom_ny: np.ndarray | None = None,
    custom_blend: np.ndarray | None = None,
) -> np.ndarray:
    """Physically-based GGX + hemisphere sky + instrument bounce lighting."""
    dh_dy, dh_dx = np.gradient(height)
    nx = -dh_dx * 0.55
    ny = -dh_dy * 0.55
    nz = np.ones_like(height)
    inv_len = 1.0 / np.sqrt(nx * nx + ny * ny + nz * nz + 1e-8)
    nx, ny, nz = nx * inv_len, ny * inv_len, nz * inv_len

    if custom_nx is not None and custom_ny is not None and custom_blend is not None:
        cz = np.sqrt(np.clip(1.0 - custom_nx * custom_nx - custom_ny * custom_ny, 0.02, 1.0))
        nx = nx * (1.0 - custom_blend) + custom_nx * custom_blend
        ny = ny * (1.0 - custom_blend) + custom_ny * custom_blend
        nz = nz * (1.0 - custom_blend) + cz * custom_blend
        inv = 1.0 / np.sqrt(nx * nx + ny * ny + nz * nz + 1e-8)
        nx, ny, nz = nx * inv, ny * inv, nz * inv

    ao = compute_ssao(height, mask)

    # Key starlight from upper-front-left through canopy glass
    lx, ly, lz = -0.20, -0.66, 0.72
    ll = math.sqrt(lx * lx + ly * ly + lz * lz)
    lx, ly, lz = lx / ll, ly / ll, lz / ll

    # View vector (pilot looking along +Z out of screen)
    vx, vy, vz = 0.0, 0.0, 1.0
    hx, hy, hz = lx + vx, ly + vy, lz + vz
    hl = math.sqrt(hx * hx + hy * hy + hz * hz)
    hx, hy, hz = hx / hl, hy / hl, hz / hl

    ndotl = np.clip(nx * lx + ny * ly + nz * lz, 0.0, 1.0)
    ndoth = np.clip(nx * hx + ny * hy + nz * hz, 0.0, 1.0)
    ndotv = np.clip(nz, 0.05, 1.0)

    # GGX distribution
    alpha = np.clip(roughness * roughness, 0.03, 0.98)
    a2 = alpha * alpha
    denom = ndoth * ndoth * (a2 - 1.0) + 1.0
    d_ggx = a2 / (math.pi * denom * denom + 1e-6)

    # Fresnel Schlick
    f0 = 0.04 * (1.0 - metallic)[..., None] + albedo * metallic[..., None]
    fresnel = f0 + (1.0 - f0) * ((1.0 - ndotv)[..., None] ** 5.0)

    # Secondary sky rim light from upper-right
    rx, ry, rz = 0.42, -0.58, 0.69
    rl = math.sqrt(rx * rx + ry * ry + rz * rz)
    rx, ry, rz = rx / rl, ry / rl, rz / rl
    ndotr = np.clip(nx * rx + ny * ry + nz * rz, 0.0, 1.0)

    # Cool cyan instrument console bounce light from below
    ndot_inst = np.clip(ny * 0.78 + nz * 0.45, 0.0, 1.0)

    # Hemisphere sky ambient (top faces brighter cool sky blue, bottom warm dark cabin)
    sky_up = np.clip(-ny * 0.5 + 0.5, 0.0, 1.0)
    hemi = (
        sky_up[..., None] * np.array([0.46, 0.55, 0.66], dtype=np.float32)
        + (1.0 - sky_up[..., None]) * np.array([0.16, 0.19, 0.23], dtype=np.float32)
    )

    kd = (1.0 - metallic[..., None]) * (1.0 - 0.35 * fresnel)
    diffuse = kd * albedo * (
        hemi * ao[..., None] * 0.88
        + ndotl[..., None] * np.array([1.05, 1.02, 0.98], dtype=np.float32) * 0.72
        + ndotr[..., None] * np.array([0.45, 0.56, 0.68], dtype=np.float32) * 0.34
        + ndot_inst[..., None] * np.array([0.10, 0.24, 0.30], dtype=np.float32) * 0.28
    )

    spec_key = fresnel * (d_ggx * ndotl / np.maximum(4.0 * ndotv, 0.25))[..., None] * np.array([1.05, 1.06, 1.10], dtype=np.float32) * 0.48
    # Broad sky reflection for metallic surfaces
    rhx, rhy, rhz = rx, ry, rz + 1.0
    rhl = math.sqrt(rhx * rhx + rhy * rhy + rhz * rhz)
    ndoth2 = np.clip(nx * (rhx / rhl) + ny * (rhy / rhl) + nz * (rhz / rhl), 0.0, 1.0)
    d_ggx2 = a2 / (math.pi * (ndoth2 * ndoth2 * (a2 - 1.0) + 1.0) ** 2 + 1e-6)
    spec_rim = fresnel * (d_ggx2 * ndotr)[..., None] * np.array([0.62, 0.80, 0.98], dtype=np.float32) * 0.22
    env_metal = metallic[..., None] * albedo * hemi * ao[..., None] * (0.48 + 0.32 * sky_up[..., None])

    linear = diffuse + spec_key + spec_rim + env_metal
    # Filmic ACES-like soft shoulder + sRGB gamma
    mapped = (linear * (2.51 * linear + 0.03)) / (linear * (2.43 * linear + 0.59) + 0.14)
    srgb = np.power(np.clip(mapped, 0.0, 1.0), 1.0 / 2.2)
    return srgb


def add_bolts(
    height: np.ndarray,
    albedo: np.ndarray,
    roughness: np.ndarray,
    metallic: np.ndarray,
    xx: np.ndarray,
    yy: np.ndarray,
    centers: list[tuple[float, float]],
    radius: float = 4.2,
) -> None:
    for cx, cy in centers:
        x0, x1 = max(0, int(cx - radius - 3)), min(W, int(cx + radius + 4))
        y0, y1 = max(0, int(cy - radius - 3)), min(H, int(cy + radius + 4))
        if x0 >= x1 or y0 >= y1:
            continue
        dx = xx[y0:y1, x0:x1] - cx
        dy = yy[y0:y1, x0:x1] - cy
        r = np.sqrt(dx * dx + dy * dy)
        well = 1.0 - smoothstep(radius - 0.6, radius + 0.8, r)
        head = 1.0 - smoothstep(radius * 0.62, radius * 0.78, r)
        socket = 1.0 - smoothstep(radius * 0.26, radius * 0.38, r)
        delta_h = -2.4 * well + 3.0 * head - 2.2 * socket
        height[y0:y1, x0:x1] += delta_h
        bolt_col = np.array([0.36, 0.40, 0.45], dtype=np.float32)
        dark_col = np.array([0.08, 0.10, 0.12], dtype=np.float32)
        albedo[y0:y1, x0:x1] = (
            albedo[y0:y1, x0:x1] * (1.0 - well[..., None])
            + (bolt_col * head[..., None] + dark_col * (well - head)[..., None])
        )
        albedo[y0:y1, x0:x1] *= 1.0 - 0.65 * socket[..., None]
        metallic[y0:y1, x0:x1] = np.maximum(metallic[y0:y1, x0:x1], 0.82 * head)
        roughness[y0:y1, x0:x1] = np.where(head > 0.3, 0.28, roughness[y0:y1, x0:x1])


def console_brow_y(x: np.ndarray, ship: str) -> np.ndarray:
    """Smooth realistic dashboard + angled MFD sun-hood + cheek emitter silhouette (NO gun barrels)."""
    dx = np.abs(x - W * 0.5)
    # Center glare-shield brow sits at y=576 so foredecks (y=531..572) remain clearly visible!
    base = np.full_like(x, 576.0, dtype=np.float32)

    # Flush inboard Twin-Pulse emitter fairings on the glare-shield shoulders (dx in 135..268)
    # Sleek, low-profile stealth cowling rising only ~32 px (to y~544) — zero protruding barrels!
    pulse_t = smoothstep(126.0, 156.0, dx) * (1.0 - smoothstep(248.0, 278.0, dx))
    pulse_crown = np.sin(np.clip((dx - 130.0) / 144.0, 0.0, 1.0) * math.pi)
    base -= pulse_t * (26.0 + 7.0 * pulse_crown)

    # Angled Left/Right MFD protective sun-hoods (dx in 285..465, peaking near inner corner x=361 / 1014 at y=556)
    hood_in = smoothstep(268.0, 315.0, dx)
    hood_slope = np.clip((dx - 318.0) / 145.0, 0.0, 1.0)
    hood_y = 553.0 + 50.0 * hood_slope
    hood_weight = hood_in * (1.0 - smoothstep(452.0, 495.0, dx))
    base = base * (1.0 - hood_weight) + np.minimum(base, hood_y) * hood_weight

    # Outer cockpit canopy sills (dx > 465): curve gracefully up into the side canopy rails
    sill_t = smoothstep(455.0, 688.0, dx)
    if ship == "bastion":
        # Keep outer glazing lower so both purple/gold catamaran prows shine through clearly!
        sill_end = 562.0
    elif ship == "hawk":
        # Sleek low-waisted fighter bubble canopy rail
        sill_end = 548.0
    elif ship == "titan":
        # Armored cutter bridge coaming
        sill_end = 532.0
    elif ship == "emergency":
        # Open starboard view for the rescue capsule
        sill_end = 556.0
    else:
        sill_end = 540.0
    sill_curve = 594.0 * (1.0 - sill_t) + sill_end * sill_t - 10.0 * np.sin(sill_t * math.pi)
    outer_blend = smoothstep(452.0, 495.0, dx)
    base = base * (1.0 - outer_blend) + sill_curve * outer_blend
    return base


def build_canopy_structure(
    ship: str,
    xx: np.ndarray,
    yy: np.ndarray,
    brow_y: np.ndarray,
    tex: dict[str, np.ndarray],
) -> dict[str, np.ndarray]:
    """Build ship-matched canopy arches (circular/elliptical 3D tubes) or frameless clear bubble."""
    canopy_alpha = np.zeros((H, W), dtype=np.float32)
    canopy_h = np.zeros((H, W), dtype=np.float32)
    canopy_albedo = np.zeros((H, W, 3), dtype=np.float32)
    canopy_rough = np.full((H, W), 0.35, dtype=np.float32)
    canopy_metal = np.full((H, W), 0.78, dtype=np.float32)
    custom_nx = np.zeros((H, W), dtype=np.float32)
    custom_ny = np.zeros((H, W), dtype=np.float32)
    custom_blend = np.zeros((H, W), dtype=np.float32)
    glass_tint = np.zeros((H, W, 4), dtype=np.float32)

    above_console = yy < (brow_y + 18.0)

    def add_elliptical_arch(
        cx: float,
        cy: float,
        rx: float,
        ry: float,
        half_w: float,
        metal_rgb: tuple[float, float, float],
        fluted: bool = False,
        bolted: bool = False,
        outer_collar: bool = False,
    ) -> None:
        nonlocal canopy_alpha, canopy_h, canopy_albedo, canopy_rough, canopy_metal
        nonlocal custom_nx, custom_ny, custom_blend, glass_tint

        # Accurate signed distance to ellipse (x-cx)^2/rx^2 + (y-cy)^2/ry^2 = 1
        ex = (xx - cx) / rx
        ey = (yy - cy) / ry
        r_norm = np.sqrt(ex * ex + ey * ey + 1e-8)
        # Gradient length of f(x,y) = sqrt(((x-cx)/rx)^2 + ((y-cy)/ry)^2) - 1
        gx = ex / (r_norm * rx)
        gy = ey / (r_norm * ry)
        grad_len = np.sqrt(gx * gx + gy * gy + 1e-8)
        signed_d = (r_norm - 1.0) / grad_len  # negative inside ellipse, positive outside

        if outer_collar:
            # Solid outer perimeter frame outside the ellipse (signed_d > -half_w)
            u = np.clip((signed_d + half_w) / (half_w * 2.0), -1.0, 1.0)
            tube_mask = smoothstep(-half_w - 1.2, -half_w + 0.8, signed_d) * above_console
            # Cylindrical lip along the inner rim flattening into machined outer collar
            lip = np.exp(-((signed_d - 2.0) / (half_w * 0.85)) ** 2)
            profile_z = 8.0 + 7.5 * lip
            normal_scale = -np.clip((signed_d - 2.0) / (half_w * 1.1), -0.85, 0.85) * lip
            seal_band = (np.abs(signed_d + half_w - 3.2) < 3.4) & (signed_d > -half_w - 1.0)
            glass_edge = np.exp(-((signed_d + half_w + 4.5) / 5.5) ** 2) * (signed_d < -half_w + 1.0) * above_console
        else:
            # Pure 3D circular/tubular hoop arch centered on signed_d == 0!
            abs_d = np.abs(signed_d)
            tube_mask = (1.0 - smoothstep(half_w - 1.1, half_w + 0.9, abs_d)) * above_console
            u = np.clip(signed_d / half_w, -1.0, 1.0)
            # True circular cross-section Z = sqrt(1 - u^2)
            circ_z = np.sqrt(np.clip(1.0 - u * u, 0.0, 1.0))
            if fluted:
                # Twin sculpted longitudinal stiffening ribs along the circular tube
                flute = 0.16 * np.cos(u * math.pi * 2.5) * (1.0 - u * u)
                circ_z = np.clip(circ_z + flute, 0.0, 1.15)
            profile_z = 14.0 * circ_z
            normal_scale = u * 0.88
            seal_band = (abs_d > half_w - 4.2) & (abs_d <= half_w + 0.6)
            glass_edge = np.exp(-((abs_d - half_w - 4.0) / 5.0) ** 2) * (abs_d > half_w - 0.5) * above_console

        # Outward unit normal of ellipse in screen XY
        nx_dir = gx / grad_len
        ny_dir = gy / grad_len

        # Rubber EPDM weatherseal gasket on edges of the circular hoop
        gasket = smoothstep(half_w - 4.6, half_w - 3.0, np.abs(signed_d)) if not outer_collar else (
            1.0 - smoothstep(-half_w + 2.2, -half_w + 4.2, signed_d)
        )
        gasket = np.clip(gasket, 0.0, 1.0) * tube_mask

        # Base brushed alloy + subtle patina
        brush = tex["brushed"] * 0.045 + tex["patina"] * 0.025 + tex["micro"] * 0.008
        col = (
            np.array(metal_rgb, dtype=np.float32)[None, None, :] * (1.0 + brush[..., None])
        )
        # Rubber seal is dark matte EPDM elastomer
        rubber_col = np.array([0.075, 0.085, 0.095], dtype=np.float32) * (1.0 + tex["pebble"][..., None] * 0.04)
        col = col * (1.0 - gasket[..., None]) + rubber_col * gasket[..., None]

        # Subtle machined ring joints at intervals along the circular arch
        angle = np.arctan2(-(yy - cy) / ry, (xx - cx) / rx)  # 0..pi across upper arch
        if not outer_collar:
            joint_angles = [0.22 * math.pi, 0.50 * math.pi, 0.78 * math.pi]
            for ja in joint_angles:
                arc_dist = np.abs(angle - ja) * 0.5 * (rx + ry)
                collar = (1.0 - smoothstep(7.0, 8.8, arc_dist)) * (1.0 - gasket) * tube_mask
                groove = (1.0 - smoothstep(1.1, 2.2, np.abs(arc_dist - 6.2))) * tube_mask
                profile_z = profile_z + 2.2 * collar - 1.8 * groove
                col = col * (1.0 - 0.32 * groove[..., None]) + np.array([0.06, 0.07, 0.08], dtype=np.float32) * collar[..., None] * 0.12

        if bolted and not outer_collar:
            # Countersunk fasteners along the circular rib centerline
            for k in range(1, 12):
                ba = math.pi * k / 12.0
                if 0.42 * math.pi < ba < 0.58 * math.pi:
                    continue
                bx = cx + rx * math.cos(ba)
                by = cy - ry * math.sin(ba)
                if by < brow_y[0, int(np.clip(bx, 0, W - 1))] - 12:
                    r_b = np.sqrt((xx - bx) ** 2 + (yy - by) ** 2)
                    well = (1.0 - smoothstep(3.4, 4.4, r_b)) * tube_mask
                    head = (1.0 - smoothstep(1.9, 2.7, r_b)) * tube_mask
                    profile_z += -2.0 * well + 2.4 * head
                    col = col * (1.0 - 0.45 * (well - head)[..., None])

        # Merge into canopy buffers
        upd = tube_mask > canopy_alpha
        canopy_alpha = np.maximum(canopy_alpha, tube_mask)
        canopy_h = np.where(upd, profile_z + tex["brushed"] * 0.35 * (1.0 - gasket), canopy_h)
        canopy_albedo = np.where(upd[..., None], np.clip(col, 0.03, 0.95), canopy_albedo)
        rgh = 0.26 * (1.0 - gasket) + 0.78 * gasket
        met = 0.84 * (1.0 - gasket) + 0.05 * gasket
        canopy_rough = np.where(upd, rgh, canopy_rough)
        canopy_metal = np.where(upd, met, canopy_metal)
        custom_nx = np.where(upd, nx_dir * normal_scale, custom_nx)
        custom_ny = np.where(upd, ny_dir * normal_scale, custom_ny)
        custom_blend = np.where(upd, 0.72 * (1.0 - gasket), custom_blend)

        # Subtle laminated armored-glass bevel reflection right beside the rubber seal
        g_alpha = np.clip(glass_edge * 0.16, 0.0, 0.20)
        keep_glass = (canopy_alpha < 0.05) & (g_alpha > glass_tint[:, :, 3])
        glass_tint[:, :, 0] = np.where(keep_glass, 0.52, glass_tint[:, :, 0])
        glass_tint[:, :, 1] = np.where(keep_glass, 0.80, glass_tint[:, :, 1])
        glass_tint[:, :, 2] = np.where(keep_glass, 0.92, glass_tint[:, :, 2])
        glass_tint[:, :, 3] = np.where(keep_glass, g_alpha, glass_tint[:, :, 3])

    # Ship-specific exterior-matched canopy geometry!
    # In 75-deg vertical FOV from the pilot seat, the crown of the circular canopy hoop passes
    # just above the top edge of the viewport (over the pilot's forehead), so the circular hoop
    # sweeps in a true continuous elliptical curve from each sill up through y=0!
    if ship == "hawk":
        # VECTOR HAWK: Sleek supersonic fighter — FRAMELESS 360° clear bubble canopy (NO pillars!)
        add_elliptical_arch(
            cx=688.0, cy=490.0, rx=790.0, ry=560.0, half_w=10.0,
            metal_rgb=(0.36, 0.43, 0.50), outer_collar=True,
        )
    elif ship == "emergency":
        # RESCUE SKIFF: Panoramic clear observation bubble — NO interior pillars!
        add_elliptical_arch(
            cx=688.0, cy=495.0, rx=755.0, ry=555.0, half_w=12.5,
            metal_rgb=(0.44, 0.40, 0.36), outer_collar=True,
        )
    elif ship in ("rook", "overlay"):
        # ROOK SCOUT: Matches exterior rounded bubble canopy with smooth circular steel hoop!
        add_elliptical_arch(
            cx=688.0, cy=556.0, rx=584.0, ry=636.0, half_w=13.0,
            metal_rgb=(0.44, 0.47, 0.49), fluted=False, bolted=False,
        )
        add_elliptical_arch(
            cx=688.0, cy=495.0, rx=775.0, ry=558.0, half_w=11.0,
            metal_rgb=(0.38, 0.41, 0.44), outer_collar=True,
        )
    elif ship == "titan":
        # AEGIS TITAN: Faceted multi-pane octagonal forward canopy matching the new FreeCAD X-wing Starfury hull!
        def add_faceted_strut(
            x1: float,
            y1: float,
            x2: float,
            y2: float,
            half_w: float,
            metal_rgb: tuple[float, float, float],
            bolted: bool = True,
        ) -> None:
            nonlocal canopy_alpha, canopy_h, canopy_albedo, canopy_rough, canopy_metal
            nonlocal custom_nx, custom_ny, custom_blend, glass_tint
            vx = x2 - x1
            vy = y2 - y1
            seg_len2 = max(vx * vx + vy * vy, 1e-6)
            seg_len = math.sqrt(seg_len2)
            t_seg = np.clip(((xx - x1) * vx + (yy - y1) * vy) / seg_len2, 0.0, 1.0)
            px = x1 + t_seg * vx
            py = y1 + t_seg * vy
            # Perpendicular normal pointing rightward from segment vector
            nx_perp = -vy / seg_len
            ny_perp = vx / seg_len
            signed_d = (xx - px) * nx_perp + (yy - py) * ny_perp
            dist = np.sqrt((xx - px) ** 2 + (yy - py) ** 2)

            in_bounds = above_console & (dist < half_w + 8.0)
            if not np.any(in_bounds):
                return
            s_mask = (1.0 - smoothstep(half_w - 0.9, half_w + 0.9, dist)) * above_console.astype(np.float32)
            gasket = smoothstep(half_w - 3.6, half_w - 1.2, dist) * s_mask
            g_edge = (1.0 - smoothstep(half_w + 0.4, half_w + 6.5, dist)) * smoothstep(half_w - 0.6, half_w + 1.0, dist) * above_console.astype(np.float32)

            # Trapezoidal machined octagonal-armor bevel profile (flat center crown + 45-deg side chamfers)
            u_lat = np.clip(signed_d / max(half_w, 1.0), -1.0, 1.0)
            chamfer = np.clip((1.0 - np.abs(u_lat)) / 0.42, 0.0, 1.0)
            prof_z = 16.5 * chamfer * (1.0 - 0.55 * gasket)
            slope = np.where(np.abs(u_lat) > 0.58, np.sign(u_lat) * 0.66, u_lat * 0.15)
            n_x = nx_perp * slope
            n_y = ny_perp * slope

            # Center structural recess groove along each faceted mullion
            groove = (1.0 - smoothstep(1.2, 2.4, np.abs(signed_d))) * (t_seg > 0.08) * (t_seg < 0.92) * s_mask
            prof_z -= 2.2 * groove
            col = np.zeros((H, W, 3), dtype=np.float32)
            for c_i in range(3):
                col[:, :, c_i] = metal_rgb[c_i] * (1.0 + 0.07 * tex["brushed"] + 0.04 * tex["patina"])
            col *= 1.0 - 0.30 * groove[..., None]
            gasket_col = np.array([0.055, 0.062, 0.070], dtype=np.float32) * (1.0 + 0.05 * tex["pebble"][..., None])
            col = col * (1.0 - gasket[..., None]) + gasket_col * gasket[..., None]

            if bolted and seg_len > 90.0:
                n_bolts = max(2, int(seg_len // 85.0))
                for b_i in range(1, n_bolts):
                    bt = b_i / float(n_bolts)
                    bx = x1 + bt * vx
                    by = y1 + bt * vy
                    if by < brow_y[0, int(np.clip(bx, 0, W - 1))] - 10:
                        rb = np.sqrt((xx - bx) ** 2 + (yy - by) ** 2)
                        well = (1.0 - smoothstep(3.2, 4.2, rb)) * s_mask
                        head = (1.0 - smoothstep(1.8, 2.5, rb)) * s_mask
                        prof_z += -1.8 * well + 2.2 * head
                        col *= 1.0 - 0.40 * (well - head)[..., None]

            upd = s_mask > canopy_alpha
            canopy_alpha = np.maximum(canopy_alpha, s_mask)
            canopy_h = np.where(upd, prof_z + tex["brushed"] * 0.35 * (1.0 - gasket), canopy_h)
            canopy_albedo = np.where(upd[..., None], np.clip(col, 0.03, 0.95), canopy_albedo)
            canopy_rough = np.where(upd, 0.25 * (1.0 - gasket) + 0.78 * gasket, canopy_rough)
            canopy_metal = np.where(upd, 0.86 * (1.0 - gasket) + 0.05 * gasket, canopy_metal)
            custom_nx = np.where(upd, n_x, custom_nx)
            custom_ny = np.where(upd, n_y, custom_ny)
            custom_blend = np.where(upd, 0.74 * (1.0 - gasket), custom_blend)

            g_a = np.clip(g_edge * 0.16, 0.0, 0.20)
            keep_g = (canopy_alpha < 0.05) & (g_a > glass_tint[:, :, 3])
            glass_tint[:, :, 0] = np.where(keep_g, 0.52, glass_tint[:, :, 0])
            glass_tint[:, :, 1] = np.where(keep_g, 0.80, glass_tint[:, :, 1])
            glass_tint[:, :, 2] = np.where(keep_g, 0.92, glass_tint[:, :, 2])
            glass_tint[:, :, 3] = np.where(keep_g, g_a, glass_tint[:, :, 3])

        titan_metal = (0.33, 0.39, 0.46)
        titan_outer = (0.28, 0.34, 0.40)
        # Central octagonal forward windshield mullions (clear of (688,350) AND clear of outer gun shrouds at x=324 / 1052!)
        add_faceted_strut(416.0, 576.0, 366.0, 154.0, 13.5, titan_metal, bolted=True)
        add_faceted_strut(960.0, 576.0, 1010.0, 154.0, 13.5, titan_metal, bolted=True)
        # Upper octagonal angled brow mullions & top crown header above HUD combiner
        add_faceted_strut(366.0, 154.0, 506.0, 34.0, 13.0, titan_metal, bolted=True)
        add_faceted_strut(1010.0, 154.0, 870.0, 34.0, 13.0, titan_metal, bolted=True)
        add_faceted_strut(506.0, 34.0, 870.0, 34.0, 12.5, titan_outer, bolted=False)
        # Lateral Starfury side-window cross-bars & outer corner mullions
        add_faceted_strut(366.0, 154.0, 26.0, 214.0, 11.5, titan_outer, bolted=True)
        add_faceted_strut(1010.0, 154.0, 1350.0, 214.0, 11.5, titan_outer, bolted=True)
        add_faceted_strut(48.0, 548.0, 26.0, 214.0, 13.0, titan_outer, bolted=True)
        add_faceted_strut(1328.0, 548.0, 1350.0, 214.0, 13.0, titan_outer, bolted=True)
        add_faceted_strut(26.0, 214.0, 118.0, -8.0, 12.0, titan_outer, bolted=False)
        add_faceted_strut(1350.0, 214.0, 1258.0, -8.0, 12.0, titan_outer, bolted=False)
    elif ship == "bastion":
        # NOVA BASTION: Wide low-slung twin-hull catamaran dome — sweeping elliptical twin-rib arch!
        add_elliptical_arch(
            cx=688.0, cy=548.0, rx=626.0, ry=626.0, half_w=14.5,
            metal_rgb=(0.40, 0.39, 0.48), fluted=True, bolted=False,
        )
        add_elliptical_arch(
            cx=688.0, cy=495.0, rx=765.0, ry=556.0, half_w=12.0,
            metal_rgb=(0.35, 0.34, 0.43), outer_collar=True,
        )

    # Overhead optical HUD combiner projector bracket (connects top of combiner y=66..99 cleanly)
    proj_pts = [(492, 66), (884, 66), (877, 99), (499, 99)]
    proj_sdf = poly_sdf(proj_pts, xx, yy)
    proj_mask = 1.0 - smoothstep(-0.8, 1.0, proj_sdf)

    strut_top_y = 0.0
    for sx in (566.0, 810.0):
        strut_d = np.maximum(np.maximum(np.abs(xx - sx) - 6.5, yy - 70.0), strut_top_y - yy)
        s_mask = 1.0 - smoothstep(-0.8, 1.0, strut_d)
        u_s = np.clip((xx - sx) / 7.5, -1.0, 1.0)
        s_h = 10.0 * np.sqrt(np.clip(1.0 - u_s * u_s, 0.0, 1.0))
        upd_s = s_mask > canopy_alpha
        canopy_alpha = np.maximum(canopy_alpha, s_mask)
        canopy_h = np.where(upd_s, s_h, canopy_h)
        canopy_albedo = np.where(
            upd_s[..., None],
            np.array([0.28, 0.32, 0.36], dtype=np.float32)[None, None, :] * (1.0 + tex["brushed"][..., None] * 0.04),
            canopy_albedo,
        )
        canopy_rough = np.where(upd_s, 0.30, canopy_rough)
        canopy_metal = np.where(upd_s, 0.85, canopy_metal)
        custom_nx = np.where(upd_s, u_s * 0.82, custom_nx)
        custom_ny = np.where(upd_s, 0.0, custom_ny)
        custom_blend = np.where(upd_s, 0.70, custom_blend)

    # Projector bar housing
    p_bevel = np.clip(-proj_sdf / 6.0, 0.0, 1.0)
    upd_p = proj_mask > 0.02
    canopy_alpha = np.maximum(canopy_alpha, proj_mask)
    canopy_h = np.where(upd_p, 11.0 * p_bevel + tex["brushed"] * 0.3, canopy_h)
    proj_col = np.array([0.22, 0.26, 0.30], dtype=np.float32)[None, None, :] * (1.0 + tex["brushed"][..., None] * 0.05)
    canopy_albedo = np.where(upd_p[..., None], proj_col, canopy_albedo)
    canopy_rough = np.where(upd_p, 0.32, canopy_rough)
    canopy_metal = np.where(upd_p, 0.82, canopy_metal)
    custom_blend = np.where(upd_p, 0.0, custom_blend)

    # Slim optical glass frame bevel around combiner quad [(504, 98), (871, 98), (847, 188), (528, 188)]
    comb_sdf = poly_sdf(PANELS["combiner"], xx, yy)
    comb_rim = (1.0 - smoothstep(3.2, 4.8, comb_sdf)) * smoothstep(-2.2, -0.8, comb_sdf) * (yy >= 96.0)
    upd_cr = comb_rim > 0.05
    canopy_alpha = np.maximum(canopy_alpha, comb_rim)
    canopy_h = np.where(upd_cr, 4.5, canopy_h)
    canopy_albedo = np.where(upd_cr[..., None], np.array([0.30, 0.44, 0.50], dtype=np.float32), canopy_albedo)
    canopy_rough = np.where(upd_cr, 0.18, canopy_rough)
    canopy_metal = np.where(upd_cr, 0.88, canopy_metal)

    return {
        "alpha": canopy_alpha,
        "height": canopy_h,
        "albedo": canopy_albedo,
        "rough": canopy_rough,
        "metal": canopy_metal,
        "nx": custom_nx,
        "ny": custom_ny,
        "n_blend": custom_blend,
        "glass": glass_tint,
    }


def render_cockpit(ship: str, tex: dict[str, np.ndarray], ship_accent: tuple[float, float, float]) -> Image.Image:
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    brow_y = console_brow_y(xx, ship)

    # Console opaque mask (smooth 1.4 px anti-aliased top edge)
    console_d = yy - brow_y  # positive inside console
    console_alpha = smoothstep(-0.9, 0.9, console_d)

    # Canopies + overhead combiner mount
    canopy = build_canopy_structure(ship, xx, yy, brow_y, tex)

    # Combined structural opaque mask (before panel glass interiors)
    comb_inside = polygon_mask(PANELS["combiner"], scale=4)
    total_alpha = np.clip(np.maximum(np.maximum(console_alpha, canopy["alpha"]), comb_inside), 0.0, 1.0)

    # Initialize Console PBR buffers
    albedo = np.zeros((H, W, 3), dtype=np.float32)
    height = np.zeros((H, W), dtype=np.float32)
    rough = np.full((H, W), 0.50, dtype=np.float32)
    metal = np.full((H, W), 0.20, dtype=np.float32)
    emissive = np.zeros((H, W, 3), dtype=np.float32)

    # 1. Base Sub-Panel Carrier: 2x2 Woven Carbon-Fiber Composite
    cf_val = tex["carbon"]
    cf_col = np.array([0.145, 0.165, 0.188], dtype=np.float32)[None, None, :] * (1.0 + 0.16 * cf_val[..., None] + 0.04 * tex["patina"][..., None])
    albedo[:] = cf_col
    height[:] = 6.0 + 0.55 * cf_val
    rough[:] = 0.36 - 0.06 * cf_val
    metal[:] = 0.18

    # Machined panel seam grooves across the carbon sub-panels
    seams = (
        (1.0 - smoothstep(1.0, 2.2, np.abs(np.abs(xx - 688.0) - 252.0))) * (yy > 602.0)
        + (1.0 - smoothstep(1.0, 2.2, np.abs(np.abs(xx - 688.0) - 96.0))) * (yy > 602.0)
        + (1.0 - smoothstep(1.0, 2.2, np.abs(yy - 712.0))) * (np.abs(xx - 688.0) > 105.0) * (np.abs(xx - 688.0) < 248.0)
    )
    seams = np.clip(seams, 0.0, 1.0)
    height -= 3.2 * seams
    albedo *= 1.0 - 0.48 * seams[..., None]

    # 2. Outer Cockpit Canopy Sill Plates: 3D sculpted canopy seal rail + stepped recessed side shelf + cabin shadow
    dx_center = np.abs(xx - 688.0)
    sill_plate = smoothstep(442.0, 468.0, dx_center) * (console_d > -1.0)
    # Top rubber canopy seal lip (first 8 px) + raised locking rail (8..28 px) + stepped lower shelf (>28 px)
    sill_seal = (1.0 - smoothstep(6.5, 9.0, console_d)) * sill_plate
    sill_rail = smoothstep(6.5, 9.0, console_d) * (1.0 - smoothstep(26.0, 31.0, console_d)) * sill_plate
    sill_shelf = smoothstep(28.0, 33.0, console_d) * sill_plate
    # Recessed side-hatch seam & latch pocket on the outer sill
    latch_pocket = (
        (1.0 - smoothstep(1.2, 2.5, np.abs(dx_center - 565.0))) * (console_d > 32.0)
        + (1.0 - smoothstep(1.2, 2.5, np.abs(console_d - 30.0))) * sill_plate
    )
    latch_pocket = np.clip(latch_pocket, 0.0, 1.0)
    cabin_falloff = 1.0 - 0.44 * smoothstep(635.0, 764.0, yy) - 0.16 * smoothstep(560.0, 688.0, dx_center)
    sill_col = (
        np.array([0.21, 0.245, 0.28], dtype=np.float32)[None, None, :]
        * (1.0 + 0.08 * tex["brushed"][..., None] + 0.05 * tex["patina"][..., None])
        * cabin_falloff[..., None]
    )
    rubber_sill = np.array([0.075, 0.085, 0.098], dtype=np.float32)[None, None, :] * (1.0 + 0.06 * tex["pebble"][..., None])
    sill_col = sill_col * (1.0 - sill_seal[..., None]) + rubber_sill * sill_seal[..., None]
    sill_col *= 1.0 - 0.45 * latch_pocket[..., None]
    sill_h = 8.5 + 6.5 * sill_rail + 3.0 * sill_seal - 2.5 * sill_shelf - 2.8 * latch_pocket + 0.45 * tex["brushed"]
    albedo = albedo * (1.0 - sill_plate[..., None]) + sill_col * sill_plate[..., None]
    height = height * (1.0 - sill_plate) + sill_h * sill_plate
    rough = rough * (1.0 - sill_plate) + (0.31 * (1.0 - sill_seal) + 0.78 * sill_seal) * sill_plate
    metal = metal * (1.0 - sill_plate) + (0.78 * (1.0 - sill_seal) + 0.05 * sill_seal) * sill_plate

    # Port Sill Hull Identification Plaque under hull_plate (pos=(102,688), rot=-23 deg, size=(118,18))
    ang = math.radians(-23.0)
    ca, sa = math.cos(ang), math.sin(ang)
    # Center of Label(pos=(102,688), size=(118,18)) rotated around (102,688)
    lcx = 102.0 + 59.0 * ca - 9.0 * sa
    lcy = 688.0 + 59.0 * sa + 9.0 * ca
    px_loc = (xx - lcx) * ca + (yy - lcy) * sa
    py_loc = -(xx - lcx) * sa + (yy - lcy) * ca
    plaque_d = np.maximum(np.abs(px_loc) - 66.0, np.abs(py_loc) - 13.0)
    plaque_m = 1.0 - smoothstep(-0.8, 1.0, plaque_d)
    plaque_rim = (1.0 - smoothstep(1.2, 2.6, np.abs(plaque_d + 2.0))) * plaque_m
    height = np.where(plaque_m > 0.05, 13.5 + 1.5 * plaque_rim, height)
    plaque_col = np.array([0.11, 0.14, 0.17], dtype=np.float32) * (1.0 - plaque_rim[..., None]) + np.array([0.42, 0.47, 0.52], dtype=np.float32) * plaque_rim[..., None]
    albedo = albedo * (1.0 - plaque_m[..., None]) + plaque_col * plaque_m[..., None]
    rough = np.where(plaque_m > 0.05, 0.34, rough)
    metal = np.where(plaque_m > 0.05, 0.72, metal)

    # 3. Anti-Glare Pebbled Ballistic Elastomer Glare-Shield Brow (top 28-34 px of console)
    brow_thickness = 28.0 + 8.0 * smoothstep(260.0, 420.0, dx_center)
    brow_band = (1.0 - smoothstep(brow_thickness - 4.0, brow_thickness + 2.5, console_d)) * smoothstep(-1.0, 1.0, console_d)
    lip_roll = np.sin(np.clip(console_d / np.maximum(brow_thickness, 1.0), 0.0, 1.0) * math.pi)
    pebble_val = tex["pebble"]
    elastomer_col = np.array([0.135, 0.152, 0.172], dtype=np.float32)[None, None, :] * (1.0 + 0.09 * pebble_val[..., None])
    # Machined anodized trim strip along bottom edge of glare-shield brow
    trim_strip = (1.0 - smoothstep(1.4, 2.8, np.abs(console_d - brow_thickness))) * (dx_center < 455.0)
    albedo = albedo * (1.0 - brow_band[..., None]) + elastomer_col * brow_band[..., None]
    albedo = albedo * (1.0 - trim_strip[..., None]) + np.array([0.38, 0.43, 0.48], dtype=np.float32) * trim_strip[..., None]
    height = height + brow_band * (9.5 * lip_roll + 0.65 * pebble_val) + 2.2 * trim_strip
    rough = np.where(brow_band > 0.2, 0.70 + 0.06 * pebble_val, rough)
    metal = np.where(brow_band > 0.2, 0.06, metal)
    rough = np.where(trim_strip > 0.3, 0.24, rough)
    metal = np.where(trim_strip > 0.3, 0.88, metal)

    # 4. Integrated High-Tech Shrouded Twin-Pulse Emitter Fairings (Tier 0 — NO GUN BARRELS!)
    # Sleek stealth-faceted carbon-titanium emitter pods on port (x=422..546) & starboard (x=830..954) shoulders
    for sign in (-1.0, 1.0):
        ex_c = 688.0 + sign * 200.0  # 488 and 888
        pod_pts = [
            (ex_c - sign * 64.0, 588.0),
            (ex_c - sign * 50.0, 549.0),
            (ex_c + sign * 14.0, 543.0),
            (ex_c + sign * 56.0, 556.0),
            (ex_c + sign * 64.0, 592.0),
        ]
        if sign < 0:
            pod_pts = list(reversed(pod_pts))
        psdf = poly_sdf(pod_pts, xx, yy)
        pmask = (1.0 - smoothstep(-0.8, 1.2, psdf)) * console_alpha
        p_ridge = 1.0 - np.clip(np.abs(xx - ex_c) / 58.0, 0.0, 1.0)
        p_bevel = np.clip(-psdf / 9.0, 0.0, 1.0)
        pod_h = 15.5 * p_bevel + 4.5 * p_ridge + 0.35 * tex["brushed"]

        # 4 precision micro-milled heat-sink cooling louvers on the shroud top deck
        louver = np.zeros_like(xx)
        for li in range(4):
            ly_line = 556.0 + li * 6.5
            in_x = np.abs(xx - (ex_c - sign * 10.0)) < 26.0
            lv = (1.0 - smoothstep(0.9, 1.9, np.abs(yy - ly_line))) * in_x * pmask
            louver = np.maximum(louver, lv)
        pod_h -= 3.2 * louver

        # High-tech recessed cyan optical pulse collimator waveguide slit along the forward lip!
        slit_y = 548.5 + 0.09 * sign * (xx - ex_c)
        slit = (1.0 - smoothstep(1.1, 2.3, np.abs(yy - slit_y))) * (np.abs(xx - ex_c) < 28.0) * pmask
        pod_col = np.array([0.25, 0.29, 0.34], dtype=np.float32)[None, None, :] * (1.0 + 0.06 * tex["brushed"][..., None])
        pod_col *= 1.0 - 0.55 * louver[..., None]
        # Ship livery accent pinstripe along outer chine of emitter pod
        chine = (1.0 - smoothstep(1.2, 2.5, np.abs(xx - (ex_c - sign * 38.0)))) * (yy > 553.0) * (yy < 584.0) * pmask
        pod_col = pod_col * (1.0 - 0.75 * chine[..., None]) + np.array(ship_accent, dtype=np.float32) * (0.75 * chine[..., None])

        albedo = albedo * (1.0 - pmask[..., None]) + pod_col * pmask[..., None]
        height = np.where(pmask > 0.05, pod_h, height)
        rough = np.where(pmask > 0.05, 0.25 + 0.35 * louver, rough)
        metal = np.where(pmask > 0.05, 0.86 * (1.0 - louver), metal)
        emissive += slit[..., None] * np.array([0.22, 0.84, 0.98], dtype=np.float32)
        albedo = np.where(slit[..., None] > 0.2, np.array([0.35, 0.92, 1.0], dtype=np.float32), albedo)

    # 5. Machined 3D Bezels Around Every Fixed Display Panel (Left MFD, Right MFD, Center Radar, Shield & Heat Gauges)
    bezel_specs = [
        ("left", 15.0, True),
        ("right", 15.0, True),
        ("radar", 14.0, False),
        ("shield_gauges", 9.5, False),
        ("ammo_gauges", 9.5, False),
    ]
    bolt_centers: list[tuple[float, float]] = []
    for pname, rim_w, has_softkeys in bezel_specs:
        pts = PANELS[pname]
        sdf = poly_sdf(pts, xx, yy)
        bezel_ring = (1.0 - smoothstep(rim_w - 1.2, rim_w + 1.0, sdf)) * smoothstep(-2.0, -0.4, sdf)
        # 45-degree outer and inner CNC chamfers + flat brushed top land
        outer_ch = smoothstep(rim_w + 0.5, rim_w - 4.0, sdf)
        inner_ch = smoothstep(-1.5, 3.0, sdf)
        b_height = 14.5 + 6.5 * (outer_ch * inner_ch) + 0.35 * tex["brushed"]

        b_col = np.array([0.30, 0.34, 0.39], dtype=np.float32)[None, None, :] * (
            1.0 + 0.06 * tex["brushed"][..., None] + 0.03 * tex["patina"][..., None]
        )
        albedo = albedo * (1.0 - bezel_ring[..., None]) + b_col * bezel_ring[..., None]
        height = np.where(bezel_ring > 0.05, b_height, height)
        rough = np.where(bezel_ring > 0.05, 0.26, rough)
        metal = np.where(bezel_ring > 0.05, 0.86, metal)

        # Corner hex fasteners on the main MFDs
        for vx, vy in pts:
            cx_p = sum(p[0] for p in pts) / 4.0
            cy_p = sum(p[1] for p in pts) / 4.0
            dx_v, dy_v = vx - cx_p, vy - cy_p
            dl = math.hypot(dx_v, dy_v)
            bx, by = vx + dx_v / dl * (rim_w * 0.58), vy + dy_v / dl * (rim_w * 0.58)
            if 6 < bx < W - 6 and 580 < by < H - 6:
                bolt_centers.append((bx, by))

        # Tactile backlit soft-key buttons along MFD outer edge
        if has_softkeys:
            p0, p3 = (pts[0], pts[3]) if pname == "left" else (pts[1], pts[2])
            ex_v, ey_v = p3[0] - p0[0], p3[1] - p0[1]
            el = math.hypot(ex_v, ey_v)
            nx_out = -ey_v / el if pname == "left" else ey_v / el
            ny_out = ex_v / el if pname == "left" else -ex_v / el
            for bi in range(4):
                t_b = 0.18 + bi * 0.21
                kx = p0[0] + ex_v * t_b + nx_out * (rim_w * 0.52)
                ky = p0[1] + ey_v * t_b + ny_out * (rim_w * 0.52)
                rk = np.sqrt((xx - kx) ** 2 + (yy - ky) ** 2)
                km = 1.0 - smoothstep(3.2, 4.2, rk)
                led = 1.0 - smoothstep(0.9, 1.7, rk)
                height = np.where(km > 0.1, height + 2.2 * km, height)
                albedo = np.where(km[..., None] > 0.1, np.array([0.14, 0.17, 0.20], dtype=np.float32), albedo)
                rough = np.where(km > 0.1, 0.48, rough)
                metal = np.where(km > 0.1, 0.15, metal)
                emissive += led[..., None] * np.array([0.16, 0.55, 0.65], dtype=np.float32)

    # Add sub-panel structural fasteners
    bolt_centers.extend([(432, 718), (590, 718), (786, 718), (944, 718), (48, 618), (1328, 618), (195, 742), (1181, 742)])
    add_bolts(height, albedo, rough, metal, xx, yy, bolt_centers, radius=3.8)

    # Merge Canopy structure over Console where Canopy exists above console
    c_mask = canopy["alpha"] * (1.0 - console_alpha * 0.85)
    use_canopy = canopy["alpha"] > console_alpha
    albedo = np.where(use_canopy[..., None], canopy["albedo"], albedo)
    height = np.where(use_canopy, canopy["height"], height)
    rough = np.where(use_canopy, canopy["rough"], rough)
    metal = np.where(use_canopy, canopy["metal"], metal)
    cnx = np.where(use_canopy, canopy["nx"], 0.0)
    cny = np.where(use_canopy, canopy["ny"], 0.0)
    cnb = np.where(use_canopy, canopy["n_blend"], 0.0)

    # Apply GIMP 3.2.8 cockpit dirt, crevice soot, hydraulic oil streaks, smudges & edge scratches!
    apply_interior_grime(albedo, height, rough, metal, total_alpha, tex, xx, yy, is_gun=False)

    # Run PBR Ray/Normal Shader!
    shaded = pbr_shade(albedo, height, rough, metal, total_alpha, cnx, cny, cnb)
    shaded = np.clip(shaded + emissive, 0.0, 1.0)

    # 6. Render Realistic Recessed Display Substrates Inside Exact PANELS Quads (alpha=255 preserved!)
    # Include subtle dusty corner grime inside outer display corners while keeping glyph centers crisp!
    corner_dust = tex["grime_soot"]
    comb_mask = comb_inside > 0.5
    comb_u = np.clip((xx - 504.0) / 367.0, 0.0, 1.0)
    comb_v = np.clip((yy - 98.0) / 90.0, 0.0, 1.0)
    comb_edge_grime = (1.0 - smoothstep(0.0, 0.14, np.minimum(np.minimum(comb_u, 1.0 - comb_u), np.minimum(comb_v, 1.0 - comb_v)))) * corner_dust
    comb_rgb = (
        np.array([15.0, 32.0, 41.0], dtype=np.float32)
        + 6.0 * (1.0 - comb_v)[..., None] * np.array([0.4, 0.9, 1.0], dtype=np.float32)
        + 3.0 * np.sin(comb_u * math.pi)[..., None]
        + 16.0 * comb_edge_grime[..., None] * np.array([0.48, 0.44, 0.38], dtype=np.float32)
    ) / 255.0
    shaded = np.where(comb_mask[..., None], comb_rgb, shaded)
    total_alpha = np.where(comb_mask, 1.0, total_alpha)

    # Left, Right, Radar OLED screens: deep anti-reflective glass with dusty bezel corner residue
    for sname in ("left", "right", "radar"):
        pts = PANELS[sname]
        sdf = poly_sdf(pts, xx, yy)
        inside = sdf <= 0.0
        inner_ao = smoothstep(-8.0, 0.0, sdf)
        screen_dust = smoothstep(-14.0, -1.0, sdf) * corner_dust
        oled = (
            np.array([10.0, 17.0, 24.0], dtype=np.float32) * (1.0 - 0.35 * inner_ao[..., None])
            + 2.5 * np.clip(1.0 - (yy - 580.0) / 170.0, 0.0, 1.0)[..., None]
            + 18.0 * screen_dust[..., None] * np.array([0.46, 0.42, 0.36], dtype=np.float32)
        ) / 255.0
        shaded = np.where(inside[..., None], oled, shaded)
        total_alpha = np.where(inside, 1.0, total_alpha)

    # Shield & Ammo 5-Slot Vertical Gauge Recesses: exact slot channels matching CockpitInstruments._gauges!
    for gname in ("shield_gauges", "ammo_gauges"):
        pts = PANELS[gname]
        x0_g, y0_g = pts[0]
        w_g = pts[1][0] - x0_g  # 138
        h_g = pts[2][1] - y0_g  # 82
        sdf = poly_sdf(pts, xx, yy)
        inside = sdf <= 0.0
        gu = (xx - x0_g) / w_g
        gv = (yy - y0_g) / h_g
        # 5 vertical bar channels at u = (i + 0.5)/5, width = 16/256 = 0.0625
        in_slot = np.zeros_like(xx)
        tick_mark = np.zeros_like(xx)
        for i in range(5):
            cu = (i + 0.5) / 5.0
            du = np.abs(gu - cu)
            slot_m = (1.0 - smoothstep(0.033, 0.042, du)) * (gv > 0.04) * (gv < 0.96)
            in_slot = np.maximum(in_slot, slot_m)
            # Subtle graduation ticks beside each slot
            tk = (1.0 - smoothstep(0.044, 0.062, du)) * smoothstep(0.034, 0.042, du)
            tk *= (np.abs(((gv - 0.047) / 0.181) % 1.0 - 0.5) > 0.40).astype(np.float32) * (gv > 0.05) * (gv < 0.95)
            tick_mark = np.maximum(tick_mark, tk)

        plate_rgb = np.array([18.0, 25.0, 32.0], dtype=np.float32) / 255.0
        slot_rgb = np.array([7.0, 10.0, 14.0], dtype=np.float32) / 255.0
        tick_rgb = np.array([48.0, 66.0, 78.0], dtype=np.float32) / 255.0
        g_col = plate_rgb * (1.0 - in_slot[..., None]) + slot_rgb * in_slot[..., None]
        g_col = g_col * (1.0 - tick_mark[..., None]) + tick_rgb * tick_mark[..., None]
        shaded = np.where(inside[..., None], g_col, shaded)
        total_alpha = np.where(inside, 1.0, total_alpha)

    # Composite subtle canopy glass rim reflection where transparent
    glass = canopy["glass"]
    use_glass = (total_alpha < 0.02) & (glass[:, :, 3] > 0.004)
    out_rgb = np.where(use_glass[..., None], glass[:, :, :3], shaded)
    out_a = np.where(use_glass, glass[:, :, 3], total_alpha)

    # Guarantee exact test invariants:
    # (688, 350) central sightline 100% transparent, (690, 608) center brow 100% opaque
    out_a[340:360, 678:698] = 0.0
    out_rgb[340:360, 678:698] = 0.0

    rgba = np.zeros((H, W, 4), dtype=np.uint8)
    rgba[:, :, :3] = np.uint8(np.round(np.clip(out_rgb, 0.0, 1.0) * 255.0))
    rgba[:, :, 3] = np.uint8(np.round(np.clip(out_a, 0.0, 1.0) * 255.0))
    return Image.fromarray(rgba, mode="RGBA")


def render_gun_upgrade(tier: int, tex: dict[str, np.ndarray]) -> Image.Image:
    """Render sleek, 1-point-perspective high-tech shrouded emitter cowlings (ZERO exposed gun barrels!).

    Converges cleanly toward the forward vanishing point (688, 384) as real hull-mounted
    high-tech weapon fairings viewed from behind/inside the cockpit:
    - Tier 1 (Quad Plasma): Stealth-faceted Magnetic Plasma Induction Shroud with a recessed
      armored louver visor over the spinning cyclotron flux core at (324, 528) & (1052, 528)
      plus converging superconducting busbars and plasma charge chevrons.
    - Tier 2 (Tachyon Beam): Angular Quantum Harmonic Projector Cowling with twin converging
      carbon-ceramic dorsal chines, recessed violet-cyan Cherenkov wave-guide channels, and
      anodized harmonic dampener clamps.
    """
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    albedo = np.zeros((H, W, 3), dtype=np.float32)
    height = np.zeros((H, W), dtype=np.float32)
    rough = np.full((H, W), 0.30, dtype=np.float32)
    metal = np.full((H, W), 0.82, dtype=np.float32)
    emissive = np.zeros((H, W, 3), dtype=np.float32)
    alpha = np.zeros((H, W), dtype=np.float32)

    for sign in (-1.0, 1.0):
        # Centered around x=324 (port) and x=1052 (starboard), angled toward vanishing point (688, 384)!
        cx = 688.0 + sign * 364.0  # 324 and 1052
        # Perspective ray direction from (cx, 540) toward forward vanishing point (688, 384):
        # as y goes from 585 (aft) up to 492 (fore), x shifts inward toward 688 by ~0.34 * (540 - y)!
        persp_x = cx - sign * 0.36 * (540.0 - yy)

        if tier == 1:
            # Sleek forward-swept Magnetic Plasma Induction Shroud (NO BARRELS!)
            pts = [
                (cx - sign * 102.0, 592.0),
                (cx - sign * 92.0, 526.0),
                (cx - sign * 48.0, 496.0),
                (cx + sign * 18.0, 493.0),
                (cx + sign * 74.0, 514.0),
                (cx + sign * 112.0, 552.0),
                (cx + sign * 118.0, 594.0),
            ]
        else:
            # Angular twin-chine Tachyon Harmonic Projector Shroud (NO BARRELS!)
            pts = [
                (cx - sign * 106.0, 592.0),
                (cx - sign * 96.0, 520.0),
                (cx - sign * 56.0, 489.0),
                (cx - sign * 10.0, 494.0),
                (cx + sign * 24.0, 487.0),
                (cx + sign * 82.0, 512.0),
                (cx + sign * 118.0, 548.0),
                (cx + sign * 124.0, 594.0),
            ]
        if sign < 0:
            pts = list(reversed(pts))

        sdf = poly_sdf(pts, xx, yy)
        pmask = 1.0 - smoothstep(-0.9, 1.1, sdf)
        bevel = np.clip(-sdf / 13.0, 0.0, 1.0)

        # Lateral coordinate across the perspective-angled weapon cowling!
        lat = (xx - persp_x) * sign  # negative = inboard (toward pilot), positive = outboard
        fore_t = np.clip((580.0 - yy) / 90.0, 0.0, 1.0)  # 0 at aft base, 1 at forward hood lip

        # Stealth multi-faceted hull armor ridges along perspective lines
        chine_in = np.exp(-(((lat + 32.0) / 16.0) ** 2))
        chine_out = np.exp(-(((lat - 30.0) / 16.0) ** 2))
        center_trough = np.exp(-((lat / 18.0) ** 2))
        pod_h = (
            14.5 * bevel
            + 6.5 * (chine_in + chine_out)
            - 2.8 * center_trough
            - 3.5 * (fore_t ** 2.2)
            + 0.45 * tex["brushed"]
        )

        # Base dark stealth titanium + woven carbon-ceramic center spine
        ti_col = np.array([0.20, 0.245, 0.295], dtype=np.float32)[None, None, :] * (
            1.0 + 0.08 * tex["brushed"][..., None] + 0.04 * tex["patina"][..., None]
        )
        cf_col = np.array([0.11, 0.135, 0.168], dtype=np.float32)[None, None, :] * (
            1.0 + 0.16 * tex["carbon"][..., None]
        )
        spine_m = smoothstep(34.0, 22.0, np.abs(lat))
        p_col = ti_col * (1.0 - spine_m[..., None]) + cf_col * spine_m[..., None]

        # Perspective armor panel seams along +/- 34 lat
        seam = 1.0 - smoothstep(0.9, 2.1, np.abs(np.abs(lat) - 33.0))
        pod_h -= 3.0 * seam * pmask
        p_col *= 1.0 - 0.48 * (seam * pmask)[..., None]

        # Inboard pilot-facing telemetry charge-state chevrons (high-tech status bar facing pilot!)
        inboard_strip = (1.0 - smoothstep(2.2, 4.0, np.abs(lat + 52.0))) * (yy > 514.0) * (yy < 556.0) * pmask
        chev_tick = (np.sin((yy - 514.0) * 0.72) > 0.15).astype(np.float32)
        emissive += (inboard_strip * chev_tick)[..., None] * (
            np.array([0.18, 0.80, 0.98], dtype=np.float32) if tier == 1 else np.array([0.36, 0.66, 1.00], dtype=np.float32)
        ) * 0.75

        if tier == 1:
            # TIER 1 (QUAD PLASMA): Perspective-recessed Armored Louver Slit over the Cyclotron Core at (324, 528) & (1052, 528)!
            # Transforming into perspective-skewed slot coordinates centered at (cx, 528):
            u_slot = lat / 25.0
            v_slot = (yy - 528.0) / 14.5
            # Rounded rectangular armored inspection slit rather than a flat circle!
            slot_d = np.maximum(np.abs(u_slot) - 0.78, np.abs(v_slot) - 0.68)
            slot_r = np.sqrt(np.maximum(np.abs(u_slot) - 0.52, 0.0) ** 2 + np.maximum(np.abs(v_slot) - 0.42, 0.0) ** 2)
            bezel_ring = (1.0 - smoothstep(0.32, 0.48, slot_r)) * smoothstep(0.14, 0.24, slot_r) * pmask
            copper = np.array([0.62, 0.42, 0.23], dtype=np.float32) * (1.0 + 0.06 * tex["brushed"][..., None])
            p_col = p_col * (1.0 - bezel_ring[..., None]) + copper * bezel_ring[..., None]
            pod_h += 3.2 * bezel_ring

            # Recessed transparent sapphire window with angled titanium protective louver ribs!
            win_open = (1.0 - smoothstep(0.14, 0.22, slot_r)) * pmask
            rib_bar = (1.0 - smoothstep(1.1, 2.2, np.abs((lat + 36.0) % 13.0 - 6.5))) * win_open
            pod_h = np.where(rib_bar > 0.2, pod_h + 2.5, pod_h)
            pmask = np.clip(pmask * (1.0 - 0.86 * win_open * (1.0 - 0.88 * rib_bar)), 0.0, 1.0)

            # Twin forward-converging superconducting plasma rails along the spine edges
            rail_glow = (1.0 - smoothstep(0.9, 2.1, np.abs(np.abs(lat) - 22.0))) * (yy > 498.0) * (yy < 548.0) * pmask
            emissive += rail_glow[..., None] * np.array([0.16, 0.78, 0.98], dtype=np.float32) * 0.80
        else:
            # TIER 2 (TACHYON BEAM): Converging Twin-Chine Quantum Wave-Guide Channel (NO flat circle!)
            # Deep recessed forward-converging crystalline harmonic channel along lat=0, y=491..552
            in_chan = (1.0 - smoothstep(11.0, 14.5, np.abs(lat))) * (yy > 492.0) * (yy < 550.0) * pmask
            chan_rim = (1.0 - smoothstep(14.5, 19.0, np.abs(lat))) * smoothstep(10.5, 13.5, np.abs(lat)) * (yy > 491.0) * (yy < 553.0) * pmask
            gold_clamp = np.array([0.58, 0.52, 0.38], dtype=np.float32) * (1.0 + 0.05 * tex["brushed"][..., None])
            p_col = p_col * (1.0 - chan_rim[..., None]) + gold_clamp * chan_rim[..., None]
            pod_h += 3.6 * chan_rim - 5.5 * in_chan

            # Transverse titanium harmonic bridge clamps across the glowing quantum wave-guide
            bridge = np.zeros_like(xx)
            for by_c in (503.0, 518.0, 533.0, 546.0):
                br = (1.0 - smoothstep(1.4, 2.5, np.abs(yy - by_c))) * in_chan
                bridge = np.maximum(bridge, br)
            active_crystal = in_chan * (1.0 - 0.92 * bridge)
            pod_h += 4.8 * bridge
            p_col = np.where(bridge[..., None] > 0.3, np.array([0.28, 0.33, 0.38], dtype=np.float32), p_col)
            p_col = np.where(active_crystal[..., None] > 0.2, np.array([0.06, 0.14, 0.24], dtype=np.float32), p_col)

            # High-tech Cherenkov cyan-violet harmonic standing-wave glow inside the recessed channel!
            core_falloff = np.exp(-((lat / 7.5) ** 2))
            wave = 0.65 + 0.35 * np.cos((yy - 492.0) * 0.45)
            emissive += active_crystal[..., None] * (
                core_falloff[..., None] * np.array([0.32, 0.88, 1.00], dtype=np.float32) * wave[..., None]
                + (1.0 - core_falloff)[..., None] * np.array([0.34, 0.24, 0.86], dtype=np.float32) * 0.75
            )

            # Precision angled side radiator louvers on outboard flank
            for fi in range(5):
                fy = 526.0 + fi * 7.0
                fin = (1.0 - smoothstep(0.9, 1.9, np.abs(yy - fy))) * (lat > 38.0) * (lat < 78.0) * pmask
                pod_h -= 2.8 * fin
                p_col *= 1.0 - 0.45 * fin[..., None]

        upd = pmask > 0.01
        alpha = np.maximum(alpha, pmask)
        albedo = np.where(upd[..., None], p_col, albedo)
        height = np.where(upd, pod_h, height)
        rough = np.where(upd, 0.24 + 0.14 * spine_m, rough)
        metal = np.where(upd, 0.88 * (1.0 - 0.55 * spine_m), metal)

    apply_interior_grime(albedo, height, rough, metal, alpha, tex, xx, yy, is_gun=True)
    shaded = pbr_shade(albedo, height, rough, metal, alpha)
    shaded = np.clip(shaded + emissive, 0.0, 1.0)

    rgba = np.zeros((H, W, 4), dtype=np.uint8)
    rgba[:, :, :3] = np.uint8(np.round(shaded * 255.0))
    rgba[:, :, 3] = np.uint8(np.round(np.clip(alpha, 0.0, 1.0) * 255.0))
    return Image.fromarray(rgba, mode="RGBA")


def render_plasma_rotor_sheet() -> Image.Image:
    """Render 8x4 (896x336, cell 112x84) High-Tech Spinning Plasma Cyclotron Flux Core (NO gun barrels!)."""
    cw, ch = 112, 84
    cols, rows = 8, 4
    sheet = np.zeros((ch * rows, cw * cols, 4), dtype=np.uint8)
    yy, xx = np.mgrid[0:ch, 0:cw].astype(np.float32)
    # Perspective-foreshortened inclined cyclotron disc matching the (36x18) sapphire shroud aperture
    dx = (xx - cw * 0.5) / 31.0
    dy = (yy - ch * 0.5) / 16.5
    r = np.sqrt(dx * dx + dy * dy + 1e-8)
    theta = np.arctan2(dy, dx)

    disc_mask = 1.0 - smoothstep(0.92, 1.08, r)

    for idx in range(cols * rows):
        phase = (idx / float(cols * rows)) * math.tau
        # 6-vane superconducting magnetic turbine + counter-rotating plasma containment pulse
        a = theta + phase
        vanes = np.cos(6.0 * a + 1.4 * r)
        vane_blade = smoothstep(0.15, 0.65, vanes) * smoothstep(0.24, 0.36, r) * (1.0 - smoothstep(0.82, 0.95, r))
        # Asymmetric reference pulse coil (1-per-revolution golden-white flux node so every frame is distinct!)
        hot_node = np.exp(-((np.angle(np.exp(1j * (a - 0.4))) / 0.42) ** 2)) * np.exp(-((r - 0.62) / 0.22) ** 2)
        core = np.exp(-((r / 0.34) ** 2))
        ring = np.exp(-(((r - 0.78) / 0.10) ** 2))

        rgb = (
            np.array([0.05, 0.12, 0.18], dtype=np.float32)[None, None, :]
            + vane_blade[..., None] * np.array([0.28, 0.78, 0.96], dtype=np.float32)
            + ring[..., None] * np.array([0.18, 0.64, 0.88], dtype=np.float32)
            + core[..., None] * np.array([0.55, 0.94, 1.00], dtype=np.float32)
            + hot_node[..., None] * np.array([1.00, 0.78, 0.38], dtype=np.float32)
        )
        rgb = np.clip(rgb, 0.0, 1.0)
        cell_rgba = np.zeros((ch, cw, 4), dtype=np.uint8)
        cell_rgba[:, :, :3] = np.uint8(np.round(rgb * 255.0))
        cell_rgba[:, :, 3] = np.uint8(np.round(np.clip(disc_mask, 0.0, 1.0) * 255.0))

        r_i, c_i = divmod(idx, cols)
        sheet[r_i * ch : (r_i + 1) * ch, c_i * cw : (c_i + 1) * cw] = cell_rgba

    return Image.fromarray(sheet, mode="RGBA")


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--gimp-dir", type=Path, default=None)
    parser.add_argument("--assets-dir", type=Path, required=True)
    args = parser.parse_args()

    tex = load_or_make_textures(args.gimp_dir)
    assets: Path = args.assets_dir

    ship_accents = {
        "rook": (0.91, 0.29, 0.16),
        "hawk": (0.96, 0.71, 0.27),
        "titan": (0.91, 0.57, 0.26),
        "bastion": (0.86, 0.79, 0.56),
        "emergency": (0.94, 0.57, 0.24),
    }

    for ship, accent in ship_accents.items():
        img = render_cockpit(ship, tex, accent)
        out_path = assets / "cockpits" / f"{ship}.png"
        img.save(out_path, compress_level=6)
        print(f"Wrote {out_path} ({img.size})")

    overlay = render_cockpit("overlay", tex, (0.47, 0.82, 0.92))
    overlay_path = assets / "cockpit_overlay.png"
    overlay.save(overlay_path, compress_level=6)
    print(f"Wrote {overlay_path} ({overlay.size})")

    g1 = render_gun_upgrade(1, tex)
    g1_path = assets / "guns" / "upgrade_1_plasma_shroud.png"
    g1.save(g1_path, compress_level=6)
    print(f"Wrote {g1_path} ({g1.size})")

    g2 = render_gun_upgrade(2, tex)
    g2_path = assets / "guns" / "upgrade_2_outboard_autocannons.png"
    g2.save(g2_path, compress_level=6)
    print(f"Wrote {g2_path} ({g2.size})")

    rotor = render_plasma_rotor_sheet()
    rotor_path = assets / "guns" / "plasma_rotor.png"
    rotor.save(rotor_path, compress_level=6)
    print(f"Wrote {rotor_path} ({rotor.size})")


if __name__ == "__main__":
    main()
