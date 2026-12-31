"""Reproducible 2048x1536 (512x512 per tile) photorealistic PBR atlas generator for #02 Jaxen "Scrap" Thorne.

Team 1 — Atelier Solaris (Marcus Korr)
Blends Nano Banana Pro seamless PBR swatches (pbr_wool_twill, pbr_saddle_leather,
pbr_brushed_titanium, pbr_hammered_brass) with procedural weathering, physically based
AO/Roughness/Metallic maps, OpenGL tangent-space normal maps, and a GIMP 3.2 GEGL look-dev pass.

Generates:
    tools/sunday/textures/v02_albedo.png  (sRGB 2048x1536, 4x3 tiles)
    tools/sunday/textures/v02_normal.png  (OpenGL tangent-space normal map 2048x1536)
    tools/sunday/textures/v02_orm.png     (R=AO, G=Roughness, B=Metallic 2048x1536)

Atlas row layout (PNG top-to-bottom -> Blender V=1..0):
    Row 0 (top):    tiles  8 (oil-weathered canvas), 9 (cyan welding glass), 10 (ivory skull/trim), 11 (hammered brass)
    Row 1 (middle): tiles  4 (emissive cyan lamp),   5 (brushed steel),       6 (vulcanized rubber), 7 (saddle leather)
    Row 2 (bottom): tiles  0 (charcoal flight suit), 1 (gunmetal armor),      2 (rust-red stencil),  3 (dark titanium)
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


def _height_to_normal(height, strength=2.6):
    dx = (np.roll(height, -1, axis=1) - np.roll(height, 1, axis=1)) * 0.5 * strength
    dy = (np.roll(height, -1, axis=0) - np.roll(height, 1, axis=0)) * 0.5 * strength
    nx = -dx
    ny = dy  # OpenGL +Y up (PNG row 0 is top)
    nz = np.ones_like(height)
    inv = 1.0 / np.sqrt(nx * nx + ny * ny + nz * nz + 1e-8)
    return np.dstack((nx * inv * 0.5 + 0.5, ny * inv * 0.5 + 0.5, nz * inv * 0.5 + 0.5))


def _periodic_blur(arr, sigma):
    """Wrap-around Gaussian blur in frequency domain so edges stay 100% seamless."""
    h, w = arr.shape[:2]
    fy = np.fft.fftfreq(h)[:, None]
    fx = np.fft.fftfreq(w)[None, :]
    kernel = np.exp(-2.0 * (pi ** 2) * (sigma ** 2) * (fx * fx + fy * fy))
    if arr.ndim == 2:
        return np.fft.ifft2(np.fft.fft2(arr) * kernel).real
    out = np.empty_like(arr)
    for c in range(arr.shape[2]):
        out[..., c] = np.fft.ifft2(np.fft.fft2(arr[..., c]) * kernel).real
    return out


def _load_nano_swatch(name, flatten_strength=0.78, scale_repeat=1, crop_margin=0):
    """Load a Nano Banana Pro seamless swatch, normalize uneven shading, and extract detail + RGB."""
    path = NANO_DIR / name
    im = Image.open(path).convert("RGB")
    if crop_margin > 0:
        w0, h0 = im.size
        im = im.crop((crop_margin, crop_margin, w0 - crop_margin, h0 - crop_margin))
    if scale_repeat > 1:
        sub = TILE // scale_repeat
        im = im.resize((sub, sub), Image.Resampling.LANCZOS)
        arr = np.asarray(im, dtype=np.float64) / 255.0
        arr = np.tile(arr, (scale_repeat, scale_repeat, 1))
        arr = cv2.resize(arr, (TILE, TILE), interpolation=cv2.INTER_CUBIC)
    else:
        im = im.resize((TILE, TILE), Image.Resampling.LANCZOS)
        arr = np.asarray(im, dtype=np.float64) / 255.0

    # Gentle seamless illumination flattening to eliminate directional hotspot gradients while keeping all grain
    lum = 0.299 * arr[..., 0] + 0.587 * arr[..., 1] + 0.114 * arr[..., 2]
    lum_macro = _periodic_blur(lum, sigma=48.0)
    lum_mean = float(np.mean(lum))
    gain = lum_mean / np.maximum(lum_macro, 0.08)
    gain = 1.0 + flatten_strength * (gain - 1.0)
    flat_rgb = np.clip(arr * gain[..., None], 0.0, 1.0)

    flat_lum = 0.299 * flat_rgb[..., 0] + 0.587 * flat_rgb[..., 1] + 0.114 * flat_rgb[..., 2]
    # Zero-mean normalized relief detail from the real photographic swatch
    detail_med = flat_lum - _periodic_blur(flat_lum, sigma=18.0)
    detail_fine = flat_lum - _periodic_blur(flat_lum, sigma=3.5)
    detail_norm = (flat_lum - float(np.mean(flat_lum))) / (float(np.std(flat_lum)) + 1e-6)
    return flat_rgb, detail_norm, detail_med, detail_fine


def _make_suit_twill_tile(seed, base_hex, dust_hex="4a443c", rough_base=0.80, oil_strength=0.14):
    """Dark weathered charcoal/slate heavy utility flight-suit twill grounded in Nano Banana wool twill."""
    rng = np.random.default_rng(seed)
    n = TILE
    sw_rgb, sw_norm, sw_med, sw_fine = _load_nano_swatch("pbr_wool_twill.png", flatten_strength=0.80, scale_repeat=1, crop_margin=10)

    macro = _tile_noise(rng, n, (2, 4, 6))
    med = _tile_noise(rng, n, (8, 16, 28))
    oil_stain = np.clip(-macro * 0.52 + 0.24 * med, 0.0, 1.0) ** 1.45
    dust = np.clip(macro * 0.45 - 0.15 * med, 0.0, 0.42)

    base = _hex(base_hex)
    sw_mean = np.maximum(np.mean(sw_rgb, axis=(0, 1)), 0.08)
    tinted = np.clip(sw_rgb * (base / sw_mean)[None, None, :], 0.0, 1.0)

    # Blend weathered oil darkening and subtle hull-dust mottling
    albedo = tinted * (1.0 - oil_strength * oil_stain[..., None]) * (0.98 + 0.04 * macro[..., None])
    albedo = np.clip(albedo + dust[..., None] * _hex(dust_hex) * 0.20, 0.0, 1.0)

    height = 0.50 + 0.16 * sw_norm * 0.35 + 0.95 * sw_fine + 0.05 * macro
    ao = np.clip(0.95 + 0.045 * sw_norm * 0.4 - 0.07 * oil_stain, 0.78, 1.0)
    rough = np.clip(rough_base - 0.10 * oil_stain + 0.045 * med - 0.03 * sw_norm * 0.35, 0.58, 0.95)
    metal = np.full((n, n), 0.015, dtype=np.float64)
    return albedo, np.dstack((ao, rough, metal)), _height_to_normal(height, strength=3.0)


def _make_titanium_armor_tile(
    seed,
    base_hex,
    metallic_val=0.82,
    rough_base=0.33,
    scratch_count=46,
    chip_color=None,
    grime_strength=0.18,
):
    """Battle-scratched brushed gunmetal titanium / painted salvage armor from Nano Banana brushed titanium."""
    rng = np.random.default_rng(seed)
    n = TILE
    y, x = np.mgrid[0:n, 0:n]
    sw_rgb, sw_norm, sw_med, sw_fine = _load_nano_swatch("pbr_brushed_titanium.png", flatten_strength=0.90, scale_repeat=1, crop_margin=24)

    macro = _tile_noise(rng, n, (2, 4, 8))
    med = _tile_noise(rng, n, (10, 20, 34))

    # Additional crisp combat/salvage hull-cutter micro-scratches layered over Nano Banana brushing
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
            np.exp(-(along / rng.uniform(18.0, 96.0)) ** 2 - (across / rng.uniform(0.65, 1.35)) ** 2)
            * rng.uniform(0.26, 0.72)
        )
    scratches = np.clip(scratches, 0.0, 0.95)

    patina = np.clip(-macro * 0.42 + 0.22 * med, 0.0, 0.72)
    base = _hex(base_hex)
    sw_mean = np.maximum(np.mean(sw_rgb, axis=(0, 1)), 0.08)
    # Preserve monochrome brushing detail cleanly while matching exact target color
    sw_lum = 0.299 * sw_rgb[..., 0] + 0.587 * sw_rgb[..., 1] + 0.114 * sw_rgb[..., 2]
    sw_lum_ratio = sw_lum / max(float(np.mean(sw_lum)), 0.08)
    tinted = base[None, None, :] * (0.35 + 0.65 * sw_lum_ratio[..., None])

    ao = np.clip(0.96 - 0.10 * patina - 0.07 * scratches + 0.03 * sw_norm * 0.4, 0.74, 1.0)
    tone = 0.99 + 0.06 * macro - grime_strength * 0.35 * patina

    if chip_color is not None:
        # Painted metal (e.g. salvage red stencil / bone-white hull enamel) chipping down to bare steel!
        bare = _hex(chip_color)
        chip_mask = np.clip(scratches * 0.85 + np.clip(sw_fine * 3.8, 0.0, 0.55), 0.0, 0.85)
        albedo = np.clip(
            tinted * tone[..., None] * ao[..., None] * (1.0 - chip_mask[..., None])
            + bare[None, None, :] * chip_mask[..., None],
            0.0, 1.0,
        )
        rough = np.clip(rough_base + 0.12 * patina - 0.16 * chip_mask + 0.04 * sw_norm * 0.3, 0.18, 0.72)
        metal = np.clip(metallic_val + (0.86 - metallic_val) * chip_mask - 0.08 * patina, 0.12, 0.94)
    else:
        albedo = np.clip(
            tinted * tone[..., None] * ao[..., None]
            + scratches[..., None] * np.array([0.11, 0.115, 0.125])
            + np.clip(sw_fine, 0.0, 0.25)[..., None] * 0.22,
            0.0, 1.0,
        )
        rough = np.clip(rough_base + 0.14 * patina - 0.10 * scratches - 0.03 * sw_norm * 0.35, 0.16, 0.66)
        metal = np.clip(metallic_val - 0.14 * patina + 0.10 * scratches, 0.35, 0.96)

    height = 0.52 + 0.045 * macro + 0.08 * sw_norm * 0.45 + 0.70 * sw_fine - 0.15 * scratches
    return albedo, np.dstack((ao, rough, metal)), _height_to_normal(height, strength=3.0)


def _make_saddle_leather_tile(seed, base_hex="62442e"):
    """Full-grain oil-weathered saddle leather grounded directly in Nano Banana pbr_saddle_leather."""
    rng = np.random.default_rng(seed)
    n = TILE
    y, x = np.mgrid[0:n, 0:n]
    sw_rgb, sw_norm, sw_med, sw_fine = _load_nano_swatch("pbr_saddle_leather.png", flatten_strength=0.72, scale_repeat=1)

    macro = _tile_noise(rng, n, (2, 4, 6))
    med = _tile_noise(rng, n, (8, 16, 26))

    # Subtle weathered utility scuffs across pouches and belt straps
    scuffs = np.zeros((n, n), dtype=np.float64)
    for _ in range(22):
        su, sv = rng.uniform(0, n, 2)
        ang = rng.uniform(-pi, pi)
        ca, sa = cos(ang), sin(ang)
        du = ((x - su + n * 0.5) % n) - n * 0.5
        dv = ((y - sv + n * 0.5) % n) - n * 0.5
        scuffs += np.exp(-((du * ca + dv * sa) / rng.uniform(14.0, 48.0)) ** 2 - ((-du * sa + dv * ca) / rng.uniform(1.0, 2.4)) ** 2) * 0.34
    scuffs = np.clip(scuffs, 0.0, 0.52)

    base = _hex(base_hex)
    sw_mean = np.maximum(np.mean(sw_rgb, axis=(0, 1)), 0.08)
    tinted = np.clip(sw_rgb * (base / sw_mean)[None, None, :], 0.0, 1.0)

    crease = np.clip(-sw_med * 3.2 - macro * 0.25, 0.0, 0.65)
    burnish = np.clip(sw_med * 2.5 + macro * 0.28 + 0.12, 0.0, 0.38)
    ao = np.clip(0.95 - 0.16 * crease + 0.05 * sw_norm * 0.35, 0.72, 1.0)

    albedo = np.clip(
        tinted * (0.98 + 0.06 * macro)[..., None] * ao[..., None]
        + burnish[..., None] * np.array([0.055, 0.036, 0.018])
        + scuffs[..., None] * np.array([0.065, 0.048, 0.030]),
        0.0, 1.0,
    )
    rough = np.clip(0.55 - 0.14 * burnish + 0.14 * crease + 0.09 * scuffs + 0.03 * med, 0.34, 0.84)
    metal = np.full((n, n), 0.02, dtype=np.float64)
    height = 0.52 + 0.14 * sw_norm * 0.45 + 0.90 * sw_fine - 0.06 * scuffs
    return albedo, np.dstack((ao, rough, metal)), _height_to_normal(height, strength=3.4)


def _make_hammered_brass_tile(seed, base_hex="b48a4d"):
    """Aged hammered salvage brass/bronze grounded directly in Nano Banana pbr_hammered_brass."""
    rng = np.random.default_rng(seed)
    n = TILE
    sw_rgb, sw_norm, sw_med, sw_fine = _load_nano_swatch("pbr_hammered_brass.png", flatten_strength=0.82, scale_repeat=1)

    macro = _tile_noise(rng, n, (2, 4, 8))
    patina = np.clip(-sw_med * 2.4 - macro * 0.28, 0.0, 0.60)
    high = np.clip(sw_med * 2.8 + 0.15, 0.0, 0.55)

    base = _hex(base_hex)
    sw_mean = np.maximum(np.mean(sw_rgb, axis=(0, 1)), 0.08)
    tinted = np.clip(sw_rgb * (base / sw_mean)[None, None, :], 0.0, 1.0)

    ao = np.clip(0.95 - 0.12 * patina + 0.04 * sw_norm * 0.35, 0.74, 1.0)
    albedo = np.clip(
        tinted * (0.98 + 0.06 * macro)[..., None] * ao[..., None]
        + high[..., None] * np.array([0.07, 0.055, 0.025])
        - patina[..., None] * np.array([0.05, 0.03, 0.02]),
        0.0, 1.0,
    )
    rough = np.clip(0.30 + 0.18 * patina - 0.09 * high, 0.16, 0.58)
    metal = np.clip(0.88 - 0.16 * patina + 0.06 * high, 0.58, 0.96)
    height = 0.52 + 0.16 * sw_norm * 0.45 + 0.75 * sw_fine
    return albedo, np.dstack((ao, rough, metal)), _height_to_normal(height, strength=3.1)


def _make_vulcan_rubber_tile(seed, base_hex="1d2127"):
    """Ribbed dark graphite vulcanized rubber for oxygen hoses, boot treads, and rescue glove palms."""
    rng = np.random.default_rng(seed)
    n = TILE
    y, x = np.mgrid[0:n, 0:n]
    u = x / float(n)
    v = y / float(n)

    macro = _tile_noise(rng, n, (2, 4, 8))
    med = _tile_noise(rng, n, (10, 20, 32))
    fine = cv2.GaussianBlur(rng.normal(0.0, 1.0, (n, n)).astype(np.float32), (3, 3), 0.6).astype(np.float64)

    # Subtle ballistic micro-grip diamond/rib pattern
    rib = 0.55 * np.sin(2.0 * pi * v * 46.0) + 0.30 * np.cos(2.0 * pi * u * 46.0) + 0.15 * np.sin(2.0 * pi * (u + v) * 64.0)
    height = 0.50 + 0.11 * rib + 0.04 * macro + 0.025 * fine
    ao = np.clip(0.94 + 0.05 * rib + 0.03 * macro, 0.78, 1.0)
    base = _hex(base_hex)
    albedo = np.clip(base * (0.98 + 0.05 * macro + 0.03 * rib)[..., None] * ao[..., None], 0.0, 1.0)
    rough = np.clip(0.68 + 0.07 * med - 0.05 * rib + 0.02 * fine, 0.50, 0.86)
    metal = np.full((n, n), 0.04, dtype=np.float64)
    return albedo, np.dstack((ao, rough, metal)), _height_to_normal(height, strength=2.6)


def _make_welding_glass_tile(seed, base_hex="152f3d"):
    """Glossy deep cyan-tinted reflective welding optical glass with cool horizon catchlight sheen."""
    rng = np.random.default_rng(seed)
    n = TILE
    y, x = np.mgrid[0:n, 0:n]
    u = x / float(n)
    v = y / float(n)

    macro = _tile_noise(rng, n, (2, 4))
    # Soft curved optical anti-reflective teal-cyan coating + subtle diagonal specular catchlight
    r = np.sqrt((u - 0.5) ** 2 + (v - 0.5) ** 2)
    fresnel = np.clip((r / 0.52) ** 1.6, 0.0, 1.0)
    sheen = np.exp(-(((u - 0.34) * 0.8 + (v - 0.30) * 0.6) / 0.22) ** 2) * 0.55
    base = _hex(base_hex)
    teal_coat = np.array([0.16, 0.44, 0.54], dtype=np.float64)
    glint = np.array([0.62, 0.86, 0.94], dtype=np.float64)
    albedo = np.clip(
        base * (0.78 + 0.22 * (1.0 - fresnel))[..., None]
        + teal_coat * (0.34 * fresnel + 0.08 * macro)[..., None]
        + glint * (0.28 * sheen)[..., None],
        0.0, 1.0,
    )
    orm = np.dstack((np.ones((n, n)), np.clip(0.07 + 0.025 * np.abs(macro), 0.05, 0.12), np.full((n, n), 0.28)))
    normal = _height_to_normal(0.5 + 0.012 * macro, strength=0.4)
    return albedo, orm, normal


def _make_cyan_lamp_tile(seed, base_hex="5ae8ff"):
    """Luminous cyan shoulder searchlight optical lens with concentric Fresnel lens rings."""
    n = TILE
    y, x = np.mgrid[0:n, 0:n]
    u = x / float(n)
    v = y / float(n)
    r = np.sqrt((u - 0.5) ** 2 + (v - 0.5) ** 2)
    core = np.exp(-(r / 0.36) ** 2)
    fresnel = 0.06 * np.sin(2.0 * pi * r * 18.0)
    base = _hex(base_hex)
    hot = np.array([0.90, 0.98, 1.0], dtype=np.float64)
    albedo = np.clip(
        base * (0.82 + 0.24 * core + fresnel)[..., None] * (1.0 - 0.35 * core[..., None])
        + hot * (0.35 * core[..., None]),
        0.0, 1.0,
    )
    orm = np.dstack((np.ones((n, n)), np.full((n, n), 0.12), np.full((n, n), 0.06)))
    normal = _height_to_normal(0.5 + 0.04 * fresnel, strength=0.9)
    return albedo, orm, normal


def _gimp_enhance(path_albedo):
    """Run GIMP 3.2 native Python-Fu GEGL look-dev pass (crisp metallic/leather micro-clarity)."""
    if not GIMP_CONSOLE.is_file():
        return False
    tmp_out = path_albedo.with_name("v02_albedo_gimp.png")
    p_in = str(path_albedo).replace("\\", "/")
    p_out = str(tmp_out).replace("\\", "/")
    py_script = (
        "import gi; gi.require_version('Gimp', '3.0'); "
        "from gi.repository import Gimp, Gio; "
        f"img = Gimp.file_load(Gimp.RunMode.NONINTERACTIVE, Gio.File.new_for_path('{p_in}')); "
        "drw = img.get_layers()[0]; "
        "f1 = Gimp.DrawableFilter.new(drw, 'gegl:unsharp-mask', 'micro-detail'); "
        "c1 = f1.get_config(); c1.set_property('std-dev', 1.25); c1.set_property('scale', 0.28); c1.set_property('threshold', 0.008); "
        "drw.merge_filter(f1); "
        "f2 = Gimp.DrawableFilter.new(drw, 'gegl:brightness-contrast', 'salvage-contrast'); "
        "c2 = f2.get_config(); c2.set_property('contrast', 1.05); c2.set_property('brightness', 0.005); "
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
            capture_output=True, text=True, timeout=120,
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
        try:
            tmp_out.unlink(missing_ok=True)
        except OSError:
            pass
    return False


def build_atlas():
    OUT_DIR.mkdir(parents=True, exist_ok=True)

    tiles_a = [None] * 12
    tiles_o = [None] * 12
    tiles_n = [None] * 12

    # Bottom row (0..3): charcoal flight suit, gunmetal armor, rust-red stencil plate, dark titanium
    tiles_a[0], tiles_o[0], tiles_n[0] = _make_suit_twill_tile(200, "3d454f", dust_hex="625a50", rough_base=0.82, oil_strength=0.14)
    tiles_a[1], tiles_o[1], tiles_n[1] = _make_titanium_armor_tile(201, "78828c", metallic_val=0.62, rough_base=0.43, scratch_count=58, grime_strength=0.15)
    tiles_a[2], tiles_o[2], tiles_n[2] = _make_titanium_armor_tile(202, "c4503d", metallic_val=0.20, rough_base=0.46, scratch_count=38, chip_color="868f99", grime_strength=0.14)
    tiles_a[3], tiles_o[3], tiles_n[3] = _make_titanium_armor_tile(203, "4e5762", metallic_val=0.56, rough_base=0.46, scratch_count=46, grime_strength=0.16)

    # Middle row (4..7): emissive cyan searchlight, machined steel, vulcanized rubber, saddle leather
    tiles_a[4], tiles_o[4], tiles_n[4] = _make_cyan_lamp_tile(204, "5ae8ff")
    tiles_a[5], tiles_o[5], tiles_n[5] = _make_titanium_armor_tile(205, "a0a9b3", metallic_val=0.84, rough_base=0.28, scratch_count=36, grime_strength=0.08)
    tiles_a[6], tiles_o[6], tiles_n[6] = _make_vulcan_rubber_tile(206, "2e343d")
    tiles_a[7], tiles_o[7], tiles_n[7] = _make_saddle_leather_tile(207, "6e4c33")

    # Top row (8..11): oil-weathered work apron canvas, welding optical glass, weathered ivory skull/trim, hammered brass
    tiles_a[8], tiles_o[8], tiles_n[8] = _make_suit_twill_tile(208, "4a4138", dust_hex="726352", rough_base=0.85, oil_strength=0.18)
    tiles_a[9], tiles_o[9], tiles_n[9] = _make_welding_glass_tile(209, "132c3a")
    tiles_a[10], tiles_o[10], tiles_n[10] = _make_titanium_armor_tile(210, "d6d0c4", metallic_val=0.14, rough_base=0.52, scratch_count=26, chip_color="767e87", grime_strength=0.12)
    tiles_a[11], tiles_o[11], tiles_n[11] = _make_hammered_brass_tile(211, "bc9353")

    def _save(tiles, filename):
        atlas = np.vstack([np.hstack(tiles[r:r + 4]) for r in (8, 4, 0)])
        rgb = np.clip(atlas * 255.0 + 0.5, 0.0, 255.0).astype(np.uint8)
        out = OUT_DIR / filename
        Image.fromarray(rgb, mode="RGB").save(out, format="PNG", optimize=True)
        return out

    p_albedo = _save(tiles_a, "v02_albedo.png")
    p_orm = _save(tiles_o, "v02_orm.png")
    p_normal = _save(tiles_n, "v02_normal.png")

    gimp_ok = _gimp_enhance(p_albedo)
    print(f"PAINTED_V02_ATLAS gimp={gimp_ok} albedo={p_albedo} orm={p_orm} normal={p_normal}", flush=True)


if __name__ == "__main__":
    build_atlas()
