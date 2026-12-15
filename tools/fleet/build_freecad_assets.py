"""FreeCAD 26.3 parametric B-rep solid builder for Cosmic Conflict v1.0.22.

Run with FreeCAD 26.3's bundled Python:
  "C:\\Users\\lakdu\\AppData\\Local\\Programs\\FreeCAD 26.3\\bin\\python.exe" tools/fleet/build_freecad_assets.py

Generates original, high-detail CAD solid models exported as single-surface glTF 2.0 (.glb)
meshes compatible with FleetArt.mesh_for(...) and hull_finish.gdshaderinc:
  1. current_dev/assets/fleet/titan.glb                (Aurora-Starfury-inspired X-wing heavy gunship)
  2. current_dev/assets/fleet/intro_cruiser.glb        (Ben-Hur-inspired industrial command cruiser/destroyer)
  3. current_dev/assets/ground/hangar_crane_trolley.glb (Detailed overhead hoist trolley & spreader)
  4. current_dev/assets/ground/hangar_scissor_lift.glb  (Detailed pantograph hydraulic scissor lift)
  5. current_dev/assets/ground/hangar_tracked_robot.glb (Detailed tracked industrial welding robot)
  6. current_dev/assets/ground/hangar_humanoid_bot.glb  (Detailed bipedal humanoid repair robot)
  7. current_dev/assets/ground/astra_promenade_dome.glb (Curved observation dome for Completion Sequence)

Coordinate convention directly in Godot / glTF space:
  +X = Starboard (right)
  +Y = Up (dorsal)
  -Z = Bow / Forward
  +Z = Stern / Aft (engine exhausts)
"""

from __future__ import annotations

import FreeCAD as App
from FreeCAD import Base, Rotation, Vector
import MeshPart
import Part
import json
import math
import struct
from pathlib import Path as FsPath

ROOT = FsPath(__file__).resolve().parents[2]
FLEET_OUT = ROOT / "current_dev" / "assets" / "fleet"
GROUND_OUT = ROOT / "current_dev" / "assets" / "ground"

LIVERIES = {
    "titan_gunmetal": ("566d83", "e79143", "6fe7ff", "1b3645"),
    "cruiser_naval": ("6d8092", "de8d3c", "8cf4ff", "153a4c"),
    "industrial_yellow": ("d69234", "455c6b", "7ceeff", "1a3c4d"),
    "robotics_alloy": ("5c7485", "eba03f", "76f2ff", "16394a"),
    "promenade_ivory": ("cfd8de", "d99a4e", "9ef6ff", "1e485c"),
}
COMMON = {
    "frame": "36434c",
    "seam": "1e2933",
    "steel": "8a99a1",
    "ceramic": "ece6d4",
    "copper": "b88453",
    "red": "ff5e4d",
    "green": "7ef5b0",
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
    box = Part.makeBox(sx, sy, sz, Vector(cx - sx * 0.5, cy - sy * 0.5, cz - sz * 0.5))
    return box


def make_cyl_z(radius: float, length: float, cx: float = 0.0, cy: float = 0.0, z_start: float = 0.0) -> Part.Shape:
    return Part.makeCylinder(radius, length, Vector(cx, cy, z_start), Vector(0, 0, 1))


def make_cone_z(r1: float, r2: float, length: float, cx: float = 0.0, cy: float = 0.0, z_start: float = 0.0) -> Part.Shape:
    return Part.makeCone(r1, r2, length, Vector(cx, cy, z_start), Vector(0, 0, 1))


def make_cyl_between(p1: tuple[float, float, float], p2: tuple[float, float, float], radius: float) -> Part.Shape:
    v1 = Vector(*p1)
    v2 = Vector(*p2)
    diff = v2.sub(v1)
    length = diff.Length
    if length < 1e-4:
        return Part.makeSphere(radius, v1)
    return Part.makeCylinder(radius, length, v1, diff)


def make_loft_sections(sections_pts: list[list[tuple[float, float, float]]], solid: bool = True, ruled: bool = True) -> Part.Shape:
    wires = []
    for pts in sections_pts:
        closed = list(pts) + [pts[0]]
        wires.append(Part.makePolygon([Vector(*p) for p in closed]))
    return Part.makeLoft(wires, solid, ruled)


def transform_shape(shape: Part.Shape, pos: tuple[float, float, float] = (0, 0, 0), rot_xyz_deg: tuple[float, float, float] = (0, 0, 0)) -> Part.Shape:
    s = shape.copy()
    rx, ry, rz = rot_xyz_deg
    if abs(rx) > 1e-5:
        s.rotate(Vector(0, 0, 0), Vector(1, 0, 0), rx)
    if abs(ry) > 1e-5:
        s.rotate(Vector(0, 0, 0), Vector(0, 1, 0), ry)
    if abs(rz) > 1e-5:
        s.rotate(Vector(0, 0, 0), Vector(0, 0, 1), rz)
    if any(abs(c) > 1e-5 for c in pos):
        s.translate(Vector(*pos))
    return s


class FreeCADAssembly:
    def __init__(self, name: str, livery: str):
        self.name = name
        self.palette = dict(COMMON, **dict(zip(("paint", "stripe", "light", "glass"), LIVERIES[livery])))
        self.palette["jet"] = self.palette["light"]
        self.parts: list[tuple[Part.Shape, str, float, tuple[float, float] | None]] = []

    def add(
        self,
        shape: Part.Shape,
        finish: str = "paint",
        lin_deflect: float = 0.06,
        jet_center: tuple[float, float] | None = None,
    ) -> None:
        self.parts.append((shape, finish, lin_deflect, jet_center))

    def add_mirrored_x(
        self,
        shape: Part.Shape,
        finish: str = "paint",
        lin_deflect: float = 0.06,
        jet_center: tuple[float, float] | None = None,
    ) -> None:
        self.add(shape, finish, lin_deflect, jet_center)
        mirror_mat = Base.Matrix()
        mirror_mat.scale(-1.0, 1.0, 1.0)
        mirrored = shape.transformGeometry(mirror_mat)
        mirrored.reverse()
        m_jet = (-jet_center[0], jet_center[1]) if jet_center is not None else None
        self.add(mirrored, finish, lin_deflect, m_jet)

    def export_glb(self, out_path: FsPath) -> tuple[int, int]:
        out_positions: list[tuple[float, float, float]] = []
        out_normals: list[tuple[float, float, float]] = []
        out_uvs: list[tuple[float, float]] = []
        out_colors: list[tuple[float, float, float, float]] = []
        out_indices: list[int] = []

        for shape, finish, lin_deflect, jet_center in self.parts:
            mesh = MeshPart.meshFromShape(
                Shape=shape,
                LinearDeflection=lin_deflect,
                AngularDeflection=0.26,
                Relative=False,
            )
            pts = mesh.Points
            facets = mesh.Facets
            u_val = FINISH[finish]
            col_rgb = linear_rgb(self.palette[finish])
            rgba = (col_rgb[0], col_rgb[1], col_rgb[2], 1.0)

            for facet in facets:
                p_idx = facet.PointIndices
                p0 = pts[p_idx[0]]
                p1 = pts[p_idx[1]]
                p2 = pts[p_idx[2]]
                v0 = (float(p0.x), float(p0.y), float(p0.z))
                v1 = (float(p1.x), float(p1.y), float(p1.z))
                v2 = (float(p2.x), float(p2.y), float(p2.z))
                nx, ny, nz = facet.Normal
                n_len = math.sqrt(nx * nx + ny * ny + nz * nz)
                if n_len < 1e-8:
                    continue
                nrm = (float(nx / n_len), float(ny / n_len), float(nz / n_len))

                base_idx = len(out_positions)
                for vx, vy, vz in (v0, v1, v2):
                    out_positions.append((vx, vy, vz))
                    out_normals.append(nrm)
                    v_coord = 0.0
                    if finish == "jet" and jet_center is not None:
                        dx = vx - jet_center[0]
                        dy = vy - jet_center[1]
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

        chunks = [pos_bytes, nrm_bytes, uv_bytes, col_bytes, idx_bytes]
        offsets = []
        bin_blob = bytearray()
        for ch in chunks:
            while len(bin_blob) % 4 != 0:
                bin_blob.append(0)
            offsets.append((len(bin_blob), len(ch)))
            bin_blob.extend(ch)
        while len(bin_blob) % 4 != 0:
            bin_blob.append(0)

        v_count = len(out_positions)
        i_count = len(out_indices)
        gltf = {
            "asset": {"version": "2.0", "generator": "FreeCAD 26.3 Cosmic Conflict Builder"},
            "scene": 0,
            "scenes": [{"name": self.name, "nodes": [0]}],
            "nodes": [{"name": self.name, "mesh": 0}],
            "meshes": [
                {
                    "name": self.name,
                    "primitives": [
                        {
                            "attributes": {
                                "POSITION": 0,
                                "NORMAL": 1,
                                "TEXCOORD_0": 2,
                                "COLOR_0": 3,
                            },
                            "indices": 4,
                            "mode": 4,
                        }
                    ],
                }
            ],
            "buffers": [{"byteLength": len(bin_blob)}],
            "bufferViews": [
                {"buffer": 0, "byteOffset": offsets[0][0], "byteLength": offsets[0][1], "target": 34962},
                {"buffer": 0, "byteOffset": offsets[1][0], "byteLength": offsets[1][1], "target": 34962},
                {"buffer": 0, "byteOffset": offsets[2][0], "byteLength": offsets[2][1], "target": 34962},
                {"buffer": 0, "byteOffset": offsets[3][0], "byteLength": offsets[3][1], "target": 34962},
                {"buffer": 0, "byteOffset": offsets[4][0], "byteLength": offsets[4][1], "target": 34963},
            ],
            "accessors": [
                {
                    "bufferView": 0,
                    "componentType": 5126,
                    "count": v_count,
                    "type": "VEC3",
                    "min": pos_min,
                    "max": pos_max,
                },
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
        header = struct.pack("<4sII", b"glTF", 2, total_len)
        json_chunk = struct.pack("<I4s", len(json_bytes), b"JSON") + json_bytes
        bin_chunk = struct.pack("<I4s", len(bin_blob), b"BIN\x00") + bytes(bin_blob)

        out_path.parent.mkdir(parents=True, exist_ok=True)
        out_path.write_bytes(header + json_chunk + bin_chunk)
        return v_count, i_count // 3


def oct_section(cx: float, cy: float, z: float, rx: float, ry: float, bevel: float = 0.42) -> list[tuple[float, float, float]]:
    bx = rx * bevel
    by = ry * bevel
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


def build_aegis_titan() -> None:
    """Aurora-Starfury-inspired Newtonian X-wing heavy superiority gunship."""
    asm = FreeCADAssembly("titan", "titan_gunmetal")

    # 1. Central octagonal armored command fuselage pod (-Z forward sloping nose, +Z aft)
    hull_loft = make_loft_sections(
        [
            oct_section(0.0, -0.22, -4.35, 0.54, 0.36, 0.46),
            oct_section(0.0, 0.02, -3.15, 0.94, 0.62, 0.46),
            oct_section(0.0, 0.18, -1.20, 1.18, 0.96, 0.44),
            oct_section(0.0, 0.16, 1.45, 1.12, 0.95, 0.44),
            oct_section(0.0, 0.12, 3.05, 0.78, 0.72, 0.46),
        ]
    )
    asm.add(hull_loft, "paint", 0.05)

    # Dorsal armored spine aft of the elevated Starfury canopy + ceramic nose heat shield
    spine = make_loft_sections(
        [
            oct_section(0.0, 1.12, -1.65, 0.52, 0.32, 0.5),
            oct_section(0.0, 1.22, -0.40, 0.48, 0.34, 0.5),
            oct_section(0.0, 1.08, 1.85, 0.38, 0.28, 0.5),
            oct_section(0.0, 0.76, 2.95, 0.24, 0.18, 0.5),
        ]
    )
    asm.add(spine, "stripe", 0.05)
    nose_cap = make_loft_sections(
        [
            oct_section(0.0, -0.32, -4.68, 0.32, 0.20, 0.5),
            oct_section(0.0, -0.22, -4.28, 0.54, 0.34, 0.5),
        ]
    )
    asm.add(nose_cap, "ceramic", 0.04)

    # Aft central auxiliary reactor core & docking ring
    asm.add(make_cyl_z(0.58, 0.55, 0.0, 0.12, 3.00), "steel", 0.04)
    asm.add(make_cone_z(0.52, 0.36, 0.32, 0.0, 0.12, 3.52), "frame", 0.04)
    asm.add(make_cyl_z(0.32, 0.06, 0.0, 0.12, 3.82), "jet", 0.04, jet_center=(0.0, 0.12))

    # 2. Elevated Faceted Multi-Pane Starfury Observation Canopy (matching interior cockpit & clear forward sightline!)
    canopy_glass = make_loft_sections(
        [
            oct_section(0.0, 0.72, -3.75, 0.46, 0.32, 0.48),
            oct_section(0.0, 1.06, -2.85, 0.80, 0.56, 0.48),
            oct_section(0.0, 1.14, -1.75, 0.84, 0.54, 0.48),
        ]
    )
    asm.add(canopy_glass, "glass", 0.04)

    # Exterior octagonal canopy mullions / armored struts framing the forward & upper panes
    canopy_arch_front = [
        (-0.46, 0.44, -3.72),
        (-0.62, 0.78, -3.60),
        (-0.34, 1.06, -3.48),
        (0.0, 1.12, -3.45),
        (0.34, 1.06, -3.48),
        (0.62, 0.78, -3.60),
        (0.46, 0.44, -3.72),
    ]
    canopy_arch_mid = [
        (-0.76, 0.58, -2.85),
        (-0.84, 1.08, -2.80),
        (-0.44, 1.58, -2.72),
        (0.0, 1.65, -2.68),
        (0.44, 1.58, -2.72),
        (0.84, 1.08, -2.80),
        (0.76, 0.58, -2.85),
    ]
    canopy_arch_aft = [
        (-0.80, 0.68, -1.75),
        (-0.88, 1.16, -1.75),
        (-0.46, 1.64, -1.75),
        (0.0, 1.70, -1.75),
        (0.46, 1.64, -1.75),
        (0.88, 1.16, -1.75),
        (0.80, 0.68, -1.75),
    ]
    for ring_pts in (canopy_arch_front, canopy_arch_mid, canopy_arch_aft):
        for i in range(len(ring_pts) - 1):
            asm.add(make_cyl_between(ring_pts[i], ring_pts[i + 1], 0.055), "frame", 0.03)
    for idx in (0, 1, 2, 4, 5, 6):
        asm.add(make_cyl_between(canopy_arch_front[idx], canopy_arch_mid[idx], 0.052), "frame", 0.03)
        asm.add(make_cyl_between(canopy_arch_mid[idx], canopy_arch_aft[idx], 0.052), "frame", 0.03)

    # Chin twin pulse cannon pods under the forward cockpit cheeks
    chin_pod = make_cyl_z(0.20, 1.65, 0.82, -0.36, -3.75)
    chin_shroud = make_centered_box(0.46, 0.38, 1.35, 0.82, -0.36, -2.95)
    asm.add_mirrored_x(chin_pod, "steel", 0.04)
    asm.add_mirrored_x(chin_shroud, "frame", 0.04)

    # 3. Four Swept X-Configured Outrigger Wing-Pylons + 4 Wingtip Cylindrical Thruster Nacelles
    # Starboard upper (+X, +Y) and starboard lower (+X, -Y), mirrored cleanly to port (-X)
    wing_configs = [
        {"y_root": 0.48, "y_tip": 1.88, "sign_y": 1.0},
        {"y_root": -0.26, "y_tip": -1.62, "sign_y": -1.0},
    ]
    for wc in wing_configs:
        yr = wc["y_root"]
        yt = wc["y_tip"]
        sy = wc["sign_y"]

        # Main swept structural X-wing pylon with CSG lightening cutouts!
        pylon_raw = make_loft_sections(
            [
                [
                    (0.92, yr + 0.22 * sy, -1.55),
                    (0.92, yr - 0.20 * sy, -1.55),
                    (0.92, yr - 0.24 * sy, 1.95),
                    (0.92, yr + 0.24 * sy, 1.95),
                ],
                [
                    (2.55, (yr + yt) * 0.5 + 0.19 * sy, -0.95),
                    (2.55, (yr + yt) * 0.5 - 0.19 * sy, -0.95),
                    (2.55, (yr + yt) * 0.5 - 0.21 * sy, 2.25),
                    (2.55, (yr + yt) * 0.5 + 0.21 * sy, 2.25),
                ],
                [
                    (4.05, yt + 0.16 * sy, -0.45),
                    (4.05, yt - 0.16 * sy, -0.45),
                    (4.05, yt - 0.18 * sy, 2.45),
                    (4.05, yt + 0.18 * sy, 2.45),
                ],
            ]
        )
        # Cut two industrial truss lightening pockets through the wing web via FreeCAD CSG!
        pocket1 = transform_shape(make_centered_box(0.72, 1.8, 0.62), (1.85, (yr + yt) * 0.38, 0.45), (0, 0, sy * 24.0))
        pocket2 = transform_shape(make_centered_box(0.68, 1.8, 0.58), (3.05, (yr + yt) * 0.72, 0.92), (0, 0, sy * 24.0))
        pylon_cut = pylon_raw.cut(pocket1).cut(pocket2)
        asm.add_mirrored_x(pylon_cut, "paint", 0.05)

        # Leading-edge amber squadron stripe & mid-wing radiator louver bank
        le_stripe = make_loft_sections(
            [
                [(1.02, yr + 0.08, -1.62), (1.02, yr - 0.08, -1.62), (1.02, yr - 0.08, -1.22), (1.02, yr + 0.08, -1.22)],
                [(3.95, yt + 0.07, -0.52), (3.95, yt - 0.07, -0.52), (3.95, yt - 0.07, -0.18), (3.95, yt + 0.07, -0.18)],
            ]
        )
        asm.add_mirrored_x(le_stripe, "stripe", 0.05)

        for r_idx in range(4):
            z_fin = -0.15 + r_idx * 0.52
            fin = transform_shape(
                make_centered_box(1.95, 0.06, 0.22),
                (2.45, (yr + yt) * 0.5 + 0.22 * sy, z_fin),
                (0, 0, sy * 23.5),
            )
            asm.add_mirrored_x(fin, "seam", 0.05)

        # Diagonal hydraulic torque-brace tube & copper fuel line along each X-pylon
        asm.add_mirrored_x(make_cyl_between((0.95, yr - 0.35 * sy, 0.15), (3.95, yt - 0.22 * sy, 0.95), 0.11), "steel", 0.04)
        asm.add_mirrored_x(make_cyl_between((1.05, yr + 0.12 * sy, 1.65), (4.05, yt + 0.08 * sy, 2.15), 0.065), "copper", 0.04)

        # Massive Wingtip Gimbaled Cylindrical Fusion Thruster Pod (extending forward beside cockpit!)
        nx = 4.32
        ny = yt
        nacelle_main = make_cyl_z(0.68, 6.25, nx, ny, -3.45)
        asm.add_mirrored_x(nacelle_main, "paint", 0.05)

        # Forward armored retro-thruster intake cowling & reaction control vents
        fwd_cowl = make_cone_z(0.46, 0.70, 0.85, nx, ny, -4.30)
        asm.add_mirrored_x(fwd_cowl, "frame", 0.04)
        fwd_retro = make_cyl_z(0.34, 0.08, nx, ny, -4.36)
        asm.add_mirrored_x(fwd_retro, "steel", 0.04)

        # Circumferential heat-sink collar rings & gimbal trunnion drum
        for z_ring in (-2.65, -1.15, 0.35, 1.85):
            collar = make_cyl_z(0.74, 0.22, nx, ny, z_ring)
            asm.add_mirrored_x(collar, "frame" if z_ring < 0.5 else "steel", 0.04)
        asm.add_mirrored_x(make_cyl_z(0.75, 0.38, nx, ny, -0.35), "stripe", 0.04)

        # 4 copper RCS Vernier thruster nozzles around forward & aft pod collars
        for ang_deg in (45, 135, 225, 315):
            ang = math.radians(ang_deg)
            rx_p = nx + math.cos(ang) * 0.72
            ry_p = ny + math.sin(ang) * 0.72
            rcs = make_centered_box(0.16, 0.16, 0.28, rx_p, ry_p, -3.10)
            asm.add_mirrored_x(rcs, "copper", 0.03)

        # Aft flared magnetic-confinement bell nozzle + glowing plasma jet disc
        aft_bell = make_cone_z(0.66, 0.82, 0.88, nx, ny, 2.80)
        asm.add_mirrored_x(aft_bell, "frame", 0.04)
        aft_inner = make_cone_z(0.60, 0.48, 0.35, nx, ny, 3.45)
        asm.add_mirrored_x(aft_inner, "steel", 0.04)
        jet_disc = make_cyl_z(0.54, 0.07, nx, ny, 3.66)
        asm.add_mirrored_x(jet_disc, "jet", 0.04, jet_center=(nx, ny))

        # Outboard navigation lights (green on starboard +X, red on port -X)
        nav_stbd = make_centered_box(0.14, 0.18, 0.48, nx + 0.72, ny, -0.20)
        nav_port = make_centered_box(0.14, 0.18, 0.48, -(nx + 0.72), ny, -0.20)
        asm.add(nav_stbd, "green", 0.03)
        asm.add(nav_port, "red", 0.03)

    v_cnt, f_cnt = asm.export_glb(FLEET_OUT / "titan.glb")
    print(f"Built titan.glb: {v_cnt} verts, {f_cnt} tris")


def build_intro_cruiser() -> None:
    """EAS Ben-Hur / Earth-fleet inspired heavy industrial modular command cruiser-destroyer."""
    asm = FreeCADAssembly("intro_cruiser", "cruiser_naval")

    # 1. Armored Hammerhead / Chiseled Slab-Sided Forward Prow (z = -18.0 to -6.5)
    prow_raw = make_loft_sections(
        [
            oct_section(0.0, 0.0, -18.2, 2.45, 2.85, 0.62),
            oct_section(0.0, 0.1, -14.8, 3.85, 3.55, 0.60),
            oct_section(0.0, 0.15, -9.8, 4.35, 3.65, 0.58),
            oct_section(0.0, 0.10, -6.2, 3.60, 3.15, 0.56),
        ]
    )
    # Recessed forward flight/launch bay cut into the bow face!
    bay_cut = make_centered_box(2.90, 1.55, 3.80, 0.0, -0.35, -17.1)
    prow = prow_raw.cut(bay_cut)
    asm.add(prow, "paint", 0.14)

    # Illuminated interior launch bay deck & glowing landing guide strips
    asm.add(make_centered_box(2.75, 0.18, 3.20, 0.0, -1.05, -16.8), "frame", 0.10)
    asm.add_mirrored_x(make_centered_box(0.18, 0.08, 2.95, 0.85, -0.94, -16.8), "light", 0.08)

    # Bold Earth-fleet diagonal/vertical hull stripes & armored cheek sponsons
    asm.add_mirrored_x(make_centered_box(0.42, 3.25, 2.65, 4.18, 0.12, -11.8), "stripe", 0.10)
    asm.add_mirrored_x(make_centered_box(1.45, 1.35, 5.60, 4.65, -0.65, -11.5), "frame", 0.12)
    # Forward heavy twin railgun / plasma batteries in cheek casemates
    for barrel_y in (-0.42, -0.88):
        asm.add_mirrored_x(make_cyl_z(0.22, 3.80, 4.75, barrel_y, -17.2), "steel", 0.08)

    # Forward long-range phased-array sensor booms protruding from bow corners
    asm.add_mirrored_x(make_cone_z(0.06, 0.24, 3.60, 2.05, 1.95, -21.6), "steel", 0.06)
    asm.add_mirrored_x(make_centered_box(0.16, 0.16, 0.22, 2.05, 1.95, -21.65), "light", 0.05)

    # Elevated Armored Command Bridge & CIC Superstructure Tower
    bridge_base = make_loft_sections(
        [
            oct_section(0.0, 3.65, -13.2, 1.85, 0.85, 0.65),
            oct_section(0.0, 4.85, -11.4, 2.35, 1.05, 0.65),
            oct_section(0.0, 4.75, -8.2, 1.95, 0.95, 0.65),
        ]
    )
    asm.add(bridge_base, "paint", 0.10)
    asm.add(make_centered_box(3.35, 0.42, 0.55, 0.0, 5.15, -12.35), "glass", 0.06)
    asm.add(make_centered_box(3.55, 0.18, 0.72, 0.0, 5.45, -12.28), "frame", 0.06)
    # Rotating-style dorsal radar crossbar & comms mast atop the CIC
    asm.add(make_cyl_between((0.0, 5.55, -10.4), (0.0, 7.35, -10.1), 0.18), "steel", 0.06)
    asm.add(make_centered_box(4.20, 0.28, 0.42, 0.0, 7.35, -10.1), "ceramic", 0.06)

    # 2. Industrial Midships Structural Truss Spine, Crew Tube & Radiator Wings (z = -6.5 to +6.8)
    asm.add(make_cyl_z(1.85, 13.8, 0.0, 0.0, -6.6), "frame", 0.12)
    # 4 heavy longitudinal box girders + cross-bracing rings
    for gx, gy in ((2.65, 2.15), (2.65, -2.15)):
        asm.add_mirrored_x(make_centered_box(0.48, 0.48, 13.6, gx, gy, 0.2), "steel", 0.10)
    for z_ring in (-4.8, -1.6, 1.6, 4.8):
        ring_frame = make_centered_box(5.85, 4.85, 0.52, 0.0, 0.0, z_ring).cut(
            make_centered_box(4.65, 3.65, 0.80, 0.0, 0.0, z_ring)
        )
        asm.add(ring_frame, "frame", 0.10)

    # Cantilevered lateral VLS missile/cargo pods & tall industrial heat-radiator vanes
    for pod_z in (-3.2, 2.8):
        asm.add_mirrored_x(make_centered_box(3.80, 1.95, 3.90, 4.35, 0.0, pod_z), "paint", 0.10)
        asm.add_mirrored_x(make_centered_box(3.92, 0.38, 3.98, 4.35, 0.0, pod_z), "stripe", 0.10)
        # Dorsal & ventral radiator fin arrays
        for fin_i in range(4):
            fz = pod_z - 1.35 + fin_i * 0.90
            asm.add_mirrored_x(make_centered_box(2.60, 3.40, 0.14, 5.15, 2.55, fz), "seam", 0.08)
            asm.add_mirrored_x(make_centered_box(2.60, 3.10, 0.14, 5.15, -2.45, fz), "seam", 0.08)

    # Dorsal & ventral twin-barrel defense turrets
    for tz in (-14.2, -2.0, 4.2):
        for ty_sign in (1.0, -1.0):
            if tz < -10.0 and ty_sign > 0:
                continue
            ty = (3.55 if tz < -10.0 else 2.65) * ty_sign
            asm.add(make_cyl_between((0.0, ty, tz), (0.0, ty + 0.55 * ty_sign, tz), 0.78), "frame", 0.08)
            asm.add_mirrored_x(make_cyl_z(0.14, 1.85, 0.32, ty + 0.65 * ty_sign, tz - 1.95), "steel", 0.06)

    # 3. Massive Armored Engineering Block & Quad-Bell Fusion Drive (z = +6.8 to +18.2)
    eng_hull = make_loft_sections(
        [
            oct_section(0.0, 0.0, 6.6, 3.85, 3.25, 0.58),
            oct_section(0.0, 0.05, 10.5, 4.85, 3.95, 0.58),
            oct_section(0.0, 0.05, 15.6, 4.65, 3.80, 0.58),
        ]
    )
    asm.add(eng_hull, "paint", 0.14)
    asm.add_mirrored_x(make_centered_box(0.35, 3.45, 5.80, 4.78, 0.05, 12.2), "stripe", 0.10)
    # Copper coolant manifolds along reactor flanks
    for cy_off in (-1.35, 1.45):
        asm.add_mirrored_x(make_cyl_z(0.28, 7.6, 4.25, cy_off, 7.4), "copper", 0.08)

    # Navigation beacons on port/starboard stern quarters
    asm.add(make_centered_box(0.32, 0.55, 0.95, 4.92, 0.85, 14.5), "green", 0.06)
    asm.add(make_centered_box(0.32, 0.55, 0.95, -4.92, 0.85, 14.5), "red", 0.06)

    # Quad Flared Fusion Engine Nozzles (2x2 cluster at z = +15.5..+18.4)
    for ex in (1.95,):
        for ey in (1.42, -1.32):
            bell = make_cone_z(1.18, 1.56, 2.75, ex, ey, 15.5)
            liner = make_cone_z(1.08, 0.86, 0.95, ex, ey, 17.2)
            core = make_cyl_z(0.96, 0.12, ex, ey, 18.18)
            asm.add_mirrored_x(bell, "frame", 0.08)
            asm.add_mirrored_x(liner, "steel", 0.08)
            asm.add_mirrored_x(core, "jet", 0.08, jet_center=(ex, ey))

    v_cnt, f_cnt = asm.export_glb(FLEET_OUT / "intro_cruiser.glb")
    print(f"Built intro_cruiser.glb: {v_cnt} verts, {f_cnt} tris")


def build_hangar_crane_trolley() -> None:
    """Detailed industrial hoist trolley + drum winch + 4-wheel bogie + spreader clamp."""
    asm = FreeCADAssembly("hangar_crane_trolley", "industrial_yellow")

    # Main structural carriage frame riding the twin bridge girders (z = ±1.35)
    asm.add_mirrored_x(make_centered_box(0.42, 0.95, 3.85, 2.35, 0.15, 0.0), "paint", 0.05)
    for z_beam in (-1.45, 1.45):
        asm.add(make_centered_box(5.10, 0.72, 0.46, 0.0, 0.22, z_beam), "paint", 0.05)
    # 4 flanged steel rail wheels + axle housings
    for wx in (1.85,):
        for wz in (-1.35, 1.35):
            wheel = transform_shape(Part.makeCylinder(0.42, 0.28, Vector(0, 0, -0.14), Vector(0, 0, 1)), (wx, -0.32, wz))
            asm.add_mirrored_x(wheel, "steel", 0.04)
            asm.add_mirrored_x(make_centered_box(0.55, 0.45, 0.42, wx, -0.18, wz), "frame", 0.04)

    # Twin ribbed cable winch drums + electric drive motor + gearbox
    for dz in (-0.58, 0.58):
        drum = transform_shape(Part.makeCylinder(0.48, 2.85, Vector(-1.42, 0, 0), Vector(1, 0, 0)), (0.0, 0.45, dz))
        asm.add(drum, "steel", 0.04)
    asm.add(make_centered_box(1.15, 0.88, 1.45, 2.05, 0.65, 0.0), "frame", 0.05)
    asm.add(transform_shape(Part.makeCylinder(0.38, 0.95, Vector(0, 0, 0), Vector(1, 0, 0)), (1.10, 0.68, -0.58)), "copper", 0.04)
    # Maintenance railed catwalk & amber strobe dome on top
    asm.add(make_centered_box(5.30, 0.10, 3.95, 0.0, 0.72, 0.0), "frame", 0.06)
    asm.add(Part.makeSphere(0.22, Vector(0.0, 1.05, 1.75)), "light", 0.04)

    v_cnt, f_cnt = asm.export_glb(GROUND_OUT / "hangar_crane_trolley.glb")
    print(f"Built hangar_crane_trolley.glb: {v_cnt} verts, {f_cnt} tris")


def build_hangar_scissor_lift() -> None:
    """Detailed hydraulic pantograph scissor-lift work platform."""
    asm = FreeCADAssembly("hangar_scissor_lift", "industrial_yellow")

    # Heavy wheeled base chassis (y = 0..0.48)
    asm.add(make_centered_box(2.55, 0.36, 4.35, 0.0, 0.26, 0.0), "frame", 0.05)
    asm.add_mirrored_x(make_centered_box(0.18, 0.24, 4.45, 1.24, 0.28, 0.0), "paint", 0.05)
    for wz in (-1.65, 1.65):
        wheel = transform_shape(Part.makeCylinder(0.28, 0.22, Vector(-0.11, 0, 0), Vector(1, 0, 0)), (1.36, 0.28, wz))
        asm.add_mirrored_x(wheel, "seam", 0.04)
        # Hydraulic leveling outrigger jacks
        asm.add_mirrored_x(make_cyl_between((1.32, 0.35, wz * 0.72), (1.58, 0.04, wz * 0.72), 0.07), "steel", 0.03)

    # Two-stage crossed pantograph scissor arms + chrome hydraulic lift cylinders
    tiers = [(0.42, 1.78), (1.78, 3.14)]
    for y0, y1 in tiers:
        for sx in (0.96,):
            asm.add_mirrored_x(make_cyl_between((sx, y0, -1.65), (sx, y1, 1.65), 0.085), "paint", 0.03)
            asm.add_mirrored_x(make_cyl_between((sx - 0.14, y0, 1.65), (sx - 0.14, y1, -1.65), 0.085), "paint", 0.03)
        # Crossed axle pins & hydraulic ram
        ym = (y0 + y1) * 0.5
        asm.add(make_cyl_between((-1.05, ym, 0.0), (1.05, ym, 0.0), 0.07), "steel", 0.03)
        asm.add_mirrored_x(make_cyl_between((0.52, y0 + 0.1, -1.10), (0.52, ym + 0.22, 0.35), 0.10), "copper", 0.03)
        asm.add_mirrored_x(make_cyl_between((0.52, ym - 0.05, -0.25), (0.52, y1 - 0.08, 0.95), 0.065), "steel", 0.03)

    # Upper railed work deck (y = 3.18..4.35) + operator console + tool cabinet
    asm.add(make_centered_box(2.65, 0.18, 4.65, 0.0, 3.22, 0.0), "frame", 0.05)
    asm.add_mirrored_x(make_centered_box(0.08, 0.22, 4.65, 1.29, 3.40, 0.0), "paint", 0.05)
    # Tubular safety guardrails
    for post_z in (-2.22, -0.75, 0.75, 2.22):
        asm.add_mirrored_x(make_cyl_between((1.26, 3.32, post_z), (1.26, 4.32, post_z), 0.042), "paint", 0.03)
    for rail_y in (3.82, 4.30):
        asm.add_mirrored_x(make_cyl_between((1.26, rail_y, -2.22), (1.26, rail_y, 2.22), 0.042), "paint", 0.03)
        asm.add(make_cyl_between((-1.26, rail_y, -2.22), (1.26, rail_y, -2.22), 0.042), "paint", 0.03)
        asm.add(make_cyl_between((-1.26, rail_y, 2.22), (1.26, rail_y, 2.22), 0.042), "paint", 0.03)

    # Operator control box + glowing diagnostic screen + red tool chest
    asm.add(make_centered_box(0.58, 0.42, 0.38, 0.82, 4.18, -2.05), "frame", 0.04)
    asm.add(make_centered_box(0.44, 0.06, 0.24, 0.82, 4.40, -2.05), "light", 0.03)
    asm.add(make_centered_box(0.95, 0.52, 0.56, -0.58, 3.56, 1.65), "copper", 0.04)

    v_cnt, f_cnt = asm.export_glb(GROUND_OUT / "hangar_scissor_lift.glb")
    print(f"Built hangar_scissor_lift.glb: {v_cnt} verts, {f_cnt} tris")


def build_hangar_tracked_robot() -> None:
    """Detailed tracked chassis base for the articulated hangar welding robots."""
    asm = FreeCADAssembly("hangar_tracked_robot", "robotics_alloy")

    # Central armored lower hull & battery pack
    asm.add(make_centered_box(1.48, 0.56, 2.45, 0.0, 0.44, 0.0), "paint", 0.04)
    asm.add(make_centered_box(1.26, 0.22, 1.95, 0.0, 0.78, 0.05), "stripe", 0.04)
    # Slewing bearing ring
    asm.add(Part.makeCylinder(0.58, 0.16, Vector(0, 0.86, 0.05), Vector(0, 1, 0)), "steel", 0.04)

    # Detailed twin caterpillar track pods with 5 bogie wheels + drive sprocket + armored fender
    asm.add_mirrored_x(make_centered_box(0.42, 0.50, 2.75, 0.98, 0.32, 0.0), "seam", 0.04)
    asm.add_mirrored_x(make_centered_box(0.46, 0.10, 2.85, 0.98, 0.62, 0.0), "stripe", 0.04)
    for w_i in range(5):
        wz = -1.04 + w_i * 0.52
        wheel = transform_shape(Part.makeCylinder(0.22, 0.46, Vector(-0.23, 0, 0), Vector(1, 0, 0)), (0.98, 0.24, wz))
        asm.add_mirrored_x(wheel, "steel", 0.03)
    # Forward dual LED work-lamps + aft radiator grille & power reel
    asm.add_mirrored_x(make_centered_box(0.24, 0.14, 0.08, 0.46, 0.54, -1.24), "light", 0.03)
    asm.add(make_centered_box(0.92, 0.36, 0.18, 0.0, 0.48, 1.28), "copper", 0.04)

    v_cnt, f_cnt = asm.export_glb(GROUND_OUT / "hangar_tracked_robot.glb")
    print(f"Built hangar_tracked_robot.glb: {v_cnt} verts, {f_cnt} tris")


def build_hangar_humanoid_bot() -> None:
    """Detailed bipedal humanoid maintenance robot (~2.45m tall) for active ship repair."""
    asm = FreeCADAssembly("hangar_humanoid_bot", "robotics_alloy")

    # Magnetic clamp boots, ankle pistons, shins, knee actuators & thighs
    for side in (1.0,):
        hx = 0.30 * side
        # Boot
        asm.add_mirrored_x(make_centered_box(0.28, 0.16, 0.52, hx, 0.08, -0.08), "frame", 0.03)
        asm.add_mirrored_x(make_centered_box(0.30, 0.06, 0.22, hx, 0.03, -0.24), "stripe", 0.03)
        # Shin & hydraulic calf strut
        asm.add_mirrored_x(make_cyl_between((hx, 0.16, -0.02), (hx, 0.78, -0.06), 0.11), "paint", 0.03)
        asm.add_mirrored_x(make_cyl_between((hx, 0.18, 0.10), (hx, 0.72, 0.06), 0.045), "steel", 0.025)
        # Knee drum
        knee = transform_shape(Part.makeCylinder(0.13, 0.24, Vector(-0.12, 0, 0), Vector(1, 0, 0)), (hx, 0.80, -0.06))
        asm.add_mirrored_x(knee, "steel", 0.03)
        # Thigh
        asm.add_mirrored_x(make_cyl_between((hx, 0.82, -0.06), (hx, 1.38, 0.0), 0.13), "paint", 0.03)

    # Pelvis & waist actuator column
    asm.add(make_centered_box(0.76, 0.24, 0.38, 0.0, 1.44, 0.0), "frame", 0.03)
    asm.add(Part.makeCylinder(0.18, 0.22, Vector(0, 1.54, 0), Vector(0, 1, 0)), "steel", 0.03)

    # Armored industrial chest torso + dorsal fusion power pack + coolant coils
    chest = make_loft_sections(
        [
            oct_section(0.0, 1.76, -0.22, 0.42, 0.18, 0.55),
            oct_section(0.0, 1.98, 0.0, 0.54, 0.48, 0.55),
            oct_section(0.0, 2.02, 0.24, 0.46, 0.36, 0.55),
        ]
    )
    asm.add(chest, "paint", 0.035)
    asm.add(make_centered_box(0.68, 0.16, 0.48, 0.0, 2.12, -0.02), "stripe", 0.03)
    asm.add(make_centered_box(0.52, 0.58, 0.28, 0.0, 1.96, 0.32), "frame", 0.03)
    asm.add_mirrored_x(Part.makeCylinder(0.09, 0.46, Vector(0.16, 1.72, 0.38), Vector(0, 1, 0)), "copper", 0.025)

    # Articulated sensor head with glowing cyan visor & dual antenna ears
    asm.add(Part.makeCylinder(0.11, 0.16, Vector(0, 2.22, -0.02), Vector(0, 1, 0)), "steel", 0.025)
    asm.add(make_centered_box(0.34, 0.32, 0.36, 0.0, 2.46, -0.04), "paint", 0.03)
    asm.add(make_centered_box(0.30, 0.10, 0.06, 0.0, 2.48, -0.22), "light", 0.025)
    asm.add_mirrored_x(make_cyl_between((0.18, 2.52, 0.0), (0.22, 2.74, 0.04), 0.022), "steel", 0.02)

    # Shoulder pauldrons (arms will be animated in GDScript or posed working forward!)
    asm.add_mirrored_x(Part.makeSphere(0.17, Vector(0.60, 2.08, 0.0)), "stripe", 0.03)
    # Left arm posed holding diagnostic scanner pad forward (-Z)
    asm.add(make_cyl_between((-0.60, 2.06, 0.0), (-0.64, 1.66, -0.26), 0.095), "paint", 0.03)
    asm.add(Part.makeSphere(0.10, Vector(-0.64, 1.66, -0.26)), "steel", 0.025)
    asm.add(make_cyl_between((-0.64, 1.66, -0.26), (-0.42, 1.78, -0.68), 0.082), "frame", 0.03)
    asm.add(make_centered_box(0.32, 0.06, 0.26, -0.36, 1.82, -0.78), "light", 0.025)

    v_cnt, f_cnt = asm.export_glb(GROUND_OUT / "hangar_humanoid_bot.glb")
    print(f"Built hangar_humanoid_bot.glb: {v_cnt} verts, {f_cnt} tris")


def build_promenade_dome() -> None:
    """Curved sunlit Astra Observation Promenade & Memorial Gallery for Completion Sequence."""
    asm = FreeCADAssembly("astra_promenade_dome", "promenade_ivory")

    # Wide curved observation concourse deck (x = -34..+34, z = -28..+24)
    asm.add(make_centered_box(68.0, 1.2, 52.0, 0.0, -0.6, -2.0), "frame", 0.25)
    asm.add(make_centered_box(54.0, 0.16, 42.0, 0.0, 0.08, -2.0), "paint", 0.20)
    asm.add_mirrored_x(make_centered_box(0.45, 0.18, 40.0, 12.5, 0.10, -2.0), "stripe", 0.15)

    # Grand arched panoramic observation ribs spanning over the viewport to space (-Z)
    for rib_i in range(-4, 5):
        rx = rib_i * 6.8
        arch_pts = []
        for step in range(13):
            ang = math.pi * 0.5 * (step / 12.0)
            z_p = -24.0 + (1.0 - math.cos(ang)) * 22.0
            y_p = math.sin(ang) * 18.5
            arch_pts.append((rx, y_p, z_p))
        for s_i in range(len(arch_pts) - 1):
            asm.add(make_cyl_between(arch_pts[s_i], arch_pts[s_i + 1], 0.34), "steel", 0.08)

    # Horizontal window transoms across the curved dome
    for h_step in (2, 5, 8, 11):
        ang = math.pi * 0.5 * (h_step / 12.0)
        z_p = -24.0 + (1.0 - math.cos(ang)) * 22.0
        y_p = math.sin(ang) * 18.5
        asm.add(make_cyl_between((-27.5, y_p, z_p), (27.5, y_p, z_p), 0.22), "frame", 0.08)

    # Forward observation railing & illuminated memorial plinth in center
    asm.add(make_cyl_between((-26.0, 1.15, -21.5), (26.0, 1.15, -21.5), 0.08), "copper", 0.05)
    for p_i in range(-5, 6):
        px = p_i * 5.0
        asm.add(make_cyl_between((px, 0.1, -21.5), (px, 1.15, -21.5), 0.06), "steel", 0.04)

    # Central Astra Rescue Memorial Plinth & Twin-Ring Beacon
    asm.add(Part.makeCylinder(2.4, 0.45, Vector(0, 0.1, -12.0), Vector(0, 1, 0)), "frame", 0.08)
    asm.add(Part.makeCone(1.35, 0.85, 1.85, Vector(0, 0.55, -12.0), Vector(0, 1, 0)), "ceramic", 0.06)
    asm.add(Part.makeTorus(1.15, 0.09, Vector(0, 3.15, -12.0), Vector(0, 0, 1)), "copper", 0.05)
    asm.add(Part.makeSphere(0.42, Vector(0, 3.15, -12.0)), "light", 0.05)

    v_cnt, f_cnt = asm.export_glb(GROUND_OUT / "astra_promenade_dome.glb")
    print(f"Built astra_promenade_dome.glb: {v_cnt} verts, {f_cnt} tris")


def main() -> None:
    print("Running FreeCAD", App.Version()[:3], "asset builder...")
    build_aegis_titan()
    build_intro_cruiser()
    build_hangar_crane_trolley()
    build_hangar_scissor_lift()
    build_hangar_tracked_robot()
    build_hangar_humanoid_bot()
    build_promenade_dome()
    print("All 7 FreeCAD .glb assets built successfully!")


if __name__ == "__main__":
    main()
