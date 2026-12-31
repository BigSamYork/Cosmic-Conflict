"""Reproducible 2048x1536 (512x512 per tile) photorealistic PBR atlas generator for #31 Matriarch Lyria.

Generates:
    tools/sunday/textures/v31_albedo.png  (sRGB 2048x1536, 4x3 tiles)
    tools/sunday/textures/v31_normal.png  (OpenGL tangent-space normal map 2048x1536)
    tools/sunday/textures/v31_orm.png     (R=AO, G=Roughness, B=Metallic 2048x1536)

Atlas row layout (PNG top-to-bottom -> glTF V=0..1):
    Row 0 (top,    V=0/3..1/3): tiles 8, 9, 10, 11  (11 = blinked + speaking face for outrider_eyes.gdshader)
    Row 1 (middle, V=1/3..2/3): tiles 4, 5,  6,  7
    Row 2 (bottom, V=2/3..3/3): tiles 0, 1,  2,  3  ( 3 = open face for outrider_eyes.gdshader)

Tile map for #31 Matriarch Lyria ("The Stellar Weaver"):
    0  : Deep midnight-indigo woven velvet with subtle stardust weave (gown, hood, cape, sleeves)
    1  : Star-loom embroidered indigo silk with woven silver-gold constellation threads & relief (stole, bodice, capelet)
    2  : Burnished antique champagne-gold filigree metallic (halo rays, hem trim, stars, bangles, diadem)
    3  : Matriarch Lyria open-eye human portrait (exact outrider_eyes.gdshader registration)
    4  : Luminous starlight sapphire crystal (emissive gem cores)
    5  : Burnished celestial silver filigree metallic (halo ring, silver bezels, loom accents)
    6  : Deep midnight-black silk/hair & velvet shadow (hair framing, slippers, dark collar recess)
    7  : Rich plum-slate satin silk lining (inner cape, inner bell sleeves, inner gown/hood lining)
    8  : Clean smooth warm alabaster-ivory skin (bare hands, wrists, throat — matched to Orbital luminance)
    9  : Faceted deep celestial sapphire gemstone (non-emissive glossy brooch/buckle facets)
    10 : Embroidered midnight-slate loom brocade (waist belt, mandarin collar, hip trim bands)
    11 : Matriarch Lyria blinked + speaking portrait (exact outrider_eyes.gdshader registration)
"""
from math import cos, pi, sin
from pathlib import Path
import shutil
import subprocess

import cv2
import numpy as np
from PIL import Image

TILE = 512
OUT_DIR = Path(__file__).resolve().parent / "textures"
NANO_DIR = OUT_DIR / "nano_banana"
NANO_FACE = NANO_DIR / "v31_face.png"
GIMP_CONSOLE = Path(r"C:\Users\lakdu\AppData\Local\Programs\GIMP 3\bin\gimp-console-3.2.exe")


def _load_nano_pbr(filename):
    """Load a 512x512 seamless Nano Banana PBR texture, returning (rgb, norm_lum, highpass)."""
    p = NANO_DIR / filename
    if not p.is_file():
        return None, None, None
    im = Image.open(p).convert("RGB")
    if im.size != (TILE, TILE):
        im = im.resize((TILE, TILE), Image.Resampling.LANCZOS)
    rgb = np.asarray(im, dtype=np.float64) / 255.0
    lum = 0.299 * rgb[..., 0] + 0.587 * rgb[..., 1] + 0.114 * rgb[..., 2]
    mean_l = max(float(lum.mean()), 1e-4)
    norm_lum = lum / mean_l
    blur = cv2.GaussianBlur(lum.astype(np.float32), (21, 21), 5.0).astype(np.float64)
    hp = (lum - blur) / (float(np.std(lum - blur)) + 1e-6)
    return rgb, norm_lum, hp


def _hex(code):
    return np.array([int(code[i:i + 2], 16) / 255.0 for i in (0, 2, 4)], dtype=np.float64)


def _smoothstep(e0, e1, x):
    t = np.clip((x - e0) / np.maximum(e1 - e0, 1e-8), 0.0, 1.0)
    return t * t * (3.0 - 2.0 * t)


def _tile_noise(rng, n, octaves=(2, 4, 8, 16)):
    y, x = np.mgrid[0:n, 0:n] / float(n)
    acc = np.zeros((n, n), dtype=np.float64)
    amp = 1.0
    total = 0.0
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
            total += amp
        amp *= 0.55
    return acc / max(total, 1e-6)


def _height_to_normal(height, strength=2.2):
    dx = (np.roll(height, -1, axis=1) - np.roll(height, 1, axis=1)) * 0.5 * strength
    dy = (np.roll(height, -1, axis=0) - np.roll(height, 1, axis=0)) * 0.5 * strength
    nx = -dx
    ny = dy  # OpenGL +Y up (PNG row 0 is top -> dH/dy_up = -dH/dy_png -> ny = +dy)
    nz = np.ones_like(height)
    inv = 1.0 / np.sqrt(nx * nx + ny * ny + nz * nz + 1e-8)
    return np.dstack((nx * inv * 0.5 + 0.5, ny * inv * 0.5 + 0.5, nz * inv * 0.5 + 0.5))


def _make_velvet_tile(seed, base_hex="272a43", stardust=True, rough_base=0.78):
    """Deep midnight-indigo woven velvet with plush pile sheen and delicate silver-gold stardust."""
    rng = np.random.default_rng(seed)
    n = TILE
    y, x = np.mgrid[0:n, 0:n]
    u = x / float(n)
    v = y / float(n)

    macro = _tile_noise(rng, n, (2, 4, 6))
    med = _tile_noise(rng, n, (8, 16, 28))
    fine = cv2.GaussianBlur(rng.normal(0.0, 1.0, (n, n)).astype(np.float32), (3, 3), 0.7).astype(np.float64)

    # Fine velvet silk-twill pile weave
    warp = np.sin(2.0 * pi * u * 116.0)
    weft = np.cos(2.0 * pi * v * 116.0)
    diag = np.sin(2.0 * pi * (u * 84.0 + v * 42.0))
    weave = 0.45 * diag + 0.55 * (warp * weft)
    drape = 0.58 * macro + 0.28 * med

    height = 0.5 + 0.085 * weave + 0.055 * drape + 0.025 * fine
    ao = np.clip(0.95 + 0.045 * drape + 0.02 * weave, 0.84, 1.0)
    tone = 1.00 + 0.065 * drape + 0.028 * weave + 0.015 * fine

    base = _hex(base_hex)
    plum_sheen = _hex("3b3e62")
    sheen_m = np.clip(0.28 * (drape + 0.35), 0.0, 0.36)
    albedo = np.clip((base * (1.0 - sheen_m[..., None]) + plum_sheen * sheen_m[..., None]) * tone[..., None] * ao[..., None], 0.0, 1.0)
    rough = np.clip(rough_base - 0.06 * sheen_m + 0.04 * med + 0.02 * fine, 0.62, 0.92)
    metal = np.full((n, n), 0.02, dtype=np.float64)

    # Blend seamless Nano Banana Pro fine woven wool-twill textile detail & normal relief into velvet robes!
    _, twill_lum, twill_hp = _load_nano_pbr("pbr_wool_twill.png")
    if twill_lum is not None:
        twill_mod = np.clip(0.68 + 0.32 * twill_lum, 0.76, 1.24)
        albedo = np.clip(albedo * twill_mod[..., None], 0.0, 1.0)
        ao = np.clip(ao * np.clip(0.88 + 0.12 * twill_lum, 0.78, 1.02), 0.76, 1.0)
        rough = np.clip(rough - 0.025 * twill_hp, 0.60, 0.94)
        height = 0.45 * height + 0.55 * np.clip(0.5 + 0.14 * twill_hp + 0.08 * (twill_lum - 1.0), 0.0, 1.0)

    if stardust:
        # Subtle scattered celestial star-specks & tiny woven silver-gold dust (faithful to 31.jpg!)
        dust = np.zeros((n, n), dtype=np.float64)
        for _ in range(190):
            sx = int(rng.integers(4, n - 4))
            sy = int(rng.integers(4, n - 4))
            sr = 1 if rng.random() < 0.82 else 2
            sa = float(rng.uniform(0.22, 0.62))
            cv2.circle(dust, (sx, sy), sr, sa, -1, lineType=cv2.LINE_AA)
        dust = cv2.GaussianBlur(dust.astype(np.float32), (3, 3), 0.55).astype(np.float64)
        gold_speck = _hex("d8c498")
        albedo = np.clip(albedo * (1.0 - 0.68 * dust[..., None]) + gold_speck * (0.68 * dust[..., None]), 0.0, 1.0)
        height += 0.14 * dust
        rough = np.clip(rough - 0.36 * dust, 0.24, 0.92)
        metal = np.clip(metal + 0.65 * dust, 0.02, 0.80)

    return albedo, np.dstack((ao, rough, metal)), _height_to_normal(height, strength=2.6)


def _make_embroidered_silk_tile(seed, base_hex="303352"):
    """Celestial star-loom embroidered indigo silk with raised silver-gold constellation threads & nodes."""
    albedo, orm, _ = _make_velvet_tile(seed, base_hex=base_hex, stardust=True, rough_base=0.72)
    n = TILE
    rng = np.random.default_rng(seed + 77)
    y, x = np.mgrid[0:n, 0:n]
    u = x / float(n)
    v = y / float(n)

    # Subtle woven damask lattice under-pattern
    lattice = (
        np.exp(-((np.sin(pi * (u * 8.0 + v * 8.0))) / 0.11) ** 2)
        + np.exp(-((np.sin(pi * (u * 8.0 - v * 8.0))) / 0.11) ** 2)
    ) * 0.22
    lattice = np.clip(lattice, 0.0, 0.35)

    # Tileable delicate constellation star-loom thread network (silver-gold embroidery!)
    emb = np.zeros((n, n), dtype=np.float64)
    nodes = [
        (0.16, 0.14), (0.38, 0.24), (0.64, 0.18), (0.84, 0.30),
        (0.24, 0.48), (0.50, 0.44), (0.74, 0.56), (0.14, 0.76),
        (0.42, 0.72), (0.68, 0.82), (0.86, 0.74), (0.50, 0.90),
    ]
    edges = [
        (0, 1), (1, 2), (2, 3), (0, 4), (1, 5), (2, 5), (3, 6),
        (4, 5), (5, 6), (4, 7), (4, 8), (5, 8), (6, 9), (6, 10),
        (7, 8), (8, 9), (8, 11), (9, 11), (9, 10),
    ]
    for a, b in edges:
        p0 = (round(nodes[a][0] * n), round(nodes[a][1] * n))
        p1 = (round(nodes[b][0] * n), round(nodes[b][1] * n))
        cv2.line(emb, p0, p1, 0.52, thickness=1, lineType=cv2.LINE_AA)
    for nx_p, ny_p in nodes:
        cx, cy = round(nx_p * n), round(ny_p * n)
        # Small 4-point embroidered star node
        r_s = int(rng.integers(5, 10))
        cv2.line(emb, (cx - r_s, cy), (cx + r_s, cy), 0.88, thickness=1, lineType=cv2.LINE_AA)
        cv2.line(emb, (cx, cy - r_s), (cx, cy + r_s), 0.88, thickness=1, lineType=cv2.LINE_AA)
        cv2.circle(emb, (cx, cy), 2, 0.95, -1, lineType=cv2.LINE_AA)

    emb = cv2.GaussianBlur(emb.astype(np.float32), (3, 3), 0.55).astype(np.float64)
    gold_thread = _hex("d7c395")
    silver_thread = _hex("c5cfdf")
    mix_thread = 0.65 * gold_thread + 0.35 * silver_thread

    # Blend subtle damask & crisp constellation embroidery
    albedo = np.clip(
        albedo * (1.0 + 0.14 * lattice[..., None]) * (1.0 - 0.72 * emb[..., None])
        + mix_thread * (0.72 * emb[..., None]),
        0.0, 1.0,
    )
    ao = np.clip(orm[:, :, 0] - 0.04 * lattice + 0.04 * emb, 0.78, 1.0)
    rough = np.clip(orm[:, :, 1] - 0.08 * lattice - 0.42 * emb, 0.22, 0.88)
    metal = np.clip(orm[:, :, 2] + 0.06 * lattice + 0.78 * emb, 0.02, 0.88)

    # Raised embroidery normal-map relief!
    weave = np.sin(2.0 * pi * u * 124.0) * np.cos(2.0 * pi * v * 124.0)
    height = 0.5 + 0.07 * weave + 0.09 * lattice + 0.28 * emb
    return albedo, np.dstack((ao, rough, metal)), _height_to_normal(height, strength=3.2)


def _make_brocade_tile(seed, base_hex="2c2f4c"):
    """Woven geometric star-loom brocade for waist belt, mandarin collar, and hip trim bands."""
    rng = np.random.default_rng(seed)
    n = TILE
    y, x = np.mgrid[0:n, 0:n]
    u = x / float(n)
    v = y / float(n)

    macro = _tile_noise(rng, n, (2, 4, 8))
    weave = np.sin(2.0 * pi * u * 120.0) * np.cos(2.0 * pi * v * 120.0)
    # Diamond filigree brocade repeat
    d1 = np.abs(((u * 12.0 + v * 12.0) % 1.0) - 0.5)
    d2 = np.abs(((u * 12.0 - v * 12.0) % 1.0) - 0.5)
    diamond = np.exp(-((np.minimum(d1, d2)) / 0.055) ** 2)
    dot = np.exp(-((((u * 12.0) % 1.0 - 0.5) ** 2 + ((v * 12.0) % 1.0 - 0.5) ** 2) / 0.012))
    motif = np.clip(0.55 * diamond + 0.75 * dot, 0.0, 1.0)

    base = _hex(base_hex)
    gold = _hex("cfb98a")
    albedo = np.clip(base * (0.98 + 0.06 * macro + 0.03 * weave)[..., None] * (1.0 - 0.45 * motif[..., None]) + gold * (0.45 * motif[..., None]), 0.0, 1.0)
    ao = np.clip(0.94 + 0.04 * macro - 0.05 * diamond, 0.80, 1.0)
    rough = np.clip(0.74 - 0.36 * motif + 0.04 * macro, 0.26, 0.88)
    metal = np.clip(0.03 + 0.62 * motif, 0.02, 0.76)
    height = 0.5 + 0.08 * weave + 0.22 * motif
    return albedo, np.dstack((ao, rough, metal)), _height_to_normal(height, strength=3.0)


def _make_silk_lining_tile(seed, base_hex="211e35"):
    """Rich plum-slate satin silk lining with soft anisotropic drape sheen."""
    rng = np.random.default_rng(seed)
    n = TILE
    y, x = np.mgrid[0:n, 0:n]
    u = x / float(n)
    v = y / float(n)
    macro = _tile_noise(rng, n, (2, 4, 8))
    satin = np.sin(2.0 * pi * (u * 140.0 + 0.12 * macro)) * 0.45 + np.cos(2.0 * pi * v * 96.0) * 0.35
    sheen = 0.5 + 0.5 * np.sin(2.0 * pi * (v * 2.0 + 0.15 * macro))
    base = _hex(base_hex)
    hi = _hex("3a3357")
    albedo = np.clip((base * (1.0 - 0.26 * sheen[..., None]) + hi * (0.26 * sheen[..., None])) * (0.97 + 0.05 * macro)[..., None], 0.0, 1.0)
    ao = np.clip(0.95 + 0.04 * macro, 0.85, 1.0)
    rough = np.clip(0.56 - 0.09 * sheen + 0.03 * satin, 0.42, 0.70)
    metal = np.full((n, n), 0.04, dtype=np.float64)
    height = 0.5 + 0.05 * satin + 0.04 * macro
    return albedo, np.dstack((ao, rough, metal)), _height_to_normal(height, strength=1.8)


def _make_metal_tile(seed, base_hex, metallic_val=0.90, rough_base=0.24, is_gold=True):
    """Burnished antique champagne-gold or celestial silver filigree metal."""
    rng = np.random.default_rng(seed)
    n = TILE
    y, x = np.mgrid[0:n, 0:n]
    u = x / float(n)
    v = y / float(n)

    macro = _tile_noise(rng, n, (2, 4, 8))
    med = _tile_noise(rng, n, (10, 20, 32))
    streak = rng.normal(0.0, 1.0, (n, 1)) * np.ones((1, n))
    streak = cv2.GaussianBlur(streak.astype(np.float32), (1, 5), 0.8).astype(np.float64)
    brush = 0.50 * streak * 0.22 + 0.50 * np.sin(2.0 * pi * (v * 128.0 + 0.05 * macro)) * 0.22

    # Fine ornamental filigree engraving lines
    fil = np.sin(2.0 * pi * (u * 24.0 + 0.15 * np.sin(2.0 * pi * v * 12.0))) * 0.06

    scratches = np.zeros((n, n), dtype=np.float64)
    for _ in range(22):
        su, sv = rng.uniform(0, n, 2)
        ang = rng.uniform(-0.3, 0.3) if is_gold else rng.uniform(-pi, pi)
        ca, sa = cos(ang), sin(ang)
        du = ((x - su + n * 0.5) % n) - n * 0.5
        dv = ((y - sv + n * 0.5) % n) - n * 0.5
        along = du * ca + dv * sa
        across = -du * sa + dv * ca
        scratches += np.exp(-(along / rng.uniform(35, 115)) ** 2 - (across / rng.uniform(0.7, 1.3)) ** 2) * rng.uniform(0.18, 0.48)
    scratches = np.clip(scratches, 0.0, 0.75)

    patina = np.clip(-macro * 0.32 + 0.15 * med, 0.0, 0.5)
    height = 0.52 + 0.05 * macro + 0.07 * brush + 0.06 * fil - 0.10 * scratches
    ao = np.clip(0.96 - 0.07 * patina - 0.05 * scratches, 0.80, 1.0)
    tone = 0.99 + 0.05 * macro + 0.04 * brush + 0.07 * scratches
    base = _hex(base_hex)
    if is_gold:
        albedo = np.clip(base * tone[..., None] * ao[..., None] + patina[..., None] * np.array([-0.03, -0.02, -0.03]), 0.0, 1.0)
    else:
        albedo = np.clip(base * tone[..., None] * ao[..., None] + scratches[..., None] * 0.06, 0.0, 1.0)
    rough = np.clip(rough_base + 0.10 * patina - 0.06 * scratches + 0.02 * brush, 0.14, 0.48)
    metal = np.clip(metallic_val - 0.08 * patina + 0.05 * scratches, 0.65, 0.97)

    # Blend seamless Nano Banana Pro hand-hammered artisanal metalwork into Lyria's silver-gold loom halo!
    brass_rgb, brass_lum, brass_hp = _load_nano_pbr("pbr_hammered_brass.png")
    if brass_lum is not None:
        brass_mod = np.clip(0.62 + 0.38 * brass_lum, 0.68, 1.32)
        albedo = np.clip(albedo * brass_mod[..., None], 0.0, 1.0)
        if is_gold:
            albedo = np.clip(0.80 * albedo + 0.20 * brass_rgb * (base / np.maximum(brass_rgb.mean(axis=(0, 1)), 0.05)), 0.0, 1.0)
        ao = np.clip(ao * np.clip(0.86 + 0.14 * brass_lum, 0.76, 1.04), 0.74, 1.0)
        rough = np.clip(rough + 0.05 * np.clip(1.0 - brass_lum, -0.30, 0.40) - 0.02 * brass_hp, 0.14, 0.50)
        height = 0.42 * height + 0.58 * np.clip(0.5 + 0.14 * brass_hp + 0.12 * (brass_lum - 1.0), 0.0, 1.0)

    return albedo, np.dstack((ao, rough, metal)), _height_to_normal(height, strength=2.6)


def _make_sapphire_gem_tile(seed, base_hex="4264a8", emissive=False):
    """Radial diamond-cut celestial sapphire crystal (tile 9 glossy jewel, tile 4 luminous starlight core)."""
    n = TILE
    y, x = np.mgrid[0:n, 0:n]
    u = (x + 0.5) / float(n) - 0.5
    v = (y + 0.5) / float(n) - 0.5
    r = np.sqrt(u * u + v * v)
    ang = np.arctan2(v, u)

    # Crisp 8-fold emerald/lozenge jewel-cut radial facets (no grid polka dots!)
    sector = np.floor((ang + pi) / (pi / 4.0))
    sector_shade = 0.80 + 0.24 * np.cos(sector * 1.9 + 0.4)
    table = 1.0 - _smoothstep(0.16, 0.22, r)
    crown = _smoothstep(0.18, 0.24, r) * (1.0 - _smoothstep(0.42, 0.50, r))
    ridge = np.exp(-((np.sin(4.0 * ang)) / 0.14) ** 2) * crown
    facet = np.clip(0.88 * table + (0.68 * sector_shade + 0.34 * ridge) * crown + 0.52 * (1.0 - table - crown), 0.25, 1.25)

    base = _hex(base_hex)
    if emissive:
        # Radiant celestial starlight core with subtle 4-point star cross
        star = (
            np.exp(-(r / 0.24) ** 2)
            + 0.45 * np.exp(-((np.abs(u) / 0.045) ** 2 + (np.abs(v) / 0.34) ** 2))
            + 0.45 * np.exp(-((np.abs(v) / 0.045) ** 2 + (np.abs(u) / 0.34) ** 2))
        )
        star = np.clip(star, 0.0, 1.2)
        albedo = np.clip(base * (0.78 + 0.25 * facet)[..., None] + star[..., None] * np.array([0.28, 0.32, 0.38]), 0.0, 1.0)
        orm = np.dstack((np.ones((n, n)), np.full((n, n), 0.14), np.full((n, n), 0.08)))
        return albedo, orm, _height_to_normal(0.5 + 0.06 * facet, strength=1.2)
    else:
        glint = np.clip((facet - 0.85) * 2.2, 0.0, 1.0)
        albedo = np.clip(base * (0.58 + 0.56 * facet)[..., None] + glint[..., None] * np.array([0.26, 0.38, 0.52]), 0.0, 1.0)
        ao = np.clip(0.88 + 0.12 * facet, 0.76, 1.0)
        rough = np.clip(0.10 + 0.08 * (1.0 - np.clip(facet, 0.0, 1.0)), 0.06, 0.22)
        metal = np.clip(0.18 + 0.18 * np.clip(facet, 0.0, 1.0), 0.12, 0.42)
        return albedo, np.dstack((ao, rough, metal)), _height_to_normal(0.5 + 0.20 * facet, strength=2.6)


def _make_dark_hair_tile(seed, base_hex="1a1b2a"):
    """Sleek midnight-dark hair & inner shadow velvet."""
    rng = np.random.default_rng(seed)
    n = TILE
    y, x = np.mgrid[0:n, 0:n]
    u = x / float(n)
    v = y / float(n)
    col_med = cv2.GaussianBlur(rng.normal(0.0, 1.0, (1, n)).astype(np.float32), (5, 1), 1.1).astype(np.float64)
    col_med /= (np.std(col_med) + 1e-6)
    idx = np.clip((u * n).astype(np.int32), 0, n - 1)
    strands = 0.55 * np.sin(2.0 * pi * u * 190.0) + 0.45 * col_med[0, idx]
    sheen = 0.5 + 0.5 * np.sin(2.0 * pi * v * 1.5)
    base = _hex(base_hex)
    hi = _hex("31334d")
    mix_h = np.clip(0.16 * sheen + 0.12 * np.clip(strands, 0.0, 1.0), 0.0, 0.34)
    albedo = np.clip(base * (1.0 - mix_h[..., None]) + hi * mix_h[..., None], 0.0, 1.0)
    orm = np.dstack((np.full((n, n), 0.94), np.clip(0.62 - 0.10 * sheen, 0.46, 0.74), np.full((n, n), 0.02)))
    return albedo, orm, _height_to_normal(0.5 + 0.12 * strands, strength=2.4)


def _make_clean_skin_tile(seed, base_hex="d8b7a8"):
    """Clean smooth warm alabaster-ivory skin for bare slender hands, wrists, and throat.
    Luminance is calibrated for standard Station enamel material to match Orbital's outrider_eyes tone.
    """
    rng = np.random.default_rng(seed)
    n = TILE
    mottle = cv2.GaussianBlur(rng.normal(0.0, 1.0, (n, n)).astype(np.float32), (0, 0), 16.0).astype(np.float64)
    pores = cv2.GaussianBlur(rng.normal(0.0, 1.0, (n, n)).astype(np.float32), (3, 3), 0.75).astype(np.float64)
    mottle /= (np.std(mottle) + 1e-6)
    pores /= (np.std(pores) + 1e-6)

    base = _hex(base_hex)
    albedo = np.clip(base * (1.0 + 0.012 * mottle + 0.008 * pores)[..., None] + (0.005 * mottle)[..., None] * np.array([0.7, -0.2, -0.25]), 0.0, 1.0)
    ao = np.clip(0.97 + 0.02 * mottle, 0.91, 1.0)
    rough = np.clip(0.50 + 0.04 * pores + 0.02 * mottle, 0.38, 0.64)
    metal = np.full((n, n), 0.01, dtype=np.float64)
    height = 0.5 + 0.035 * pores + 0.018 * mottle
    return albedo, np.dstack((ao, rough, metal)), _height_to_normal(height, strength=1.1)


def _load_warped_nano_face():
    """Load and affine-register Nano Banana Pro v31_face.png onto Tile 3 (512x512).

    Measured landmarks in v31_face.png (1024x1024):
      - Left iris center:   (372.00, 472.00) -> Tile 3 (184.627, 245.146)  [px=-0.1394, py=-0.0212]
      - Right iris center:  (646.20, 472.00) -> Tile 3 (327.373, 245.146)  [px=+0.1394, py=-0.0212]
      - Mouth seam center:  (509.10, 774.50) -> Tile 3 (256.000, 389.120)  [px= 0.0000, py=+0.2600]
    """
    raw = Image.open(NANO_FACE).convert("RGB")
    src = np.asarray(raw, dtype=np.float32) / 255.0

    src_pts = np.float32([
        [372.00, 472.00],
        [646.20, 472.00],
        [509.10, 774.50],
    ])
    dst_pts = np.float32([
        [(0.5 - 0.1394) * TILE, (0.5 - 0.0212) * TILE],
        [(0.5 + 0.1394) * TILE, (0.5 - 0.0212) * TILE],
        [0.5 * TILE,            (0.5 + 0.2600) * TILE],
    ])
    M = cv2.getAffineTransform(src_pts, dst_pts)
    warped = cv2.warpAffine(
        src, M, (TILE, TILE),
        flags=cv2.INTER_LANCZOS4,
        borderMode=cv2.BORDER_REPLICATE,
    )
    return np.clip(warped.astype(np.float64), 0.0, 1.0)


def _sample_lyria_skin(warped):
    """Sample luminous porcelain-ivory skin RGB directly from warped v31_face.png."""
    patch_forehead = warped[140:182, 212:300]
    patch_cheek_l = warped[270:335, 146:194]
    patch_cheek_r = warped[270:335, 318:366]
    patch_chin = warped[414:446, 226:286]
    return (
        0.30 * patch_forehead.mean(axis=(0, 1))
        + 0.25 * patch_cheek_l.mean(axis=(0, 1))
        + 0.25 * patch_cheek_r.mean(axis=(0, 1))
        + 0.20 * patch_chin.mean(axis=(0, 1))
    )


def _paint_lyria_portrait(blinked=False):
    """Composite Nano Banana Pro photorealistic portrait of #31 Matriarch Lyria into 512x512 Tile 3 & Tile 11.

    Sub-pixel registered to outrider_eyes.gdshader:
      - Open serene face (blinked=False): Tile 3 (bottom-right)
      - Blinked closed eyelids + gracefully parted speaking mouth (blinked=True): Tile 11 (top-right)
    """
    n = TILE
    rng = np.random.default_rng(312026)
    yy, xx = np.mgrid[0:n, 0:n]
    px = (xx + 0.5) / float(n) - 0.5
    py = (yy + 0.5) / float(n) - 0.5
    ax = np.abs(px)

    warped = _load_warped_nano_face()
    base_skin = _sample_lyria_skin(warped)

    # --- 1. Seamless warm ivory skin perimeter backdrop sampled directly from v31_face.png ---
    mottle_coarse = cv2.GaussianBlur(rng.normal(0.0, 1.0, (n, n)).astype(np.float32), (0, 0), 18.0).astype(np.float64)
    mottle_med = cv2.GaussianBlur(rng.normal(0.0, 1.0, (n, n)).astype(np.float32), (0, 0), 5.0).astype(np.float64)
    pores = cv2.GaussianBlur(rng.normal(0.0, 1.0, (n, n)).astype(np.float32), (3, 3), 0.72).astype(np.float64)
    mottle_coarse /= (np.std(mottle_coarse) + 1e-6)
    mottle_med /= (np.std(mottle_med) + 1e-6)
    pores /= (np.std(pores) + 1e-6)

    backdrop = np.broadcast_to(base_skin, (n, n, 3)).copy()
    backdrop *= (1.0 + 0.005 * mottle_coarse + 0.005 * mottle_med + 0.007 * pores)[..., None]
    oval_bg = np.sqrt((px / 0.38) ** 2 + ((py - 0.04) / 0.45) ** 2)
    backdrop *= (1.0 - 0.032 * _smoothstep(0.68, 1.12, oval_bg) * (1.0 - _smoothstep(1.16, 1.48, oval_bg)))[..., None]

    # --- 2. Clean anatomical oval face mask excluding dark photo hair/hood & outer shadow ---
    w_curve = np.where(
        py < -0.04,
        0.278 - 0.22 * np.clip(-0.04 - py, 0.0, 0.30) ** 1.35,
        0.278 - 0.25 * np.clip(py + 0.04, 0.0, 0.42) ** 1.55,
    )
    w_curve = np.maximum(w_curve, 0.145)
    rad_x = ax / w_curve
    rad_top = np.clip((-py - 0.02) / 0.270, 0.0, 2.0)
    rad_bot = np.clip((py - 0.02) / 0.385, 0.0, 2.0)
    rad_y = np.where(py < 0.02, rad_top, rad_bot)
    face_r = np.sqrt(rad_x ** 2 + rad_y ** 2)
    face_mask = 1.0 - _smoothstep(0.76, 0.98, face_r)

    lum = 0.299 * warped[..., 0] + 0.587 * warped[..., 1] + 0.114 * warped[..., 2]
    protect_features = (
        (1.0 - _smoothstep(0.08, 0.14, np.sqrt((ax - 0.1394) ** 2 + (py + 0.035) ** 2)))
        + (1.0 - _smoothstep(0.11, 0.17, np.sqrt(px ** 2 + ((py - 0.255) / 0.65) ** 2)))
        + (1.0 - _smoothstep(0.05, 0.09, np.sqrt(px ** 2 + ((py - 0.145) / 0.7) ** 2)))
    )
    protect_features = np.clip(protect_features, 0.0, 1.0)
    dark_hair = (1.0 - _smoothstep(0.20, 0.38, lum)) * (1.0 - protect_features) * _smoothstep(0.55, 0.85, face_r)
    dark_hair = cv2.GaussianBlur(dark_hair.astype(np.float32), (11, 11), 2.8).astype(np.float64)
    face_mask = np.clip(face_mask * (1.0 - np.clip(dark_hair * 1.4, 0.0, 1.0)), 0.0, 1.0)
    face_mask = cv2.GaussianBlur(face_mask.astype(np.float32), (13, 13), 3.0).astype(np.float64)

    img = backdrop * (1.0 - face_mask[..., None]) + warped * face_mask[..., None]

    # --- 3. Tile 11: Synthesize Photo-Matched Blinked Eyelids + Gracefully Parted Speaking Mouth ---
    ex = ax - 0.1394
    ey = py + 0.0212
    if blinked:
        # A. Serene closed eyelids sampled directly from her own upper-eyelid skin texture
        lid_patch = np.roll(img, shift=15, axis=0)
        lid_smooth = cv2.GaussianBlur(lid_patch.astype(np.float32), (9, 9), 2.2).astype(np.float64)
        lid_tex = 0.65 * lid_patch + 0.35 * lid_smooth

        u_eye = np.clip(ex / 0.072, -1.0, 1.0)
        in_x = 1.0 - _smoothstep(0.84, 1.06, np.abs(ex) / 0.072)
        lid_up = -0.029 * np.power(np.maximum(0.0, 1.0 - u_eye * u_eye), 0.68) - 0.004 * u_eye
        lid_lo = +0.024 * np.power(np.maximum(0.0, 1.0 - u_eye * u_eye), 0.72) - 0.004 * u_eye
        cover = in_x * _smoothstep(lid_up - 0.008, lid_up + 0.004, ey) * (1.0 - _smoothstep(lid_lo - 0.005, lid_lo + 0.008, ey))
        cover = cv2.GaussianBlur(cover.astype(np.float32), (7, 7), 1.6).astype(np.float64)
        lid_dome = in_x * np.exp(-((ey + 0.009) / 0.020) ** 2)
        lid_tex = np.clip(lid_tex + 0.022 * lid_dome[..., None] * np.array([1.0, 0.94, 0.90]), 0.0, 1.0)
        img = img * (1.0 - cover[..., None]) + lid_tex * cover[..., None]

        closed_y = 0.0095 - 0.0075 * u_eye * u_eye - 0.003 * u_eye
        lash_w = 0.0040 * (0.78 + 0.45 * _smoothstep(-0.3, 0.7, u_eye)) * (1.0 - 0.45 * _smoothstep(0.72, 1.0, np.abs(u_eye)))
        closed_lash = in_x * np.exp(-((ey - closed_y) / np.maximum(lash_w, 0.0014)) ** 2)
        lash_sh = in_x * np.exp(-((ey - (closed_y + 0.0045)) / 0.0065) ** 2)
        lash_col = np.array([26.0, 20.0, 28.0]) / 255.0
        img *= 1.0 - 0.14 * lash_sh[..., None]
        img = img * (1.0 - 0.86 * closed_lash[..., None]) + lash_col * (0.86 * closed_lash[..., None])

        # B. Gracefully parted speaking mouth warped smoothly from her own real photo lips
        mouth_w = np.exp(-((px / 0.102) ** 2))
        upper_zone = _smoothstep(0.205, 0.242, py) * (1.0 - _smoothstep(0.256, 0.264, py)) * mouth_w
        lower_zone = _smoothstep(0.256, 0.264, py) * (1.0 - _smoothstep(0.320, 0.355, py)) * mouth_w
        dy_shift = (+5.5 * upper_zone - 10.5 * lower_zone).astype(np.float32)
        map_x = xx.astype(np.float32)
        map_y = np.clip(yy.astype(np.float32) + dy_shift, 0.0, float(n - 1))
        parted = cv2.remap(img.astype(np.float32), map_x, map_y, interpolation=cv2.INTER_LANCZOS4, borderMode=cv2.BORDER_REPLICATE).astype(np.float64)

        u_lip = np.clip(px / 0.096, -1.0, 1.0)
        in_lip_x = 1.0 - _smoothstep(0.74, 0.98, np.abs(u_lip))
        up_inner = 0.247 + 0.011 * (u_lip ** 2)
        lo_inner = 0.281 - 0.023 * (u_lip ** 2)
        cavity_m = in_lip_x * _smoothstep(up_inner - 0.0025, up_inner + 0.0025, py) * (1.0 - _smoothstep(lo_inner - 0.0025, lo_inner + 0.0025, py))
        cavity_m = cv2.GaussianBlur(cavity_m.astype(np.float32), (5, 5), 0.9).astype(np.float64)
        cavity_col = np.array([56.0, 28.0, 30.0]) / 255.0
        teeth_m = cavity_m * (1.0 - _smoothstep(0.257, 0.265, py)) * (1.0 - _smoothstep(0.48, 0.72, np.abs(u_lip)))
        teeth_shade = 0.76 + 0.20 * _smoothstep(0.247, 0.258, py)
        teeth_col = (np.array([214.0, 206.0, 198.0]) / 255.0) * teeth_shade[..., None]
        parted = parted * (1.0 - cavity_m[..., None]) + cavity_col * cavity_m[..., None]
        parted = parted * (1.0 - 0.72 * teeth_m[..., None]) + teeth_col * (0.72 * teeth_m[..., None])

        mouth_blend = np.exp(-((px / 0.142) ** 2) - (((py - 0.266) / 0.088) ** 2))
        mouth_blend = _smoothstep(0.08, 0.55, mouth_blend)
        img = img * (1.0 - mouth_blend[..., None]) + parted * mouth_blend[..., None]

    # --- 4. Calibrated warm ivory skin in bottom-left UV corner for pole caps/hidden rear vertices ---
    corner_m = (1.0 - _smoothstep(-0.37, -0.31, px)) * _smoothstep(0.31, 0.37, py)
    neck_skin = np.clip(base_skin * np.array([0.85, 0.83, 0.81]), 0.0, 1.0)
    img = img * (1.0 - corner_m[..., None]) + neck_skin * corner_m[..., None]

    # --- 5. Photo-Derived Porcelain Skin Micro-Relief Normal Map & Physically Balanced ORM ---
    img_lum = 0.299 * img[..., 0] + 0.587 * img[..., 1] + 0.114 * img[..., 2]
    blur_lum = cv2.GaussianBlur(img_lum.astype(np.float32), (11, 11), 2.5).astype(np.float64)
    highpass = np.clip((img_lum - blur_lum) * 2.0, -0.15, 0.15)

    hi_forehead = np.exp(-(px / 0.135) ** 2 - ((py + 0.185) / 0.080) ** 2)
    nose_tip_hi = np.exp(-(px / 0.028) ** 2 - ((py - 0.120) / 0.024) ** 2)
    lip_sheen = np.exp(-(px / 0.085) ** 2 - ((py - 0.264) / 0.030) ** 2)
    socket = np.exp(-((ax - 0.1394) / 0.082) ** 2 - ((py + 0.024) / 0.052) ** 2)
    nose_under = np.exp(-(px / 0.052) ** 2 - ((py - 0.155) / 0.018) ** 2)

    skin_height = 0.5 + 0.055 * highpass + 0.018 * pores
    skin_ao = np.clip(0.97 - 0.04 * socket - 0.04 * nose_under, 0.86, 1.0)
    skin_rough = np.clip(0.47 + 0.04 * pores - 0.06 * (hi_forehead + nose_tip_hi) - 0.08 * lip_sheen, 0.34, 0.62)
    skin_metal = np.full((n, n), 0.01, dtype=np.float64)

    return np.clip(img, 0.0, 1.0), np.dstack((skin_ao, skin_rough, skin_metal)), _height_to_normal(skin_height, strength=1.35)


def _gimp_lookdev_pass(path_albedo):
    """Run GIMP 3.2 non-interactive look-dev polish (subtle unsharp/tonal balance + clean PNG save)."""
    if not GIMP_CONSOLE.is_file():
        return False
    tmp_out = path_albedo.with_name("v31_albedo_gimp.png")
    p_in = str(path_albedo).replace("\\", "/")
    p_out = str(tmp_out).replace("\\", "/")
    script = (
        f'(let* ((img (car (gimp-file-load RUN-NONINTERACTIVE "{p_in}"))) '
        f'(drw (vector-ref (car (gimp-image-get-layers img)) 0))) '
        f'(gimp-drawable-brightness-contrast drw 0.005 0.018) '
        f'(gimp-file-save RUN-NONINTERACTIVE img "{p_out}") '
        f'(gimp-image-delete img))'
    )
    try:
        res = subprocess.run(
            [str(GIMP_CONSOLE), "-i", "--batch-interpreter=plug-in-script-fu-eval", "-b", script, "-b", "(gimp-quit 0)"],
            capture_output=True, text=True, timeout=150
        )
        if res.returncode == 0 and tmp_out.is_file():
            im = Image.open(tmp_out)
            if im.size == (TILE * 4, TILE * 3):
                im.close()
                shutil.move(str(tmp_out), str(path_albedo))
                return True
            im.close()
            tmp_out.unlink(missing_ok=True)
    except Exception:
        tmp_out.unlink(missing_ok=True)
    return False


def build_atlas():
    OUT_DIR.mkdir(parents=True, exist_ok=True)

    tiles_a = [None] * 12
    tiles_o = [None] * 12
    tiles_n = [None] * 12

    # Calibrate bare hand/throat skin directly from Nano Banana Pro v31_face.png!
    warped_ref = _load_warped_nano_face()
    hand_rgb = np.clip(_sample_lyria_skin(warped_ref) * np.array([0.85, 0.83, 0.81]), 0.0, 1.0)
    hand_hex = "{:02x}{:02x}{:02x}".format(*(int(round(c * 255.0)) for c in hand_rgb))

    # Bottom row (0..3)
    tiles_a[0], tiles_o[0], tiles_n[0] = _make_velvet_tile(3100, "272a43", stardust=True, rough_base=0.78)
    tiles_a[1], tiles_o[1], tiles_n[1] = _make_embroidered_silk_tile(3101, "303352")
    tiles_a[2], tiles_o[2], tiles_n[2] = _make_metal_tile(3102, "cbb282", metallic_val=0.90, rough_base=0.24, is_gold=True)
    tiles_a[3], tiles_o[3], tiles_n[3] = _paint_lyria_portrait(blinked=False)

    # Middle row (4..7)
    tiles_a[4], tiles_o[4], tiles_n[4] = _make_sapphire_gem_tile(3104, "84b4fa", emissive=True)
    tiles_a[5], tiles_o[5], tiles_n[5] = _make_metal_tile(3105, "bcc5d6", metallic_val=0.91, rough_base=0.22, is_gold=False)
    tiles_a[6], tiles_o[6], tiles_n[6] = _make_dark_hair_tile(3106, "1a1b2a")
    tiles_a[7], tiles_o[7], tiles_n[7] = _make_silk_lining_tile(3107, "221f37")

    # Top row (8..11)
    tiles_a[8], tiles_o[8], tiles_n[8] = _make_clean_skin_tile(3108, hand_hex)
    tiles_a[9], tiles_o[9], tiles_n[9] = _make_sapphire_gem_tile(3109, "4162a6", emissive=False)
    tiles_a[10], tiles_o[10], tiles_n[10] = _make_brocade_tile(3110, "2c2f4c")
    tiles_a[11], tiles_o[11], tiles_n[11] = _paint_lyria_portrait(blinked=True)

    def _save(tiles, filename):
        atlas = np.vstack([np.hstack(tiles[r:r + 4]) for r in (8, 4, 0)])
        rgb = np.clip(atlas * 255.0 + 0.5, 0.0, 255.0).astype(np.uint8)
        out = OUT_DIR / filename
        Image.fromarray(rgb, mode="RGB").save(out, format="PNG", optimize=True)
        return out

    p_albedo = _save(tiles_a, "v31_albedo.png")
    p_normal = _save(tiles_n, "v31_normal.png")
    p_orm = _save(tiles_o, "v31_orm.png")
    print(f"V31 NANO BANANA PRO PBR ATLAS BUILT: {p_albedo.name}, {p_normal.name}, {p_orm.name} (2048x1536, hand_skin=#{hand_hex})")


if __name__ == "__main__":
    build_atlas()
