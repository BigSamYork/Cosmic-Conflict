"""FreeCAD 26.3 builder for the Cosmic Conflict v1.0.28 crane rigging and android shoulder RCS pods.

Run from the checkout root with FreeCAD 26.3's bundled Python:
  "C:\\Users\\lakdu\\AppData\\Local\\Programs\\FreeCAD 26.3\\bin\\python.exe" tools/fleet/build_v1028_freecad_assets.py

Single-surface glTF 2.0 assets in Godot coordinates (+Y up), written to current_dev/assets/ground.
Crane parts are authored in crane-1 hook space (the hook node origin; the four hoist ropes end at
(+-1.15, ROPE_PICKUP, +-0.45)). The mating constants are mirrored in scripts/crane_resupply.gd.

  hangar_crane_block          Bottom block: crosshead box girder, two 0.9 m sheaves (each takes two rope
                              falls tangentially at z = +-0.45), cheek plates, axle pins, swivel housing
  hangar_crane_hook           Swivelling forged hook (rotates about Y with the spreader)
  hangar_spreader_core        Bail, rotator and main-beam housing of the telescoping spreader gantry
  hangar_spreader_stage_1..3  Nested main-beam stages (outer end face at z = 0, body toward -z)
  hangar_spreader_header      Cross header carried on the last main stage (centred at its origin)
  hangar_spreader_hstage_1..2 Nested header stages (outer end face at x = 0, body toward -x)
  hangar_sling_reel           Hydraulic sling reel on the header tip (sling leaves the drum at SLING_EXIT)
  hangar_sling_hook           Sling-end safety hook (eye at the origin, hanging along -y)
  humanoid_shoulder_rcs       Android shoulder reaction-control pod (nozzle along +x, tilted up)
"""

from __future__ import annotations

import math
import sys
from pathlib import Path as FsPath

sys.path.insert(0, str(FsPath(__file__).resolve().parent))

import build_v1026_freecad_assets as base  # noqa: E402
from build_v1026_freecad_assets import (  # noqa: E402
    GROUND_OUT,
    FreeCADAssembly,
    Vector,
    make_centered_box,
    make_cyl_between,
    make_cyl_y,
    make_cyl_z,
    make_loft_sections,
    oct_xy,
)
import Part  # noqa: E402
import math  # noqa: E402  (FreeCAD's start-up drops earlier module globals)

# Per-model angular deflection (the shared exporter fixes 0.24 rad, too fine for small rigging parts).
_ANGULAR = {"rad": 0.24}
_mesh_from_shape = base.MeshPart.meshFromShape


def _coarse_mesh(**kw):
    kw["AngularDeflection"] = _ANGULAR["rad"]
    return _mesh_from_shape(**kw)


base.MeshPart.meshFromShape = _coarse_mesh


def export(asm: FreeCADAssembly, angular: float) -> None:
    _ANGULAR["rad"] = angular
    v, f = asm.export_glb(GROUND_OUT / f"{asm.name}.glb")
    print(f"{asm.name}: {v} verts, {f} tris")

base.PALETTES["crane_rigging"] = {
    "paint": "b07a38",
    "ceramic": "cfd8de",
    "stripe": "e2b13c",
    "frame": "34424c",
    "seam": "1d262e",
    "steel": "8e9da6",
    "copper": "b88453",
    "glass": "1a3c4d",
    "light": "ffd27a",
    "jet": "ffd27a",
    "red": "ff5e4d",
    "green": "7ef5b0",
}

# Hook-space mating constants (mirrored in crane_resupply.gd).
ROPE_PICKUP = 0.63
ROPE_X = 1.15
ROPE_Z = 0.45
SHEAVE_R = 0.45          # rope-centre radius: both falls of each sheave hang plumb at z = +-ROPE_Z
BAIL_PIN_Y = -1.115      # spreader bail pin seated in the hook bowl
YC = -1.77               # spreader beam centre line
ZH = 0.95                # main housing half length
STAGE_LEN = 1.85
STAGE_W = (0.40, 0.34, 0.28)
STAGE_H = (0.36, 0.30, 0.24)
XH = 0.55                # header core half length
HSTAGE_LEN = 0.90
HSTAGE_S = (0.34, 0.28)
SLING_EXIT = (0.12, -0.42, 0.0)  # from the last header stage's end face, header centre height


def cyl_x(radius: float, length: float, cx: float, cy: float, cz: float) -> Part.Shape:
    return Part.makeCylinder(radius, length, Vector(cx - length * 0.5, cy, cz), Vector(1, 0, 0))


def torus_x(major: float, minor: float, cx: float, cy: float, cz: float) -> Part.Shape:
    return Part.makeTorus(major, minor, Vector(cx, cy, cz), Vector(1, 0, 0))


def build_block() -> None:
    s = FreeCADAssembly("hangar_crane_block", "crane_rigging")
    # Crosshead box girder: flanges, webs and stiffener ribs.
    s.add(make_centered_box(2.84, 0.05, 0.64, 0.0, 0.085, 0.0), "paint", 0.01)
    s.add(make_centered_box(2.84, 0.05, 0.64, 0.0, -0.165, 0.0), "paint", 0.01)
    for wz in (-0.26, 0.26):
        s.add(make_centered_box(2.76, 0.21, 0.035, 0.0, -0.04, wz), "frame", 0.01)
    for rx in (-0.85, -0.45, 0.0, 0.45, 0.85):
        for wz in (-0.30, 0.30):
            s.add(make_centered_box(0.035, 0.24, 0.045, rx, -0.04, wz), "paint", 0.01)
    for ex in (-1.42, 1.42):
        s.add(make_centered_box(0.06, 0.30, 0.68, ex, -0.04, 0.0), "stripe", 0.01)
    for sx in (-1.0, 1.0):
        x = sx * ROPE_X
        # Sheave: grooved rim, perforated web and hub, with the rope wrapped under it.
        rim = cyl_x(SHEAVE_R + 0.055, 0.15, x, ROPE_PICKUP, 0.0)
        groove = torus_x(SHEAVE_R, 0.058, x, ROPE_PICKUP, 0.0)
        s.add(rim.cut(cyl_x(SHEAVE_R - 0.07, 0.2, x, ROPE_PICKUP, 0.0)).cut(groove), "steel", 0.02)
        web = cyl_x(SHEAVE_R - 0.06, 0.04, x, ROPE_PICKUP, 0.0)
        for k in range(6):
            a = k * math.tau / 6
            web = web.cut(cyl_x(0.075, 0.1, x, ROPE_PICKUP + math.sin(a) * 0.25, math.cos(a) * 0.25))
        s.add(web, "frame", 0.02)
        s.add(cyl_x(0.11, 0.16, x, ROPE_PICKUP, 0.0), "steel", 0.006)
        wrap = torus_x(SHEAVE_R, 0.041, x, ROPE_PICKUP, 0.0)
        s.add(wrap.common(make_centered_box(0.2, SHEAVE_R + 0.1, 1.2, x, ROPE_PICKUP - (SHEAVE_R + 0.1) * 0.5, 0.0)), "seam", 0.02)
        # Cheek plates (D-shaped, lightened) straddle the sheave; the falls enter between them.
        for cx in (x - 0.125, x + 0.125):
            plate = cyl_x(0.58, 0.045, cx, ROPE_PICKUP, 0.0).fuse(make_centered_box(0.045, 0.60, 1.16, cx, 0.36, 0.0))
            plate = plate.cut(make_centered_box(0.1, 0.6, 0.18, cx, ROPE_PICKUP + 0.62, 0.0))
            for hz in (-0.34, 0.34):
                plate = plate.cut(cyl_x(0.09, 0.1, cx, 0.32, hz))
            s.add(plate.removeSplitter(), "paint", 0.01)
            s.add(cyl_x(0.075, 0.03, cx + (0.035 if cx > x else -0.035), ROPE_PICKUP, 0.0), "frame", 0.005)
        s.add(cyl_x(0.05, 0.40, x, ROPE_PICKUP, 0.0), "steel", 0.005)
        # Rope guard bar across the top of each sheave and a hazard-striped end plate.
        s.add(make_centered_box(0.30, 0.05, 0.08, x, ROPE_PICKUP + 0.6, 0.0), "stripe", 0.006)
    # Swivel housing with its thrust-bearing flange.
    s.add(make_cyl_y(0.32, 0.04, 0.0, -0.23, 0.0), "frame", 0.02)
    s.add(make_cyl_y(0.26, 0.24, 0.0, -0.44, 0.0), "paint", 0.02)
    s.add(make_cyl_y(0.29, 0.035, 0.0, -0.46, 0.0), "steel", 0.02)
    for k in range(8):
        a = k * math.tau / 8
        s.add(make_cyl_y(0.022, 0.05, math.cos(a) * 0.29, -0.22, math.sin(a) * 0.29), "steel", 0.004)
    s.add(make_centered_box(0.42, 0.08, 0.1, 0.0, 0.16, 0.25), "frame", 0.006)
    s.add(make_centered_box(0.30, 0.06, 0.02, 0.0, 0.16, 0.30), "light", 0.004)
    export(s, 0.42)


def build_hook() -> None:
    s = FreeCADAssembly("hangar_crane_hook", "crane_rigging")
    s.add(make_cyl_y(0.15, 0.05, 0.0, -0.51, 0.0), "steel", 0.005)
    s.add(make_cyl_y(0.12, 0.07, 0.0, -0.58, 0.0), "frame", 0.005)
    s.add(make_cyl_y(0.075, 0.24, 0.0, -0.82, 0.0), "steel", 0.005)
    # Forged hook bowl in the XY plane (pin axis along Z), opening up on the +x side.
    cy = -0.97
    body = Part.makeTorus(0.17, 0.07, Vector(0, cy, 0), Vector(0, 0, 1))
    body = body.cut(make_centered_box(0.4, 0.3, 0.3, 0.27, cy + 0.15, 0.0))
    s.add(body, "paint", 0.012)
    s.add(Part.makeSphere(0.075, Vector(0.17, cy + 0.01, 0.0)), "paint", 0.004)
    s.add(make_cyl_between((0.0, -0.82, 0.0), (0.0, cy + 0.17, 0.0), 0.08), "paint", 0.004)
    # Spring safety latch across the throat.
    s.add(make_cyl_between((0.05, -0.80, 0.0), (0.19, cy + 0.06, 0.0), 0.014), "stripe", 0.003)
    export(s, 0.55)


def build_spreader() -> None:
    core = FreeCADAssembly("hangar_spreader_core", "crane_rigging")
    for z in (-0.115, 0.115):
        bail = make_centered_box(0.20, 0.40, 0.035, 0.0, -1.24, z)
        bail = bail.fuse(Part.makeCylinder(0.1, 0.035, Vector(0.0, BAIL_PIN_Y, z - 0.0175), Vector(0, 0, 1)))
        core.add(bail.removeSplitter(), "paint", 0.004)
    core.add(make_cyl_z(0.045, 0.30, 0.0, BAIL_PIN_Y, -0.15), "steel", 0.003)
    for z in (-0.15, 0.15):
        core.add(make_cyl_z(0.06, 0.02, 0.0, BAIL_PIN_Y, z - 0.01), "frame", 0.003)
    core.add(make_cyl_y(0.30, 0.13, 0.0, -1.56, 0.0), "frame", 0.006)
    core.add(make_cyl_y(0.34, 0.035, 0.0, -1.50, 0.0), "steel", 0.006)
    core.add(make_centered_box(0.22, 0.16, 0.18, 0.36, -1.48, 0.0), "paint", 0.004)
    core.add(make_cyl_y(0.05, 0.10, 0.36, -1.40, 0.0), "steel", 0.003)
    hw, hh = 0.46, 0.42
    shell = make_centered_box(hw, hh, ZH * 2.0, 0.0, YC, 0.0).cut(make_centered_box(hw - 0.05, hh - 0.05, ZH * 2.0 + 0.1, 0.0, YC, 0.0))
    core.add(shell, "paint", 0.006)
    for z in (-ZH + 0.04, ZH - 0.04):
        collar = make_centered_box(hw + 0.06, hh + 0.06, 0.08, 0.0, YC, z).cut(make_centered_box(STAGE_W[0] + 0.01, STAGE_H[0] + 0.01, 0.2, 0.0, YC, z))
        core.add(collar, "stripe", 0.005)
    for z in (-0.55, -0.2, 0.2, 0.55):
        core.add(make_centered_box(hw + 0.03, 0.03, 0.05, 0.0, YC + hh * 0.5 + 0.015, z), "frame", 0.004)
    # Twin hydraulic rams that drive the main stages, along the housing flanks.
    for sx in (-1.0, 1.0):
        core.add(make_cyl_z(0.045, ZH * 1.8, sx * (hw * 0.5 + 0.05), YC + 0.08, -ZH * 0.9), "steel", 0.004)
    core.add(make_centered_box(0.18, 0.04, 0.5, 0.0, YC - hh * 0.5 - 0.02, 0.0), "seam", 0.004)
    export(core, 0.45)

    for k in range(3):
        st = FreeCADAssembly(f"hangar_spreader_stage_{k + 1}", "crane_rigging")
        w, h = STAGE_W[k], STAGE_H[k]
        tube = make_centered_box(w, h, STAGE_LEN, 0.0, 0.0, -STAGE_LEN * 0.5)
        tube = tube.cut(make_centered_box(w - 0.04, h - 0.04, STAGE_LEN + 0.1, 0.0, 0.0, -STAGE_LEN * 0.5))
        st.add(tube, "paint" if k < 2 else "stripe", 0.005)
        st.add(make_centered_box(w + 0.03, h + 0.03, 0.07, 0.0, 0.0, -0.035), "stripe" if k < 2 else "frame", 0.004)
        for z in (-0.4, -1.0, -1.6):
            st.add(make_centered_box(w * 0.6, 0.012, 0.12, 0.0, h * 0.5 + 0.006, z), "seam", 0.003)
        if k == 2:
            st.add(make_centered_box(w + 0.05, h + 0.05, 0.03, 0.0, 0.0, -0.015), "frame", 0.003)
        export(st, 0.5)

    hd = FreeCADAssembly("hangar_spreader_header", "crane_rigging")
    shell = make_centered_box(XH * 2.0, 0.40, 0.40).cut(make_centered_box(XH * 2.0 + 0.1, 0.36, 0.36))
    hd.add(shell, "paint", 0.005)
    hd.add(make_centered_box(0.34, 0.34, 0.06, 0.0, 0.0, -0.17), "frame", 0.004)
    for x in (-XH + 0.04, XH - 0.04):
        collar = make_centered_box(0.08, 0.46, 0.46, x, 0.0, 0.0).cut(make_centered_box(0.2, HSTAGE_S[0] + 0.01, HSTAGE_S[0] + 0.01, x, 0.0, 0.0))
        hd.add(collar, "stripe", 0.004)
    for x in (-0.3, 0.3):
        hd.add(make_centered_box(0.04, 0.44, 0.04, x, 0.0, 0.2), "frame", 0.003)
    hd.add(make_centered_box(0.42, 0.06, 0.02, 0.0, 0.08, 0.205), "light", 0.003)
    export(hd, 0.5)

    for j in range(2):
        hs = FreeCADAssembly(f"hangar_spreader_hstage_{j + 1}", "crane_rigging")
        sz = HSTAGE_S[j]
        tube = make_centered_box(HSTAGE_LEN, sz, sz, -HSTAGE_LEN * 0.5, 0.0, 0.0)
        tube = tube.cut(make_centered_box(HSTAGE_LEN + 0.1, sz - 0.04, sz - 0.04, -HSTAGE_LEN * 0.5, 0.0, 0.0))
        hs.add(tube, "paint" if j == 0 else "stripe", 0.004)
        hs.add(make_centered_box(0.06, sz + 0.03, sz + 0.03, -0.03, 0.0, 0.0), "frame", 0.003)
        export(hs, 0.5)

    reel = FreeCADAssembly("hangar_sling_reel", "crane_rigging")
    ex, ey, _ez = SLING_EXIT
    reel.add(make_centered_box(0.05, 0.32, 0.32, 0.025, 0.0, 0.0), "frame", 0.003)
    for z in (-0.12, 0.12):
        side = make_centered_box(0.26, 0.50, 0.03, 0.13, -0.16, z)
        side = side.fuse(Part.makeCylinder(0.13, 0.03, Vector(ex, ey + 0.12, z - 0.015), Vector(0, 0, 1)))
        reel.add(side.removeSplitter(), "paint", 0.004)
    reel.add(make_cyl_z(0.035, 0.30, ex, ey + 0.12, -0.15), "steel", 0.003)
    reel.add(make_cyl_z(0.10, 0.20, ex, ey + 0.12, -0.10), "seam", 0.004)
    for z in (-0.10, 0.08):
        reel.add(make_cyl_z(0.125, 0.02, ex, ey + 0.12, z), "frame", 0.003)
    reel.add(make_cyl_z(0.06, 0.08, ex, ey + 0.12, 0.135), "copper", 0.003)
    # Fairlead the sling pays out through.
    fair = make_cyl_y(0.045, 0.06, ex, ey - 0.02, 0.0).cut(make_cyl_y(0.025, 0.1, ex, ey - 0.05, 0.0))
    reel.add(fair, "steel", 0.002)
    reel.add(make_centered_box(0.05, 0.04, 0.22, 0.26, -0.02, 0.0), "light", 0.002)
    export(reel, 0.5)

    sh = FreeCADAssembly("hangar_sling_hook", "crane_rigging")
    eye = Part.makeTorus(0.045, 0.014, Vector(0, -0.05, 0), Vector(0, 0, 1))
    sh.add(eye, "steel", 0.008)
    sh.add(make_cyl_y(0.028, 0.10, 0.0, -0.18, 0.0), "steel", 0.002)
    bowl = Part.makeTorus(0.055, 0.02, Vector(0, -0.24, 0), Vector(0, 0, 1))
    bowl = bowl.cut(make_centered_box(0.1, 0.08, 0.1, 0.06, -0.21, 0.0))
    sh.add(bowl, "stripe", 0.008)
    sh.add(make_cyl_between((0.012, -0.17, 0.0), (0.06, -0.215, 0.0), 0.006), "frame", 0.001)
    export(sh, 0.75)


def build_shoulder_rcs() -> None:
    s = FreeCADAssembly("humanoid_shoulder_rcs", "android_robotics")
    body = make_loft_sections([oct_xy(0.0, 0.0, -0.075, 0.05, 0.043, 0.5), oct_xy(0.0, 0.0, 0.075, 0.05, 0.043, 0.5)])
    s.add(body, "paint", 0.002)
    s.add(make_centered_box(0.104, 0.012, 0.11, 0.0, 0.043, 0.0), "stripe", 0.0015)
    s.add(make_centered_box(0.08, 0.02, 0.13, 0.0, -0.05, 0.0), "frame", 0.0015)
    for z in (-0.045, 0.045):
        s.add(make_cyl_y(0.008, 0.012, -0.03, 0.043, z), "steel", 0.001)
    tilt = 20.0
    bell = Part.makeCone(0.018, 0.03, 0.045, Vector(0.045, 0.0, 0.0), Vector(1, 0, 0))
    bell = bell.cut(Part.makeCone(0.012, 0.025, 0.046, Vector(0.046, 0.0, 0.0), Vector(1, 0, 0)))
    bell.rotate(Vector(0.045, 0.0, 0.0), Vector(0, 0, 1), tilt)
    s.add(bell, "steel", 0.0012)
    throat = Part.makeCylinder(0.013, 0.012, Vector(0.04, 0.0, 0.0), Vector(1, 0, 0))
    throat.rotate(Vector(0.045, 0.0, 0.0), Vector(0, 0, 1), tilt)
    s.add(throat, "seam", 0.001)
    export(s, 0.6)


def main() -> None:
    build_block()
    build_hook()
    build_spreader()
    build_shoulder_rcs()
    print("All v1.0.28 FreeCAD rigging assets built.")


if __name__ == "__main__":
    main()
