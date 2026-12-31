"""Reproducible 2048x1536 (512x512 per tile) photorealistic PBR atlas generator for #01 Kaelen Vash.

Team 1 — Atelier Solaris ("The Sand-Star Drifter"):
Generates:
    tools/sunday/textures/v01_albedo.png  (sRGB 2048x1536, 4x3 tiles, GIMP 3.2 look-dev polished)
    tools/sunday/textures/v01_normal.png  (OpenGL tangent-space normal map 2048x1536)
    tools/sunday/textures/v01_orm.png     (R=AO, G=Roughness, B=Metallic 2048x1536)

Atlas row layout (PNG top-to-bottom -> glTF V=0..1):
    Row 0 (top,    V=0/3..1/3): tiles 8, 9, 10, 11
    Row 1 (middle, V=1/3..2/3): tiles 4, 5,  6,  7
    Row 2 (bottom, V=2/3..3/3): tiles 0, 1,  2,  3

Tile legend:
    0: Sun-bleached ochre/sand heavy desert linen (hood, shemagh, cape, sleeves, bedroll)
    1: Sun-washed raw cream/ivory linen (inner V-tunic, center tabard, forearm/shin wraps)
    2: Sand-pitted oxidized bronze / aged brass (goggle accents, buckles, canteen cap, compass)
    3: Weathered dusty-umber desert coat canvas (side coat flaps, vest flanks, backpack body)
    4: Glowing turquoise storm-goggle optical core (emissive Pilot light)
    5: Sand-pitted dark gunmetal / brushed steel (respirator snout, canisters, belt buckle, antenna)
    6: Deep charcoal-umber nomad twill / respirator seal (bloused trousers, balaclava, boot soles)
    7: Cracked sun-baked saddle leather (X-bandolier, utility belt, satchels, boots, gloves)
    8: Twisted raw hemp rope & stitched hem binding (backpack rope coil, cordage, hem stitching)
    9: Deep turquoise-tinted optical goggle glass (goggle outer lenses, wrist compass dial)
   10: Weathered russet/oxblood desert hide & deep lining (left shoulder mantle, cape/hood lining)
   11: Weathered olive-sage expedition canvas (signature left-thigh field chart/map pouch)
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
GIMP_CONSOLE = Path(r"C:\Users\lakdu\AppData\Local\Programs\GIMP 3\bin\gimp-console-3.2.exe")


def _hex(code):
    return np.array([int(code[i:i + 2], 16) / 255.0 for i in (0, 2, 4)], dtype=np.float64)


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
        amp *= 0.56
    return acc / max(total, 1e-6)


def _height_to_normal(height, strength=2.6):
    dx = (np.roll(height, -1, axis=1) - np.roll(height, 1, axis=1)) * 0.5 * strength
    dy = (np.roll(height, -1, axis=0) - np.roll(height, 1, axis=0)) * 0.5 * strength
    nx = -dx
    ny = dy  # OpenGL +Y up (PNG row 0 is top -> dH/dy_up = -dH/dy_png -> ny = +dy)
    nz = np.ones_like(height)
    inv = 1.0 / np.sqrt(nx * nx + ny * ny + nz * nz + 1e-8)
    return np.dstack((nx * inv * 0.5 + 0.5, ny * inv * 0.5 + 0.5, nz * inv * 0.5 + 0.5))


def _make_desert_linen_tile(
    seed,
    base_hex,
    weave_freq=76.0,
    rough_base=0.86,
    dust_amount=0.14,
    slub_strength=0.18,
    stitch_rows=False,
    dust_gradient=False,
):
    """Coarse sun-bleached desert linen / heavy canvas weave with dust settling & optional hem stitching."""
    rng = np.random.default_rng(seed)
    n = TILE
    y, x = np.mgrid[0:n, 0:n]
    u = x / float(n)
    v = y / float(n)

    macro = _tile_noise(rng, n, (2, 4, 6))
    med = _tile_noise(rng, n, (8, 16, 28))
    fine = cv2.GaussianBlur(rng.normal(0.0, 1.0, (n, n)).astype(np.float32), (3, 3), 0.72).astype(np.float64)

    # Irregular organic raw-linen warp & weft threads (slightly jittered by macro tension)
    uw = u + 0.004 * macro
    vw = v + 0.004 * med
    warp = np.sin(2.0 * pi * uw * weave_freq)
    weft = np.sin(2.0 * pi * vw * weave_freq)
    # Basket/plain linen over-under crossing
    crossing = np.sin(2.0 * pi * uw * weave_freq) * np.cos(2.0 * pi * vw * weave_freq)
    diag = 0.5 * np.sin(2.0 * pi * (uw * weave_freq * 0.5 + vw * weave_freq * 0.5))
    weave = 0.44 * crossing + 0.24 * warp + 0.20 * weft + 0.12 * diag

    # Organic raw-linen fiber slubs (thickened yarn streaks along warp & weft)
    slub_u = np.sin(2.0 * pi * (u * 29.0 + 0.14 * macro)) * np.exp(-((np.sin(pi * (v * 9.0 + 0.3 * med))) / 0.22) ** 2)
    slub_v = np.sin(2.0 * pi * (v * 34.0 + 0.12 * med)) * np.exp(-((np.sin(pi * (u * 7.0 - 0.25 * macro))) / 0.24) ** 2)
    slub = slub_strength * (0.55 * slub_u + 0.45 * slub_v)

    drape = 0.58 * macro + 0.26 * med
    height = 0.50 + 0.13 * weave + 0.08 * slub + 0.075 * drape + 0.028 * fine

    # Subtle stitched hem-line micro-relief (normal-driven, ultra-clean with zero artificial stripes)
    stitch_ao = np.zeros((n, n), dtype=np.float64)
    if stitch_rows:
        sv = 0.045
        dist_v = np.abs(((v - sv + 0.5) % 1.0) - 0.5)
        dash = np.clip(np.sin(2.0 * pi * u * 44.0), 0.0, 1.0) ** 0.8
        thread = np.exp(-((dist_v) / 0.0038) ** 2) * dash
        groove = np.exp(-((dist_v) / 0.0075) ** 2) * (1.0 - dash)
        height += 0.11 * thread - 0.035 * groove
        stitch_ao += 0.045 * groove

    ao = np.clip(0.945 + 0.045 * drape + 0.032 * weave - stitch_ao, 0.76, 1.0)

    # Sun-bleached highs + warm desert sand dust settling in weave valleys & lower folds
    bleach = np.clip(macro * 0.42 + 0.14, 0.0, 0.36)
    dust = np.clip(-drape * 0.55 - 0.18 * weave + 0.14 * med, 0.0, 1.0)
    if dust_gradient:
        # Extra desert sand weathering toward lower hem (v -> 1 in PNG / bottom of panels)
        hem_wear = np.clip((v - 0.55) / 0.45, 0.0, 1.0) ** 1.6
        dust = np.clip(dust + 0.45 * hem_wear, 0.0, 1.0)

    base = _hex(base_hex)
    sand_col = _hex("bfa987")
    sun_col = _hex("dcd0b8")
    tone = 0.99 + 0.055 * drape + 0.042 * weave + 0.025 * slub + 0.016 * fine
    albedo = base * tone[..., None] * ao[..., None]
    albedo = albedo * (1.0 - dust_amount * dust[..., None]) + sand_col * (dust_amount * dust[..., None])
    albedo = albedo * (1.0 - 0.09 * bleach[..., None]) + sun_col * (0.09 * bleach[..., None])
    albedo = np.clip(albedo, 0.0, 1.0)

    rough = np.clip(rough_base + 0.055 * med + 0.04 * dust - 0.03 * weave + 0.02 * fine, 0.72, 0.97)
    metal = np.full((n, n), 0.012, dtype=np.float64)
    return albedo, np.dstack((ao, rough, metal)), _height_to_normal(height, strength=3.4)


def _make_cracked_leather_tile(seed, base_hex="67442d", rough_base=0.58):
    """Cracked sun-baked desert saddle leather with pebble grain, stress cracks & burnished ridges."""
    rng = np.random.default_rng(seed)
    n = TILE
    y, x = np.mgrid[0:n, 0:n]
    u = x / float(n)
    v = y / float(n)

    macro = _tile_noise(rng, n, (2, 4, 6))
    med = _tile_noise(rng, n, (8, 16, 28))
    hi = _tile_noise(rng, n, (32, 56, 84))
    fine = cv2.GaussianBlur(rng.normal(0.0, 1.0, (n, n)).astype(np.float32), (3, 3), 0.7).astype(np.float64)

    # Full-grain organic pebble hide
    wu = u + 0.020 * med
    wv = v + 0.020 * macro
    pebble = (
        np.abs(np.sin(2.0 * pi * wu * 44.0 + 1.5 * hi) * np.cos(2.0 * pi * wv * 44.0 - 1.3 * med))
        + 0.48 * np.abs(np.sin(2.0 * pi * (wu * 66.0 + wv * 33.0)) * np.cos(2.0 * pi * (wv * 66.0 - wu * 33.0)))
    )
    pebble = (pebble - np.mean(pebble)) / (np.std(pebble) + 1e-6)

    # Sun-baked dry stress cracks (sharp thin dark grooves with light dried edges)
    crack_field = np.abs(np.sin(2.0 * pi * (u * 3.0 + v * 2.0 + 0.28 * macro + 0.14 * med)))
    crack_field2 = np.abs(np.sin(2.0 * pi * (u * 5.0 - v * 4.0 + 0.22 * med + 0.10 * hi)))
    cracks = np.exp(-((crack_field) / 0.065) ** 2) * 0.72 + np.exp(-((crack_field2) / 0.055) ** 2) * 0.48
    cracks = np.clip(cracks * np.clip(0.55 - 0.55 * macro, 0.2, 1.0), 0.0, 1.0)
    crack_lip = np.exp(-((crack_field - 0.09) / 0.05) ** 2) * 0.35

    height = 0.54 + 0.095 * pebble - 0.19 * cracks + 0.04 * crack_lip + 0.075 * macro + 0.025 * fine
    ao = np.clip(0.95 - 0.24 * cracks + 0.04 * pebble, 0.64, 1.0)

    burnish = np.clip(macro * 0.42 + 0.22, 0.0, 0.44)
    dust = np.clip(cracks * 0.45 + np.clip(-macro, 0.0, 0.5) * 0.35, 0.0, 0.6)
    base = _hex(base_hex)
    tone = 0.98 + 0.08 * macro + 0.04 * pebble - 0.16 * cracks + 0.07 * crack_lip
    albedo = base * tone[..., None] * ao[..., None]
    albedo += burnish[..., None] * np.array([0.075, 0.044, 0.018])
    albedo += dust[..., None] * np.array([0.055, 0.048, 0.036])
    albedo = np.clip(albedo, 0.0, 1.0)

    rough = np.clip(rough_base - 0.15 * burnish + 0.20 * cracks + 0.08 * dust + 0.035 * fine, 0.34, 0.88)
    metal = np.full((n, n), 0.02, dtype=np.float64)
    return albedo, np.dstack((ao, rough, metal)), _height_to_normal(height, strength=3.6)


def _make_pitted_metal_tile(seed, base_hex, metallic_val=0.84, rough_base=0.34, is_bronze=False):
    """Sand-pitted oxidized bronze or dark weathered gunmetal steel with desert abrasion."""
    rng = np.random.default_rng(seed)
    n = TILE
    y, x = np.mgrid[0:n, 0:n]
    u = x / float(n)
    v = y / float(n)

    macro = _tile_noise(rng, n, (2, 4, 8))
    med = _tile_noise(rng, n, (10, 20, 34))
    fine = cv2.GaussianBlur(rng.normal(0.0, 1.0, (n, n)).astype(np.float32), (3, 3), 0.65).astype(np.float64)

    # Anisotropic directional metal brushing
    streak = rng.normal(0.0, 1.0, (n, 1)) * np.ones((1, n))
    streak = cv2.GaussianBlur(streak.astype(np.float32), (1, 5), 0.85).astype(np.float64)
    brush = 0.55 * streak * 0.22 + 0.45 * np.sin(2.0 * pi * (v * 116.0 + 0.06 * macro)) * 0.22

    # Windblown desert sand-pitting micro-craters (fine realistic abrasion, never polka-dots)
    pits = np.zeros((n, n), dtype=np.float64)
    for _ in range(180):
        pu, pv = rng.uniform(0, n, 2)
        pr = rng.uniform(1.1, 2.8)
        du = ((x - pu + n * 0.5) % n) - n * 0.5
        dv = ((y - pv + n * 0.5) % n) - n * 0.5
        pits += np.exp(-(du * du + dv * dv) / (pr * pr)) * rng.uniform(0.22, 0.55)
    pits = np.clip(pits, 0.0, 0.85)

    # Fine abrasion scratches from sand & rock
    scratches = np.zeros((n, n), dtype=np.float64)
    for _ in range(36):
        su, sv = rng.uniform(0, n, 2)
        ang = rng.uniform(-0.45, 0.45) if is_bronze else rng.uniform(-pi, pi)
        ca, sa = cos(ang), sin(ang)
        du = ((x - su + n * 0.5) % n) - n * 0.5
        dv = ((y - sv + n * 0.5) % n) - n * 0.5
        along = du * ca + dv * sa
        across = -du * sa + dv * ca
        scratches += np.exp(-(along / rng.uniform(28, 95)) ** 2 - (across / rng.uniform(0.65, 1.25)) ** 2) * rng.uniform(0.22, 0.58)
    scratches = np.clip(scratches, 0.0, 0.85)

    patina = np.clip(-macro * 0.42 + 0.22 * med + 0.22 * pits, 0.0, 0.78)
    height = 0.54 + 0.05 * macro + 0.06 * brush - 0.13 * pits - 0.09 * scratches + 0.02 * fine
    ao = np.clip(0.97 - 0.07 * pits - 0.07 * patina - 0.04 * scratches, 0.80, 1.0)

    base = _hex(base_hex)
    tone = 0.98 + 0.06 * macro + 0.04 * brush + 0.09 * scratches - 0.04 * pits
    albedo = base * tone[..., None] * ao[..., None]
    if is_bronze:
        # Warm antique bronze with subtle oxidized teal-brown patina in sand pits
        albedo += patina[..., None] * np.array([-0.055, 0.014, 0.006])
        albedo += scratches[..., None] * np.array([0.09, 0.065, 0.032])
    else:
        # Dark sand-blasted gunmetal steel with subtle dusty pits & bright steel scratches
        albedo += pits[..., None] * np.array([0.032, 0.026, 0.018])
        albedo += scratches[..., None] * np.array([0.085, 0.090, 0.095])
    albedo = np.clip(albedo, 0.0, 1.0)

    rough = np.clip(rough_base + 0.16 * patina + 0.10 * pits - 0.10 * scratches + 0.025 * brush, 0.18, 0.68)
    metal = np.clip(metallic_val - 0.22 * patina - 0.12 * pits + 0.08 * scratches, 0.42, 0.95)
    return albedo, np.dstack((ao, rough, metal)), _height_to_normal(height, strength=3.2)


def _make_hemp_rope_tile(seed, base_hex="baa98c"):
    """Twisted expedition hemp rope & heavy raw twine cordage."""
    rng = np.random.default_rng(seed)
    n = TILE
    y, x = np.mgrid[0:n, 0:n]
    u = x / float(n)
    v = y / float(n)

    macro = _tile_noise(rng, n, (2, 4, 8))
    fine = cv2.GaussianBlur(rng.normal(0.0, 1.0, (n, n)).astype(np.float32), (3, 3), 0.7).astype(np.float64)

    strand = np.sin(2.0 * pi * (u * 26.0 + v * 14.0 + 0.06 * macro))
    fiber = np.sin(2.0 * pi * (u * 82.0 + v * 44.0))
    height = 0.50 + 0.20 * strand + 0.07 * fiber + 0.05 * macro + 0.03 * fine
    ao = np.clip(0.88 + 0.12 * strand, 0.68, 1.0)
    base = _hex(base_hex)
    albedo = np.clip(base * (0.97 + 0.09 * strand + 0.04 * fiber + 0.05 * macro)[..., None] * ao[..., None], 0.0, 1.0)
    rough = np.clip(0.90 - 0.04 * strand + 0.03 * fine, 0.80, 0.97)
    metal = np.full((n, n), 0.008, dtype=np.float64)
    return albedo, np.dstack((ao, rough, metal)), _height_to_normal(height, strength=3.8)


def _make_turquoise_signal_tile(seed, base_hex="36d8ef"):
    """Luminous glowing turquoise optical storm-goggle lens core (emissive Tile 4)."""
    n = TILE
    y, x = np.mgrid[0:n, 0:n]
    u = x / float(n) - 0.5
    v = y / float(n) - 0.5
    r = np.sqrt(u * u + v * v)

    # Smooth luminous crystalline turquoise optical lens core (silky glow, zero bullseye ripples)
    core_glow = np.exp(-(r / 0.38) ** 2)
    hot_spot = np.exp(-(((u + 0.07) ** 2 + (v + 0.07) ** 2) / (0.16 ** 2)))
    ring = np.exp(-((r - 0.32) / 0.045) ** 2)

    base = _hex(base_hex)
    hot = _hex("ccfaff")
    deep = _hex("168ca6")
    albedo = deep * (1.0 - core_glow[..., None]) + base * core_glow[..., None]
    albedo += (0.34 * hot_spot + 0.14 * ring)[..., None] * (hot - base)
    albedo = np.clip(albedo, 0.0, 1.0)

    orm = np.dstack((np.ones((n, n)), np.full((n, n), 0.14), np.full((n, n), 0.05)))
    normal = _height_to_normal(0.5 + 0.03 * ring, strength=1.2)
    return albedo, orm, normal


def _make_optical_glass_tile(seed, base_hex="1c4f5c"):
    """Curved storm-goggle tinted optical glass with crisp desert-sky specular sheen."""
    n = TILE
    y, x = np.mgrid[0:n, 0:n]
    u = x / float(n)
    v = y / float(n)

    sheen1 = 0.22 * np.exp(-((u + v - 0.78) / 0.16) ** 2)
    sheen2 = 0.10 * np.exp(-((u + v - 1.25) / 0.24) ** 2)
    ring = 0.06 * np.exp(-((np.sqrt((u - 0.5) ** 2 + (v - 0.5) ** 2) - 0.38) / 0.05) ** 2)
    base = _hex(base_hex)
    albedo = np.clip(
        base
        + (sheen1 + sheen2)[..., None] * np.array([0.28, 0.62, 0.68])
        + ring[..., None] * np.array([0.12, 0.30, 0.34]),
        0.0, 1.0,
    )
    orm = np.dstack((np.full((n, n), 0.98), np.full((n, n), 0.09), np.full((n, n), 0.16)))
    normal = _height_to_normal(np.full((n, n), 0.5), strength=0.4)
    return albedo, orm, normal


def _gimp_lookdev_pass(path_albedo):
    """Run GIMP 3.2 non-interactive GEGL look-dev pass (tactile micro-clarity + warm desert polish)."""
    if not GIMP_CONSOLE.is_file():
        print("GIMP_LOOKDEV skipped (gimp-console-3.2.exe not found)", flush=True)
        return False

    tmp_out = path_albedo.with_name("v01_albedo_gimp.png")
    p_in = str(path_albedo).replace("\\", "/")
    p_out = str(tmp_out).replace("\\", "/")

    # GIMP 3.2 native Python-Fu GEGL look-dev pass (tactile micro-clarity; strip venv from PATH)
    import os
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
        "f1 = Gimp.DrawableFilter.new(drw, 'gegl:unsharp-mask', 'tactile')\n"
        "c1 = f1.get_config()\n"
        "c1.set_property('std-dev', 1.35)\n"
        "c1.set_property('scale', 0.24)\n"
        "c1.set_property('threshold', 0.01)\n"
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
            timeout=45,
        )
        if res.returncode == 0 and tmp_out.is_file():
            im = Image.open(tmp_out)
            size = im.size
            mode = im.mode
            im.close()
            if size == (TILE * 4, TILE * 3):
                if mode != "RGB":
                    Image.open(tmp_out).convert("RGB").save(path_albedo, format="PNG", optimize=True)
                    tmp_out.unlink(missing_ok=True)
                else:
                    shutil.move(str(tmp_out), str(path_albedo))
                print("GIMP_LOOKDEV_OK gegl:unsharp-mask applied cleanly (2048x1536 RGB)", flush=True)
                return True
            tmp_out.unlink(missing_ok=True)
        else:
            print(f"GIMP_LOOKDEV_WARN rc={res.returncode} stderr={res.stderr.strip()[:200]}", flush=True)
            tmp_out.unlink(missing_ok=True)
    except Exception as exc:
        print(f"GIMP_LOOKDEV_ERR {exc}", flush=True)
        tmp_out.unlink(missing_ok=True)
    return False


def build_atlas():
    OUT_DIR.mkdir(parents=True, exist_ok=True)

    tiles_a = [None] * 12
    tiles_o = [None] * 12
    tiles_n = [None] * 12

    # Bottom row (0..3)
    # 0: Sun-bleached ochre/sand heavy desert linen (hood, shemagh, cape, sleeves, bedroll)
    tiles_a[0], tiles_o[0], tiles_n[0] = _make_desert_linen_tile(
        100, "9b886c", weave_freq=74.0, rough_base=0.86, dust_amount=0.15, slub_strength=0.20, stitch_rows=False,
    )
    # 1: Sun-washed raw cream/ivory linen (inner V-tunic, center tabard, forearm/shin wraps)
    tiles_a[1], tiles_o[1], tiles_n[1] = _make_desert_linen_tile(
        101, "b9a88c", weave_freq=86.0, rough_base=0.83, dust_amount=0.12, slub_strength=0.16, stitch_rows=False,
    )
    # 2: Sand-pitted oxidized bronze / aged brass
    tiles_a[2], tiles_o[2], tiles_n[2] = _make_pitted_metal_tile(
        102, "9e7949", metallic_val=0.85, rough_base=0.33, is_bronze=True,
    )
    # 3: Weathered dusty-umber desert coat canvas (side coat flaps, outer vest, backpack body)
    tiles_a[3], tiles_o[3], tiles_n[3] = _make_desert_linen_tile(
        103, "745e49", weave_freq=66.0, rough_base=0.88, dust_amount=0.20, slub_strength=0.22, stitch_rows=True, dust_gradient=True,
    )

    # Middle row (4..7)
    # 4: Glowing turquoise storm-goggle optical core (emissive!)
    tiles_a[4], tiles_o[4], tiles_n[4] = _make_turquoise_signal_tile(104, "36d8ef")
    # 5: Sand-pitted dark gunmetal / weathered steel
    tiles_a[5], tiles_o[5], tiles_n[5] = _make_pitted_metal_tile(
        105, "4e565e", metallic_val=0.82, rough_base=0.35, is_bronze=False,
    )
    # 6: Deep charcoal-umber nomad twill / trousers / respirator seal
    tiles_a[6], tiles_o[6], tiles_n[6] = _make_desert_linen_tile(
        106, "39302a", weave_freq=92.0, rough_base=0.86, dust_amount=0.09, slub_strength=0.12,
    )
    # 7: Cracked sun-baked saddle leather
    tiles_a[7], tiles_o[7], tiles_n[7] = _make_cracked_leather_tile(107, "68452e", rough_base=0.56)

    # Top row (8..11)
    # 8: Twisted raw hemp rope & stitched hem cordage
    tiles_a[8], tiles_o[8], tiles_n[8] = _make_hemp_rope_tile(108, "bda98a")
    # 9: Deep turquoise-tinted optical goggle glass
    tiles_a[9], tiles_o[9], tiles_n[9] = _make_optical_glass_tile(109, "1c4f5c")
    # 10: Weathered russet/oxblood desert hide & deep lining (left shoulder mantle, cape/hood underside)
    tiles_a[10], tiles_o[10], tiles_n[10] = _make_cracked_leather_tile(110, "674034", rough_base=0.72)
    # 11: Weathered olive-sage expedition canvas (signature left-thigh field chart/map pouch)
    tiles_a[11], tiles_o[11], tiles_n[11] = _make_desert_linen_tile(
        111, "6f7b5d", weave_freq=80.0, rough_base=0.86, dust_amount=0.14, slub_strength=0.16, stitch_rows=True,
    )

    # Stack rows in PNG top-to-bottom order: top=(8..11), mid=(4..7), bottom=(0..3)
    def _save(tiles, filename):
        atlas = np.vstack([np.hstack(tiles[r:r + 4]) for r in (8, 4, 0)])
        rgb = np.clip(atlas * 255.0 + 0.5, 0.0, 255.0).astype(np.uint8)
        out = OUT_DIR / filename
        Image.fromarray(rgb, mode="RGB").save(out, format="PNG", optimize=True)
        return out

    p_albedo = _save(tiles_a, "v01_albedo.png")
    p_orm = _save(tiles_o, "v01_orm.png")
    p_normal = _save(tiles_n, "v01_normal.png")

    _gimp_lookdev_pass(p_albedo)
    print(f"PAINTED_V01_ATLAS albedo={p_albedo} orm={p_orm} normal={p_normal}", flush=True)


if __name__ == "__main__":
    build_atlas()
