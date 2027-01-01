"""FreeCAD 26.3 B-Rep hard-surface CAD generator for Nell and Jo (Kenji Sato scope).

Generates clean, game-optimized watertight Wavefront OBJs (in meters) under tools/sunday/cad/:
  - nell_chronometer.obj  : Tarnished brass Night-Line pocket chronometer, crown, fob bow & chain
  - nell_collar_clasp.obj : Wide tarnished-brass neck gorget collar with twin riveted D-rings & central bar (matching nell_nano.png!)
  - nell_buckle.obj       : Slotted frontier navigator leather-harness buckle
  - jo_buckles.obj        : Heavy aerospace relief-pilot quick-release harness buckle & D-ring assembly
"""
from math import cos, pi, sin
from pathlib import Path

import FreeCAD as App
import MeshPart
import Part

OUT_DIR = Path(__file__).resolve().parent


def export_shape(shape: Part.Shape, out_path: Path, lin_defl: float = 0.0024, ang_defl: float = 0.38):
    mesh = MeshPart.meshFromShape(
        Shape=shape,
        LinearDeflection=lin_defl,
        AngularDeflection=ang_defl,
        Relative=False,
    )
    lines = [f"# FreeCAD 26.3 B-Rep CAD export: {out_path.name}"]
    for p in mesh.Points:
        lines.append(f"v {p.x:.6f} {p.y:.6f} {p.z:.6f}")
    for f in mesh.Facets:
        i0, i1, i2 = f.PointIndices
        lines.append(f"f {i0 + 1} {i1 + 1} {i2 + 1}")
    out_path.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"CAD_OK {out_path.name}: verts={mesh.CountPoints} tris={mesh.CountFacets}")


def make_nell_chronometer() -> Part.Shape:
    """Night-Line brass pocket chronometer + fob bow + 8-link chain (centered at origin, dial facing -Y)."""
    parts = []
    case_main = Part.makeCylinder(0.044, 0.018, App.Vector(0, -0.009, 0), App.Vector(0, 1, 0))
    dial_cut = Part.makeCylinder(0.0365, 0.006, App.Vector(0, -0.011, 0), App.Vector(0, 1, 0))
    parts.append(case_main.cut(dial_cut))

    parts.append(Part.makeTorus(0.0425, 0.0042, App.Vector(0, -0.0085, 0), App.Vector(0, 1, 0)))
    parts.append(Part.makeTorus(0.0380, 0.0024, App.Vector(0, -0.0110, 0), App.Vector(0, 1, 0)))
    parts.append(Part.makeTorus(0.0420, 0.0035, App.Vector(0, +0.0085, 0), App.Vector(0, 1, 0)))

    parts.append(Part.makeCylinder(0.0052, 0.012, App.Vector(0, 0, 0.043), App.Vector(0, 0, 1)))
    parts.append(Part.makeCylinder(0.0098, 0.008, App.Vector(0, 0, 0.053), App.Vector(0, 0, 1)))
    parts.append(Part.makeTorus(0.0098, 0.0018, App.Vector(0, 0, 0.057), App.Vector(0, 0, 1)))
    parts.append(Part.makeTorus(0.0135, 0.0025, App.Vector(0, 0, 0.066), App.Vector(0, 1, 0)))

    p_dir = App.Vector(sin(pi / 5.5), 0, cos(pi / 5.5))
    parts.append(Part.makeCylinder(0.0044, 0.012, p_dir * 0.042, p_dir))

    for i in range(8):
        t = i / 7.0
        cx = -0.006 - 0.088 * (t ** 1.1)
        cy = -0.003 - 0.010 * sin(pi * t)
        cz = 0.076 + 0.054 * t - 0.020 * sin(pi * t)
        normal = App.Vector(0.25, 1.0, 0.15) if (i % 2 == 0) else App.Vector(0.78, -0.15, 0.60)
        parts.append(Part.makeTorus(0.0082, 0.0023, App.Vector(cx, cy, cz), normal))

    parts.append(Part.makeCylinder(0.0032, 0.032, App.Vector(-0.106, -0.005, 0.140), App.Vector(0.94, 0.0, -0.34)))
    return Part.makeCompound(parts)


def make_nell_collar_clasp() -> Part.Shape:
    """Wide tarnished-brass neck collar band with twin riveted D-ring tabs & central locking bar."""
    parts = []
    r_out_top, r_out_bot = 0.138, 0.156
    outer = Part.makeCone(r_out_bot, r_out_top, 0.056, App.Vector(0, 0, -0.028), App.Vector(0, 0, 1))
    inner = Part.makeCone(r_out_bot - 0.011, r_out_top - 0.011, 0.064, App.Vector(0, 0, -0.032), App.Vector(0, 0, 1))
    gap = Part.makeBox(0.046, 0.10, 0.08, App.Vector(-0.023, -0.20, -0.04))
    parts.append(outer.cut(inner).cut(gap))

    parts.append(Part.makeTorus(r_out_top - 0.003, 0.0038, App.Vector(0, 0, 0.027), App.Vector(0, 0, 1)).cut(gap))
    parts.append(Part.makeTorus(r_out_bot - 0.003, 0.0040, App.Vector(0, 0, -0.027), App.Vector(0, 0, 1)).cut(gap))

    for sx in (-1, 1):
        lug = Part.makeBox(0.036, 0.014, 0.044, App.Vector(sx * 0.040 - 0.018, -0.152, -0.022))
        hole = Part.makeBox(0.016, 0.024, 0.024, App.Vector(sx * 0.036 - 0.008, -0.158, -0.012))
        lug = lug.cut(hole)
        lug.rotate(App.Vector(sx * 0.040, -0.146, 0), App.Vector(0, 0, 1), sx * (-14.0))
        parts.append(lug)
        for sz in (-0.012, 0.012):
            parts.append(Part.makeSphere(0.0045, App.Vector(sx * 0.056, -0.144, sz)))

    parts.append(Part.makeCylinder(0.0052, 0.072, App.Vector(-0.036, -0.151, -0.002), App.Vector(1, 0, 0)))
    parts.append(Part.makeBox(0.020, 0.015, 0.016, App.Vector(-0.010, -0.158, -0.010)))
    return Part.makeCompound(parts)


def make_nell_buckle() -> Part.Shape:
    outer = Part.makeBox(0.054, 0.010, 0.040, App.Vector(-0.027, -0.005, -0.020))
    slot1 = Part.makeBox(0.038, 0.026, 0.011, App.Vector(-0.019, -0.013, -0.014))
    slot2 = Part.makeBox(0.038, 0.026, 0.011, App.Vector(-0.019, -0.013, +0.003))
    frame = outer.cut(slot1).cut(slot2)
    bar = Part.makeCylinder(0.0032, 0.054, App.Vector(-0.027, 0.0, 0.0), App.Vector(1, 0, 0))
    prong = Part.makeCylinder(0.0028, 0.022, App.Vector(0.0, -0.002, -0.002), App.Vector(0, -0.25, 0.97))
    rivets = [Part.makeSphere(0.0034, App.Vector(sx * 0.022, -0.005, sz * 0.015)) for sx in (-1, 1) for sz in (-1, 1)]
    return Part.makeCompound([frame, bar, prong] + rivets)


def make_jo_buckles() -> Part.Shape:
    parts = []
    body = Part.makeBox(0.058, 0.014, 0.048, App.Vector(-0.029, -0.007, -0.024))
    well = Part.makeBox(0.036, 0.008, 0.026, App.Vector(-0.018, -0.009, -0.013))
    slot_top = Part.makeBox(0.042, 0.024, 0.008, App.Vector(-0.021, -0.012, 0.012))
    slot_bot = Part.makeBox(0.042, 0.024, 0.008, App.Vector(-0.021, -0.012, -0.020))
    parts.append(body.cut(well).cut(slot_top).cut(slot_bot))

    paddle = Part.makeCylinder(0.0115, 0.007, App.Vector(0, -0.0095, 0), App.Vector(0, 1, 0))
    groove = Part.makeBox(0.018, 0.005, 0.004, App.Vector(-0.009, -0.011, -0.002))
    parts.append(paddle.cut(groove))

    for sx in (-1, 1):
        parts.append(Part.makeCylinder(0.0065, 0.008, App.Vector(sx * 0.028, 0, -0.004), App.Vector(sx, 0, 0)))
        for sz in (-1, 1):
            parts.append(Part.makeSphere(0.0036, App.Vector(sx * 0.023, -0.007, sz * 0.018)))

    parts.append(Part.makeCylinder(0.0034, 0.032, App.Vector(-0.016, -0.003, -0.027), App.Vector(1, 0, 0)))
    dring = Part.makeTorus(0.0145, 0.0032, App.Vector(0, -0.004, -0.035), App.Vector(0, 1, 0))
    parts.append(dring.cut(Part.makeBox(0.04, 0.02, 0.02, App.Vector(-0.02, -0.014, -0.027))))
    return Part.makeCompound(parts)


def main():
    export_shape(make_nell_chronometer(), OUT_DIR / "nell_chronometer.obj")
    export_shape(make_nell_collar_clasp(), OUT_DIR / "nell_collar_clasp.obj")
    export_shape(make_nell_buckle(), OUT_DIR / "nell_buckle.obj")
    export_shape(make_jo_buckles(), OUT_DIR / "jo_buckles.obj")


main()
