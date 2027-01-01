"""FreeCAD 26.3 B-Rep hard-surface gear generator for Rill and Sol (Elena Vance scope).

Generates crisp, watertight, beveled hard-surface meshes (in meters) under tools/sunday/cad/:
  - principal_rill_ladle.obj
  - principal_rill_cleaver.obj
  - principal_rill_spatula.obj
  - principal_rill_canister.obj
  - principal_rill_spoon.obj
  - principal_rill_fork.obj
  - principal_rill_buckle.obj
  - principal_sol_tusk_ferrule.obj
  - principal_sol_manifest_clasp.obj
  - principal_sol_tally_tag.obj

Run with:
  "%LOCALAPPDATA%\\Programs\\FreeCAD 26.3\\bin\\freecadcmd.exe" tools/sunday/cad/build_principal_cad.py
"""
from math import cos, pi, sin
from pathlib import Path

import FreeCAD as App
import MeshPart
import Part

OUT_DIR = Path(__file__).resolve().parent


def export_shape(shape: Part.Shape, filename: str, lin_defl: float = 0.0028, ang_defl: float = 0.38):
    """Tessellate a FreeCAD Part.Shape cleanly into a watertight Wavefront OBJ (in meters)."""
    mesh = MeshPart.meshFromShape(
        Shape=shape,
        LinearDeflection=lin_defl,
        AngularDeflection=ang_defl,
        Relative=False,
    )
    out_path = OUT_DIR / filename
    lines = [f"# FreeCAD 26.3 CAD export: {filename}"]
    for p in mesh.Points:
        lines.append(f"v {p.x:.6f} {p.y:.6f} {p.z:.6f}")
    for f in mesh.Facets:
        i0, i1, i2 = f.PointIndices
        lines.append(f"f {i0 + 1} {i1 + 1} {i2 + 1}")
    out_path.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"CAD_OK {filename}: verts={mesh.CountPoints} tris={mesh.CountFacets}")


def make_rill_ladle() -> Part.Shape:
    # Handle along +Z from z=-0.070 to z=+0.175, cupped ladle bowl at top facing -Y
    shaft = Part.makeCylinder(0.0056, 0.240, App.Vector(0, 0, -0.070), App.Vector(0, 0, 1))
    collar1 = Part.makeCylinder(0.0085, 0.016, App.Vector(0, 0, 0.045), App.Vector(0, 0, 1))
    collar2 = Part.makeCylinder(0.0096, 0.022, App.Vector(0, 0, 0.155), App.Vector(0, 0, 1))
    pommel = Part.makeTorus(0.0105, 0.0032, App.Vector(0, 0, -0.074), App.Vector(0, 1, 0))

    # Hollow hemispherical galley ladle cup centered at (0, -0.026, 0.205) opening toward -Y/+Z
    bowl_c = App.Vector(0, -0.024, 0.206)
    outer_sp = Part.makeSphere(0.041, bowl_c)
    inner_sp = Part.makeSphere(0.0355, bowl_c)
    cut_box = Part.makeBox(0.14, 0.14, 0.14, App.Vector(-0.07, -0.14, 0.202))
    cut_box.rotate(bowl_c, App.Vector(1, 0, 0), -28.0)
    cup = outer_sp.cut(cut_box).cut(inner_sp)
    rim = Part.makeTorus(0.0385, 0.0032, bowl_c, App.Vector(0, -0.88, 0.47))
    neck = Part.makeCylinder(0.0068, 0.042, App.Vector(0, 0, 0.168), App.Vector(0, -0.52, 0.85))
    return Part.makeCompound([shaft, collar1, collar2, pommel, cup, rim, neck])


def make_rill_cleaver() -> Part.Shape:
    # Ex-Navy galley butcher cleaver: grip z=-0.068..+0.055, broad heavy rectangular blade z=0.058..0.228
    grip = Part.makeCylinder(0.0115, 0.122, App.Vector(0, 0, -0.066), App.Vector(0, 0, 1))
    bolster = Part.makeCylinder(0.0145, 0.018, App.Vector(0, 0, 0.048), App.Vector(0, 0, 1))
    pommel = Part.makeCylinder(0.0135, 0.010, App.Vector(0, 0, -0.072), App.Vector(0, 0, 1))

    # Broad cleaver blade in X-Z plane (thin in Y), cutting edge toward -X
    blade = Part.makeBox(0.082, 0.0056, 0.172, App.Vector(-0.068, -0.0028, 0.060))
    # Hanging hole near top corner of blade
    hole = Part.makeCylinder(0.0085, 0.020, App.Vector(-0.048, -0.010, 0.208), App.Vector(0, 1, 0))
    blade = blade.cut(hole)
    spine = Part.makeBox(0.010, 0.0084, 0.170, App.Vector(0.006, -0.0042, 0.060))
    rivets = [
        Part.makeSphere(0.0042, App.Vector(0, -0.011, z_r))
        for z_r in (-0.040, -0.008, 0.024)
    ] + [
        Part.makeSphere(0.0042, App.Vector(0, 0.011, z_r))
        for z_r in (-0.040, -0.008, 0.024)
    ]
    return Part.makeCompound([grip, bolster, pommel, blade, spine] + rivets)


def make_rill_spatula() -> Part.Shape:
    shaft = Part.makeCylinder(0.0054, 0.225, App.Vector(0, 0, -0.068), App.Vector(0, 0, 1))
    ferrule = Part.makeCylinder(0.0082, 0.022, App.Vector(0, 0, 0.048), App.Vector(0, 0, 1))
    pommel = Part.makeTorus(0.0098, 0.0030, App.Vector(0, 0, -0.072), App.Vector(0, 1, 0))
    # Slotted turner paddle z=0.155..0.268
    paddle = Part.makeBox(0.068, 0.0048, 0.112, App.Vector(-0.034, -0.0024, 0.156))
    for sx in (-0.019, 0.0, 0.019):
        slot = Part.makeBox(0.0075, 0.020, 0.068, App.Vector(sx - 0.00375, -0.010, 0.178))
        paddle = paddle.cut(slot)
    gusset = Part.makeCone(0.0065, 0.014, 0.026, App.Vector(0, 0, 0.138), App.Vector(0, 0, 1))
    return Part.makeCompound([shaft, ferrule, pommel, paddle, gusset])


def make_rill_canister() -> Part.Shape:
    # Frontier brass-bound galley spice canister held in hand (z=-0.055..+0.075)
    body = Part.makeCylinder(0.028, 0.108, App.Vector(0, 0, -0.052), App.Vector(0, 0, 1))
    band_lo = Part.makeTorus(0.0285, 0.0036, App.Vector(0, 0, -0.034), App.Vector(0, 0, 1))
    band_mid = Part.makeTorus(0.0285, 0.0036, App.Vector(0, 0, 0.010), App.Vector(0, 0, 1))
    band_hi = Part.makeTorus(0.0292, 0.0042, App.Vector(0, 0, 0.052), App.Vector(0, 0, 1))
    dome = Part.makeSphere(0.027, App.Vector(0, 0, 0.054))
    cut_bot = Part.makeBox(0.08, 0.08, 0.06, App.Vector(-0.04, -0.04, -0.006))
    dome = dome.cut(cut_bot)
    # Shaker perforations
    for a_i in range(6):
        ang = a_i * pi / 3.0
        hole = Part.makeCylinder(0.0032, 0.030, App.Vector(0.012 * cos(ang), 0.012 * sin(ang), 0.062), App.Vector(0, 0, 1))
        dome = dome.cut(hole)
    knob = Part.makeSphere(0.0055, App.Vector(0, 0, 0.082))
    return Part.makeCompound([body, band_lo, band_mid, band_hi, dome, knob])


def make_rill_buckle() -> Part.Shape:
    # Heavy frontier apron strap buckle centered at origin in X-Z plane (front is -Y)
    outer = Part.makeBox(0.064, 0.012, 0.046, App.Vector(-0.032, -0.006, -0.023))
    hole1 = Part.makeBox(0.046, 0.030, 0.013, App.Vector(-0.023, -0.015, -0.016))
    hole2 = Part.makeBox(0.046, 0.030, 0.013, App.Vector(-0.023, -0.015, 0.003))
    frame = outer.cut(hole1).cut(hole2)
    prong = Part.makeCylinder(0.0038, 0.028, App.Vector(0, -0.005, -0.004), App.Vector(0, -0.18, 0.98))
    rivets = [
        Part.makeSphere(0.0042, App.Vector(sx * 0.026, -0.006, sz * 0.017))
        for sx in (-1, 1) for sz in (-1, 1)
    ]
    return Part.makeCompound([frame, prong] + rivets)


def make_rill_spoon() -> Part.Shape:
    # Long hammered tasting/basting spoon: handle z=-0.070..+0.165, concave oval bowl z=0.165..0.275
    shaft = Part.makeCylinder(0.0052, 0.235, App.Vector(0, 0, -0.070), App.Vector(0, 0, 1))
    ferrule = Part.makeCylinder(0.0078, 0.018, App.Vector(0, 0, 0.046), App.Vector(0, 0, 1))
    pommel = Part.makeTorus(0.0095, 0.0028, App.Vector(0, 0, -0.073), App.Vector(0, 1, 0))
    bowl_c = App.Vector(0, 0.006, 0.222)
    outer = Part.makeSphere(0.044, bowl_c)
    inner = Part.makeSphere(0.039, bowl_c + App.Vector(0, -0.006, 0))
    cut_back = Part.makeBox(0.12, 0.08, 0.14, App.Vector(-0.06, -0.082, 0.150))
    bowl = outer.cut(cut_back).cut(inner)
    # Scale slightly narrower in X via box trim on sides for classic oval tasting bowl
    trim_l = Part.makeBox(0.04, 0.12, 0.14, App.Vector(-0.074, -0.06, 0.150))
    trim_r = Part.makeBox(0.04, 0.12, 0.14, App.Vector(0.034, -0.06, 0.150))
    bowl = bowl.cut(trim_l).cut(trim_r)
    return Part.makeCompound([shaft, ferrule, pommel, bowl])


def make_rill_fork() -> Part.Shape:
    # Two-tined forged galley carving/roasting fork: handle z=-0.068..+0.150, twin curved tines z=0.150..0.255
    shaft = Part.makeCylinder(0.0055, 0.215, App.Vector(0, 0, -0.068), App.Vector(0, 0, 1))
    bolster = Part.makeCylinder(0.0088, 0.018, App.Vector(0, 0, 0.044), App.Vector(0, 0, 1))
    pommel = Part.makeTorus(0.0098, 0.0030, App.Vector(0, 0, -0.072), App.Vector(0, 1, 0))
    yoke = Part.makeBox(0.038, 0.007, 0.014, App.Vector(-0.019, -0.0035, 0.144))
    tine_l = Part.makeCone(0.0040, 0.0012, 0.102, App.Vector(-0.014, 0, 0.154), App.Vector(-0.03, -0.06, 1.0))
    tine_r = Part.makeCone(0.0040, 0.0012, 0.102, App.Vector(0.014, 0, 0.154), App.Vector(0.03, -0.06, 1.0))
    return Part.makeCompound([shaft, bolster, pommel, yoke, tine_l, tine_r])


def make_sol_tusk_ferrule() -> Part.Shape:
    # Heavy hammered-brass tusk repair clamp sleeve along Z axis, inner radius ~0.029m, outer ~0.0365m
    outer = Part.makeCylinder(0.0365, 0.036, App.Vector(0, 0, -0.018), App.Vector(0, 0, 1))
    inner = Part.makeCylinder(0.0275, 0.044, App.Vector(0, 0, -0.022), App.Vector(0, 0, 1))
    sleeve = outer.cut(inner)
    rib_lo = Part.makeTorus(0.0365, 0.0038, App.Vector(0, 0, -0.014), App.Vector(0, 0, 1))
    rib_mid = Part.makeTorus(0.0362, 0.0030, App.Vector(0, 0, 0.0), App.Vector(0, 0, 1))
    rib_hi = Part.makeTorus(0.0365, 0.0038, App.Vector(0, 0, 0.014), App.Vector(0, 0, 1))
    # Outer clamping lug flange (+X side) with twin cinch bolts
    lug1 = Part.makeBox(0.014, 0.007, 0.032, App.Vector(0.032, -0.009, -0.016))
    lug2 = Part.makeBox(0.014, 0.007, 0.032, App.Vector(0.032, 0.002, -0.016))
    b1 = Part.makeCylinder(0.0038, 0.022, App.Vector(0.040, -0.011, -0.008), App.Vector(0, 1, 0))
    b2 = Part.makeCylinder(0.0038, 0.022, App.Vector(0.040, -0.011, 0.008), App.Vector(0, 1, 0))
    return Part.makeCompound([sleeve, rib_lo, rib_mid, rib_hi, lug1, lug2, b1, b2])


def make_sol_manifest_clasp() -> Part.Shape:
    # Heavy freight-ledger bandolier buckle + stamped cargo seal plate + D-ring
    plate = Part.makeBox(0.088, 0.014, 0.064, App.Vector(-0.044, -0.007, -0.032))
    recess = Part.makeBox(0.066, 0.006, 0.042, App.Vector(-0.033, -0.009, -0.021))
    plate = plate.cut(recess)
    seal = Part.makeCylinder(0.015, 0.006, App.Vector(0, -0.004, 0), App.Vector(0, -1, 0))
    dring = Part.makeTorus(0.022, 0.0048, App.Vector(0, -0.002, -0.038), App.Vector(0, 1, 0))
    rivets = [
        Part.makeSphere(0.0048, App.Vector(sx * 0.036, -0.007, sz * 0.024))
        for sx in (-1, 1) for sz in (-1, 1)
    ]
    return Part.makeCompound([plate, seal, dring] + rivets)


def make_sol_tally_tag() -> Part.Shape:
    # Stamped brass & steel freight manifest clipboard/tally slate held in Sol's veteran hand
    board = Part.makeBox(0.092, 0.010, 0.132, App.Vector(-0.046, -0.005, -0.066))
    frame_cut = Part.makeBox(0.074, 0.004, 0.098, App.Vector(-0.037, -0.007, -0.052))
    board = board.cut(frame_cut)
    clip = Part.makeBox(0.052, 0.016, 0.018, App.Vector(-0.026, -0.010, 0.052))
    ring = Part.makeTorus(0.013, 0.0032, App.Vector(0, -0.002, 0.072), App.Vector(0, 1, 0))
    return Part.makeCompound([board, clip, ring])


def main():
    export_shape(make_rill_ladle(), "principal_rill_ladle.obj")
    export_shape(make_rill_cleaver(), "principal_rill_cleaver.obj")
    export_shape(make_rill_spatula(), "principal_rill_spatula.obj")
    export_shape(make_rill_canister(), "principal_rill_canister.obj")
    export_shape(make_rill_spoon(), "principal_rill_spoon.obj")
    export_shape(make_rill_fork(), "principal_rill_fork.obj")
    export_shape(make_rill_buckle(), "principal_rill_buckle.obj")
    export_shape(make_sol_tusk_ferrule(), "principal_sol_tusk_ferrule.obj")
    export_shape(make_sol_manifest_clasp(), "principal_sol_manifest_clasp.obj")
    export_shape(make_sol_tally_tag(), "principal_sol_tally_tag.obj")


main()
