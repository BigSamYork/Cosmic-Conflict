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


def build_oil_and_completion_maps():
    # 1. Hangar Leaking Oil Pool Map (512x512 RGBA)
    # R: spreading organic oil body; G: turbulent thin-film iridescence thickness;
    # B: surface tension meniscus & floor micro-grain; A: smooth puddle alpha mask
    w, h = 512, 512
    lobe_noise = solid_noise_gray(w, h, 5101, 5, 3.6, 3.6, turbulent=False, tileable=False)
    film_swirl = solid_noise_gray(w, h, 5102, 8, 6.5, 6.5, turbulent=True, tileable=True)
    micro_grain = solid_noise_gray(w, h, 5103, 10, 15.0, 15.0, turbulent=False, tileable=True)

    rgba_oil = bytearray(w * h * 4)
    cx, cy = w * 0.5, h * 0.5
    for y in range(h):
        dy = (y - cy) / (h * 0.44)
        for x in range(w):
            dx = (x - cx) / (w * 0.44)
            idx = y * w + x
            ang = math.atan2(dy, dx)
            # Multi-lobed viscous spreading puddle contour
            lobe = (
                1.0
                + 0.14 * math.sin(ang * 3.0 + 0.7)
                + 0.09 * math.cos(ang * 5.0 - 1.1)
                + 0.18 * ((lobe_noise[idx] / 255.0) - 0.5)
            )
            r_norm = math.sqrt(dx * dx + dy * dy) / max(0.35, lobe)
            # Smooth meniscus edge at r_norm = 0.88..0.98
            alpha = max(0.0, min(1.0, (0.97 - r_norm) / 0.11))
            alpha = alpha * alpha * (3.0 - 2.0 * alpha)
            meniscus = math.exp(-(((r_norm - 0.89) / 0.055) ** 2)) * (1.0 if r_norm < 0.99 else 0.0)
            depth = max(0.0, min(1.0, (1.0 - r_norm * 0.82) * alpha))

            j = idx * 4
            rgba_oil[j] = int(depth * 255.0)
            rgba_oil[j + 1] = film_swirl[idx]
            rgba_oil[j + 2] = int(max(0.0, min(1.0, meniscus * 0.72 + (micro_grain[idx] / 255.0) * 0.28)) * 255.0)
            rgba_oil[j + 3] = max(1, int(alpha * 255.0)) if r_norm < 1.02 else 0
    save_rgba_via_gimp(
        RUNTIME_TEX / "hangar_oil_pool.png",
        w,
        h,
        bytes(rgba_oil),
        post_filters=[("gegl:gaussian-blur", {"std_dev_x": 0.85, "std_dev_y": 0.85})],
    )

    # 2. Photorealistic Completion Sequence Dawn Nebula & Planetary Limb Panorama (1024x512 RGBA)
    pw, ph = 1024, 512
    neb_macro = solid_noise_gray(pw, ph, 6101, 6, 3.2, 2.4, turbulent=False, tileable=True)
    neb_fine = solid_noise_gray(pw, ph, 6102, 10, 8.5, 5.5, turbulent=True, tileable=True)
    star_seed = solid_noise_gray(pw, ph, 6103, 12, 16.0, 16.0, turbulent=False, tileable=True)

    rgba_dawn = bytearray(pw * ph * 4)
    rng = random.Random(20261214)
    for y in range(ph):
        v = y / float(ph - 1)  # 0 = zenith space, 1 = sunlit planetary limb
        horizon_glow = math.exp(-(((v - 0.74) / 0.14) ** 2))
        atmo_band = math.exp(-(((v - 0.68) / 0.065) ** 2))
        upper_space = max(0.0, min(1.0, (0.68 - v) / 0.58))
        planet_disc = 1.0 / (1.0 + math.exp(-(v - 0.76) * 55.0))
        for x in range(pw):
            u = x / float(pw - 1)
            idx = y * pw + x
            sun_dx = (u - 0.52) * 2.15
            sun_dy = (v - 0.70) * 2.65
            sun_r2 = sun_dx * sun_dx + sun_dy * sun_dy
            sun_core = math.exp(-sun_r2 * 52.0)
            sun_aureole = math.exp(-sun_r2 * 5.8)

            nm = neb_macro[idx] / 255.0
            nf = neb_fine[idx] / 255.0
            wisp = max(0.0, nm * 0.72 + (1.0 - nf) * 0.42 - 0.36) * upper_space

            # Deep space indigo -> turquoise Rayleigh limb -> warm golden sunrise -> sunlit cloud deck
            r = 0.015 + 0.14 * wisp + 0.98 * horizon_glow * (0.45 + 0.55 * sun_aureole) + 0.22 * atmo_band
            g = 0.024 + 0.30 * wisp + 0.68 * horizon_glow * (0.38 + 0.62 * sun_aureole) + 0.58 * atmo_band
            b = 0.052 + 0.44 * wisp + 0.34 * horizon_glow + 0.86 * atmo_band

            # Sunlit home-sector ocean & cloud swirls below the curved limb
            if planet_disc > 0.01:
                cloud = max(0.0, min(1.0, (nm * 0.62 + nf * 0.58 - 0.32) * 1.45))
                lit = max(0.18, min(1.0, 1.12 - abs(u - 0.52) * 1.35))
                pr = (0.09 + 0.78 * cloud) * lit + 0.25 * sun_aureole
                pg = (0.25 + 0.68 * cloud) * lit + 0.18 * sun_aureole
                pb = (0.44 + 0.52 * cloud) * lit + 0.10 * sun_aureole
                r = r * (1.0 - planet_disc) + pr * planet_disc
                g = g * (1.0 - planet_disc) + pg * planet_disc
                b = b * (1.0 - planet_disc) + pb * planet_disc

            # Crisp stars in upper space
            if upper_space > 0.15 and star_seed[idx] > 236 and rng.random() < 0.32:
                br = ((star_seed[idx] - 236) / 19.0) * upper_space
                r += 0.95 * br
                g += 0.96 * br
                b += 1.00 * br

            # Brilliant sunrise core
            r += 1.25 * sun_core + 0.45 * sun_aureole
            g += 1.12 * sun_core + 0.32 * sun_aureole
            b += 0.90 * sun_core + 0.16 * sun_aureole

            j = idx * 4
            rgba_dawn[j] = int(max(0.0, min(1.0, r)) * 255.0)
            rgba_dawn[j + 1] = int(max(0.0, min(1.0, g)) * 255.0)
            rgba_dawn[j + 2] = int(max(0.0, min(1.0, b)) * 255.0)
            rgba_dawn[j + 3] = 255
    save_rgba_via_gimp(RUNTIME_TEX / "completion_dawn_panorama.png", pw, ph, bytes(rgba_dawn))

    # 3. Completion Promenade Architectural Terrazzo & Brushed Alloy PBR Map (512x512 seamless)
    # R: brushed metal/stone micro-grain; G: specular polish variation; B: tile bevel height; A: subtle patina
    brushed = solid_noise_gray(w, h, 6201, 7, 14.0, 3.0, turbulent=False, tileable=True)
    polish = solid_noise_gray(w, h, 6202, 6, 5.0, 5.0, turbulent=False, tileable=True)
    patina = solid_noise_gray(w, h, 6203, 8, 9.0, 9.0, turbulent=True, tileable=True)
    rgba_deck = bytearray(w * h * 4)
    for y in range(h):
        ty = min(y % 128, 128 - (y % 128))
        for x in range(w):
            tx = min(x % 128, 128 - (x % 128))
            idx = y * w + x
            groove = min(1.0, min(tx, ty) / 4.0)
            j = idx * 4
            rgba_deck[j] = brushed[idx]
            rgba_deck[j + 1] = polish[idx]
            rgba_deck[j + 2] = int(groove * 255.0)
            rgba_deck[j + 3] = patina[idx]
    save_rgba_via_gimp(RUNTIME_TEX / "completion_deck_pbr.png", w, h, bytes(rgba_deck))


def build_intro_photoreal_maps():
    pw, ph = 1024, 512
    mw_macro = solid_noise_gray(pw, ph, 7101, 6, 3.5, 2.8, turbulent=False, tileable=True)
    mw_dust = solid_noise_gray(pw, ph, 7102, 10, 9.0, 6.5, turbulent=True, tileable=True)
    stars = solid_noise_gray(pw, ph, 7103, 12, 16.0, 16.0, turbulent=False, tileable=True)

    # 1. Intro High-Orbit Deep-Space & Milky Way Panorama (1024x512 RGBA)
    rgba_orbit = bytearray(pw * ph * 4)
    rng = random.Random(20261215)
    for y in range(ph):
        v = y / float(ph - 1)
        limb_glow = math.exp(-(((v - 0.80) / 0.055) ** 2))
        planet_mask = 1.0 / (1.0 + math.exp(-(v - 0.82) * 60.0))
        for x in range(pw):
            u = x / float(pw - 1)
            idx = y * pw + x
            nm = mw_macro[idx] / 255.0
            nd = mw_dust[idx] / 255.0
            # Diagonal galactic Milky Way band + dark dust lane
            band_d = (v - (0.36 + 0.16 * math.sin(u * math.tau))) / 0.18
            galactic = math.exp(-(band_d * band_d)) * max(0.0, nm * 0.85 - nd * 0.42)

            sun_dx = (u - 0.22) * 2.4
            sun_dy = (v - 0.34) * 2.4
            sun_r2 = sun_dx * sun_dx + sun_dy * sun_dy
            sun_core = math.exp(-sun_r2 * 95.0)
            sun_halo = math.exp(-sun_r2 * 8.5)

            r = 0.008 + 0.12 * galactic + 0.18 * limb_glow + 1.25 * sun_core + 0.28 * sun_halo
            g = 0.013 + 0.19 * galactic + 0.52 * limb_glow + 1.22 * sun_core + 0.32 * sun_halo
            b = 0.026 + 0.30 * galactic + 0.88 * limb_glow + 1.18 * sun_core + 0.38 * sun_halo

            if planet_mask > 0.01:
                cyclone = max(0.0, min(1.0, (nm * 0.58 + (1.0 - nd) * 0.55 - 0.28) * 1.4))
                terminator = max(0.06, min(1.0, 0.95 - abs(u - 0.28) * 1.65))
                pr = (0.04 + 0.68 * cyclone) * terminator
                pg = (0.18 + 0.66 * cyclone) * terminator
                pb = (0.36 + 0.58 * cyclone) * terminator
                r = r * (1.0 - planet_mask) + pr * planet_mask
                g = g * (1.0 - planet_mask) + pg * planet_mask
                b = b * (1.0 - planet_mask) + pb * planet_mask
            elif stars[idx] > 234 and rng.random() < 0.36:
                st = (stars[idx] - 234) / 21.0
                r += 0.90 * st
                g += 0.94 * st
                b += 1.00 * st

            j = idx * 4
            rgba_orbit[j] = int(max(0.0, min(1.0, r)) * 255.0)
            rgba_orbit[j + 1] = int(max(0.0, min(1.0, g)) * 255.0)
            rgba_orbit[j + 2] = int(max(0.0, min(1.0, b)) * 255.0)
            rgba_orbit[j + 3] = 255
    save_rgba_via_gimp(RUNTIME_TEX / "intro_orbit_panorama.png", pw, ph, bytes(rgba_orbit))

    # 2. Intro Pre-Dawn Stratospheric Launch & Ascent Panorama (1024x512 RGBA)
    rgba_ascent = bytearray(pw * ph * 4)
    for y in range(ph):
        v = y / float(ph - 1)
        horizon = math.exp(-(((v - 0.56) / 0.11) ** 2))
        cobalt_air = math.exp(-(((v - 0.46) / 0.12) ** 2))
        clouds_below = 1.0 / (1.0 + math.exp(-(v - 0.58) * 32.0))
        zenith = max(0.0, min(1.0, (0.48 - v) / 0.45))
        for x in range(pw):
            u = x / float(pw - 1)
            idx = y * pw + x
            nm = mw_macro[idx] / 255.0
            nd = mw_dust[idx] / 255.0
            dawn_focus = math.exp(-(((u - 0.48) / 0.28) ** 2))

            r = 0.012 + 0.05 * cobalt_air + 0.92 * horizon * (0.35 + 0.65 * dawn_focus)
            g = 0.020 + 0.22 * cobalt_air + 0.42 * horizon * (0.30 + 0.70 * dawn_focus)
            b = 0.048 + 0.52 * cobalt_air + 0.22 * horizon

            if clouds_below > 0.01:
                deck = max(0.0, min(1.0, nm * 0.65 + nd * 0.45 - 0.22))
                cr = 0.05 + 0.38 * deck * dawn_focus
                cg = 0.05 + 0.19 * deck * dawn_focus
                cb = 0.08 + 0.14 * deck
                r = r * (1.0 - clouds_below) + cr * clouds_below
                g = g * (1.0 - clouds_below) + cg * clouds_below
                b = b * (1.0 - clouds_below) + cb * clouds_below
            elif zenith > 0.2 and stars[idx] > 236 and rng.random() < 0.30:
                st = ((stars[idx] - 236) / 19.0) * zenith
                r += 0.88 * st
                g += 0.92 * st
                b += 1.00 * st

            j = idx * 4
            rgba_ascent[j] = int(max(0.0, min(1.0, r)) * 255.0)
            rgba_ascent[j + 1] = int(max(0.0, min(1.0, g)) * 255.0)
            rgba_ascent[j + 2] = int(max(0.0, min(1.0, b)) * 255.0)
            rgba_ascent[j + 3] = 255
    save_rgba_via_gimp(RUNTIME_TEX / "intro_ascent_panorama.png", pw, ph, bytes(rgba_ascent))

    # 3. Intro Wet-Brushed Spaceport Concrete & Anodized Steel Apron PBR Map (512x512 seamless)
    w, h = 512, 512
    conc_grain = solid_noise_gray(w, h, 7201, 9, 15.0, 15.0, turbulent=False, tileable=True)
    damp_sheen = solid_noise_gray(w, h, 7202, 6, 4.2, 4.2, turbulent=True, tileable=True)
    wear_noise = solid_noise_gray(w, h, 7203, 8, 8.0, 8.0, turbulent=True, tileable=True)
    rgba_apron = bytearray(w * h * 4)
    for y in range(h):
        sy = min(y % 128, 128 - (y % 128))
        for x in range(w):
            sx = min(x % 128, 128 - (x % 128))
            idx = y * w + x
            slab_joint = min(1.0, min(sx, sy) / 3.5)
            j = idx * 4
            rgba_apron[j] = conc_grain[idx]
            rgba_apron[j + 1] = damp_sheen[idx]
            rgba_apron[j + 2] = int(slab_joint * 255.0)
            rgba_apron[j + 3] = wear_noise[idx]
    save_rgba_via_gimp(RUNTIME_TEX / "intro_apron_pbr.png", w, h, bytes(rgba_apron))


def build_high_ship_detail_map():
    """Author 1024x1024 seamless High-Graphics Spacecraft Hull Aztec Plating, Rivet & Normal-Bevel Map.

    Channels (designed for single-pass artifact-free triplanar PBR + mipmapping):
      R: Clean architectural armor panel seams, sub-hatches, louvers & subtle corner rivets (1.0=plate, 0.0=seam)
      G: Sleek per-panel Aztec reflectance & anisotropic GIMP satin-rolled titanium sheen (0.5=neutral)
      B: Pre-baked smooth tangent bevel slope dH/du (0.5=flat, 0..1=-1..+1) — zero dFdx/dFdy artifacts!
      A: Pre-baked smooth tangent bevel slope dH/dv (0.5=flat, 0..1=-1..+1) — zero dFdx/dFdy artifacts!
    """
    w, h = 1024, 1024
    # Subtle anisotropic satin-brushed alloy sheen via GIMP 3.2.8 GEGL motion-blurred solid noise
    img_h = Gimp.Image.new(w, h, Gimp.ImageBaseType.RGB)
    lay_h = Gimp.Layer.new(img_h, "grain_h", w, h, Gimp.ImageType.RGBA_IMAGE, 100.0, Gimp.LayerMode.NORMAL)
    img_h.insert_layer(lay_h, None, 0)
    apply_gegl(lay_h, "gegl:noise-solid", tileable=True, turbulent=False, seed=9101, detail=4, x_size=12.0, y_size=12.0)
    apply_gegl(lay_h, "gegl:motion-blur-linear", length=40.0, angle=0.0)
    grain_x = bytearray(lay_h.get_buffer().get(Gegl.Rectangle.new(0, 0, w, h), 1.0, "Y' u8", Gegl.AbyssPolicy.LOOP))
    img_h.delete()

    img_v = Gimp.Image.new(w, h, Gimp.ImageBaseType.RGB)
    lay_v = Gimp.Layer.new(img_v, "grain_v", w, h, Gimp.ImageType.RGBA_IMAGE, 100.0, Gimp.LayerMode.NORMAL)
    img_v.insert_layer(lay_v, None, 0)
    apply_gegl(lay_v, "gegl:noise-solid", tileable=True, turbulent=False, seed=9103, detail=4, x_size=12.0, y_size=12.0)
    apply_gegl(lay_v, "gegl:motion-blur-linear", length=40.0, angle=90.0)
    grain_y = bytearray(lay_v.get_buffer().get(Gegl.Rectangle.new(0, 0, w, h), 1.0, "Y' u8", Gegl.AbyssPolicy.LOOP))
    img_v.delete()

    def cell_hash(cx: int, cy: int, mod_x: int, mod_y: int, salt: int = 0) -> float:
        ix = cx % mod_x
        iy = cy % mod_y
        n = (ix * 374761393 + iy * 668265263 + salt * 1442695041) & 0xFFFFFFFF
        n = ((n ^ (n >> 13)) * 1274126177) & 0xFFFFFFFF
        return ((n ^ (n >> 16)) & 0xFFFF) / 65535.0

    seam_buf = [1.0] * (w * h)
    aztec_buf = [0.5] * (w * h)
    height_buf = [0.5] * (w * h)

    # Bold architectural 4-row staggered aerospace hull plating (256px tall x 256/512px wide plates)
    rows_n = 4
    row_h = h // rows_n

    for y in range(h):
        band = y // row_h
        ly = y - band * row_h
        cols_n = 2 if (band % 2 == 0) else 4
        col_w = w // cols_n
        stagger = ((band * 3) % 4) * 128
        dy_edge = min(ly, row_h - ly)

        for x in range(w):
            idx = y * w + x
            xw = (x + stagger) % w
            col = xw // col_w
            lx = xw - col * col_w
            dx_edge = min(lx, col_w - lx)

            h_rnd = cell_hash(col, band, cols_n, rows_n, 11)
            h_sub = cell_hash(col, band, cols_n, rows_n, 29)
            h_aztec = cell_hash(col, band, cols_n, rows_n, 53)

            # Chamfered primary hull plate border (14px corner chamfer)
            cdx = max(0.0, 14.0 - dx_edge)
            cdy = max(0.0, 14.0 - dy_edge)
            border_d = min(dx_edge, dy_edge)
            if dx_edge < 14.0 and dy_edge < 14.0:
                border_d = max(0.0, 14.0 - math.hypot(cdx, cdy))

            seam = min(1.0, border_d / 3.2)
            bevel = min(1.0, border_d / 7.5)
            hatch_h = 0.0
            sub_aztec = 0.0

            # Clean secondary spacecraft panel detailing (inspection hatches, sub-seams & louver vents)
            if h_sub < 0.36 and col_w >= 512:
                sub_dx = abs(lx - col_w * 0.5)
                seam = min(seam, min(1.0, sub_dx / 2.6))
                bevel = min(bevel, min(1.0, sub_dx / 6.0))
                if lx > col_w * 0.5:
                    sub_aztec = 0.14
            elif 0.36 <= h_sub < 0.74:
                hx0, hx1 = col_w * 0.28, col_w * 0.72
                hy0, hy1 = row_h * 0.26, row_h * 0.74
                if hx0 - 6.0 <= lx <= hx1 + 6.0 and hy0 - 6.0 <= ly <= hy1 + 6.0:
                    in_x = min(lx - hx0, hx1 - lx)
                    in_y = min(ly - hy0, hy1 - ly)
                    h_edge = min(in_x, in_y)
                    seam = min(seam, 0.26 + 0.74 * min(1.0, abs(h_edge) / 2.4))
                    if h_edge > 0.0:
                        hatch_h = 0.14 * min(1.0, h_edge / 5.5)
                        sub_aztec = -0.10
            elif h_sub >= 0.82:
                vx0, vx1 = col_w * 0.32, col_w * 0.68
                vy0, vy1 = row_h * 0.32, row_h * 0.68
                if vx0 <= lx <= vx1 and vy0 <= ly <= vy1:
                    slot = (ly - vy0) % 12.0
                    if 2.5 <= slot <= 7.5:
                        seam = min(seam, 0.32)
                        hatch_h = -0.18

            # Subtle precision countersunk fastener dimples along plate perimeter (every 32px)
            rivet_dimple = 0.0
            if 7.0 < border_d < 14.0:
                if abs(dy_edge - 10.5) < 2.6 and dx_edge >= 22.0:
                    rd = math.hypot((lx % 32.0) - 16.0, dy_edge - 10.5)
                    if rd < 2.5:
                        rivet_dimple = 1.0 - rd / 2.5
                elif abs(dx_edge - 10.5) < 2.6 and dy_edge >= 22.0:
                    rd = math.hypot(dx_edge - 10.5, (ly % 32.0) - 16.0)
                    if rd < 2.5:
                        rivet_dimple = 1.0 - rd / 2.5

            gx = (grain_x[idx] / 255.0) - 0.5
            gy = (grain_y[idx] / 255.0) - 0.5
            satin = gx if h_rnd < 0.6 else gy

            seam_buf[idx] = max(0.0, min(1.0, seam - rivet_dimple * 0.32))
            aztec_buf[idx] = max(0.05, min(0.95, 0.24 + 0.52 * h_aztec + sub_aztec + satin * 0.12))
            height_buf[idx] = (
                0.55
                - (1.0 - bevel) * 0.36
                + hatch_h
                - rivet_dimple * 0.12
                + satin * 0.035
            )

    # Pre-bake clean central-difference normal slopes (dH/du, dH/dv) with wrap-around indexing!
    rgba = bytearray(w * h * 4)
    slope_gain = 2.4
    for y in range(h):
        ym = ((y - 1) % h) * w
        yp = ((y + 1) % h) * w
        yc = y * w
        for x in range(w):
            xm = (x - 1) % w
            xp = (x + 1) % w
            idx = yc + x
            dh_du = (height_buf[yc + xp] - height_buf[yc + xm]) * slope_gain
            dh_dv = (height_buf[yp + x] - height_buf[ym + x]) * slope_gain
            nu = max(0.0, min(1.0, 0.5 - dh_du * 0.5))
            nv = max(0.0, min(1.0, 0.5 - dh_dv * 0.5))
            j = idx * 4
            rgba[j] = int(seam_buf[idx] * 255.0)
            rgba[j + 1] = int(aztec_buf[idx] * 255.0)
            rgba[j + 2] = int(nu * 255.0)
            rgba[j + 3] = max(2, int(nv * 255.0))

    save_rgba_via_gimp(
        RUNTIME_TEX / "hull_high_detail.png",
        w,
        h,
        bytes(rgba),
        post_filters=[("gegl:gaussian-blur", {"std_dev_x": 0.75, "std_dev_y": 0.75})],
    )


if not (WORK_TEX / "cockpit_grime.png").exists():
    build_cockpit_base_maps()
if not (RUNTIME_TEX / "hull_blaster_scars.png").exists():
    build_hull_grime_and_blasters()
if not (RUNTIME_TEX / "cabin_smoke_fire.png").exists():
    build_canopy_and_cabin_maps()
if not (RUNTIME_TEX / "hangar_oil_pool.png").exists():
    build_oil_and_completion_maps()
if not (RUNTIME_TEX / "intro_orbit_panorama.png").exists():
    build_intro_photoreal_maps()
build_high_ship_detail_map()
print("ALL GIMP 3.2.8 TEXTURES GENERATED SUCCESSFULLY!")
