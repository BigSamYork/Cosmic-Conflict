"""GIMP 3.2.8 batch texture generator for Cosmic Conflict.

Invoke with GIMP 3.2.8 console:
  gimp-console-3.2.exe -i -d -f --batch-interpreter=python-fu-eval \
      -b "exec(open(r'C:/temp/Cosmic_Conflict/tools/fleet/build_gimp3_textures.py').read())" --quit

Generates seamless weathering, blaster impact, canopy fracture detail, cabin
smoke/fire turbulence, and cockpit surface/grime maps using GIMP 3.2.8's native
GEGL 0.4 filters and layer pipeline.
"""

import math
import random
from pathlib import Path

import gi
gi.require_version("Gimp", "3.0")
gi.require_version("Gegl", "0.4")
from gi.repository import Gimp, Gegl, Gio

REPO = Path(r"C:\temp\Cosmic_Conflict")
RUNTIME_TEX = REPO / "current_dev" / "assets" / "textures"
WORK_TEX = Path(r"c:\Users\lakdu\.copilot\session-state\79d0da13-abb0-4224-98c0-aa993c97fcbe\files\gimp3_work")
RUNTIME_TEX.mkdir(parents=True, exist_ok=True)
WORK_TEX.mkdir(parents=True, exist_ok=True)


def apply_gegl(layer, op_name, **props):
    flt = Gimp.DrawableFilter.new(layer, op_name, op_name)
    cfg = flt.get_config()
    for k, v in props.items():
        cfg.set_property(k.replace("_", "-"), v)
    layer.append_filter(flt)
    layer.merge_filters()


def solid_noise_gray(w, h, seed, detail, x_size, y_size, turbulent=False, tileable=True):
    """Render a tileable GEGL solid-noise layer in GIMP 3.2.8 and return raw bytes (w*h)."""
    img = Gimp.Image.new(w, h, Gimp.ImageBaseType.RGB)
    layer = Gimp.Layer.new(img, "n", w, h, Gimp.ImageType.RGBA_IMAGE, 100.0, Gimp.LayerMode.NORMAL)
    img.insert_layer(layer, None, 0)
    apply_gegl(
        layer,
        "gegl:noise-solid",
        tileable=tileable,
        turbulent=turbulent,
        seed=seed,
        detail=detail,
        x_size=float(x_size),
        y_size=float(y_size),
    )
    buf = layer.get_buffer()
    raw = buf.get(Gegl.Rectangle.new(0, 0, w, h), 1.0, "Y' u8", Gegl.AbyssPolicy.LOOP)
    img.delete()
    return bytearray(raw)


def save_rgba_via_gimp(path: Path, w: int, h: int, rgba_bytes: bytes, post_filters=None):
    """Create a GIMP 3.2.8 RGBA image from packed bytes, run optional GEGL post-filters, and export PNG."""
    img = Gimp.Image.new(w, h, Gimp.ImageBaseType.RGB)
    layer = Gimp.Layer.new(img, path.stem, w, h, Gimp.ImageType.RGBA_IMAGE, 100.0, Gimp.LayerMode.NORMAL)
    img.insert_layer(layer, None, 0)
    buf = layer.get_buffer()
    buf.set(Gegl.Rectangle.new(0, 0, w, h), "R'G'B'A u8", rgba_bytes)
    buf.flush()
    layer.update(0, 0, w, h)
    if post_filters:
        for op_name, kwargs in post_filters:
            apply_gegl(layer, op_name, **kwargs)
    out_file = Gio.File.new_for_path(str(path))
    Gimp.file_save(Gimp.RunMode.NONINTERACTIVE, img, out_file, None)
    img.delete()
    print(f"GIMP 3.2.8 exported: {path} ({w}x{h})")


def build_cockpit_base_maps():
    w, h = 1024, 1024
    # 1. Brushed titanium in GIMP 3.2.8 (solid noise + RGB noise + linear motion blur)
    img = Gimp.Image.new(w, h, Gimp.ImageBaseType.RGB)
    lay = Gimp.Layer.new(img, "brushed", w, h, Gimp.ImageType.RGBA_IMAGE, 100.0, Gimp.LayerMode.NORMAL)
    img.insert_layer(lay, None, 0)
    apply_gegl(lay, "gegl:noise-solid", tileable=True, turbulent=False, seed=4211, detail=5, x_size=12.0, y_size=12.0)
    apply_gegl(lay, "gegl:noise-rgb", correlated=True, independent=False, linear=False, red=0.28, green=0.28, blue=0.28, alpha=0.0, seed=91)
    apply_gegl(lay, "gegl:motion-blur-linear", length=28.0, angle=0.0)
    Gimp.file_save(Gimp.RunMode.NONINTERACTIVE, img, Gio.File.new_for_path(str(WORK_TEX / "brushed_titanium.png")), None)
    img.delete()
    print("GIMP 3.2.8 exported: brushed_titanium.png")

    # 2. Pebbled ballistic elastomer in GIMP 3.2.8
    img2 = Gimp.Image.new(w, h, Gimp.ImageBaseType.RGB)
    lay2 = Gimp.Layer.new(img2, "pebble", w, h, Gimp.ImageType.RGBA_IMAGE, 100.0, Gimp.LayerMode.NORMAL)
    img2.insert_layer(lay2, None, 0)
    apply_gegl(lay2, "gegl:noise-solid", tileable=True, turbulent=True, seed=8817, detail=7, x_size=16.0, y_size=16.0)
    apply_gegl(lay2, "gegl:noise-rgb", correlated=True, independent=False, linear=False, red=0.10, green=0.10, blue=0.10, alpha=0.0, seed=44)
    Gimp.file_save(Gimp.RunMode.NONINTERACTIVE, img2, Gio.File.new_for_path(str(WORK_TEX / "pebbled_elastomer.png")), None)
    img2.delete()
    print("GIMP 3.2.8 exported: pebbled_elastomer.png")

    # 3. Machined alloy patina in GIMP 3.2.8
    img3 = Gimp.Image.new(w, h, Gimp.ImageBaseType.RGB)
    lay3 = Gimp.Layer.new(img3, "patina", w, h, Gimp.ImageType.RGBA_IMAGE, 100.0, Gimp.LayerMode.NORMAL)
    img3.insert_layer(lay3, None, 0)
    apply_gegl(lay3, "gegl:noise-solid", tileable=True, turbulent=True, seed=3109, detail=8, x_size=6.0, y_size=6.0)
    Gimp.file_save(Gimp.RunMode.NONINTERACTIVE, img3, Gio.File.new_for_path(str(WORK_TEX / "machined_patina.png")), None)
    img3.delete()
    print("GIMP 3.2.8 exported: machined_patina.png")

    # 4. Multi-channel Cockpit Grime & Scratches Map (1024x1024 RGBA)
    # R: crevice soot & grime blotches; G: vertical oil drip streaks; B: fine scratches & scuffs; A: handling smudges
    soot_coarse = solid_noise_gray(w, h, 5501, 7, 5.0, 5.0, turbulent=True)
    soot_fine = solid_noise_gray(w, h, 5502, 9, 14.0, 14.0, turbulent=True)

    # Vertical oil drips via GIMP motion-blurred turbulent noise
    img_oil = Gimp.Image.new(w, h, Gimp.ImageBaseType.RGB)
    lay_oil = Gimp.Layer.new(img_oil, "oil", w, h, Gimp.ImageType.RGBA_IMAGE, 100.0, Gimp.LayerMode.NORMAL)
    img_oil.insert_layer(lay_oil, None, 0)
    apply_gegl(lay_oil, "gegl:noise-solid", tileable=True, turbulent=True, seed=6612, detail=6, x_size=15.0, y_size=4.0)
    apply_gegl(lay_oil, "gegl:motion-blur-linear", length=42.0, angle=90.0)
    oil_bytes = bytearray(lay_oil.get_buffer().get(Gegl.Rectangle.new(0, 0, w, h), 1.0, "Y' u8", Gegl.AbyssPolicy.LOOP))
    img_oil.delete()

    # Multi-angle micro-scratches via two crossed GIMP motion-blurred high-freq layers
    scratches = bytearray(w * h)
    for seed_s, ang in [(7701, 24.0), (7702, -31.0), (7703, 78.0)]:
        img_sc = Gimp.Image.new(w, h, Gimp.ImageBaseType.RGB)
        lay_sc = Gimp.Layer.new(img_sc, "sc", w, h, Gimp.ImageType.RGBA_IMAGE, 100.0, Gimp.LayerMode.NORMAL)
        img_sc.insert_layer(lay_sc, None, 0)
        apply_gegl(lay_sc, "gegl:noise-solid", tileable=True, turbulent=True, seed=seed_s, detail=8, x_size=16.0, y_size=16.0)
        apply_gegl(lay_sc, "gegl:motion-blur-linear", length=22.0, angle=ang)
        sb = lay_sc.get_buffer().get(Gegl.Rectangle.new(0, 0, w, h), 1.0, "Y' u8", Gegl.AbyssPolicy.LOOP)
        img_sc.delete()
        for i in range(w * h):
            # Keep sharp ridge peaks of turbulent creases as crisp scratches!
            v = abs(sb[i] - 128)
            ridge = max(0, 255 - v * 9)
            if ridge > scratches[i]:
                scratches[i] = ridge

    smudge = solid_noise_gray(w, h, 8821, 5, 3.5, 3.5, turbulent=False)
    rgba = bytearray(w * h * 4)
    for i in range(w * h):
        r = min(255, int((soot_coarse[i] * 0.62 + soot_fine[i] * 0.38)))
        g = oil_bytes[i]
        b = scratches[i]
        a = smudge[i]
        j = i * 4
        rgba[j] = r
        rgba[j + 1] = g
        rgba[j + 2] = b
        rgba[j + 3] = a
    save_rgba_via_gimp(WORK_TEX / "cockpit_grime.png", w, h, bytes(rgba))


def build_hull_grime_and_blasters():
    w, h = 512, 512
    # 1. Runtime Hull Grime & Weathering Map (512x512 seamless RGBA)
    soot_a = solid_noise_gray(w, h, 1201, 7, 4.5, 4.5, turbulent=True)
    soot_b = solid_noise_gray(w, h, 1202, 9, 12.0, 12.0, turbulent=True)

    # Streamwise airflow oil/carbon streaks (along Y, which aligns with ship fore-aft axis)
    img_str = Gimp.Image.new(w, h, Gimp.ImageBaseType.RGB)
    lay_str = Gimp.Layer.new(img_str, "streaks", w, h, Gimp.ImageType.RGBA_IMAGE, 100.0, Gimp.LayerMode.NORMAL)
    img_str.insert_layer(lay_str, None, 0)
    apply_gegl(lay_str, "gegl:noise-solid", tileable=True, turbulent=True, seed=1305, detail=7, x_size=14.0, y_size=3.0)
    apply_gegl(lay_str, "gegl:motion-blur-linear", length=36.0, angle=90.0)
    streaks = bytearray(lay_str.get_buffer().get(Gegl.Rectangle.new(0, 0, w, h), 1.0, "Y' u8", Gegl.AbyssPolicy.LOOP))
    img_str.delete()

    pitting = solid_noise_gray(w, h, 1409, 10, 16.0, 16.0, turbulent=True)
    oxid = solid_noise_gray(w, h, 1511, 5, 3.0, 3.0, turbulent=False)

    rgba_grime = bytearray(w * h * 4)
    for i in range(w * h):
        j = i * 4
        rgba_grime[j] = min(255, int(soot_a[i] * 0.58 + soot_b[i] * 0.42))
        rgba_grime[j + 1] = streaks[i]
        rgba_grime[j + 2] = pitting[i]
        rgba_grime[j + 3] = oxid[i]
    save_rgba_via_gimp(RUNTIME_TEX / "hull_grime.png", w, h, bytes(rgba_grime))

    # 2. Runtime Hull Blaster Scars & Grazing Burn Map (512x512 seamless RGBA)
    # R: charred crater core & burn pit; G: raised spalled metal rim + radial rays; B: trailing soot plume; A: thermal heat halo
    rng = random.Random(20261214)
    fine_grain = solid_noise_gray(w, h, 2207, 8, 14.0, 14.0, turbulent=True)
    craters_r = [0.0] * (w * h)
    rims_g = [0.0] * (w * h)
    soot_b_ch = [0.0] * (w * h)
    halo_a = [0.0] * (w * h)

    # Stamp 26 seamless wrap-around blaster impacts (direct hits + angled laser grazes!)
    hits = []
    for k in range(26):
        cx = rng.uniform(0, w)
        cy = rng.uniform(0, h)
        rad = rng.uniform(9.5, 23.0) if k < 16 else rng.uniform(6.0, 11.5)
        graze = rng.uniform(1.0, 2.8) if k % 3 == 0 else rng.uniform(1.0, 1.35)
        ang = rng.uniform(-0.38, 0.38) + math.pi * 0.5  # predominantly fore-to-aft airflow/engagement angle
        hits.append((cx, cy, rad, graze, ang, rng.uniform(0.0, math.tau)))

    for cx, cy, rad, graze, ang, phase in hits:
        ca, sa = math.cos(ang), math.sin(ang)
        reach = int(rad * graze * 3.2 + 12)
        for dy_i in range(-reach, reach + 1):
            py = (int(cy) + dy_i) % h
            wy = (py - cy + h * 1.5) % h - h * 0.5
            for dx_i in range(-reach, reach + 1):
                px = (int(cx) + dx_i) % w
                wx = (px - cx + w * 1.5) % w - w * 0.5
                # Local impact coordinates: u along graze/wake, v across
                u = wx * ca + wy * sa
                v = -wx * sa + wy * ca
                idx = py * w + px
                g_val = (fine_grain[idx] / 255.0) - 0.5

                # Elliptical crater distance with jagged spall perturbation
                theta = math.atan2(v, u / graze + 1e-6)
                jagged = 0.14 * math.sin(theta * 7.0 + phase) + 0.08 * math.cos(theta * 13.0 - phase) + 0.16 * g_val
                d = math.hypot(u / graze, v) / rad + jagged

                # R: deep vaporized crater pit
                if d < 0.72:
                    core = max(0.0, min(1.0, (0.72 - d) / 0.48))
                    if core > craters_r[idx]:
                        craters_r[idx] = core

                # G: raised buckled/spalled metal lip around d ~ 0.68..1.05 + radial ejecta rays
                lip = math.exp(-(((d - 0.78) / 0.19) ** 2))
                rays = max(0.0, math.cos(theta * 9.0 + phase * 1.7)) ** 6 * math.exp(-max(0.0, d - 0.65) * 1.5) * (1.0 if d > 0.55 else 0.0)
                rim_v = min(1.0, lip * 0.85 + rays * 0.55)
                if rim_v > rims_g[idx]:
                    rims_g[idx] = rim_v

                # B: directional scorched carbon soot wake trailing along +u
                if u > -rad * 0.6:
                    wake_len = rad * graze * 2.7
                    along = max(0.0, min(1.0, (u + rad * 0.4) / wake_len))
                    spread = rad * (0.62 + 0.85 * along)
                    across = abs(v) / max(spread, 1.0)
                    plume = (1.0 - along) ** 1.35 * max(0.0, 1.0 - across * across) * (0.78 + 0.35 * g_val)
                    blast_ring = math.exp(-(((d - 0.95) / 0.45) ** 2)) * 0.65
                    sv = min(1.0, max(plume, blast_ring))
                    if sv > soot_b_ch[idx]:
                        soot_b_ch[idx] = sv

                # A: heat-tempered steel thermal halo
                if d < 1.55:
                    hv = math.exp(-(((d - 0.88) / 0.42) ** 2))
                    if hv > halo_a[idx]:
                        halo_a[idx] = hv

    rgba_scars = bytearray(w * h * 4)
    for i in range(w * h):
        j = i * 4
        rgba_scars[j] = int(max(0.0, min(1.0, craters_r[i])) * 255.0)
        rgba_scars[j + 1] = int(max(0.0, min(1.0, rims_g[i])) * 255.0)
        rgba_scars[j + 2] = int(max(0.0, min(1.0, soot_b_ch[i])) * 255.0)
        # Keep alpha >= 1 so PNG export preserves RGB soot trails everywhere
        rgba_scars[j + 3] = max(1, int(max(0.0, min(1.0, halo_a[i])) * 255.0))
    # Run slight GIMP Gaussian micro-softening so shader derivatives are silky-smooth
    save_rgba_via_gimp(
        RUNTIME_TEX / "hull_blaster_scars.png",
        w,
        h,
        bytes(rgba_scars),
        post_filters=[("gegl:gaussian-blur", {"std_dev_x": 0.65, "std_dev_y": 0.65})],
    )


def build_canopy_and_cabin_maps():
    w, h = 512, 512
    # 1. Canopy Damage Detail Map (512x512 seamless RGBA)
    facet = solid_noise_gray(w, h, 3101, 9, 15.0, 15.0, turbulent=True)
    frost = solid_noise_gray(w, h, 3102, 11, 16.0, 16.0, turbulent=False)

    img_craze = Gimp.Image.new(w, h, Gimp.ImageBaseType.RGB)
    lay_craze = Gimp.Layer.new(img_craze, "craze", w, h, Gimp.ImageType.RGBA_IMAGE, 100.0, Gimp.LayerMode.NORMAL)
    img_craze.insert_layer(lay_craze, None, 0)
    apply_gegl(lay_craze, "gegl:noise-solid", tileable=True, turbulent=True, seed=3103, detail=8, x_size=16.0, y_size=16.0)
    apply_gegl(lay_craze, "gegl:motion-blur-linear", length=14.0, angle=35.0)
    craze = bytearray(lay_craze.get_buffer().get(Gegl.Rectangle.new(0, 0, w, h), 1.0, "Y' u8", Gegl.AbyssPolicy.LOOP))
    img_craze.delete()

    soot = solid_noise_gray(w, h, 3104, 6, 6.0, 6.0, turbulent=True)
    rgba_canopy = bytearray(w * h * 4)
    for i in range(w * h):
        j = i * 4
        rgba_canopy[j] = facet[i]
        rgba_canopy[j + 1] = frost[i]
        rgba_canopy[j + 2] = craze[i]
        rgba_canopy[j + 3] = soot[i]
    save_rgba_via_gimp(RUNTIME_TEX / "canopy_damage_detail.png", w, h, bytes(rgba_canopy))

    # 2. Cabin Smoke & Fire Turbulence Atlas (512x512 seamless RGBA)
    # R: billowing smoke puffs; G: fine curling smoke wisps; B: turbulent flame tongues; A: hot ember clusters
    puff_low = solid_noise_gray(w, h, 4101, 6, 4.0, 4.0, turbulent=False)
    puff_hi = solid_noise_gray(w, h, 4102, 9, 9.0, 9.0, turbulent=True)

    img_wisp = Gimp.Image.new(w, h, Gimp.ImageBaseType.RGB)
    lay_wisp = Gimp.Layer.new(img_wisp, "wisp", w, h, Gimp.ImageType.RGBA_IMAGE, 100.0, Gimp.LayerMode.NORMAL)
    img_wisp.insert_layer(lay_wisp, None, 0)
    apply_gegl(lay_wisp, "gegl:noise-solid", tileable=True, turbulent=True, seed=4103, detail=8, x_size=10.0, y_size=6.0)
    apply_gegl(lay_wisp, "gegl:motion-blur-linear", length=18.0, angle=90.0)
    wisp = bytearray(lay_wisp.get_buffer().get(Gegl.Rectangle.new(0, 0, w, h), 1.0, "Y' u8", Gegl.AbyssPolicy.LOOP))
    img_wisp.delete()

    img_flame = Gimp.Image.new(w, h, Gimp.ImageBaseType.RGB)
    lay_flame = Gimp.Layer.new(img_flame, "flame", w, h, Gimp.ImageType.RGBA_IMAGE, 100.0, Gimp.LayerMode.NORMAL)
    img_flame.insert_layer(lay_flame, None, 0)
    apply_gegl(lay_flame, "gegl:noise-solid", tileable=True, turbulent=True, seed=4104, detail=8, x_size=11.0, y_size=4.5)
    apply_gegl(lay_flame, "gegl:motion-blur-linear", length=14.0, angle=90.0)
    flame = bytearray(lay_flame.get_buffer().get(Gegl.Rectangle.new(0, 0, w, h), 1.0, "Y' u8", Gegl.AbyssPolicy.LOOP))
    img_flame.delete()

    ember_raw = solid_noise_gray(w, h, 4105, 10, 16.0, 16.0, turbulent=False)
    rgba_sf = bytearray(w * h * 4)
    for i in range(w * h):
        j = i * 4
        # Billowing puff = smooth base modulated by turbulent folds
        puff = int(puff_low[i] * 0.65 + (255 - puff_hi[i]) * 0.35)
        rgba_sf[j] = max(0, min(255, puff))
        rgba_sf[j + 1] = wisp[i]
        rgba_sf[j + 2] = flame[i]
        # Sharp isolated bright sparks where ember_raw > 188; keep alpha >= 1 so PNG preserves RGB turbulence
        sp = max(1, min(255, (ember_raw[i] - 188) * 4))
        rgba_sf[j + 3] = sp
    save_rgba_via_gimp(RUNTIME_TEX / "cabin_smoke_fire.png", w, h, bytes(rgba_sf))


if not (WORK_TEX / "cockpit_grime.png").exists():
    build_cockpit_base_maps()
build_hull_grime_and_blasters()
build_canopy_and_cabin_maps()
print("ALL GIMP 3.2.8 TEXTURES GENERATED SUCCESSFULLY!")
