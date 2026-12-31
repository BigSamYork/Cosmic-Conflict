"""Generate high-resolution (2048x1536, 512px/tile) photorealistic Nebula-Silk,
Iridescent Violet-Orchid Organic Skin, Starlight-Cyan Bioluminescence & Pulsar-Knot Filigree
PBR atlas for Voyager #19 Irisa ("The Nebula Weaver").

Team 3 — Studio Vespera (Clara Lindqvist):
"Irisa knots the patterns of distant pulsars into her veils."

Produces:
  tools/sunday/textures/v19_albedo.png  (sRGB base color with cosmic stardust & GIMP 3.2 look-dev pass)
  tools/sunday/textures/v19_normal.png  (OpenGL tangent-space normal map — silk gauze, brocade, hammered gold, skin)
  tools/sunday/textures/v19_orm.png     (R=AO, G=Roughness, B=Metallic)

Blends seamless Nano Banana PBR tiles:
  textures/nano_banana/pbr_wool_twill.png      (fine nebula-silk gauze & woven velvet micro-weave)
  textures/nano_banana/pbr_hammered_brass.png  (burnished pulsar-gold knotwork & filigree clasps)

Atlas layout (Blender bottom-to-top before PNG flip -> glTF V=0..1):
  Row 0 (bottom of PNG, V=0/3..1/3):
    0  = NEBULA_SILK     : Translucent-look violet-indigo & pearlescent-orchid draped nebula-silk with pulsar knotwork
    1  = BODICE_VELVET   : Deep velvety midnight-violet & royal-indigo nebula-silk brocade with golden-cyan pulsar embroidery
    2  = PULSAR_GOLD     : Burnished champagne-gold & iridescent rose-brass pulsar knotwork filigree (Nano Banana brass)
    3  = IRISA_VISAGE    : Velvety violet-lavender & pearlescent-orchid astral visage skin (front u=0.75 luminous pearl-lilac!)
  Row 1 (middle of PNG, V=1/3..2/3):
    4  = STARLIGHT_GLOW  : EMISSIVE Slot 1 — Radiant starlight-cyan & pearlescent-white bioluminescence (Gaze, antenna orbs, knots)
    5  = COSMIC_SKIN     : Luminous nebula-kissed violet-indigo & cyan-magenta stardust organic skin
    6  = ORCHID_SILK     : Deep velvety royal plum-indigo & shadowed twilight-violet satin (soft nebula-silk slippers & accents)
    7  = VEIL_GOSSAMER   : Ethereal opalescent pearlescent-cyan -> lavender -> orchid-pink stardust veil & drifting ribbon silk
  Row 2 (top of PNG, V=2/3..3/3):
    8  = PEARL_ORCHID    : Soft luminous pearlescent lilac-orchid sheen (sculpted lips, pointed ears, delicate weaver hands)
    9  = SLEEVE_GRADIENT : Seamless vertical gradient starlight-cyan mist (v=0 cuff) -> orchid-violet -> indigo nebula-silk (v=1)
   10  = VEIL_LINING     : Deep twilight-amethyst silk inner lining embroidered with golden-cyan pulsar constellation knots
   11  = ANTENNA_GRADIENT: Silky vertical gradient velvety violet-indigo root (v=0) -> lavender -> luminous starlight-cyan tip (v=1)
"""
from math import cos, pi, sin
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


def _rgb(hexcode):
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


def _height_to_normal(height, strength=2.4):
    dx = (np.roll(height, -1, axis=1) - np.roll(height, 1, axis=1)) * 0.5 * strength
    dy = (np.roll(height, -1, axis=0) - np.roll(height, 1, axis=0)) * 0.5 * strength
    nx, ny, nz = -dx, -dy, np.ones_like(height)
    inv = 1.0 / np.sqrt(nx * nx + ny * ny + nz * nz + 1e-8)
    return np.dstack((nx * inv * 0.5 + 0.5, ny * inv * 0.5 + 0.5, nz * inv * 0.5 + 0.5))


def _load_nano_luma(name, n=TILE):
    """Load a seamless Nano Banana PBR tile as zero-mean normalized luminance detail in [-1, 1]."""
    p = NANO_DIR / name
    if not p.is_file():
        return None
    im = Image.open(p).convert("RGB").resize((n, n), Image.Resampling.LANCZOS)
    arr = np.asarray(im, dtype=np.float64) / 255.0
    luma = 0.299 * arr[:, :, 0] + 0.587 * arr[:, :, 1] + 0.114 * arr[:, :, 2]
    low = _blur_wrap(luma, 16.0)
    detail = luma - low
    std = float(np.std(detail))
    return np.clip(detail / max(std * 2.4, 1e-5), -1.0, 1.0)


def _front_mask(u, width=0.26):
    """Smooth periodic Gaussian mask peaking at u=0.75 (exact -Y Front in Sculpt.rings())."""
    du = ((u - 0.75 + 0.5) % 1.0) - 0.5
    return np.exp(-((du / width) ** 2))


def _stardust_field(rng, n, count=190, max_r=2):
    """Scattered soft cosmic stardust points & pulsar micro-glints."""
    dust = np.zeros((n, n), dtype=np.float64)
    for _ in range(count):
        sx = int(rng.integers(4, n - 4))
        sy = int(rng.integers(4, n - 4))
        sr = 1 if rng.random() < 0.78 else max_r
        sa = float(rng.uniform(0.22, 0.88))
        cv2.circle(dust, (sx, sy), sr, sa, -1, lineType=cv2.LINE_AA)
    return np.clip(_blur_wrap(dust, 0.65), 0.0, 1.0)


def _pulsar_knot_pattern(n, u, v, scale=2):
    """Seamless woven pulsar-constellation knotwork rings & interlaced starlight threads."""
    emb = np.zeros((n, n), dtype=np.float64)
    nodes = []
    step = 1.0 / float(scale)
    for iy in range(scale):
        for ix in range(scale):
            cx_f = (ix + 0.5) * step
            cy_f = (iy + 0.5) * step
            nodes.append((cx_f, cy_f, 0.28 * step))
            nodes.append(((ix + 0.0) * step, (iy + 0.0) * step, 0.18 * step))

    for cx_f, cy_f, rad_f in nodes:
        for ox in (-1, 0, 1):
            for oy in (-1, 0, 1):
                cx = round((cx_f + ox) * n)
                cy = round((cy_f + oy) * n)
                r = max(4, round(rad_f * n))
                if -r - 8 <= cx <= n + r + 8 and -r - 8 <= cy <= n + r + 8:
                    cv2.circle(emb, (cx, cy), r, 0.62, thickness=2, lineType=cv2.LINE_AA)
                    cv2.circle(emb, (cx, cy), max(3, round(r * 0.56)), 0.38, thickness=1, lineType=cv2.LINE_AA)
                    cv2.circle(emb, (cx, cy), 3, 0.92, -1, lineType=cv2.LINE_AA)
                    # Four cardinal pulsar beams radiating gently from each knot
                    for ang in (0.0, pi * 0.5, pi, pi * 1.5):
                        px1 = round(cx + r * 0.68 * cos(ang))
                        py1 = round(cy + r * 0.68 * sin(ang))
                        px2 = round(cx + r * 1.24 * cos(ang))
                        py2 = round(cy + r * 1.24 * sin(ang))
                        cv2.line(emb, (px1, py1), (px2, py2), 0.54, thickness=1, lineType=cv2.LINE_AA)

    # Interlaced curved wave threads connecting pulsar knots
    wave_a = np.exp(-((np.sin(pi * (u * scale * 2.0 + 0.25 * np.sin(tau_f(v * scale)))) / 0.065) ** 2)) * 0.34
    wave_b = np.exp(-((np.sin(pi * (v * scale * 2.0 - 0.25 * np.sin(tau_f(u * scale)))) / 0.065) ** 2)) * 0.28
    emb = _blur_wrap(emb, 0.60)
    return np.clip(emb + wave_a + wave_b, 0.0, 1.0)


def tau_f(x):
    return 2.0 * pi * x


def _nebula_streams(rng, n, u, v, freq=3.0, sharpness=0.17):
    """Organic swirling cosmic nebula currents & soft bioluminescent starlight filaments."""
    w1 = _tile_noise(rng, n, (2, 4, 8))
    w2 = _tile_noise(rng, n, (6, 12, 22))
    s_a = np.sin(2.0 * pi * (u * freq + 0.38 * w1) + 1.5 * np.sin(2.0 * pi * v * 2.0 + 0.65 * w2))
    s_b = np.sin(2.0 * pi * (v * (freq * 0.8) - 0.32 * w1) + 1.2 * np.cos(2.0 * pi * u * 2.0))
    va = np.exp(-((s_a / sharpness) ** 2))
    vb = np.exp(-((s_b / (sharpness * 1.25)) ** 2)) * 0.65
    spark = np.clip(0.45 + 0.55 * w2, 0.0, 1.0)
    return np.clip((va + vb * 0.55) * spark, 0.0, 1.0)


def _make_tile(tile_id, wool_detail, brass_detail, n=TILE):
    rng = np.random.default_rng(19700 + tile_id * 503 + 19)
    y, x = np.mgrid[0:n, 0:n]
    u = x / float(n)
    v = y / float(n)

    macro = _tile_noise(rng, n, (2, 4, 8))
    med = _tile_noise(rng, n, (8, 16, 32))
    fine = _blur_wrap(rng.normal(0.0, 1.0, (n, n)), 0.85)
    micro = _blur_wrap(rng.normal(0.0, 1.0, (n, n)), 0.40)

    if tile_id == 0:
        # HERO Tile 0: NEBULA_SILK — Draped Violet-Indigo & Pearlescent-Orchid Nebula Silk with Pulsar Knotwork
        deep_indigo = _rgb("362d68")
        violet_mid = _rgb("584594")
        orchid_sheen = _rgb("9c6dc0")
        cyan_mist = _rgb("78dce8")
        gold_thread = _rgb("e2c490")

        weave = (
            0.5 * np.sin(2.0 * pi * (u * 84.0 + v * 20.0))
            + 0.5 * np.sin(2.0 * pi * (v * 84.0 - u * 20.0))
        )
        if wool_detail is not None:
            weave = 0.34 * weave + 0.66 * wool_detail

        drape = 0.52 * np.sin(2.0 * pi * (u * 4.0 + 0.24 * macro) + 0.7 * v) + 0.48 * macro
        irid = 0.5 + 0.5 * np.sin(2.0 * pi * (u * 1.5 + v * 1.5 + 0.30 * macro))
        knot = _pulsar_knot_pattern(n, u, v, scale=2) * 0.58
        dust = _stardust_field(rng, n, count=195)

        t_hem = np.clip(1.0 - v * 1.25, 0.0, 1.0) ** 1.35
        color = deep_indigo * (1.0 - 0.58 * irid[..., None]) + violet_mid * (0.58 * irid[..., None])
        orch_m = np.clip(0.42 * t_hem + 0.22 * (0.5 + 0.5 * drape), 0.0, 0.62)
        color = color * (1.0 - orch_m[..., None]) + orchid_sheen * orch_m[..., None]
        cyan_m = np.clip(0.26 * np.exp(-(((v - 0.10) / 0.14) ** 2)) + 0.14 * (0.5 + 0.5 * med), 0.0, 0.38)
        color = color * (1.0 - cyan_m[..., None]) + cyan_mist * cyan_m[..., None]
        color = color * (0.96 + 0.045 * weave[..., None])

        # Golden-cyan pulsar knot embroidery + twinkling cosmic stardust
        knot_col = 0.62 * gold_thread + 0.38 * cyan_mist
        color = color * (1.0 - 0.64 * knot[..., None]) + knot_col * (0.64 * knot[..., None])
        color = color * (1.0 - 0.58 * dust[..., None]) + _rgb("dff6ff") * (0.58 * dust[..., None])

        height = np.clip(0.48 + 0.10 * drape + 0.085 * weave + 0.22 * knot + 0.05 * dust + 0.015 * fine, 0.0, 1.0)
        ao = np.clip(0.95 + 0.05 * drape + 0.02 * weave, 0.78, 1.0)
        color = np.clip(color * ao[..., None], 0.0, 1.0)
        rough = np.clip(0.56 - 0.18 * knot - 0.08 * t_hem + 0.05 * np.abs(med) - 0.03 * weave, 0.22, 0.74)
        metal = np.clip(0.06 + 0.52 * knot + 0.22 * dust, 0.03, 0.72)
        nstr = 2.4

    elif tile_id == 1:
        # HERO Tile 1: BODICE_VELVET — Deep Midnight-Violet & Royal-Indigo Nebula Bodice Brocade
        midnight = _rgb("231e4c")
        royal_vio = _rgb("42337c")
        plum_orchid = _rgb("7950a4")
        pulsar_cyan = _rgb("76e6f6")
        pulsar_gold = _rgb("e6c88e")

        weave = (
            0.5 * np.sin(2.0 * pi * (u * 92.0 + v * 24.0))
            + 0.5 * np.sin(2.0 * pi * (v * 92.0 - u * 24.0))
        )
        if wool_detail is not None:
            weave = 0.34 * weave + 0.66 * wool_detail

        streams = _nebula_streams(rng, n, u, v, freq=3.0, sharpness=0.15)
        knot = _pulsar_knot_pattern(n, u, v, scale=3) * 0.45
        dust = _stardust_field(rng, n, count=170)

        m_soft = 0.5 + 0.5 * macro
        color = midnight * (1.0 - 0.62 * m_soft[..., None]) + royal_vio * (0.62 * m_soft[..., None])
        color = color * (1.0 - 0.32 * streams[..., None]) + plum_orchid * (0.32 * streams[..., None])
        color = color * (1.0 - 0.22 * (streams * (0.5 + 0.5 * med))[..., None]) + pulsar_cyan * (0.22 * streams * (0.5 + 0.5 * med))[..., None]
        color = color * (0.96 + 0.042 * weave[..., None])

        emb_col = 0.70 * pulsar_gold + 0.30 * pulsar_cyan
        color = color * (1.0 - 0.58 * knot[..., None]) + emb_col * (0.58 * knot[..., None])
        color = color * (1.0 - 0.50 * dust[..., None]) + _rgb("d6f4ff") * (0.50 * dust[..., None])

        height = np.clip(0.50 + 0.08 * weave + 0.20 * knot + 0.06 * streams + 0.02 * fine, 0.0, 1.0)
        ao = np.clip(0.95 + 0.04 * macro + 0.02 * weave, 0.80, 1.0)
        color = np.clip(color * ao[..., None], 0.0, 1.0)
        rough = np.clip(0.62 - 0.28 * knot - 0.08 * streams + 0.04 * np.abs(med), 0.22, 0.78)
        metal = np.clip(0.05 + 0.62 * knot + 0.16 * dust, 0.03, 0.78)
        nstr = 2.6

    elif tile_id == 2:
        # HERO Tile 2: PULSAR_GOLD — Burnished Champagne-Gold & Starlight Brass Pulsar Knotwork (Nano Banana brass!)
        gold_hi = _rgb("fff0c8")
        gold_mid = _rgb("dfb97e")
        orchid_brass = _rgb("b896b8")
        patina = _rgb("78646e")

        streak = _blur_wrap(rng.normal(0.0, 1.0, (n, 1)) * np.ones((1, n)), 1.0)
        brush = 0.45 * streak * 0.24 + 0.55 * np.sin(2.0 * pi * (v * 96.0 + 0.06 * macro)) * 0.18
        hammer = brass_detail if brass_detail is not None else (0.5 * macro + 0.5 * med)
        pat_m = np.clip(-hammer * 0.28 + 0.14 * med, 0.0, 0.36)
        hi_m = np.clip(0.36 * np.clip(hammer, 0.0, 1.0) + 0.22 * (0.5 + 0.5 * brush), 0.0, 0.58)
        orch_m = np.clip(0.22 * (0.5 + 0.5 * np.sin(2.0 * pi * (u * 2.0 - v * 2.0 + 0.2 * macro))), 0.0, 0.26)

        color = gold_mid * (1.0 - orch_m[..., None]) + orchid_brass * orch_m[..., None]
        color = color * (1.0 - hi_m[..., None]) + gold_hi * hi_m[..., None]
        color = color * (1.0 - pat_m[..., None]) + patina * pat_m[..., None]

        height = np.clip(0.54 + 0.14 * hammer + 0.06 * brush + 0.03 * macro + 0.01 * micro, 0.0, 1.0)
        ao = np.clip(0.97 - 0.10 * pat_m + 0.04 * hammer, 0.78, 1.0)
        color = np.clip(color * ao[..., None], 0.0, 1.0)
        rough = np.clip(0.24 + 0.12 * pat_m - 0.05 * hammer + 0.02 * np.abs(brush), 0.14, 0.46)
        metal = np.clip(0.88 - 0.14 * pat_m, 0.66, 0.96)
        nstr = 2.6

    elif tile_id == 3:
        # HERO Tile 3: IRISA_VISAGE — Velvety Matte-Satin Violet-Lavender & Pearlescent-Orchid Astral Face (EXACT 19.jpg!!)
        # Front (u=0.75) glows soft silky pearlescent-lilac -> velvety violet-indigo temples/sides/back (ZERO plastic glare!)
        pearl_hi = _rgb("cbc8f0")
        star_cyan = _rgb("98d8ec")
        lav_face = _rgb("9480c8")
        violet_side = _rgb("725ca8")
        indigo_back = _rgb("584490")
        orchid_blush = _rgb("ad7cc2")

        pore = _blur_wrap(rng.normal(0.0, 1.0, (n, n)), 0.58)
        fm = _front_mask(u, width=0.26)
        fm_wide = _front_mask(u, width=0.40)
        brow_glow = np.exp(-(((v - 0.64) / 0.24) ** 2)) * _front_mask(u, width=0.14)
        cheek_orch = (
            np.exp(-((((((u - 0.63 + 0.5) % 1.0) - 0.5)) / 0.085) ** 2))
            + np.exp(-((((((u - 0.87 + 0.5) % 1.0) - 0.5)) / 0.085) ** 2))
        ) * np.exp(-(((v - 0.45) / 0.20) ** 2))

        color = indigo_back * (1.0 - fm_wide[..., None]) + violet_side * fm_wide[..., None]
        color = color * (1.0 - fm[..., None]) + lav_face * fm[..., None]
        color = color * (1.0 - 0.34 * brow_glow[..., None]) + pearl_hi * (0.34 * brow_glow[..., None])
        color = color * (1.0 - 0.18 * brow_glow[..., None]) + star_cyan * (0.18 * brow_glow[..., None])
        color = color * (1.0 - 0.24 * cheek_orch[..., None]) + orchid_blush * (0.24 * cheek_orch[..., None])

        # Subtle ethereal brow-temple stardust freckles like 19.jpg!
        freck = _stardust_field(rng, n, count=70, max_r=1) * fm * np.exp(-(((v - 0.68) / 0.22) ** 2))
        color = color * (1.0 - 0.38 * freck[..., None]) + _rgb("daf8ff") * (0.38 * freck[..., None])
        color = color * (0.985 + 0.022 * macro[..., None])

        height = np.clip(0.52 + 0.018 * macro + 0.012 * med + 0.008 * pore, 0.0, 1.0)
        ao = np.clip(0.99 - 0.025 * (1.0 - fm), 0.93, 1.0)
        color = np.clip(color * ao[..., None], 0.0, 1.0)
        # Soft velvety matte-satin skin roughness (ZERO plastic glare!)
        rough = np.clip(0.60 + 0.05 * np.abs(med) - 0.04 * brow_glow + 0.015 * np.abs(pore), 0.52, 0.70)
        metal = np.full((n, n), 0.01, dtype=np.float64)
        nstr = 0.70

    elif tile_id == 4:
        # HERO Tile 4 (EMISSIVE Slot 1): STARLIGHT_GLOW — Luminous Starlight-Cyan & Pearlescent-White Bioluminescence!
        core_white = _rgb("f4ffff")
        star_cyan = _rgb("8ef2ff")
        soft_lilac = _rgb("d4c4ff")

        pulse = np.exp(-((np.sin(pi * (v * 2.0 + 0.12 * macro))) / 0.62) ** 2)
        cell = 0.5 + 0.5 * med
        color = star_cyan * (1.0 - 0.26 * (1.0 - cell)[..., None]) + soft_lilac * (0.26 * (1.0 - cell)[..., None])
        color = color * (1.0 - 0.68 * pulse[..., None]) + core_white * (0.68 * pulse[..., None])

        height = np.clip(0.50 + 0.04 * pulse + 0.02 * med, 0.0, 1.0)
        ao = np.ones((n, n), dtype=np.float64)
        rough = np.full((n, n), 0.15, dtype=np.float64)
        metal = np.full((n, n), 0.04, dtype=np.float64)
        nstr = 0.7

    elif tile_id == 5:
        # HERO Tile 5: COSMIC_SKIN — Luminous Nebula-Kissed Violet-Indigo & Cyan-Magenta Stardust Skin (EXACT 19.jpg!)
        indigo_deep = _rgb("54438e")
        violet_mid = _rgb("7860b6")
        cyan_nebula = _rgb("74dce8")
        magenta_nebula = _rgb("d08ad8")
        star_hi = _rgb("e6f8ff")

        streams = _nebula_streams(rng, n, u, v, freq=3.2, sharpness=0.16)
        dust = _stardust_field(rng, n, count=155, max_r=1)
        fm = _front_mask(u, width=0.30)

        m_soft = 0.5 + 0.5 * macro
        color = indigo_deep * (1.0 - 0.55 * m_soft[..., None]) + violet_mid * (0.55 * m_soft[..., None])
        cyan_m = np.clip(0.45 * streams * (0.45 + 0.55 * fm), 0.0, 0.55)
        mag_m = np.clip(0.36 * (0.5 + 0.5 * np.sin(2.0 * pi * (u * 2.0 - v * 2.0 + 0.30 * macro))) * (0.35 + 0.65 * streams), 0.0, 0.42)
        color = color * (1.0 - cyan_m[..., None]) + cyan_nebula * cyan_m[..., None]
        color = color * (1.0 - mag_m[..., None]) + magenta_nebula * mag_m[..., None]
        color = color * (1.0 - 0.48 * dust[..., None]) + star_hi * (0.48 * dust[..., None])

        height = np.clip(0.52 + 0.04 * macro + 0.04 * streams + 0.015 * med + 0.01 * fine, 0.0, 1.0)
        ao = np.clip(0.98 - 0.04 * (1.0 - fm), 0.88, 1.0)
        color = np.clip(color * ao[..., None], 0.0, 1.0)
        rough = np.clip(0.40 - 0.08 * cyan_m + 0.05 * np.abs(med), 0.26, 0.52)
        metal = np.clip(0.05 + 0.14 * dust + 0.08 * cyan_m, 0.03, 0.28)
        nstr = 1.25

    elif tile_id == 6:
        # Tile 6: ORCHID_SILK — Deep Velvety Royal Plum-Indigo Satin (soft nebula-silk slippers, deep accents)
        deep_plum = _rgb("2c2156")
        velvet_vio = _rgb("473680")
        orchid_sheen = _rgb("7e5ea8")

        weave = (
            0.5 * np.sin(2.0 * pi * (u * 88.0 + v * 22.0))
            + 0.5 * np.sin(2.0 * pi * (v * 88.0 - u * 22.0))
        )
        if wool_detail is not None:
            weave = 0.35 * weave + 0.65 * wool_detail

        m_soft = 0.5 + 0.5 * macro
        color = deep_plum * (1.0 - 0.52 * m_soft[..., None]) + velvet_vio * (0.52 * m_soft[..., None])
        sheen_m = np.clip(0.28 * (0.5 + 0.5 * med), 0.0, 0.30)
        color = color * (1.0 - sheen_m[..., None]) + orchid_sheen * sheen_m[..., None]
        color = color * (0.96 + 0.04 * weave[..., None])

        height = np.clip(0.50 + 0.075 * weave + 0.04 * macro + 0.015 * fine, 0.0, 1.0)
        ao = np.clip(0.95 + 0.04 * macro, 0.82, 1.0)
        color = np.clip(color * ao[..., None], 0.0, 1.0)
        rough = np.clip(0.58 - 0.08 * sheen_m + 0.04 * np.abs(med), 0.42, 0.72)
        metal = np.full((n, n), 0.04, dtype=np.float64)
        nstr = 2.0

    elif tile_id == 7:
        # HERO Tile 7: VEIL_GOSSAMER — Ethereal Opalescent Cyan-Mist -> Twilight-Lavender -> Orchid-Rose Stardust Veil & Ribbons (EXACT 19.jpg!!)
        # Calibrated luminance so Back/Front views show rich translucent nebula-silk depth & glowing stardust without blowing out to white!
        ice_cyan = _rgb("98d8ea")
        mist_aqua = _rgb("6eb4d6")
        soft_lav = _rgb("8472bc")
        orchid_hem = _rgb("b272c0")
        rose_pearl = _rgb("ca8ed0")
        gold_edge = _rgb("e4c488")

        weave = (
            0.5 * np.sin(2.0 * pi * (u * 80.0 + v * 18.0))
            + 0.5 * np.sin(2.0 * pi * (v * 80.0 - u * 18.0))
        )
        if wool_detail is not None:
            weave = 0.36 * weave + 0.64 * wool_detail

        curtain = 0.5 + 0.5 * np.sin(2.0 * pi * (u * 3.0 + 0.25 * macro) + 0.8 * v)
        knot = _pulsar_knot_pattern(n, u, v, scale=2) * 0.44
        dust = _stardust_field(rng, n, count=260, max_r=2)

        t_top = np.clip((v - 0.44) / 0.56, 0.0, 1.0) ** 1.05
        t_bot = np.clip((0.50 - v) / 0.50, 0.0, 1.0) ** 1.08

        color = soft_lav * (1.0 - 0.48 * curtain[..., None]) + mist_aqua * (0.48 * curtain[..., None])
        color = color * (1.0 - 0.68 * t_top[..., None]) + ice_cyan * (0.68 * t_top[..., None])
        color = color * (1.0 - 0.66 * t_bot[..., None]) + orchid_hem * (0.66 * t_bot[..., None])
        color = color * (1.0 - 0.30 * (t_bot * curtain)[..., None]) + rose_pearl * (0.30 * t_bot * curtain)[..., None]
        color = color * (0.96 + 0.042 * weave[..., None])

        edge_trim = np.clip(
            np.exp(-(((v - 0.035) / 0.040) ** 2))
            + 0.70 * np.exp(-(((u - 0.035) / 0.036) ** 2))
            + 0.70 * np.exp(-(((u - 0.965) / 0.036) ** 2)),
            0.0, 1.0,
        )
        color = color * (1.0 - 0.58 * knot[..., None]) + (0.58 * gold_edge + 0.42 * _rgb("c8f4ff")) * (0.58 * knot[..., None])
        color = color * (1.0 - 0.62 * edge_trim[..., None]) + gold_edge * (0.62 * edge_trim[..., None])
        color = color * (1.0 - 0.68 * dust[..., None]) + _rgb("ecfcff") * (0.68 * dust[..., None])

        height = np.clip(0.50 + 0.085 * curtain + 0.075 * weave + 0.16 * knot + 0.07 * edge_trim + 0.015 * fine, 0.0, 1.0)
        ao = np.clip(0.96 + 0.04 * curtain, 0.84, 1.0)
        color = np.clip(color * ao[..., None], 0.0, 1.0)
        rough = np.clip(0.50 - 0.16 * edge_trim - 0.12 * knot + 0.05 * np.abs(med) - 0.025 * weave, 0.22, 0.66)
        metal = np.clip(0.06 + 0.38 * edge_trim + 0.36 * knot + 0.16 * dust, 0.04, 0.62)
        nstr = 2.0

    elif tile_id == 8:
        # Tile 8: PEARL_ORCHID — Soft Velvety Pearlescent Lilac-Orchid Skin (delicate weaver hands, ears, lips)
        pearl_hi = _rgb("cfbce8")
        orchid_mid = _rgb("a084ca")
        violet_mid = _rgb("7e64b0")
        cyan_glint = _rgb("a2dce8")

        irid = 0.5 + 0.5 * np.sin(2.0 * pi * (u * 1.5 + v * 1.0 + 0.24 * macro))
        color = orchid_mid * (1.0 - 0.38 * irid[..., None]) + pearl_hi * (0.38 * irid[..., None])
        color = color * (1.0 - 0.26 * (1.0 - irid)[..., None]) + violet_mid * (0.26 * (1.0 - irid)[..., None])
        glint = np.clip((0.5 + 0.5 * med) * 0.16, 0.0, 0.18)
        color = color * (1.0 - glint[..., None]) + cyan_glint * glint[..., None]

        height = np.clip(0.52 + 0.030 * macro + 0.014 * med + 0.008 * micro, 0.0, 1.0)
        ao = np.clip(0.98 + 0.02 * macro, 0.90, 1.0)
        color = np.clip(color * ao[..., None], 0.0, 1.0)
        rough = np.clip(0.56 + 0.05 * np.abs(med), 0.46, 0.66)
        metal = np.full((n, n), 0.02, dtype=np.float64)
        nstr = 0.85

    elif tile_id == 9:
        # HERO Tile 9: SLEEVE_GRADIENT — Seamless Vertical Gradient Luminous Starlight-Cyan Mist (v=0 cuff)
        # -> Iridescent Orchid-Violet (mid) -> Deep Twilight-Indigo Nebula Silk (v=1 elbow/shoulder matching Tile 0!)
        cuff_cyan = _rgb("80ddf0")
        mid_aqua = _rgb("68a4d0")
        mid_orchid = _rgb("6a52a4")
        upper_indigo = _rgb("483882")
        gold_vein = _rgb("e6ca90")

        weave = (
            0.5 * np.sin(2.0 * pi * (u * 82.0 + v * 18.0))
            + 0.5 * np.sin(2.0 * pi * (v * 82.0 - u * 18.0))
        )
        if wool_detail is not None:
            weave = 0.36 * weave + 0.64 * wool_detail

        streams = _nebula_streams(rng, n, u, v, freq=3.0, sharpness=0.15)
        dust = _stardust_field(rng, n, count=165, max_r=1)

        t_low = np.clip(1.0 - v * 1.55, 0.0, 1.0) ** 1.15
        t_mid = np.clip(1.0 - np.abs(v - 0.42) / 0.44, 0.0, 1.0)
        t_hi = np.clip((v - 0.42) / 0.58, 0.0, 1.0) ** 1.05

        color = mid_orchid * (1.0 - t_hi[..., None]) + upper_indigo * t_hi[..., None]
        color = color * (1.0 - 0.44 * t_mid[..., None]) + mid_aqua * (0.44 * t_mid[..., None])
        color = color * (1.0 - 0.80 * t_low[..., None]) + cuff_cyan * (0.80 * t_low[..., None])
        color = color * (1.0 - 0.32 * streams[..., None]) + (0.52 * cuff_cyan + 0.48 * _rgb("ce8cd8")) * (0.32 * streams[..., None])
        color = color * (0.96 + 0.04 * weave[..., None])
        color = color * (1.0 - 0.16 * (streams * t_mid)[..., None]) + gold_vein * (0.16 * streams * t_mid)[..., None]
        color = color * (1.0 - 0.50 * dust[..., None]) + _rgb("ebfcff") * (0.50 * dust[..., None])

        height = np.clip(0.50 + 0.075 * weave + 0.05 * streams + 0.025 * macro + 0.012 * fine, 0.0, 1.0)
        ao = np.clip(0.97 - 0.04 * t_hi, 0.88, 1.0)
        color = np.clip(color * ao[..., None], 0.0, 1.0)
        rough = np.clip(0.50 + 0.08 * t_hi - 0.08 * t_low - 0.04 * streams, 0.32, 0.66)
        metal = np.clip(0.05 + 0.14 * dust + 0.08 * t_low, 0.03, 0.28)
        nstr = 1.9

    elif tile_id == 10:
        # Tile 10: VEIL_LINING — Twilight-Amethyst Nebula Silk Lining Embroidered with Golden-Cyan Pulsar Knots!
        twilight = _rgb("362a66")
        amethyst = _rgb("5a4496")
        gold_emb = _rgb("eed298")
        cyan_emb = _rgb("84e8fa")

        weave = (
            0.5 * np.sin(2.0 * pi * (u * 78.0 + v * 18.0))
            + 0.5 * np.sin(2.0 * pi * (v * 78.0 - u * 18.0))
        )
        if wool_detail is not None:
            weave = 0.36 * weave + 0.64 * wool_detail

        knot = _pulsar_knot_pattern(n, u, v, scale=2)
        wave_a = 0.50 + 0.15 * np.sin(2.0 * pi * u * 3.0)
        wave_b = 0.50 - 0.15 * np.sin(2.0 * pi * u * 3.0)
        line_a = np.exp(-(((v - wave_a) / 0.014) ** 2))
        line_b = np.exp(-(((v - wave_b) / 0.012) ** 2)) * 0.82
        rails = np.exp(-((v - 0.08) / 0.014) ** 2) + np.exp(-((v - 0.92) / 0.014) ** 2)
        g_emb = np.clip(0.72 * knot + line_a + rails, 0.0, 1.0)
        c_emb = np.clip(line_b + 0.45 * knot, 0.0, 1.0)

        drape = 0.5 + 0.5 * macro
        color = twilight * (1.0 - 0.52 * drape[..., None]) + amethyst * (0.52 * drape[..., None])
        color = color * (0.96 + 0.04 * weave[..., None])
        color = color * (1.0 - 0.72 * g_emb[..., None]) + gold_emb * (0.72 * g_emb[..., None])
        color = color * (1.0 - 0.58 * c_emb[..., None]) + cyan_emb * (0.58 * c_emb[..., None])

        height = np.clip(0.48 + 0.08 * weave + 0.20 * np.maximum(g_emb, c_emb) + 0.03 * macro + 0.012 * fine, 0.0, 1.0)
        ao = np.clip(0.95 + 0.04 * macro, 0.84, 1.0)
        color = np.clip(color * ao[..., None], 0.0, 1.0)
        rough = np.clip(0.52 - 0.26 * g_emb - 0.16 * c_emb + 0.04 * np.abs(med), 0.18, 0.68)
        metal = np.clip(0.06 + 0.54 * g_emb + 0.22 * c_emb, 0.04, 0.70)
        nstr = 2.3

    else:  # tile_id == 11: ANTENNA_GRADIENT
        # HERO Tile 11: ANTENNA_GRADIENT — Smooth Silky Gradient Velvety Violet-Indigo Root (v=0)
        # -> Pearlescent Lavender -> Luminous Starlight-Cyan Bioluminescent Tip (v=1)! (ZERO striped ribs!)
        root_indigo = _rgb("5a4998")
        mid_lav = _rgb("8c7ed2")
        tip_cyan = _rgb("78e4fa")
        tip_ice = _rgb("dcfcff")

        t_mid = np.clip(v / 0.48, 0.0, 1.0)
        t_tip = np.clip((v - 0.36) / 0.64, 0.0, 1.0) ** 1.05
        t_ice = np.clip((v - 0.74) / 0.26, 0.0, 1.0) ** 1.25

        color = root_indigo * (1.0 - t_mid[..., None]) + mid_lav * t_mid[..., None]
        color = color * (1.0 - t_tip[..., None]) + tip_cyan * t_tip[..., None]
        color = color * (1.0 - 0.70 * t_ice[..., None]) + tip_ice * (0.70 * t_ice[..., None])
        color = color * (0.97 + 0.035 * macro[..., None] + 0.015 * med[..., None])
        color = np.clip(color, 0.0, 1.0)

        height = np.clip(0.52 + 0.025 * macro + 0.015 * med + 0.008 * fine, 0.0, 1.0)
        ao = np.clip(0.98 + 0.02 * macro, 0.92, 1.0)
        color = np.clip(color * ao[..., None], 0.0, 1.0)
        rough = np.clip(0.42 - 0.16 * t_tip + 0.03 * np.abs(med), 0.22, 0.52)
        metal = np.clip(0.05 + 0.12 * t_tip, 0.03, 0.20)
        nstr = 0.85

    orm = np.dstack((ao, rough, metal))
    nrm = _height_to_normal(height, nstr)
    return color, orm, nrm


def _save_atlas(tiles, path):
    grid = np.vstack([np.hstack(tiles[j:j + 4]) for j in (0, 4, 8)])
    rgb = np.clip(grid[::-1, :, :3] * 255.0 + 0.5, 0.0, 255.0).astype(np.uint8)
    Image.fromarray(rgb, mode="RGB").save(path, format="PNG", optimize=True)


def _gimp_lookdev_pass(path_albedo):
    """Run GIMP 3.2 non-interactive GEGL look-dev pass for crisp nebula-silk gauze & pulsar filigree clarity."""
    if not GIMP_CONSOLE.is_file():
        print("GIMP_LOOKDEV skipped (gimp-console-3.2.exe not found)", flush=True)
        return False

    tmp_out = path_albedo.with_name("v19_albedo_gimp.png")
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
        "f1 = Gimp.DrawableFilter.new(drw, 'gegl:unsharp-mask', 'irisa-nebula-silk-clarity')\n"
        "c1 = f1.get_config()\n"
        "c1.set_property('std-dev', 1.05)\n"
        "c1.set_property('scale', 0.25)\n"
        "c1.set_property('threshold', 0.008)\n"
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
                    try:
                        tmp_out.unlink(missing_ok=True)
                    except OSError:
                        pass
                else:
                    shutil.move(str(tmp_out), str(path_albedo))
                print("GIMP_LOOKDEV applied cleanly (gegl:unsharp-mask irisa-nebula-silk-clarity)", flush=True)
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
    wool_detail = _load_nano_luma("pbr_wool_twill.png")
    brass_detail = _load_nano_luma("pbr_hammered_brass.png")
    print(f"NANO_BANANA tiles loaded: wool={wool_detail is not None}, brass={brass_detail is not None}", flush=True)

    albedos, orms, normals = [], [], []
    for tid in range(12):
        c, o, nm = _make_tile(tid, wool_detail, brass_detail)
        albedos.append(c)
        orms.append(o)
        normals.append(nm)

    p_albedo = OUT_DIR / "v19_albedo.png"
    p_orm = OUT_DIR / "v19_orm.png"
    p_normal = OUT_DIR / "v19_normal.png"

    _save_atlas(albedos, p_albedo)
    _save_atlas(orms, p_orm)
    _save_atlas(normals, p_normal)
    _gimp_lookdev_pass(p_albedo)

    for p in (p_albedo, p_orm, p_normal):
        im = Image.open(p)
        print(f"SAVED {p.name}: {im.size} {im.mode} ({p.stat().st_size:,} bytes)", flush=True)
        im.close()


if __name__ == "__main__":
    main()
