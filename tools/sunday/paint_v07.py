"""Reproducible 2048x1536 (512x512 per tile) photorealistic PBR atlas generator for #07 Silas Vane.

Team 1 — Atelier Solaris (Elena Vance)
Generates GIMP 3.2-enhanced PBR atlases:
    tools/sunday/textures/v07_albedo.png  (sRGB 2048x1536, 4x3 tiles)
    tools/sunday/textures/v07_normal.png  (OpenGL tangent-space normal map 2048x1536)
    tools/sunday/textures/v07_orm.png     (R=AO, G=Roughness, B=Metallic 2048x1536)

Atlas row layout (PNG top-to-bottom -> Blender V=1..0):
    Row 0 (top):    tiles  8 (stitch/trim), 9 (obsidian mesh), 10 (shadow lining), 11 (violet optics)
    Row 1 (middle): tiles  4 (cyan vents),  5 (slate titanium), 6 (charcoal twill), 7 (harness leather)
    Row 2 (bottom): tiles  0 (plum canvas), 1 (indigo coat),    2 (gunmetal trim),  3 (carbon mask)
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
        amp *= 0.55
    return acc / max(total, 1e-6)


def _height_to_normal(height, strength=2.4):
    dx = (np.roll(height, -1, axis=1) - np.roll(height, 1, axis=1)) * 0.5 * strength
    dy = (np.roll(height, -1, axis=0) - np.roll(height, 1, axis=0)) * 0.5 * strength
    nx = -dx
    ny = dy  # OpenGL +Y up (PNG row 0 is top)
    nz = np.ones_like(height)
    inv = 1.0 / np.sqrt(nx * nx + ny * ny + nz * nz + 1e-8)
    return np.dstack((nx * inv * 0.5 + 0.5, ny * inv * 0.5 + 0.5, nz * inv * 0.5 + 0.5))


def _make_waxed_canvas_tile(seed, base_hex, alt_hex, weave_freq=96.0, rough_base=0.78, dust_strength=0.14):
    """Heavy waxed nebula-scout canvas with diagonal twill weave, subtle cosmic mottling, and edge wear."""
    rng = np.random.default_rng(seed)
    n = TILE
    y, x = np.mgrid[0:n, 0:n]
    u = x / float(n)
    v = y / float(n)

    macro = _tile_noise(rng, n, (2, 4, 6))
    med = _tile_noise(rng, n, (8, 16, 28))
    fine = cv2.GaussianBlur(rng.normal(0.0, 1.0, (n, n)).astype(np.float32), (3, 3), 0.7).astype(np.float64)

    # Heavy scout waxed canvas twill weave + organic thread slubs
    diag1 = np.sin(2.0 * pi * (u * weave_freq + v * weave_freq * 0.5))
    diag2 = np.sin(2.0 * pi * (u * weave_freq * 0.5 - v * weave_freq))
    warp = np.sin(2.0 * pi * u * weave_freq * 1.15)
    weft = np.cos(2.0 * pi * v * weave_freq * 1.15)
    twill = 0.48 * diag1 + 0.24 * diag2 + 0.28 * (warp * weft)
    slub = np.sin(2.0 * pi * (v * 34.0 + 0.08 * macro)) * 0.14 + np.sin(2.0 * pi * (u * 29.0 - 0.07 * med)) * 0.10
    drape = 0.58 * macro + 0.26 * med

    # Subtle weathered nebula-dust & waxed sheen variation (matches 07.jpg's dusty plum/indigo cloth)
    mottle = np.clip(0.5 + 0.48 * macro + 0.22 * med, 0.0, 1.0)
    wax_sheen = np.clip(macro * 0.4 + 0.2, 0.0, 0.45)

    height = 0.5 + 0.12 * twill + 0.045 * slub + 0.075 * drape + 0.025 * fine
    ao = np.clip(0.95 + 0.045 * drape + 0.03 * twill - 0.04 * np.clip(-macro, 0.0, 1.0), 0.80, 1.0)
    tone = 0.98 + 0.055 * drape + 0.042 * twill + 0.022 * med + 0.015 * fine

    c0 = _hex(base_hex)
    c1 = _hex(alt_hex)
    mixed = c0 * (1.0 - 0.34 * mottle[..., None]) + c1 * (0.34 * mottle[..., None])
    dust = np.clip(-drape * 0.55 + 0.20 * med, 0.0, 0.45) * dust_strength
    albedo = np.clip(mixed * tone[..., None] * ao[..., None] + dust[..., None] * np.array([0.09, 0.08, 0.11]), 0.0, 1.0)

    rough = np.clip(rough_base - 0.09 * wax_sheen + 0.055 * med - 0.025 * twill + 0.02 * fine, 0.60, 0.95)
    metal = np.full((n, n), 0.015, dtype=np.float64)
    return albedo, np.dstack((ao, rough, metal)), _height_to_normal(height, strength=3.1)


def _make_titanium_tile(seed, base_hex, metallic_val=0.78, rough_base=0.34, scratch_count=42):
    """Anodized dark slate-titanium armor plate with directional brushing, fine scratches, and patina."""
    rng = np.random.default_rng(seed)
    n = TILE
    y, x = np.mgrid[0:n, 0:n]
    u = x / float(n)
    v = y / float(n)

    macro = _tile_noise(rng, n, (2, 4, 8))
    med = _tile_noise(rng, n, (10, 20, 34))
    fine = cv2.GaussianBlur(rng.normal(0.0, 1.0, (n, n)).astype(np.float32), (3, 3), 0.65).astype(np.float64)

    # Fine anisotropic directional brushing
    streak = rng.normal(0.0, 1.0, (n, 1)) * np.ones((1, n))
    streak = cv2.GaussianBlur(streak.astype(np.float32), (1, 5), 0.85).astype(np.float64)
    brush = 0.58 * streak * 0.22 + 0.42 * np.sin(2.0 * pi * (v * 128.0 + 0.05 * macro)) * 0.22

    # Crisp tactical micro-scratches & weathered edge chips
    scratches = np.zeros((n, n), dtype=np.float64)
    for _ in range(scratch_count):
        su, sv = rng.uniform(0, n, 2)
        ang = rng.uniform(-pi, pi)
        ca, sa = cos(ang), sin(ang)
        du = ((x - su + n * 0.5) % n) - n * 0.5
        dv = ((y - sv + n * 0.5) % n) - n * 0.5
        along = du * ca + dv * sa
        across = -du * sa + dv * ca
        scratches += (
            np.exp(-(along / rng.uniform(22.0, 95.0)) ** 2 - (across / rng.uniform(0.65, 1.35)) ** 2)
            * rng.uniform(0.28, 0.72)
        )
    scratches = np.clip(scratches, 0.0, 0.95)

    patina = np.clip(-macro * 0.38 + 0.20 * med, 0.0, 0.65)
    height = 0.52 + 0.055 * macro + 0.07 * brush - 0.14 * scratches + 0.015 * fine
    ao = np.clip(0.96 - 0.09 * patina - 0.06 * scratches, 0.76, 1.0)
    tone = 0.98 + 0.06 * macro + 0.045 * brush + 0.12 * scratches

    base = _hex(base_hex)
    albedo = np.clip(base * tone[..., None] * ao[..., None] + scratches[..., None] * np.array([0.09, 0.095, 0.11]), 0.0, 1.0)
    rough = np.clip(rough_base + 0.12 * patina - 0.09 * scratches + 0.03 * brush + 0.018 * fine, 0.16, 0.64)
    metal = np.clip(metallic_val - 0.14 * patina + 0.09 * scratches, 0.35, 0.95)
    return albedo, np.dstack((ao, rough, metal)), _height_to_normal(height, strength=2.8)


def _make_carbon_mask_tile(seed, base_hex="2a2834"):
    """Bead-blasted matte stealth carbon-composite for Silas's continuous faceplate & respirator."""
    rng = np.random.default_rng(seed)
    n = TILE
    y, x = np.mgrid[0:n, 0:n]
    u = x / float(n)
    v = y / float(n)

    macro = _tile_noise(rng, n, (2, 4, 8))
    med = _tile_noise(rng, n, (12, 24, 40))
    grain = cv2.GaussianBlur(rng.normal(0.0, 1.0, (n, n)).astype(np.float32), (3, 3), 0.55).astype(np.float64)
    micro_weave = np.sin(2.0 * pi * (u * 112.0 + v * 56.0)) * np.cos(2.0 * pi * (v * 112.0 - u * 56.0))

    height = 0.50 + 0.04 * macro + 0.035 * micro_weave + 0.045 * grain
    ao = np.clip(0.95 + 0.04 * macro + 0.02 * med, 0.84, 1.0)
    tone = 0.98 + 0.06 * macro + 0.025 * med + 0.02 * grain
    base = _hex(base_hex)
    albedo = np.clip(base * tone[..., None] * ao[..., None], 0.0, 1.0)
    rough = np.clip(0.46 + 0.06 * med + 0.035 * grain - 0.03 * macro, 0.32, 0.62)
    metal = np.clip(0.32 + 0.06 * macro - 0.04 * med, 0.22, 0.44)
    return albedo, np.dstack((ao, rough, metal)), _height_to_normal(height, strength=2.2)


def _make_leather_tile(seed, base_hex="624633"):
    """Distressed full-grain tobacco-brown scout leather with pebble cells, creases, and warm burnish."""
    rng = np.random.default_rng(seed)
    n = TILE
    y, x = np.mgrid[0:n, 0:n]
    u = x / float(n)
    v = y / float(n)

    macro = _tile_noise(rng, n, (2, 4, 6))
    med = _tile_noise(rng, n, (8, 16, 28))
    hi = _tile_noise(rng, n, (32, 56, 84))
    fine = cv2.GaussianBlur(rng.normal(0.0, 1.0, (n, n)).astype(np.float32), (3, 3), 0.7).astype(np.float64)

    wu = u + 0.019 * med
    wv = v + 0.019 * macro
    pebble = (
        np.abs(np.sin(2.0 * pi * wu * 48.0 + 1.4 * hi) * np.cos(2.0 * pi * wv * 48.0 - 1.2 * med))
        + 0.45 * np.abs(np.sin(2.0 * pi * (wu * 72.0 + wv * 36.0)) * np.cos(2.0 * pi * (wv * 72.0 - wu * 36.0)))
    )
    pebble = (pebble - np.mean(pebble)) / (np.std(pebble) + 1e-6)
    crease = np.clip(-med * 0.56 - macro * 0.36, 0.0, 1.0) ** 1.7

    # Subtle distressed scuffs on leather straps & boots
    scuffs = np.zeros((n, n), dtype=np.float64)
    for _ in range(18):
        su, sv = rng.uniform(0, n, 2)
        ang = rng.uniform(-pi, pi)
        ca, sa = cos(ang), sin(ang)
        du = ((x - su + n * 0.5) % n) - n * 0.5
        dv = ((y - sv + n * 0.5) % n) - n * 0.5
        scuffs += np.exp(-((du * ca + dv * sa) / rng.uniform(14.0, 48.0)) ** 2 - ((-du * sa + dv * ca) / rng.uniform(1.0, 2.2)) ** 2) * 0.35
    scuffs = np.clip(scuffs, 0.0, 0.55)

    height = 0.54 + 0.095 * pebble - 0.12 * crease + 0.07 * macro + 0.025 * fine - 0.05 * scuffs
    ao = np.clip(0.95 - 0.16 * crease + 0.04 * pebble, 0.72, 1.0)
    burnish = np.clip(macro * 0.36 + 0.18, 0.0, 0.38)
    tone = 0.97 + 0.08 * macro + 0.038 * pebble - 0.09 * crease + 0.08 * scuffs

    base = _hex(base_hex)
    albedo = np.clip(
        base * tone[..., None] * ao[..., None]
        + burnish[..., None] * np.array([0.065, 0.042, 0.020])
        + scuffs[..., None] * np.array([0.05, 0.038, 0.024]),
        0.0, 1.0,
    )
    rough = np.clip(0.56 - 0.14 * burnish + 0.14 * crease + 0.08 * scuffs + 0.035 * fine, 0.34, 0.84)
    metal = np.full((n, n), 0.02, dtype=np.float64)
    return albedo, np.dstack((ao, rough, metal)), _height_to_normal(height, strength=3.2)


def _make_tactical_trouser_tile(seed, base_hex="23222b"):
    """Matte dark charcoal ballistic ripstop cloth for trousers, glove palms, and boot soles."""
    rng = np.random.default_rng(seed)
    n = TILE
    y, x = np.mgrid[0:n, 0:n]
    u = x / float(n)
    v = y / float(n)

    macro = _tile_noise(rng, n, (2, 4, 8))
    med = _tile_noise(rng, n, (10, 20, 32))
    fine = cv2.GaussianBlur(rng.normal(0.0, 1.0, (n, n)).astype(np.float32), (3, 3), 0.65).astype(np.float64)

    # Ripstop micro-grid weave
    grid_u = np.exp(-((np.sin(pi * u * 36.0)) / 0.14) ** 2)
    grid_v = np.exp(-((np.sin(pi * v * 36.0)) / 0.14) ** 2)
    ripstop = 0.55 * (grid_u + grid_v) + 0.45 * np.sin(2.0 * pi * u * 108.0) * np.cos(2.0 * pi * v * 108.0)

    height = 0.50 + 0.08 * ripstop + 0.055 * macro + 0.02 * fine
    ao = np.clip(0.95 + 0.04 * macro - 0.03 * np.clip(-med, 0.0, 1.0), 0.82, 1.0)
    tone = 0.98 + 0.06 * macro + 0.03 * ripstop + 0.02 * med
    base = _hex(base_hex)
    albedo = np.clip(base * tone[..., None] * ao[..., None], 0.0, 1.0)
    rough = np.clip(0.84 + 0.05 * med - 0.03 * ripstop + 0.02 * fine, 0.72, 0.96)
    metal = np.full((n, n), 0.03, dtype=np.float64)
    return albedo, np.dstack((ao, rough, metal)), _height_to_normal(height, strength=2.5)


def _make_obsidian_mesh_tile(seed, base_hex="151621"):
    """Dark acoustic speaker mesh & recessed optical cavity backing."""
    n = TILE
    y, x = np.mgrid[0:n, 0:n]
    u = x / float(n)
    v = y / float(n)
    mesh = np.sin(2.0 * pi * u * 64.0) * np.sin(2.0 * pi * v * 64.0)
    sheen = 0.05 * np.exp(-((u + v - 0.85) / 0.30) ** 2)
    base = _hex(base_hex)
    albedo = np.clip(base * (0.94 + 0.06 * mesh)[..., None] + sheen[..., None] * np.array([0.08, 0.12, 0.18]), 0.0, 1.0)
    orm = np.dstack((np.clip(0.92 + 0.08 * mesh, 0.80, 1.0), np.full((n, n), 0.24), np.full((n, n), 0.18)))
    normal = _height_to_normal(0.5 + 0.08 * mesh, strength=2.0)
    return albedo, orm, normal


def _make_cyan_signal_tile(seed, base_hex="44efff"):
    """Crisp luminous icy-cyan respirator vent & acoustic comm-beacon plasma glow."""
    n = TILE
    y, x = np.mgrid[0:n, 0:n]
    u = x / float(n)
    v = y / float(n)
    # Radial bright core + fine acoustic waveform / micro-cell texture
    r = np.sqrt((u - 0.5) ** 2 + (v - 0.5) ** 2)
    core = np.exp(-(r / 0.42) ** 2)
    wave = 0.07 * np.sin(2.0 * pi * v * 48.0) + 0.05 * np.cos(2.0 * pi * u * 48.0)
    base = _hex(base_hex)
    albedo = np.clip(base * (0.86 + 0.22 * core + wave)[..., None] + (0.14 * core)[..., None] * np.array([0.45, 0.75, 0.80]), 0.0, 1.0)
    orm = np.dstack((np.ones((n, n)), np.full((n, n), 0.16), np.full((n, n), 0.04)))
    normal = _height_to_normal(0.5 + 0.03 * wave, strength=0.8)
    return albedo, orm, normal


def _make_violet_optics_tile(seed, base_hex="d275ff"):
    """Luminous nebula-violet optics with radiant lilac core and predatory edge depth."""
    n = TILE
    y, x = np.mgrid[0:n, 0:n]
    u = x / float(n)
    v = y / float(n)
    r = np.sqrt((u - 0.5) ** 2 + (v - 0.5) ** 2)
    core = np.exp(-(r / 0.36) ** 2)
    halo = np.exp(-(r / 0.65) ** 2)
    base = _hex(base_hex)
    hot = np.array([0.98, 0.82, 1.0], dtype=np.float64)
    albedo = np.clip(base * (0.68 + 0.38 * halo)[..., None] * (1.0 - 0.45 * core[..., None]) + hot * (0.45 * core[..., None]), 0.0, 1.0)
    orm = np.dstack((np.ones((n, n)), np.full((n, n), 0.14), np.full((n, n), 0.05)))
    normal = _height_to_normal(0.5 + 0.04 * core, strength=0.6)
    return albedo, orm, normal


def _gimp_enhance(path_albedo):
    """Run GIMP 3.2 native Python-Fu GEGL look-dev pass (tactile micro-clarity + subtle nocturnal contrast)."""
    if not GIMP_CONSOLE.is_file():
        return False
    tmp_out = path_albedo.with_name("v07_albedo_gimp.png")
    p_in = str(path_albedo).replace("\\", "/")
    p_out = str(tmp_out).replace("\\", "/")
    py_script = (
        "import gi; gi.require_version('Gimp', '3.0'); "
        "from gi.repository import Gimp, Gio; "
        f"img = Gimp.file_load(Gimp.RunMode.NONINTERACTIVE, Gio.File.new_for_path('{p_in}')); "
        "drw = img.get_layers()[0]; "
        "f1 = Gimp.DrawableFilter.new(drw, 'gegl:unsharp-mask', 'tactile'); "
        "c1 = f1.get_config(); c1.set_property('std-dev', 1.3); c1.set_property('scale', 0.25); c1.set_property('threshold', 0.01); "
        "drw.merge_filter(f1); "
        "f2 = Gimp.DrawableFilter.new(drw, 'gegl:brightness-contrast', 'nocturnal'); "
        "c2 = f2.get_config(); c2.set_property('contrast', 1.05); c2.set_property('brightness', 0.004); "
        "drw.merge_filter(f2); "
        f"Gimp.file_save(Gimp.RunMode.NONINTERACTIVE, img, Gio.File.new_for_path('{p_out}')); "
        "img.delete()"
    )
    try:
        res = subprocess.run(
            [
                str(GIMP_CONSOLE), "-i", "--no-data", "--no-fonts",
                "--batch-interpreter=python-fu-eval", "-b", py_script, "--quit",
            ],
            capture_output=True, text=True, timeout=60,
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
                return True
            tmp_out.unlink(missing_ok=True)
    except Exception:
        tmp_out.unlink(missing_ok=True)
    return False


def build_atlas():
    OUT_DIR.mkdir(parents=True, exist_ok=True)

    tiles_a = [None] * 12
    tiles_o = [None] * 12
    tiles_n = [None] * 12

    # Bottom row (0..3): Hood/cowl/cape canvas, coat/tunic indigo twill, gunmetal trim, carbon mask
    tiles_a[0], tiles_o[0], tiles_n[0] = _make_waxed_canvas_tile(700, "2e2940", "463856", weave_freq=104.0, rough_base=0.76, dust_strength=0.16)
    tiles_a[1], tiles_o[1], tiles_n[1] = _make_waxed_canvas_tile(701, "353652", "4b4566", weave_freq=92.0, rough_base=0.79, dust_strength=0.20)
    tiles_a[2], tiles_o[2], tiles_n[2] = _make_titanium_tile(702, "848194", metallic_val=0.88, rough_base=0.28, scratch_count=34)
    tiles_a[3], tiles_o[3], tiles_n[3] = _make_carbon_mask_tile(703, "272532")

    # Middle row (4..7): Cyan signal, anodized slate-titanium armor, charcoal trousers, distressed brown leather
    tiles_a[4], tiles_o[4], tiles_n[4] = _make_cyan_signal_tile(704, "42f2ff")
    tiles_a[5], tiles_o[5], tiles_n[5] = _make_titanium_tile(705, "494b60", metallic_val=0.78, rough_base=0.33, scratch_count=48)
    tiles_a[6], tiles_o[6], tiles_n[6] = _make_tactical_trouser_tile(706, "201f29")
    tiles_a[7], tiles_o[7], tiles_n[7] = _make_leather_tile(707, "593f2e")

    # Top row (8..11): Stitch/trim canvas, obsidian mesh, deep shadow cloth lining, luminous violet optics
    tiles_a[8], tiles_o[8], tiles_n[8] = _make_waxed_canvas_tile(708, "847566", "6b5d50", weave_freq=116.0, rough_base=0.82, dust_strength=0.05)
    tiles_a[9], tiles_o[9], tiles_n[9] = _make_obsidian_mesh_tile(709, "141520")
    tiles_a[10], tiles_o[10], tiles_n[10] = _make_waxed_canvas_tile(710, "1c1828", "262036", weave_freq=96.0, rough_base=0.90, dust_strength=0.04)
    tiles_a[11], tiles_o[11], tiles_n[11] = _make_violet_optics_tile(711, "d275ff")

    def _save(tiles, filename):
        atlas = np.vstack([np.hstack(tiles[r:r + 4]) for r in (8, 4, 0)])
        rgb = np.clip(atlas * 255.0 + 0.5, 0.0, 255.0).astype(np.uint8)
        out = OUT_DIR / filename
        Image.fromarray(rgb, mode="RGB").save(out, format="PNG", optimize=True)
        return out

    p_albedo = _save(tiles_a, "v07_albedo.png")
    p_orm = _save(tiles_o, "v07_orm.png")
    p_normal = _save(tiles_n, "v07_normal.png")

    gimp_ok = _gimp_enhance(p_albedo)
    print(f"PAINTED_V07_ATLAS gimp={gimp_ok} albedo={p_albedo} orm={p_orm} normal={p_normal}", flush=True)


if __name__ == "__main__":
    build_atlas()
