"""25 · Apex-7 ("The Void Sentry") — Photorealistic faceted graphite exo-armor + 8-arm cephalopod reveal.

Geometry conventions (Sculpt / Blender Z-up space):
  +X = character right, -Y = front, +Z = up.
  All 26 anatomical groups and pivots match cantina_walker.gd & voyager_registry.gd exactly.
  Zero eyes anywhere; behind the hinged opening faceplate Visor are ONLY Beak + Tendril0..Tendril7.
"""
from math import cos, pi, sin, sqrt, tau
from pathlib import Path

import numpy as np
import voyager_mouth

PALETTE = "3a4654 677786 b4c5d4 b45242 6ee6f6"
FINISH = ["728291", "181d27", "cf7042", "ebd3a8", "0b111d", "6b2640", "f6c8a8"]
Z = 1.636

DARK_PLATE = 0   # Dark anodized carbon-graphite sub-armor
PLATE = 1        # Hero brushed slate-graphite exo-armor
TITANIUM = 2     # High-contrast brushed titanium-silver (glove armor, pivot hubs)
SKIN = 3         # Wet cephalopod dorsal skin
SIGNAL = 4       # Emissive cyan optical visor & energy trim
STEEL = 5        # Machined gunmetal steel trim & bezels
UNDERSUIT = 6    # Ribbed dark ballistic undersuit & void cavity
COPPER = 7       # Anodized copper-amber tactical indicator accents
GLASS = 9        # Glossy obsidian optical visor lens

CAD_DIR = Path(__file__).resolve().parent / "cad"


def wave_keys(obj, vertices, index):
    # Quadrature bends carry the suckers with the skin. Leave roots rigid
    # until the arm is clear of the socket.
    obj.shape_key_add(name="Basis")
    rest = np.asarray(vertices, dtype="f4")
    t = np.clip((-rest[:, 1] - .09) / .165, 0, 1)
    angle = tau * (index + .5) / 8
    for phase, label in ((0, "Wave"), (tau / 4, "Curl")):
        key = obj.shape_key_add(name=label, from_mix=False)
        key.slider_min = -1.
        along = .032 * t**1.4 * np.sin(5. * t + phase)
        across = .027 * t**1.6 * np.cos(4. * t + phase)
        bend = np.column_stack((
            along * cos(angle) - across * sin(angle),
            .018 * t * t * np.cos(3. * t + phase),
            along * sin(angle) + across * cos(angle),
        ))
        key.data.foreach_set("co", (rest + bend).astype("f4").ravel())


def _mirror_panel(s, rows, tile, side, smooth=True):
    s.rings(rows if side > 0 else [r[::-1] for r in rows], tile, smooth, False)


def _helmet(s):
    s.group("Head", (0, 0, 1.483))

    # --- Tactical contoured exo-helmet outer shell (sleek ovoid-angular profile, NOT a round fishbowl) ---
    shell = []
    profile = (
        (.148, .020, .026, .016),
        (.122, .086, .106, .014),
        (.062, .120, .138, .010),
        (-.012, .125, .142, .005),
        (-.074, .118, .130, .002),
        (-.110, .107, .112, .000),
        (-.114, .099, .103, .000),
        (-.058, .097, .101, .000),
    )
    for y, w, h, zoff in profile:
        row = []
        for a in np.linspace(0, tau, 44):
            ca, sa = cos(a), sin(a)
            taper = 0.89 if sa < 0 else 1.0
            rx = w * (1.0 - 0.10 * (1.0 - taper) * abs(sa))
            rz = h * (0.94 if sa < 0 else 1.02)
            row.append((rx * ca, y, Z + zoff + rz * sa))
        shell.append(row)
    s.rings(shell, PLATE, True, False)

    # Deep concave dark void cavity framing the beak & 8 arms (recessed cleanly behind buccal throat)
    void_rows = []
    for y_v, rv in ((-.096, .100), (-.055, .101), (.012, .096), (.072, .074), (.104, .016)):
        void_rows.append([(rv * cos(a), y_v, Z + rv * sin(a)) for a in np.linspace(0, tau, 36)])
    s.rings(void_rows, GLASS, True, False)
    s.line(shell[5], .0065, STEEL, n=10)
    s.line(shell[6], .0055, UNDERSUIT, n=8)

    # Sculpted tactical crown ridge (stays <= Z+0.152 so the opening faceplate glides cleanly over it)
    crown_rows = []
    for t in np.linspace(0, 1, 16):
        y = .136 - .195 * t
        ang = t * pi * 0.72
        z_top = Z + .142 + .011 * sin(ang)
        hw = .026 - .007 * abs(t - 0.45)
        crown_rows.append([
            (-hw, y, z_top - .009),
            (-hw * 0.55, y, z_top),
            (hw * 0.55, y, z_top),
            (hw, y, z_top - .009),
        ])
    s.rings(crown_rows, DARK_PLATE, False, False)

    # Side temple armor ribs, jaw collar & integrated circular ear-pods
    for side in (-1, 1):
        x = side * .122
        s.bar((x * .86, 0, Z), (x * 1.05, 0, Z), .046, DARK_PLATE, n=24)
        s.bar((x * 1.04, 0, Z), (x * 1.11, 0, Z), .036, STEEL, n=20)
        s.bar((x * 1.10, 0, Z), (x * 1.14, 0, Z), .021, TITANIUM, n=16)
        s.line([
            (x * .95, .025, Z + .032),
            (x * .88, -.045, Z + .078),
            (x * .56, -.058, Z + .126),
            (x * .38, .015, Z + .142),
            (x * .46, .105, Z + .094),
        ], .008, DARK_PLATE, n=8)
        s.line([
            (x * .92, -.025, Z - .030),
            (x * .76, -.068, Z - .088),
            (x * .38, -.104, Z - .114),
            (0, -.112, Z - .116),
        ], .012, DARK_PLATE, n=10)

    # --- Hinged Tactical Opening Faceplate ("Visor" group, pivoted at (0, 0, Z)) ---
    s.group("Visor", (0, 0, Z))

    def pane(x, h, r_sph=0.174):
        rem = max(0.0016, r_sph * r_sph - x * x - h * h)
        return (x, -sqrt(rem), Z + h)

    # Glossy obsidian optical backing dome (inset behind the faceted armor faceplate)
    glass = []
    for r in np.linspace(1.0, .002, 24):
        row = []
        for a in np.linspace(0, tau, 64):
            ca, sa = cos(a), sin(a)
            chin_pinch = 1.0 - 0.14 * max(0.0, -sa)
            gx = .118 * chin_pinch * r * ca
            gh = .118 * r * sa
            row.append(pane(gx, gh, 0.173))
        glass.append(row)
    s.rings(glass, GLASS, True, False)
    s.line(glass[0], .0075, STEEL, n=10)

    # Precision FreeCAD-machined visor hinge arms connecting faceplate temples to ear-pod pivots
    hinge_obj = CAD_DIR / "v25_visor_hinges.obj"
    if hinge_obj.is_file():
        s.import_obj(hinge_obj, STEEL, scale=0.001, smooth=False)
    else:
        for side in (-1, 1):
            s.line([(side * .114, -.136, Z + .004), (side * .134, -.092, Z + .002),
                    (side * .138, 0, Z)], .011, STEEL, n=10)
    for side in (-1, 1):
        s.bar((side * .141, 0, Z), (side * .148, 0, Z), .017, TITANIUM, n=14)

    def chevron_z(u):
        au = abs(u)
        return -0.022 + 0.044 * (au ** 1.15) - 0.006 * (au ** 3)

    # Upper faceted brow armor plate sweeping down into the V-chevron brow
    brow_rows = []
    for t in np.linspace(0, 1, 12):
        row = []
        for u in np.linspace(-1, 1, 45):
            au = abs(u)
            x = .116 * u * (1.0 - 0.08 * t)
            h_bot = chevron_z(u) + 0.014 + 0.003 * (1.0 - au)
            h_top = 0.114 * sqrt(max(0.02, 1.0 - 0.94 * u * u))
            h = h_bot + (h_top - h_bot) * t
            ridge_bump = 0.007 * (1.0 - min(1.0, au * 2.4)) * (0.35 + 0.65 * t)
            _, y, z = pane(x, h, 0.178 + ridge_bump)
            row.append((x, y, z))
        brow_rows.append(row)
    s.rings(brow_rows, PLATE, True, False)
    s.line(brow_rows[0], .0045, STEEL, n=8)

    # Lower faceted cheek & angular chin armor plates below the V-visor slit
    jaw_rows = []
    for t in np.linspace(0, 1, 12):
        row = []
        for u in np.linspace(-1, 1, 45):
            au = abs(u)
            chin_pinch = 1.0 - 0.16 * (1.0 - t)
            x = .115 * u * chin_pinch
            h_top = chevron_z(u) - 0.013 - 0.002 * (1.0 - au)
            h_bot = -0.114 * sqrt(max(0.03, 1.0 - 0.92 * u * u))
            h = h_bot + (h_top - h_bot) * t
            cheek_relief = 0.006 * (1.0 - abs(au - 0.55) * 1.4) + 0.005 * max(0.0, 1.0 - au * 3.0)
            _, y, z = pane(x, h, 0.177 + max(0.0, cheek_relief))
            row.append((x, y, z))
        jaw_rows.append(row)
    s.rings(jaw_rows, PLATE, True, False)
    s.line(jaw_rows[-1], .004, DARK_PLATE, n=8)

    # Recessed center chin vent/guard plate (matching 25.jpg vertical nose/chin accent)
    chin_rows = []
    for t in np.linspace(0, 1, 6):
        row = []
        for u in np.linspace(-1, 1, 11):
            x = (.026 + .012 * t) * u
            h = -0.112 + 0.068 * t
            _, y, z = pane(x, h, 0.181)
            row.append((x, y, z))
        chin_rows.append(row)
    s.rings(chin_rows, DARK_PLATE, False, False)

    # Signature Glowing Cyan V-Chevron Optical Visor Slit (tile 4 emissive)
    slit_rows = []
    for t in np.linspace(-1, 1, 5):
        row = []
        for u in np.linspace(-1, 1, 49):
            au = abs(u)
            x = .104 * u
            half_w = (0.0095 - 0.0038 * (au ** 1.8)) * (1.0 - 0.18 * max(0.0, 1.0 - au * 6.0))
            h = chevron_z(u) + t * half_w
            _, y, z = pane(x, h, 0.1765)
            row.append((x, y, z))
        slit_rows.append(row)
    s.rings(slit_rows, SIGNAL, True, False)

    voyager_mouth.build(s)


def _torso(s):
    s.group("Chest", (0, 0, .913))

    # --- Athletic V-taper dark ribbed ballistic undersuit core ---
    s.form([
        (.786, .128, .102),
        (.876, .178, .134),
        (.968, .166, .132),
        (1.078, .152, .126),
        (1.205, .196, .146),
        (1.348, .216, .142),
        (1.448, .134, .100),
        (1.530, .100, .090),
    ], UNDERSUIT, 36)

    # Armored articulated neck collar rings
    for z_c, r_w, r_d, tile in ((1.418, .144, .132, DARK_PLATE),
                                (1.448, .132, .122, UNDERSUIT),
                                (1.476, .120, .112, DARK_PLATE)):
        s.form([(z_c, r_w, r_d), (z_c + .026, r_w - .006, r_d - .006)], tile, 28)

    # --- Hero Precision-Chamfered FreeCAD Chest Cuirass ---
    cuirass_obj = CAD_DIR / "v25_chest_cuirass.obj"
    if cuirass_obj.is_file():
        s.import_obj(cuirass_obj, PLATE, scale=0.001, smooth=False)
    else:
        for side in (-1, 1):
            rows = []
            for h, w, d in ((1.198, .148, .155), (1.224, .196, .186),
                            (1.334, .212, .172), (1.406, .152, .116)):
                rows.append([(side * (.006 + w * t), -d + .068 * t * t, h + .058 * t)
                             for t in np.linspace(0, 1, 17)])
            _mirror_panel(s, rows, PLATE, side, smooth=False)

    # Sternum core seam + flush beveled collar yoke + recessed copper indicators + cyan rib slits
    s.block((0, -.166, 1.292), (.011, .014, .086), DARK_PLATE, .35)
    # Subtle solar-plexus horizontal trim bar matching 25.jpg
    s.block((0, -.184, 1.190), (.038, .005, .007), STEEL, .25)
    for side in (-1, 1):
        # Tapered collar yoke seated flush into the top chamfer of the chest cuirass
        s.line([
            (side * .088, -.144, 1.388),
            (side * .134, -.116, 1.418),
            (side * .150, -.022, 1.448),
            (side * .126, .094, 1.446),
            (side * .078, .156, 1.412),
        ], .019, DARK_PLATE, .016, n=12)
        # Sleek recessed copper-amber collar status strip in gunmetal bezel (matching 25.jpg!)
        s.block((side * .112, -.163, 1.390), (.017, .006, .009), STEEL, .30)
        s.block((side * .112, -.168, 1.390), (.012, .004, .005), COPPER, .25)
        s.line([
            (side * .112, -.162, 1.196),
            (side * .158, -.142, 1.224),
        ], .0065, DARK_PLATE, n=8)
        s.line([
            (side * .114, -.168, 1.196),
            (side * .156, -.148, 1.224),
        ], .0038, SIGNAL, n=8)
        oblique = []
        for t in np.linspace(0, 1, 6):
            row = []
            for u in np.linspace(0, 1, 10):
                ang = -1.15 + 1.05 * u
                rx = .166 + .018 * t
                ry = .136 + .018 * t
                row.append((side * rx * cos(ang), ry * sin(ang), 1.045 + .145 * t + .032 * u))
            oblique.append(row)
        _mirror_panel(s, oblique, DARK_PLATE, side, smooth=False)

    # --- 4-Tier Segmented Faceted Abdominal Armor Plates ---
    for i in range(4):
        z0 = 1.002 + .046 * i
        w_top = .072 + .014 * i
        w_bot = .058 + .012 * i
        y_f = -.152 - .007 * i
        ab_rows = []
        for tz, zw, yoff in ((0.0, w_bot, .004), (0.28, w_bot + .008, -.009),
                             (0.76, w_top, -.011), (1.0, w_top - .006, .002)):
            z = z0 + .039 * tz
            ab_rows.append([
                (-zw, y_f + .026 + yoff, z + .008),
                (-zw * .55, y_f + .004 + yoff, z + .002),
                (0.0, y_f + yoff, z - .006),
                (zw * .55, y_f + .004 + yoff, z + .002),
                (zw, y_f + .026 + yoff, z + .008),
            ])
        s.rings(ab_rows, PLATE if i % 2 else DARK_PLATE, False, False)

    # --- Sculpted Integrated Hip / Pelvic Exo-Belt ---
    s.form([(.916, .184, .148), (.956, .192, .154), (.992, .186, .148)], DARK_PLATE, 18, False)
    s.block((0, -.156, .958), (.058, .022, .036), PLATE, .36)
    s.block((0, -.144, .892), (.054, .032, .052), PLATE, .42)
    s.block((0, -.176, .958), (.036, .006, .020), STEEL, .30)
    s.block((0, .142, .936), (.115, .026, .058), DARK_PLATE, .34)
    for side in (-1, 1):
        s.block((side * .152, -.058, .954), (.042, .072, .048), PLATE, .38)
        s.block((side * .168, -.058, .954), (.014, .052, .028), STEEL, .30)

    # --- Sleek Streamlined Twin-Pod Dorsal Thruster Pack (matching 25.jpg) ---
    s.form([
        (1.072, .112, .052, .158),
        (1.148, .138, .068, .178),
        (1.268, .144, .076, .186),
        (1.374, .122, .068, .178),
        (1.448, .078, .044, .156),
    ], DARK_PLATE, 20, True)
    s.block((0, .238, 1.262), (.072, .024, .118), PLATE, .36)
    for h in (1.196, 1.238, 1.280, 1.322):
        s.block((0, .262, h), (.054, .007, .011), STEEL, .25)
    for side in (-1, 1):
        px = side * .106
        s.form([
            (1.118, .046, .048, .192),
            (1.186, .062, .064, .206),
            (1.318, .064, .066, .204),
            (1.422, .052, .054, .184),
            (1.472, .028, .030, .162),
        ], PLATE, 18, True, x=px)
        s.bar((px, .186, 1.446), (px, .172, 1.476), .036, STEEL, .026, n=16)
        s.bar((px, .192, 1.118), (px, .184, 1.094), .040, STEEL, .034, n=16)
        s.orb((px, .182, 1.092), (.028, .028, .010), SIGNAL, 14, 6)
        s.orb((side * .152, .148, 1.148), (.014, .018, .018), SIGNAL, 12, 6)


def _legs(s):
    """Bespoke articulated graphite exo-armor legs & tactical boots."""
    for k, side in enumerate((-1, 1)):
        x = side * .095

        s.group(f"Thigh{k}", (x, 0, .913))
        s.form([
            (.468, .068, .078),
            (.568, .080, .088),
            (.686, .090, .100),
            (.804, .098, .114),
            (.918, .094, .110),
        ], UNDERSUIT, 24, x=x)

        thigh_rows = []
        for tz, z, rw, rd, yshift in (
            (0.0, .526, .078, .096, -.010),
            (0.25, .606, .092, .108, -.014),
            (0.62, .724, .105, .120, -.015),
            (0.88, .816, .108, .122, -.012),
            (1.0, .868, .096, .108, -.006),
        ):
            row = []
            for u in np.linspace(0, 1, 17):
                a = -1.92 + 2.48 * u
                crest = 1.0 + 0.08 * max(0.0, cos((a + pi / 2) * 2.2))
                row.append((x + side * rw * crest * cos(a), yshift + rd * crest * sin(a), z))
            thigh_rows.append(row)
        _mirror_panel(s, thigh_rows, PLATE, side, smooth=False)
        s.form([
            (.564, .018, .052, -.006),
            (.628, .026, .068, -.008),
            (.758, .028, .070, -.008),
            (.824, .018, .054, -.006),
        ], DARK_PLATE, 12, False, x=x + side * .086)
        s.line([
            (x + side * .092, -.058, .556),
            (x + side * .108, -.042, .700),
            (x + side * .098, -.036, .824),
        ], .005, STEEL, n=8)
        s.block((x, .086, .692), (.056, .026, .118), DARK_PLATE, .40)

        s.group(f"Shin{k}", (x, 0, .485))
        s.form([
            (.064, .056, .066),
            (.180, .066, .076),
            (.322, .082, .094, .016),
            (.426, .074, .078),
            (.504, .074, .080),
        ], UNDERSUIT, 24, x=x)

        s.block((x, -.092, .474), (.058, .034, .068), PLATE, .40)
        s.block((x, -.116, .474), (.038, .014, .046), DARK_PLATE, .38)
        for s_in in (-1, 1):
            s.bar((x + s_in * .068, -.016, .476), (x + s_in * .086, -.016, .476), .028, STEEL, n=16)
            s.bar((x + s_in * .084, -.016, .476), (x + s_in * .090, -.016, .476), .015, TITANIUM, n=12)
        s.block((x, -.104, .392), (.020, .008, .007), COPPER, .25)

        greave_rows = []
        for z, rw, rd, yoff in (
            (.118, .068, .084, -.012),
            (.196, .076, .094, -.014),
            (.306, .088, .106, -.012),
            (.382, .084, .102, -.010),
            (.406, .070, .088, -.008),
        ):
            row = []
            for u in np.linspace(0, 1, 15):
                a = -2.25 + 2.55 * u
                crest = 1.0 + 0.11 * max(0.0, cos((a + pi / 2) * 2.4))
                row.append((x + side * rw * crest * cos(a), yoff + rd * crest * sin(a), z))
            greave_rows.append(row)
        _mirror_panel(s, greave_rows, PLATE, side, smooth=False)
        s.form([
            (.145, .054, .032, .064),
            (.285, .074, .048, .078),
            (.395, .066, .038, .064),
        ], DARK_PLATE, 14, False, x=x)
        s.form([(.106, .072, .082), (.134, .074, .084)], STEEL, 18, False, x=x)

        s.group(f"Foot{k}", (x, 0, .078))
        s.block((x, -.054, .018), (.078, .142, .019), UNDERSUIT, .24)
        for j in range(6):
            s.block((x, -.164 + j * .044, .005), (.074, .012, .006), UNDERSUIT, .20)
        s.block((x, -.042, .062), (.074, .118, .042), DARK_PLATE, .34)
        s.block((x, .056, .068), (.068, .036, .046), PLATE, .36)
        s.block((x, -.126, .058), (.072, .066, .034), PLATE, .42)
        s.block((x, -.166, .042), (.064, .036, .022), DARK_PLATE, .44)
        s.line([(x - .052, -.112, .092), (x, -.126, .096), (x + .052, -.112, .092)], .006, STEEL, n=8)
        for s_in in (-1, 1):
            s.bar((x + s_in * .068, -.006, .082), (x + s_in * .080, -.006, .082), .019, TITANIUM, n=12)


def _armored_glove(s, k, x, side):
    """High-contrast sculpted exo-armor glove: dark ballistic palm + bright brushed titanium dorsal/knuckle armor."""
    s.group(f"Palm{k}", (x, 0, .798))
    s.form([
        (.706, .042, .020),
        (.724, .052, .025),
        (.752, .050, .027, -.003),
        (.776, .043, .029, -.003),
        (.798, .036, .027),
        (.816, .034, .024),
    ], UNDERSUIT, 24, x=x)

    # High-contrast bright brushed TITANIUM dorsal hand armor, knuckle guard & wrist collar
    s.block((x, .020, .758), (.045, .016, .040), TITANIUM, .38)
    s.block((x, .026, .724), (.052, .015, .016), TITANIUM, .34)
    s.form([(.792, .043, .036), (.812, .045, .038)], TITANIUM, 18, False, x=x)
    s.block((x + side * .044, .004, .754), (.014, .024, .038), TITANIUM, .35)
    s.block((x, -.024, .748), (.038, .007, .028), STEEL, .36)
    s.block((x, .036, .774), (.014, .004, .006), SIGNAL, .20)

    thumb_path = [
        (x - side * .028, -.008, .770),
        (x - side * .054, -.022, .748),
        (x - side * .067, -.036, .722),
        (x - side * .062, -.048, .702),
    ]
    s.line(thumb_path, .016, UNDERSUIT, .010, 12)
    s.block((x - side * .050, -.010, .748), (.015, .015, .018), TITANIUM, .36)
    s.orb((x - side * .062, -.048, .702), (.011, .011, .012), TITANIUM, 12, 8)

    for j in range(4):
        dx = side * (j - 1.5) * .025
        s.orb((x + dx, .018, .724), (.013, .013, .014), TITANIUM, 12, 8)

    s.group(f"Digits{k}", (x, 0, .722))
    for j in range(4):
        dx = side * (j - 1.5) * .025
        short = (j - 1) ** 2 * .0045
        if j == 0:
            path = [
                (x + dx, 0, .726),
                (x + dx * 1.08, -.004, .684),
                (x + dx * 1.13, -.014, .654),
                (x + dx * 1.14, -.028, .632),
            ]
        else:
            path = [
                (x + dx, 0, .727),
                (x + dx * 1.09, -.006, .686 + short),
                (x + dx * 1.11, -.026, .658 + short),
                (x + dx * 1.06, -.050, .650 + short),
            ]
        s.line(path, .012, UNDERSUIT, .009, 10)
        for seg_a, seg_b in ((path[0], path[1]), (path[1], path[2])):
            mid = (0.5 * (seg_a[0] + seg_b[0]), 0.5 * (seg_a[1] + seg_b[1]) + .007, 0.5 * (seg_a[2] + seg_b[2]))
            s.orb(mid, (.011, .010, .015), TITANIUM, 10, 6)
        s.orb(path[-1], (.0105, .0105, .011), TITANIUM, 12, 8)


def _arms(s):
    for k, side in enumerate((-1, 1)):
        x = side * .232

        s.group(f"Upper{k}", (x, 0, 1.358))
        s.form([
            (1.046, .062, .066),
            (1.136, .072, .078),
            (1.248, .082, .088),
            (1.348, .088, .092),
            (1.418, .064, .068),
        ], UNDERSUIT, 24, x=x)

        s.form([
            (1.264, .100, .112),
            (1.312, .122, .128),
            (1.396, .114, .118),
            (1.454, .064, .072),
        ], PLATE, 10, False, x=x, flare=.022)
        s.block((x + side * .076, 0, 1.352), (.042, .082, .072), PLATE, .42)
        s.block((x + side * .054, -.072, 1.348), (.052, .036, .054), DARK_PLATE, .38)
        # Flush circular shoulder port detail in Y-Z plane (side-facing, NO sideways protrusion!)
        s.bar((x + side * .094, -.030, 1.348), (x + side * .116, -.030, 1.348), .026, STEEL, n=16)
        s.bar((x + side * .113, -.030, 1.348), (x + side * .119, -.030, 1.348), .016, DARK_PLATE, n=14)
        s.line([(x + side * .118, -.030 + .018 * cos(a), 1.348 + .018 * sin(a))
                for a in np.linspace(0, tau, 17)], .0026, SIGNAL, n=7)
        s.form([
            (1.124, .078, .086),
            (1.186, .088, .096),
            (1.246, .086, .094),
        ], DARK_PLATE, 12, False, x=x)
        s.block((x + side * .064, -.016, 1.186), (.030, .054, .058), PLATE, .36)

        s.group(f"Fore{k}", (x, 0, 1.060))
        s.form([
            (.788, .048, .054),
            (.868, .062, .068),
            (.968, .074, .080),
            (1.062, .068, .072),
        ], UNDERSUIT, 24, x=x)
        s.orb((x, .042, 1.052), (.054, .046, .058), DARK_PLATE, 12, 8, faceted=True)
        for s_in in (-1, 1):
            s.bar((x + s_in * .058, 0, 1.056), (x + s_in * .072, 0, 1.056), .022, STEEL, n=14)
        s.form([
            (.806, .056, .064),
            (.862, .069, .078),
            (.968, .085, .094),
            (1.018, .080, .088),
        ], PLATE, 12, False, x=x)
        s.block((x + side * .052, -.054, .916), (.032, .034, .084), DARK_PLATE, .42)
        s.block((x + side * .068, -.068, .916), (.006, .006, .054), SIGNAL, .20)
        s.block((x, -.074, .922), (.044, .016, .082), STEEL, .40)
        s.form([(.800, .058, .066), (.824, .062, .070)], TITANIUM, 16, False, x=x)

        _armored_glove(s, k, x, side)


def build(s):
    _torso(s)
    _legs(s)
    _arms(s)
    _helmet(s)
