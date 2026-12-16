"""FreeCAD 26.3 parametric B-rep solid builder for Cosmic Conflict v1.0.26.

Run with FreeCAD 26.3's bundled Python:
  "C:\\Users\\lakdu\\AppData\\Local\\Programs\\FreeCAD 26.3\\bin\\python.exe" tools/fleet/build_v1026_freecad_assets.py

Generates single-surface glTF 2.0 (.glb) assets directly in Godot coordinates
(+X right, +Y up, -Z forward, +Z aft) compatible with FleetArt.mesh_for(...)
and hull_finish.gdshaderinc:
  1. kharon_marine_radar_base.glb  (Molded marine radar gearbox pedestal)
  2. kharon_marine_radar_bar.glb   (Rotating rectangular open-array marine radar bar)
  3. thalassa_thruster_pod.glb     (Hydro-jet / hover thruster fairing for legless Tempest ship)
  4. kharon_boss_harness.glb       (Heavy weapon-sponson & socket superstructure for 3.4x Kharon walker boss)
  5. humanoid_torso.glb            (Articulated hangar android pelvis, waist & armored torso)
  6. humanoid_head.glb             (Articulated hangar android visor helmet)
  7. humanoid_thigh.glb            (Articulated hangar android upper leg link, length 0.44m)
  8. humanoid_shin.glb             (Articulated hangar android lower leg + magnetic boot, sole at y=-0.46m)
  9. humanoid_upper_arm.glb        (Articulated hangar android upper arm link, length 0.34m along +Z)
 10. humanoid_forearm.glb          (Articulated hangar android forearm, hand & weld torch along +Z)
 11. hangar_parts_rack.glb         (A-frame spare hull-plates rack for scaffold repair bay)
 12. hangar_hull_patch.glb         (Replacement starship armor plate carried, placed & welded by android)
"""

from __future__ import annotations

import FreeCAD as App
from FreeCAD import Base, Vector
import MeshPart
import Part
import json
import math
import struct
from pathlib import Path as FsPath

ROOT = FsPath(__file__).resolve().parents[2]
GROUND_OUT = ROOT / "current_dev" / "assets" / "ground"

PALETTES = {
    "marine_radar": {
        "paint": "d3dbe2",
        "ceramic": "e0e6ec",
        "stripe": "1f4775",
        "frame": "34414a",
        "seam": "1c242c",
        "steel": "8e9ca5",
        "copper": "b88453",
        "glass": "1c3c5e",
        "light": "7ef2ff",
        "jet": "7ef2ff",
        "red": "ff5e4d",
        "green": "7ef5b0",
    },
    "thalassa_naval": {
        "paint": "486978",
        "ceramic": "adbbb8",
        "stripe": "c49151",
        "frame": "33424b",
        "seam": "1e2933",
        "steel": "869695",
        "copper": "866453",
        "glass": "1b3846",
        "light": "8cf4ff",
        "jet": "7ceeff",
        "red": "ff5e4d",
        "green": "7ef5b0",
    },
    "kharon_desert": {
        "paint": "926945",
        "ceramic": "b6ae92",
        "stripe": "b18752",
        "frame": "43484a",
        "seam": "262d31",
        "steel": "999c9b",
        "copper": "986249",
        "glass": "422622",
        "light": "ffb866",
        "jet": "ffb866",
        "red": "ff5e4d",
        "green": "7ef5b0",
    },
    "android_robotics": {
        "paint": "5c7485",
        "ceramic": "cfd8de",
        "stripe": "e59a3c",
        "frame": "32404a",
        "seam": "1b242c",
        "steel": "93a3ad",
        "copper": "b8804f",
        "glass": "16394a",
        "light": "76f2ff",
        "jet": "76f2ff",
        "red": "ff5e4d",
        "green": "7ef5b0",
    },
    "hangar_industrial": {
        "paint": "d69234",
        "ceramic": "cfd8de",
        "stripe": "4e6678",
        "frame": "34424c",
        "seam": "1d262e",
        "steel": "8e9da6",
        "copper": "b88453",
        "glass": "1a3c4d",
        "light": "7ceeff",
        "jet": "7ceeff",
        "red": "ff5e4d",
        "green": "7ef5b0",
    },
}

FINISH = {
    "glass": 0.44,
    "jet": 0.73,
    "light": 0.88,
    "red": 0.91,
    "green": 0.94,
    "steel": 0.29,
    "copper": 0.32,
    "seam": 0.08,
    "frame": 0.18,
    "paint": 0.15,
    "stripe": 0.16,
    "ceramic": 0.12,
}


def linear_rgb(hexcode: str) -> tuple[float, float, float]:
    rgb = [int(hexcode[i : i + 2], 16) / 255.0 for i in (0, 2, 4)]
    return tuple(c / 12.92 if c < 0.04045 else ((c + 0.055) / 1.055) ** 2.4 for c in rgb)


def make_centered_box(sx: float, sy: float, sz: float, cx: float = 0.0, cy: float = 0.0, cz: float = 0.0) -> Part.Shape:
    return Part.makeBox(sx, sy, sz, Vector(cx - sx * 0.5, cy - sy * 0.5, cz - sz * 0.5))


def make_cyl_y(radius: float, height: float, cx: float = 0.0, y_start: float = 0.0, cz: float = 0.0) -> Part.Shape:
    return Part.makeCylinder(radius, height, Vector(cx, y_start, cz), Vector(0, 1, 0))


def make_cyl_z(radius: float, length: float, cx: float = 0.0, cy: float = 0.0, z_start: float = 0.0) -> Part.Shape:
    return Part.makeCylinder(radius, length, Vector(cx, cy, z_start), Vector(0, 0, 1))


def make_cone_z(r1: float, r2: float, length: float, cx: float = 0.0, cy: float = 0.0, z_start: float = 0.0) -> Part.Shape:
    return Part.makeCone(r1, r2, length, Vector(cx, cy, z_start), Vector(0, 0, 1))


def make_cyl_between(p1: tuple[float, float, float], p2: tuple[float, float, float], radius: float) -> Part.Shape:
    v1 = Vector(*p1)
    v2 = Vector(*p2)
    diff = v2.sub(v1)
    if diff.Length < 1e-4:
        return Part.makeSphere(radius, v1)
    return Part.makeCylinder(radius, diff.Length, v1, diff)


def make_loft_sections(sections_pts: list[list[tuple[float, float, float]]], solid: bool = True, ruled: bool = True) -> Part.Shape:
    wires = []
    for pts in sections_pts:
        closed = list(pts) + [pts[0]]
        wires.append(Part.makePolygon([Vector(*p) for p in closed]))
    return Part.makeLoft(wires, solid, ruled)


def oct_xy(cx: float, cy: float, z: float, rx: float, ry: float, bevel: float = 0.42) -> list[tuple[float, float, float]]:
    bx, by = rx * bevel, ry * bevel
    return [
        (cx - bx, cy + ry, z),
        (cx + bx, cy + ry, z),
        (cx + rx, cy + by, z),
        (cx + rx, cy - by, z),
        (cx + bx, cy - ry, z),
        (cx - bx, cy - ry, z),
        (cx - rx, cy - by, z),
        (cx - rx, cy + by, z),
    ]


def oct_xz(cx: float, y: float, cz: float, rx: float, rz: float, bevel: float = 0.42) -> list[tuple[float, float, float]]:
    bx, bz = rx * bevel, rz * bevel
    return [
        (cx - bx, y, cz + rz),
        (cx + bx, y, cz + rz),
        (cx + rx, y, cz + bz),
        (cx + rx, y, cz - bz),
        (cx + bx, y, cz - rz),
        (cx - bx, y, cz - rz),
        (cx - rx, y, cz - bz),
        (cx - rx, y, cz + bz),
    ]


class FreeCADAssembly:
    def __init__(self, name: str, palette_key: str):
        self.name = name
        self.palette = PALETTES[palette_key]
        self.parts: list[tuple[Part.Shape, str, float, tuple[float, float] | None]] = []

    def add(self, shape: Part.Shape, finish: str = "paint", lin_deflect: float = 0.04, jet_center: tuple[float, float] | None = None) -> None:
        self.parts.append((shape, finish, lin_deflect, jet_center))

    def add_mirrored_x(self, shape: Part.Shape, finish: str = "paint", lin_deflect: float = 0.04, jet_center: tuple[float, float] | None = None) -> None:
        self.add(shape, finish, lin_deflect, jet_center)
        mirror_mat = Base.Matrix()
        mirror_mat.scale(-1.0, 1.0, 1.0)
        mirrored = shape.transformGeometry(mirror_mat)
        m_jet = (-jet_center[0], jet_center[1]) if jet_center is not None else None
        self.add(mirrored, finish, lin_deflect, m_jet)

    def export_glb(self, out_path: FsPath) -> tuple[int, int]:
        out_positions: list[tuple[float, float, float]] = []
        out_normals: list[tuple[float, float, float]] = []
        out_uvs: list[tuple[float, float]] = []
        out_colors: list[tuple[float, float, float, float]] = []
        out_indices: list[int] = []

        for shape, finish, lin_deflect, jet_center in self.parts:
            mesh = MeshPart.meshFromShape(Shape=shape, LinearDeflection=lin_deflect, AngularDeflection=0.24, Relative=False)
            pts = mesh.Points
            u_val = FINISH[finish]
            col_rgb = linear_rgb(self.palette[finish])
            rgba = (col_rgb[0], col_rgb[1], col_rgb[2], 1.0)

            for facet in mesh.Facets:
                p0, p1, p2 = (pts[idx] for idx in facet.PointIndices)
                v0 = (float(p0.x), float(p0.y), float(p0.z))
                v1 = (float(p1.x), float(p1.y), float(p1.z))
                v2 = (float(p2.x), float(p2.y), float(p2.z))
                nx, ny, nz = facet.Normal
                n_len = math.sqrt(nx * nx + ny * ny + nz * nz)
                if n_len < 1e-8:
                    continue
                nrm = (float(nx / n_len), float(ny / n_len), float(nz / n_len))
                e1x, e1y, e1z = v1[0] - v0[0], v1[1] - v0[1], v1[2] - v0[2]
                e2x, e2y, e2z = v2[0] - v0[0], v2[1] - v0[1], v2[2] - v0[2]
                cx_n = e1y * e2z - e1z * e2y
                cy_n = e1z * e2x - e1x * e2z
                cz_n = e1x * e2y - e1y * e2x
                if (cx_n * nrm[0] + cy_n * nrm[1] + cz_n * nrm[2]) < 0.0:
                    v1, v2 = v2, v1

                base_idx = len(out_positions)
                for vx, vy, vz in (v0, v1, v2):
                    out_positions.append((vx, vy, vz))
                    out_normals.append(nrm)
                    v_coord = 0.0
                    if finish == "jet" and jet_center is not None:
                        dx, dy = vx - jet_center[0], vy - jet_center[1]
                        v_coord = min(1.0, math.sqrt(dx * dx + dy * dy) / 0.85)
                    out_uvs.append((u_val, v_coord))
                    out_colors.append(rgba)
                out_indices.extend((base_idx, base_idx + 1, base_idx + 2))

        pos_min = [min(p[i] for p in out_positions) for i in range(3)]
        pos_max = [max(p[i] for p in out_positions) for i in range(3)]
        pos_bytes = b"".join(struct.pack("<3f", *p) for p in out_positions)
        nrm_bytes = b"".join(struct.pack("<3f", *n) for n in out_normals)
        uv_bytes = b"".join(struct.pack("<2f", *u) for u in out_uvs)
        col_bytes = b"".join(struct.pack("<4f", *c) for c in out_colors)
        idx_bytes = b"".join(struct.pack("<I", idx) for idx in out_indices)

        offsets = []
        bin_blob = bytearray()
        for ch in (pos_bytes, nrm_bytes, uv_bytes, col_bytes, idx_bytes):
            while len(bin_blob) % 4 != 0:
                bin_blob.append(0)
            offsets.append((len(bin_blob), len(ch)))
            bin_blob.extend(ch)
        while len(bin_blob) % 4 != 0:
            bin_blob.append(0)

        v_count, i_count = len(out_positions), len(out_indices)
        gltf = {
            "asset": {"version": "2.0", "generator": "FreeCAD 26.3 Cosmic Conflict v1.0.26"},
            "scene": 0,
            "scenes": [{"name": self.name, "nodes": [0]}],
            "nodes": [{"name": self.name, "mesh": 0}],
            "meshes": [{"name": self.name, "primitives": [{"attributes": {"POSITION": 0, "NORMAL": 1, "TEXCOORD_0": 2, "COLOR_0": 3}, "indices": 4, "mode": 4}]}],
            "buffers": [{"byteLength": len(bin_blob)}],
            "bufferViews": [
                {"buffer": 0, "byteOffset": offsets[0][0], "byteLength": offsets[0][1], "target": 34962},
                {"buffer": 0, "byteOffset": offsets[1][0], "byteLength": offsets[1][1], "target": 34962},
                {"buffer": 0, "byteOffset": offsets[2][0], "byteLength": offsets[2][1], "target": 34962},
                {"buffer": 0, "byteOffset": offsets[3][0], "byteLength": offsets[3][1], "target": 34962},
                {"buffer": 0, "byteOffset": offsets[4][0], "byteLength": offsets[4][1], "target": 34963},
            ],
            "accessors": [
                {"bufferView": 0, "componentType": 5126, "count": v_count, "type": "VEC3", "min": pos_min, "max": pos_max},
                {"bufferView": 1, "componentType": 5126, "count": v_count, "type": "VEC3"},
                {"bufferView": 2, "componentType": 5126, "count": v_count, "type": "VEC2"},
                {"bufferView": 3, "componentType": 5126, "count": v_count, "type": "VEC4"},
                {"bufferView": 4, "componentType": 5125, "count": i_count, "type": "SCALAR"},
            ],
        }
        json_bytes = json.dumps(gltf, separators=(",", ":")).encode("utf-8")
        while len(json_bytes) % 4 != 0:
            json_bytes += b" "
        total_len = 12 + 8 + len(json_bytes) + 8 + len(bin_blob)
        out_path.parent.mkdir(parents=True, exist_ok=True)
        out_path.write_bytes(
            struct.pack("<4sII", b"glTF", 2, total_len)
            + struct.pack("<I4s", len(json_bytes), b"JSON") + json_bytes
            + struct.pack("<I4s", len(bin_blob), b"BIN\x00") + bytes(bin_blob)
        )
        return v_count, i_count // 3


def build_kharon_marine_radar() -> None:
    """Open-array rectangular marine radar: molded stationary motor base + rotating waveguide bar."""
    # 1. Stationary lower motor-gearbox housing (y = -1.75 .. 0.0)
    base = FreeCADAssembly("kharon_marine_radar_base", "marine_radar")
    pedestal = make_loft_sections(
        [
            oct_xz(0.0, -1.75, 0.0, 0.72, 0.82, 0.58),
            oct_xz(0.0, -1.05, 0.02, 0.80, 0.92, 0.58),
            oct_xz(0.0, -0.58, -0.04, 1.02, 1.18, 0.55),
            oct_xz(0.0, -0.14, -0.02, 0.94, 1.08, 0.55),
            oct_xz(0.0, 0.0, 0.0, 0.56, 0.62, 0.62),
        ]
    )
    base.add(pedestal, "ceramic", 0.04)
    # Rear weatherproof service cover & black rubber perimeter gasket seam (matching marine scanner housings)
    base.add(make_centered_box(1.42, 0.92, 0.08, 0.0, -0.68, 1.08), "seam", 0.03)
    base.add(make_centered_box(1.34, 0.84, 0.14, 0.0, -0.68, 1.15), "paint", 0.03)
    # Base mounting flange & stainless bolts
    base.add(make_centered_box(1.58, 0.12, 1.72, 0.0, -1.72, 0.0), "steel", 0.04)
    base.add(make_cyl_y(0.46, 0.10, 0.0, -0.05, 0.0), "frame", 0.03)
    vc, fc = base.export_glb(GROUND_OUT / "kharon_marine_radar_base.glb")
    print(f"Built kharon_marine_radar_base.glb: {vc} verts, {fc} tris")

    # 2. Rotating upper collar + wide rectangular/airfoil open-array waveguide bar (centered around y=0..1.05)
    bar = FreeCADAssembly("kharon_marine_radar_bar", "marine_radar")
    # Cylindrical rotary neck + bolted torque saddle
    bar.add(make_cyl_y(0.42, 0.34, 0.0, -0.02, 0.0), "ceramic", 0.03)
    bar.add(make_cyl_y(0.45, 0.06, 0.0, -0.02, 0.0), "seam", 0.03)
    bar.add(make_centered_box(1.24, 0.14, 0.72, 0.0, 0.34, 0.0), "paint", 0.03)
    for bx in (0.44,):
        for bz in (-0.24, 0.24):
            bar.add_mirrored_x(make_cyl_y(0.055, 0.12, bx, 0.22, bz), "steel", 0.02)

    # Wide 5.4m aerodynamic rectangular D-profile slotted-waveguide radiator bar along X!
    def airfoil_section(x_pos: float, scale_yz: float = 1.0) -> list[tuple[float, float, float]]:
        sy = scale_yz
        sz = scale_yz
        yc = 0.72
        return [
            (x_pos, yc - 0.31 * sy, -0.36 * sz),  # crisp flat front bottom edge
            (x_pos, yc + 0.25 * sy, -0.38 * sz),  # flat vertical radiating front face (-Z/+Z symmetric sweep)
            (x_pos, yc + 0.34 * sy, -0.18 * sz),  # chamfered upper brow
            (x_pos, yc + 0.32 * sy, 0.22 * sz),   # tapered upper trailing back
            (x_pos, yc + 0.12 * sy, 0.42 * sz),   # rounded aerodynamic rear spine
            (x_pos, yc - 0.18 * sy, 0.38 * sz),
            (x_pos, yc - 0.31 * sy, 0.16 * sz),
        ]

    main_beam = make_loft_sections([airfoil_section(-2.55, 1.0), airfoil_section(2.55, 1.0)], solid=True, ruled=True)
    bar.add(main_beam, "ceramic", 0.04)

    # Molded end-caps with recessed circular boss on both tips (x = ±2.55 .. ±2.82)
    for sign_x in (-1.0, 1.0):
        cap = make_loft_sections(
            [
                airfoil_section(sign_x * 2.54, 1.02),
                airfoil_section(sign_x * 2.74, 0.90),
                airfoil_section(sign_x * 2.84, 0.58),
            ],
            solid=True,
            ruled=True,
        )
        bar.add(cap, "paint", 0.03)
        bar.add(make_centered_box(0.04, 0.56, 0.72, sign_x * 2.54, 0.72, 0.02), "seam", 0.03)

    # Cobalt-blue waveguide aperture trim band along both front & back faces so rotation is unmistakable from 400m!
    bar.add(make_centered_box(4.65, 0.22, 0.04, 0.0, 0.73, -0.38), "stripe", 0.04)
    bar.add(make_centered_box(3.80, 0.14, 0.04, 0.0, 0.73, 0.41), "stripe", 0.04)
    bar.add(make_centered_box(1.65, 0.07, 0.05, 0.0, 0.94, -0.35), "light", 0.03)

    vc2, fc2 = bar.export_glb(GROUND_OUT / "kharon_marine_radar_bar.glb")
    print(f"Built kharon_marine_radar_bar.glb: {vc2} verts, {fc2} tris")


def build_thalassa_thruster_pod() -> None:
    """Streamlined naval hydro-jet / hover thruster pod replacing the removed walker leg sockets on Thalassa."""
    asm = FreeCADAssembly("thalassa_thruster_pod", "thalassa_naval")
    # Covers hip drum around local (0, 0, 0) and sweeps into an armored marine thruster pod (-Z intake, +Z jet)
    body = make_loft_sections(
        [
            oct_xy(0.35, 0.0, -5.20, 1.55, 1.25, 0.48),
            oct_xy(0.20, 0.05, -2.60, 2.75, 2.35, 0.46),
            oct_xy(0.0, 0.10, 0.40, 3.05, 2.55, 0.46),
            oct_xy(0.15, 0.05, 3.60, 2.45, 2.05, 0.48),
        ]
    )
    asm.add(body, "paint", 0.08)
    # Forward armored intake lip + louvers
    asm.add(make_centered_box(2.40, 1.65, 0.45, 0.35, 0.0, -5.25), "frame", 0.06)
    asm.add(make_centered_box(2.85, 0.36, 5.80, 1.65, 0.25, -0.60), "stripe", 0.06)
    asm.add(make_centered_box(2.25, 0.28, 4.90, 0.20, -2.25, -0.50), "ceramic", 0.06)
    # Ventral hover-cushion vectoring louver ring + aft glowing hydro-plasma nozzle (+Z)
    asm.add(make_cyl_y(1.35, 0.38, 0.15, -2.52, -0.40), "steel", 0.06)
    asm.add(make_cone_z(2.15, 1.65, 1.45, 0.15, 0.05, 3.50), "frame", 0.06)
    asm.add(make_cone_z(1.55, 1.28, 0.55, 0.15, 0.05, 4.55), "steel", 0.06)
    asm.add(make_cyl_z(1.32, 0.12, 0.15, 0.05, 4.98), "jet", 0.06, jet_center=(0.15, 0.05))
    vc, fc = asm.export_glb(GROUND_OUT / "thalassa_thruster_pod.glb")
    print(f"Built thalassa_thruster_pod.glb: {vc} verts, {fc} tris")


def build_kharon_boss_harness() -> None:
    """Heavy beveled desert-mech weapon-sponson & missile-battery harness fitted onto the Kharon Walker Boss."""
    asm = FreeCADAssembly("kharon_boss_harness", "kharon_desert")

    # 1. Central upper armored carapace & rear subsystem bulkhead (leaves +Z sightlines open for (0,8,2) & (±11,3,12)!)
    upper_deck = make_loft_sections(
        [
            oct_xy(0.0, 6.2, -13.5, 10.5, 3.4, 0.52),
            oct_xy(0.0, 6.8, -5.5, 13.8, 4.2, 0.50),
            oct_xy(0.0, 6.4, 1.4, 12.8, 4.0, 0.50),
        ]
    )
    asm.add(upper_deck, "paint", 0.16)
    # Chamfered octagonal radar mast plinths at (±8.0, y=9.2..11.6, z=0.0) so radar_mount(±8, y, 0) lands squarely!
    radar_plinth = make_loft_sections(
        [
            oct_xz(8.0, 9.0, 0.0, 3.1, 3.1, 0.48),
            oct_xz(8.0, 11.4, 0.0, 2.55, 2.55, 0.48),
        ]
    )
    asm.add_mirrored_x(radar_plinth, "ceramic", 0.10)
    asm.add_mirrored_x(make_cyl_y(2.35, 0.55, 8.0, 11.4, 0.0), "steel", 0.08)

    # Central Solar Receiver armored chamfered socket collar behind (0, 8, 2) (at z = -2.8 .. +1.8)
    core_collar = make_loft_sections(
        [
            oct_xy(0.0, 8.0, -2.9, 5.8, 4.5, 0.52),
            oct_xy(0.0, 8.0, 1.65, 5.2, 4.1, 0.52),
        ]
    )
    asm.add(core_collar, "frame", 0.12)
    asm.add(make_cyl_z(4.9, 1.4, 0.0, 8.0, 0.6), "copper", 0.10)

    # Lower rear Bus Relay chamfered glacis cheek pods behind (±11, 3, 12) (at z = +1.9 .. +11.8)
    cheek_pod = make_loft_sections(
        [
            oct_xy(11.0, 3.1, 1.9, 4.9, 3.9, 0.50),
            oct_xy(11.0, 3.0, 9.6, 4.6, 3.6, 0.50),
            oct_xy(11.0, 3.0, 11.75, 4.1, 3.2, 0.52),
        ]
    )
    asm.add_mirrored_x(cheek_pod, "paint", 0.12)
    asm.add_mirrored_x(make_centered_box(8.8, 0.85, 7.2, 11.0, 5.4, 6.4), "stripe", 0.10)
    asm.add_mirrored_x(make_cyl_z(4.6, 1.25, 11.0, 3.0, 10.65), "frame", 0.10)

    # 2. Swept Chamfered Outrigger Missile-Sponson Wings supporting BossTurret batteries:
    # Inner turrets sit at (±19, 10, 14); outer turrets sit at (±30, 8, -4)!
    inner_wing = make_loft_sections(
        [
            oct_xy(11.5, 7.2, 2.2, 1.2, 2.4, 0.52),
            oct_xy(15.6, 7.9, 8.5, 3.4, 2.0, 0.48),
            oct_xy(19.0, 8.3, 14.0, 2.6, 1.55, 0.48),
            oct_xy(19.0, 8.4, 16.8, 2.1, 1.25, 0.50),
        ]
    )
    asm.add_mirrored_x(inner_wing, "paint", 0.14)
    asm.add_mirrored_x(make_cyl_y(3.35, 1.35, 19.0, 8.85, 14.0), "frame", 0.09)
    asm.add_mirrored_x(make_cyl_y(2.85, 0.45, 19.0, 9.95, 14.0), "steel", 0.08)

    outer_wing = make_loft_sections(
        [
            oct_xy(12.2, 6.2, -10.8, 2.2, 2.5, 0.50),
            oct_xy(21.5, 6.6, -6.5, 6.2, 2.2, 0.48),
            oct_xy(30.2, 6.6, -4.0, 4.2, 1.55, 0.48),
            oct_xy(32.8, 6.5, -1.2, 2.6, 1.15, 0.50),
        ]
    )
    asm.add_mirrored_x(outer_wing, "paint", 0.14)
    # Dark steel structural armor ribs under outer wing
    for rz in (-7.2, -2.6):
        asm.add_mirrored_x(make_centered_box(16.5, 0.75, 0.85, 22.0, 5.1, rz), "frame", 0.10)
    asm.add_mirrored_x(make_cyl_y(3.35, 1.35, 30.0, 6.85, -4.0), "frame", 0.09)
    asm.add_mirrored_x(make_cyl_y(2.85, 0.45, 30.0, 7.95, -4.0), "steel", 0.08)

    # Chamfered Armored Multi-Cell Missile Pod Batteries & Desert Hazard Stripes on Outer Shoulders
    pod_housing = make_loft_sections(
        [
            oct_xy(24.8, 7.6, -6.9, 2.9, 1.35, 0.50),
            oct_xy(24.8, 7.6, -1.3, 2.75, 1.25, 0.50),
        ]
    )
    asm.add_mirrored_x(pod_housing, "frame", 0.10)
    asm.add_mirrored_x(make_centered_box(5.2, 0.42, 4.6, 24.8, 8.85, -4.1), "stripe", 0.10)
    for tube_i in range(4):
        tx = 23.15 + tube_i * 1.10
        asm.add_mirrored_x(make_cyl_z(0.48, 5.8, tx, 7.55, -6.95), "steel", 0.08)
        asm.add_mirrored_x(make_cyl_z(0.32, 0.25, tx, 7.55, -1.10), "copper", 0.06)

    # Twin towering desert exhaust smokestacks & heat vents on aft carapace (-Z)
    for sx in (5.2, 8.4):
        asm.add_mirrored_x(make_cyl_y(0.95, 6.5, sx, 8.5, -9.8), "frame", 0.10)
        asm.add_mirrored_x(make_cyl_y(1.12, 0.65, sx, 14.4, -9.8), "copper", 0.08)

    vc, fc = asm.export_glb(GROUND_OUT / "kharon_boss_harness.glb")
    print(f"Built kharon_boss_harness.glb: {vc} verts, {fc} tris")


def build_humanoid_crew_kit() -> None:
    """Articulated telescoping FreeCAD 26.3 humanoid android kit with suction-cup hands/boots,
    twin-nozzle jetpack, utility tool belt, removable wrench & plasma welder, tall parts rack & hull patch."""

    # 1. Pelvis + Utility Tool Belt (hip sockets at (±0.155, 0, 0), left holster at (-0.23, 0.09, -0.02), right holster at (+0.23, 0.09, -0.02))
    pelvis = FreeCADAssembly("humanoid_pelvis_belt", "android_robotics")
    pelvis.add(make_centered_box(0.34, 0.14, 0.22, 0.0, 0.03, 0.0), "frame", 0.012)
    pelvis.add(make_cyl_y(0.068, 0.16, 0.0, 0.06, 0.0), "seam", 0.012)
    # Segmented utility tool belt around waist (y = 0.07 .. 0.155)
    belt_ring = make_loft_sections(
        [
            oct_xz(0.0, 0.065, 0.0, 0.205, 0.145, 0.50),
            oct_xz(0.0, 0.155, 0.0, 0.210, 0.150, 0.50),
        ]
    )
    pelvis.add(belt_ring, "stripe", 0.012)
    # Front magnetic belt buckle + rear battery pouches
    pelvis.add(make_centered_box(0.09, 0.075, 0.035, 0.0, 0.11, -0.152), "steel", 0.01)
    for px in (-0.11, 0.0, 0.11):
        pelvis.add(make_centered_box(0.075, 0.085, 0.05, px, 0.11, 0.155), "frame", 0.01)
    # Left Hip Wrench Holster Loop (-X) & Right Hip Welder Scabbard (+X)
    pelvis.add(make_cyl_y(0.052, 0.11, -0.232, 0.04, -0.02), "frame", 0.01)
    pelvis.add(make_cyl_y(0.058, 0.025, -0.232, 0.135, -0.02), "copper", 0.01)
    pelvis.add(make_cyl_y(0.056, 0.13, 0.232, 0.03, -0.02), "frame", 0.01)
    pelvis.add(make_cyl_y(0.062, 0.025, 0.232, 0.140, -0.02), "copper", 0.01)
    pelvis.export_glb(GROUND_OUT / "humanoid_pelvis_belt.glb")

    # 2. Concentric Chrome Telescoping Hydraulic Piston Shaft (unit 1.0m along +Y, scaled dynamically during stretch!)
    piston = FreeCADAssembly("humanoid_piston_rod", "android_robotics")
    piston.add(make_cyl_y(0.044, 1.0, 0.0, 0.0, 0.0), "steel", 0.01)
    piston.add(make_cyl_y(0.054, 0.08, 0.0, 0.46, 0.0), "copper", 0.01)
    piston.export_glb(GROUND_OUT / "humanoid_piston_rod.glb")

    # 3. Upper Chest + Integrated Twin-Nozzle Fusion Jetpack (origin at lower ribcage y=0, shoulders at (±0.275, 0.32, 0), neck at (0, 0.42, 0))
    torso = FreeCADAssembly("humanoid_torso", "android_robotics")
    chest = make_loft_sections(
        [
            oct_xz(0.0, 0.0, 0.0, 0.185, 0.125, 0.48),
            oct_xz(0.0, 0.26, -0.01, 0.255, 0.160, 0.48),
            oct_xz(0.0, 0.40, 0.0, 0.215, 0.130, 0.48),
        ]
    )
    torso.add(chest, "paint", 0.014)
    torso.add(make_centered_box(0.28, 0.14, 0.04, 0.0, 0.24, -0.16), "stripe", 0.012)
    torso.add(make_centered_box(0.14, 0.05, 0.03, 0.0, 0.24, -0.18), "light", 0.01)
    # Twin-Nozzle Aerospace Jetpack on dorsal back (+Z: tanks at ±0.108, canted rocket bells at (±0.108, -0.02, +0.235))
    torso.add(make_centered_box(0.32, 0.32, 0.12, 0.0, 0.21, 0.17), "frame", 0.014)
    torso.add_mirrored_x(make_cyl_y(0.072, 0.31, 0.108, 0.07, 0.235), "ceramic", 0.012)
    torso.add_mirrored_x(make_cyl_y(0.076, 0.045, 0.108, 0.28, 0.235), "stripe", 0.012)
    torso.add_mirrored_x(Part.makeSphere(0.070, Vector(0.108, 0.38, 0.235)), "steel", 0.012)
    torso.add_mirrored_x(make_cyl_between((0.108, 0.18, 0.15), (0.04, 0.28, 0.15), 0.022), "copper", 0.01)
    # Flared rocket thruster bells at (±0.108, -0.04..+0.07, 0.235)
    bell = Part.makeCone(0.042, 0.078, 0.11, Vector(0.108, 0.07, 0.235), Vector(0, -1, 0.18))
    torso.add_mirrored_x(bell, "frame", 0.01)
    bell_lip = Part.makeCylinder(0.072, 0.018, Vector(0.108, -0.035, 0.254), Vector(0, -1, 0.18))
    torso.add_mirrored_x(bell_lip, "steel", 0.01)
    torso.export_glb(GROUND_OUT / "humanoid_torso.glb")

    # 4. Head (neck pivot at (0,0,0), welding visor facing -Z)
    head = FreeCADAssembly("humanoid_head", "android_robotics")
    head.add(make_cyl_y(0.065, 0.08, 0.0, 0.0, 0.0), "frame", 0.012)
    skull = make_loft_sections(
        [
            oct_xz(0.0, 0.06, 0.0, 0.105, 0.115, 0.52),
            oct_xz(0.0, 0.20, -0.01, 0.115, 0.125, 0.52),
            oct_xz(0.0, 0.28, 0.01, 0.090, 0.100, 0.52),
        ]
    )
    head.add(skull, "paint", 0.012)
    head.add(make_centered_box(0.19, 0.075, 0.05, 0.0, 0.17, -0.115), "glass", 0.01)
    head.add(make_centered_box(0.15, 0.028, 0.02, 0.0, 0.17, -0.142), "light", 0.01)
    head.add(make_centered_box(0.21, 0.04, 0.14, 0.0, 0.24, -0.03), "stripe", 0.012)
    head.export_glb(GROUND_OUT / "humanoid_head.glb")

    # 5. Thigh (hip ball at (0,0,0) -> lower sleeve at (0, -0.40, 0))
    thigh = FreeCADAssembly("humanoid_thigh", "android_robotics")
    thigh.add(Part.makeSphere(0.082, Vector(0, 0, 0)), "frame", 0.012)
    thigh.add(make_cyl_between((0.0, -0.03, 0.0), (0.0, -0.39, 0.0), 0.076), "paint", 0.012)
    thigh.add(make_centered_box(0.13, 0.24, 0.15, 0.0, -0.20, -0.015), "ceramic", 0.012)
    thigh.add(make_cyl_y(0.082, 0.045, 0.0, -0.40, 0.0), "copper", 0.01)
    thigh.export_glb(GROUND_OUT / "humanoid_thigh.glb")

    # 6. Shin (knee hinge at (0,0,0) -> ankle gimbal at (0, -0.38, 0))
    shin = FreeCADAssembly("humanoid_shin", "android_robotics")
    shin.add(Part.makeCylinder(0.074, 0.15, Vector(-0.075, 0, 0), Vector(1, 0, 0)), "steel", 0.012)
    shin.add(make_cyl_between((0.0, -0.02, 0.0), (0.0, -0.38, 0.0), 0.064), "paint", 0.012)
    shin.add(make_centered_box(0.11, 0.20, 0.05, 0.0, -0.19, -0.055), "stripe", 0.012)
    shin.export_glb(GROUND_OUT / "humanoid_shin.glb")

    # 7. Articulated Vacuum/Electro-Suction Cup Boot (ankle pivot at (0,0,0), suction rim contact at y = -0.10)
    boot = FreeCADAssembly("humanoid_suction_boot", "android_robotics")
    boot.add(Part.makeSphere(0.058, Vector(0, 0, 0)), "steel", 0.01)
    boot.add(make_centered_box(0.14, 0.045, 0.24, 0.0, -0.035, -0.035), "frame", 0.01)
    # Twin fore & aft flared elastomer vacuum suction cups + glowing cyan electro-adhesion seal ring!
    for cz in (-0.095, 0.035):
        cup_bell = Part.makeCone(0.048, 0.082, 0.048, Vector(0, -0.050, cz), Vector(0, -1, 0))
        boot.add(cup_bell, "seam", 0.008)
        boot.add(make_cyl_y(0.084, 0.012, 0.0, -0.100, cz), "seam", 0.008)
        boot.add(make_cyl_y(0.078, 0.010, 0.0, -0.086, cz), "light", 0.008)
        boot.add(make_cyl_y(0.054, 0.016, 0.0, -0.055, cz), "copper", 0.008)
    boot.export_glb(GROUND_OUT / "humanoid_suction_boot.glb")

    # 8. Upper Arm (shoulder ball at (0,0,0) -> lower sleeve at (0, 0, +0.30))
    uarm = FreeCADAssembly("humanoid_upper_arm", "android_robotics")
    uarm.add(Part.makeSphere(0.075, Vector(0, 0, 0)), "frame", 0.012)
    uarm.add(make_centered_box(0.14, 0.13, 0.11, 0.0, 0.02, 0.04), "stripe", 0.012)
    uarm.add(make_cyl_between((0.0, 0.0, 0.03), (0.0, 0.0, 0.30), 0.056), "paint", 0.012)
    uarm.add(make_cyl_z(0.062, 0.04, 0.0, 0.0, 0.27), "copper", 0.01)
    uarm.export_glb(GROUND_OUT / "humanoid_upper_arm.glb")

    # 9. Forearm (elbow hinge at (0,0,0) -> wrist gimbal at (0, 0, +0.28))
    farm = FreeCADAssembly("humanoid_forearm", "android_robotics")
    farm.add(Part.makeCylinder(0.062, 0.12, Vector(-0.06, 0, 0), Vector(1, 0, 0)), "steel", 0.012)
    farm.add(make_cyl_between((0.0, 0.0, 0.02), (0.0, 0.0, 0.28), 0.052), "paint", 0.012)
    farm.add(make_centered_box(0.09, 0.08, 0.06, 0.0, 0.0, 0.22), "stripe", 0.01)
    farm.export_glb(GROUND_OUT / "humanoid_forearm.glb")

    # 10. Suction-Cup Palm + Gripper Fingers (wrist at (0,0,0), suction cup face at z = +0.095, normal +Z)
    hand = FreeCADAssembly("humanoid_suction_hand", "android_robotics")
    hand.add(Part.makeSphere(0.048, Vector(0, 0, 0)), "steel", 0.008)
    hand.add(make_cyl_z(0.050, 0.038, 0.0, 0.0, 0.01), "frame", 0.008)
    # Flared vacuum suction cup + glowing cyan vacuum-lock indicator ring
    palm_cup = Part.makeCone(0.042, 0.074, 0.042, Vector(0, 0, 0.048), Vector(0, 0, 1))
    hand.add(palm_cup, "seam", 0.008)
    hand.add(make_cyl_z(0.076, 0.008, 0.0, 0.0, 0.088), "seam", 0.008)
    hand.add(make_cyl_z(0.068, 0.010, 0.0, 0.0, 0.076), "light", 0.008)
    # 3 radial mechanical gripper fingers around the suction cup
    for ang_deg in (35, 145, 270):
        ang = math.radians(ang_deg)
        fx, fy = math.cos(ang) * 0.058, math.sin(ang) * 0.058
        hand.add(make_cyl_between((fx * 0.85, fy * 0.85, 0.03), (fx * 1.12, fy * 1.12, 0.085), 0.013), "steel", 0.008)
    hand.export_glb(GROUND_OUT / "humanoid_suction_hand.glb")

    # 11. Removable Heavy Hydro-Spanner Wrench (grip at (0,0,0), spanner jaw at (0, 0, +0.34))
    wrench = FreeCADAssembly("humanoid_tool_wrench", "hangar_industrial")
    wrench.add(make_cyl_z(0.024, 0.24, 0.0, 0.0, -0.06), "frame", 0.008)
    wrench.add(make_cyl_z(0.028, 0.09, 0.0, 0.0, -0.04), "paint", 0.008)
    wrench.add(make_centered_box(0.055, 0.075, 0.11, 0.0, 0.0, 0.21), "copper", 0.008)
    # Open U-shaped spanner jaws at z = +0.26 .. +0.36
    wrench.add(make_centered_box(0.13, 0.036, 0.05, 0.0, 0.0, 0.275), "steel", 0.008)
    wrench.add_mirrored_x(make_centered_box(0.034, 0.036, 0.085, 0.048, 0.0, 0.325), "steel", 0.008)
    wrench.export_glb(GROUND_OUT / "humanoid_tool_wrench.glb")

    # 12. Removable Micro-Plasma Arc Welder Gun (grip at (0,0,0), tungsten arc nozzle at (0, 0, +0.32))
    welder = FreeCADAssembly("humanoid_tool_welder", "hangar_industrial")
    welder.add(make_cyl_between((0.0, -0.09, -0.02), (0.0, 0.02, 0.02), 0.024), "frame", 0.008)
    welder.add(make_centered_box(0.072, 0.088, 0.16, 0.0, 0.035, 0.06), "paint", 0.008)
    welder.add(make_cyl_z(0.032, 0.11, 0.0, 0.035, 0.14), "copper", 0.008)
    welder.add(make_cone_z(0.028, 0.012, 0.075, 0.0, 0.035, 0.245), "ceramic", 0.008)
    welder.add(make_centered_box(0.045, 0.025, 0.09, 0.0, 0.082, 0.06), "light", 0.008)
    welder.export_glb(GROUND_OUT / "humanoid_tool_welder.glb")

    # 13. Tall Overhead + Multi-Tier Spare Hull Parts Rack (height 2.92m, overhead shelf at y = 2.65m requiring robot stretch!)
    rack = FreeCADAssembly("hangar_parts_rack", "hangar_industrial")
    rack.add(make_centered_box(1.18, 0.09, 1.58, 0.0, 0.045, 0.0), "seam", 0.025)
    rack.add_mirrored_x(make_centered_box(0.10, 0.12, 1.52, 0.49, 0.11, 0.0), "paint", 0.025)
    for rz in (-0.64, 0.64):
        rack.add(make_cyl_between((-0.46, 0.12, rz), (-0.34, 2.86, rz), 0.048), "frame", 0.02)
        rack.add(make_cyl_between((0.46, 0.12, rz), (0.34, 2.86, rz), 0.048), "frame", 0.02)
        rack.add(make_centered_box(0.76, 0.06, 0.08, 0.0, 1.05, rz), "steel", 0.02)
        rack.add(make_centered_box(0.72, 0.06, 0.08, 0.0, 2.38, rz), "steel", 0.02)
    # High cantilevered overhead parts cradle at y = 2.38 .. 2.88m!
    rack.add(make_centered_box(0.74, 0.07, 1.42, 0.0, 2.38, 0.0), "paint", 0.02)
    rack.add(make_centered_box(0.56, 0.06, 1.42, 0.08, 2.88, 0.0), "frame", 0.02)
    # Reserve plates on lower & upper shelves
    for sx, sy in ((0.14, 1.36), (0.28, 1.36), (0.18, 2.68)):
        rack.add(make_centered_box(0.06, 0.56, 0.88, sx, sy, 0.0), "ceramic", 0.02)
        rack.add(make_centered_box(0.075, 0.09, 0.90, sx, sy, 0.0), "stripe", 0.02)
    rack.export_glb(GROUND_OUT / "hangar_parts_rack.glb")

    # 14. Carried & Welded Replacement Hull Patch Plate (flat along XZ when laid on dorsal ship spine! normal = +Y)
    patch = FreeCADAssembly("hangar_hull_patch", "android_robotics")
    patch.add(make_centered_box(0.74, 0.062, 0.96, 0.0, 0.031, 0.0), "ceramic", 0.015)
    patch.add(make_centered_box(0.77, 0.032, 0.14, 0.0, 0.052, 0.0), "stripe", 0.015)
    patch.add(make_centered_box(0.62, 0.025, 0.84, 0.0, 0.012, 0.0), "copper", 0.015)
    # 4 corner hex mounting bolts (torqued by the humanoid's wrench!) + 2 grab handles
    for bx in (-0.28, 0.28):
        for bz in (-0.36, 0.36):
            patch.add(make_cyl_y(0.028, 0.038, bx, 0.055, bz), "steel", 0.008)
    for hz in (-0.24, 0.24):
        patch.add(make_cyl_between((-0.16, 0.078, hz), (0.16, 0.078, hz), 0.016), "frame", 0.008)
    patch.export_glb(GROUND_OUT / "hangar_hull_patch.glb")

    # 15. Pad Location 2: Hull-Skin Easel & Marine-Radar Calibration Bench
    bench2 = FreeCADAssembly("hangar_radar_skin_bench", "hangar_industrial")
    skid2 = make_loft_sections(
        [
            oct_xz(0.0, 0.0, 0.0, 0.68, 0.88, 0.72),
            oct_xz(0.0, 0.11, 0.0, 0.66, 0.86, 0.72),
        ]
    )
    bench2.add(skid2, "seam", 0.02)
    for sz in (-0.84, 0.84):
        bench2.add(make_centered_box(1.24, 0.075, 0.09, 0.0, 0.11, sz), "paint", 0.02)
    # Forward (-Z) angled hull-skin easel with bronze pneumatic clamps (z = -0.44)
    for z_leg in (-0.72, -0.16):
        bench2.add(make_cyl_between((-0.44, 0.10, z_leg), (-0.14, 1.24, z_leg), 0.042), "frame", 0.015)
        bench2.add(make_cyl_between((0.40, 0.10, z_leg), (-0.12, 1.24, z_leg), 0.042), "frame", 0.015)
        bench2.add(make_cyl_between((-0.34, 0.56, z_leg), (0.14, 0.56, z_leg), 0.032), "steel", 0.015)
    bench2.add(make_centered_box(0.18, 0.07, 0.78, -0.26, 0.52, -0.44), "steel", 0.015)
    bench2.add(make_centered_box(0.09, 0.11, 0.74, -0.14, 1.16, -0.44), "paint", 0.015)
    bench2.add(make_cyl_y(0.036, 0.18, -0.26, 0.34, -0.44), "copper", 0.012)
    # Aft (+Z) raised octagonal calibration pedestal for Marine-Style Radar (top at y = 0.96m, z = +0.44)
    ped2 = make_loft_sections(
        [
            oct_xz(0.0, 0.10, 0.44, 0.44, 0.38, 0.62),
            oct_xz(0.0, 0.90, 0.44, 0.38, 0.34, 0.62),
        ]
    )
    bench2.add(ped2, "frame", 0.02)
    bench2.add(make_centered_box(0.86, 0.07, 0.74, 0.0, 0.935, 0.44), "steel", 0.018)
    bench2.add(make_cyl_y(0.28, 0.03, 0.0, 0.96, 0.44), "copper", 0.015)
    bench2.add(make_centered_box(0.04, 0.12, 0.32, -0.41, 0.58, 0.44), "light", 0.012)
    bench2.export_glb(GROUND_OUT / "hangar_radar_skin_bench.glb")

    # 16. Pad Location 3: Heavy Ordnance & Hull-Armor Skid (sculpted U-yokes for 2 front guns + side plate rack)
    skid3 = FreeCADAssembly("hangar_ordnance_skid", "hangar_industrial")
    base3 = make_loft_sections(
        [
            oct_xz(0.0, 0.0, 0.0, 1.16, 0.78, 0.76),
            oct_xz(0.0, 0.12, 0.0, 1.14, 0.76, 0.76),
        ]
    )
    skid3.add(base3, "seam", 0.02)
    for sx in (-1.10, 1.10):
        skid3.add(make_centered_box(0.10, 0.08, 1.44, sx, 0.12, 0.0), "paint", 0.02)
    # Sculpted semicircular cannon cradles at x = -0.68 and x = +0.08
    for gx in (-0.68, 0.08):
        for gz in (-0.44, 0.36):
            yoke_blk = make_centered_box(0.48, 0.76, 0.13, gx, 0.48, gz)
            cut_cyl = make_cyl_z(0.17, 0.30, gx, 0.86, gz - 0.15)
            skid3.add(yoke_blk.cut(cut_cyl), "frame", 0.015)
            skid3.add(make_cyl_y(0.032, 0.24, gx - 0.19, 0.62, gz), "copper", 0.012)
            skid3.add(make_cyl_y(0.032, 0.24, gx + 0.19, 0.62, gz), "copper", 0.012)
        skid3.add(make_centered_box(0.16, 0.10, 0.92, gx, 0.24, -0.04), "steel", 0.015)
        skid3.add(make_centered_box(0.36, 0.05, 0.12, gx, 0.42, 0.44), "paint", 0.015)
    # Right side (x = +0.78): Hull-plate A-frame cradle for Patch #3
    for gz in (-0.50, 0.46):
        skid3.add(make_cyl_between((0.56, 0.11, gz), (0.84, 1.14, gz), 0.038), "frame", 0.015)
        skid3.add(make_cyl_between((1.02, 0.11, gz), (0.86, 1.14, gz), 0.038), "frame", 0.015)
    skid3.add(make_centered_box(0.24, 0.07, 1.06, 0.70, 0.54, -0.02), "steel", 0.015)
    skid3.add(make_centered_box(0.09, 0.10, 1.02, 0.85, 1.08, -0.02), "paint", 0.015)
    skid3.export_glb(GROUND_OUT / "hangar_ordnance_skid.glb")

    # 17. Shipboard Armored Bow Gun Turret Barbette & Recoil Saddle
    gmount = FreeCADAssembly("hangar_bow_gun_mount", "android_robotics")
    barbette = make_loft_sections(
        [
            oct_xz(0.0, -0.24, 0.06, 0.34, 0.52, 0.58),
            oct_xz(0.0, -0.06, 0.06, 0.30, 0.46, 0.58),
            oct_xz(0.0, 0.04, 0.04, 0.24, 0.36, 0.62),
        ]
    )
    gmount.add(barbette, "frame", 0.012)
    gmount.add(make_cyl_y(0.22, 0.08, 0.0, 0.02, 0.02), "steel", 0.01)
    gmount.add_mirrored_x(make_cyl_z(0.042, 0.42, 0.17, 0.06, -0.18), "copper", 0.01)
    for bx in (0.24,):
        for bz in (-0.30, 0.38):
            gmount.add_mirrored_x(make_cyl_y(0.026, 0.045, bx, -0.07, bz), "steel", 0.008)
    gmount.export_glb(GROUND_OUT / "hangar_bow_gun_mount.glb")

    # 18. Astra Station Crew Airlock Bulkhead Portal & Vestibule (clear opening z in [-0.88, +0.88], y in [0.06, 2.58])
    airlock = FreeCADAssembly("hangar_airlock_frame", "hangar_industrial")
    # Sloped non-slip pad threshold ramp
    ramp = make_loft_sections(
        [
            [(-0.48, 0.0, -1.65), (0.48, 0.0, -1.65), (0.48, 0.0, 1.65), (-0.48, 0.0, 1.65)],
            [(-0.42, 0.06, -1.58), (0.34, 0.06, -1.58), (0.34, 0.06, 1.58), (-0.42, 0.06, 1.58)],
        ]
    )
    airlock.add(ramp, "steel", 0.02)
    airlock.add(make_centered_box(0.12, 0.025, 3.10, 0.38, 0.055, 0.0), "paint", 0.015)
    # Left & Right chamfered octagonal blast-door jamb towers (z = ±1.36)
    for sz in (-1.0, 1.0):
        jamb = make_loft_sections(
            [
                oct_xz(-0.16, 0.0, sz * 1.38, 0.42, 0.50, 0.62),
                oct_xz(-0.16, 2.72, sz * 1.38, 0.40, 0.48, 0.62),
            ]
        )
        airlock.add(jamb, "stripe", 0.02)
        airlock.add(make_centered_box(0.14, 2.52, 0.18, 0.24, 1.34, sz * 0.98), "paint", 0.015)
        airlock.add(make_cyl_y(0.036, 2.46, 0.24, 0.12, sz * 1.24), "copper", 0.015)
    # Overhead chamfered lintel & status bezel
    lintel = make_loft_sections(
        [
            oct_xz(-0.18, 2.60, 0.0, 0.46, 1.92, 0.72),
            oct_xz(-0.18, 3.42, 0.0, 0.42, 1.84, 0.72),
        ]
    )
    airlock.add(lintel, "frame", 0.025)
    airlock.add(make_centered_box(0.10, 0.28, 1.86, 0.25, 2.98, 0.0), "seam", 0.015)
    # Enclosed illuminated interior vestibule tunnel (x = -0.45 .. -8.80)
    airlock.add(make_centered_box(8.50, 0.10, 3.40, -4.65, 0.03, 0.0), "seam", 0.03)
    airlock.add(make_centered_box(8.50, 0.22, 3.56, -4.65, 3.24, 0.0), "frame", 0.03)
    for sz in (-1.0, 1.0):
        airlock.add(make_centered_box(8.50, 3.16, 0.24, -4.65, 1.62, sz * 1.68), "stripe", 0.03)
    for r_i in range(6):
        rx = -1.15 - r_i * 1.28
        airlock.add(make_centered_box(0.28, 0.02, 2.15, rx, 0.085, 0.0), "steel", 0.02)
        airlock.add(make_centered_box(0.22, 0.05, 1.32, rx, 3.08, 0.0), "light", 0.02)
        for sz in (-1.0, 1.0):
            airlock.add(make_centered_box(0.20, 2.88, 0.14, rx, 1.54, sz * 1.48), "frame", 0.02)
    airlock.add(make_centered_box(0.28, 3.20, 3.50, -8.85, 1.62, 0.0), "seam", 0.03)
    airlock.export_glb(GROUND_OUT / "hangar_airlock_frame.glb")

    # 19. Interlocking Sci-Fi Parting Blast Door Leaf (spans z in [-0.90, 0.0], y in [0.06, 2.60])
    leaf = FreeCADAssembly("hangar_airlock_leaf", "hangar_industrial")
    panel_body = make_centered_box(0.14, 2.54, 0.86, 0.0, 1.33, -0.46)
    win_cut = make_centered_box(0.24, 0.52, 0.22, 0.0, 1.76, -0.44)
    leaf.add(panel_body.cut(win_cut), "stripe", 0.015)
    leaf.add(make_centered_box(0.04, 0.50, 0.20, 0.0, 1.76, -0.44), "glass", 0.01)
    leaf.add(make_centered_box(0.16, 0.22, 0.78, 0.0, 1.16, -0.46), "paint", 0.012)
    # Interlocking beveled center seal & copper locking cylinders along z = -0.03..0.0
    leaf.add(make_centered_box(0.15, 2.54, 0.06, 0.0, 1.33, -0.03), "seam", 0.012)
    for ly in (0.68, 1.36, 2.04):
        leaf.add(make_cyl_z(0.030, 0.28, 0.065, ly, -0.32), "copper", 0.01)
        leaf.add(make_centered_box(0.16, 0.14, 0.06, 0.0, ly, -0.01), "steel", 0.01)
    leaf.export_glb(GROUND_OUT / "hangar_airlock_leaf.glb")

    print("Built all 19 humanoid android, jetpack, suction, tool-belt, benches, gun mount, airlock & patch .glb assets!")


def main() -> None:
    print("Running FreeCAD", App.Version()[:3], "v1.0.26 asset builder...")
    build_kharon_marine_radar()
    build_thalassa_thruster_pod()
    build_kharon_boss_harness()
    build_humanoid_crew_kit()
    print("All 18 v1.0.26 FreeCAD .glb assets built successfully!")


if __name__ == "__main__":
    main()
