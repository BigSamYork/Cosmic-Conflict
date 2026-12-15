"""Blender-free glTF 2.0 (.glb) generator for the expanded Astra Station Hangar.

Builds the massively enlarged Astra orbital docking ring (384 m diameter) and
410 m grand repair concourse + enclosed main hangar bay directly to
current_dev/assets/ground/astra_terminal.glb using pure Python + NumPy.

Coordinate convention matches build_fleet.py / Blender glTF export:
Blender (x, y, z) -> glTF/Godot (x, z, -y).
"""

from __future__ import annotations

import json
import math
import struct
from math import cos, pi, sin, tau
from pathlib import Path
import numpy as np

LIVERIES = {
    "patrol": ("89a8be", "f6b544", "9af6ff", "164255"),
}
COMMON = {
    "frame": "36434c",
    "seam": "202c36",
    "steel": "859499",
    "ceramic": "eee8d6",
    "copper": "b88453",
    "red": "ff6250",
    "green": "8af5b5",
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


def v_sub(a, b):
    return (a[0] - b[0], a[1] - b[1], a[2] - b[2])


def v_cross(a, b):
    return (a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0])


def v_norm(a):
    l = math.sqrt(a[0] * a[0] + a[1] * a[1] + a[2] * a[2])
    return (a[0] / l, a[1] / l, a[2] / l) if l > 1e-9 else (0.0, 0.0, 1.0)


class SkinBuilder:
    def __init__(self, name: str, livery: str):
        self.name = name
        self.palette = dict(COMMON, **dict(zip(("paint", "stripe", "light", "glass"), LIVERIES[livery])))
        self.palette["jet"] = self.palette["light"]
        self.vertices: list[tuple[float, float, float]] = []
        self.faces: list[tuple[int, ...]] = []
        self.finishes: list[str] = []
        self.smooth: list[bool] = []

    def face(self, ids: tuple[int, ...], finish: str, smooth: bool = True) -> None:
        self.faces.append(tuple(ids))
        self.finishes.append(finish)
        self.smooth.append(smooth)

    def rows(self, rows, finish: str, closed: bool = True, caps: bool = True, reverse: bool = False, smooth: bool = True) -> None:
        start = len(self.vertices)
        width = len(rows[0])
        for row in rows:
            self.vertices.extend(row)
        for i in range(len(rows) - 1):
            for j in range(width if closed else width - 1):
                a = start + i * width + j
                b = start + i * width + (j + 1) % width
                ids = (a, b, b + width, a + width)
                self.face(ids[::-1] if reverse else ids, finish, smooth)
        if caps and closed:
            front = list(range(start, start + width))
            back = [idx + (len(rows) - 1) * width for idx in front]
            self.face(tuple(front if reverse else front[::-1]), finish, False)
            self.face(tuple(back[::-1] if reverse else back), finish, False)

    def tube(self, points, radii, finish: str, sides: int = 10) -> None:
        pts = [tuple(p) for p in points]
        rows = []
        for i, p in enumerate(pts):
            axis = v_norm(v_sub(pts[min(i + 1, len(pts) - 1)], pts[max(i - 1, 0)]))
            seed = (1.0, 0.0, 0.0) if abs(axis[0]) < 0.85 else (0.0, 1.0, 0.0)
            a = v_norm(v_cross(axis, seed))
            b = v_cross(axis, a)
            row = []
            r = radii[i]
            for j in range(sides):
                ang = tau * j / sides
                ca, sa = cos(ang), sin(ang)
                row.append((
                    p[0] + r * (a[0] * ca + b[0] * sa),
                    p[1] + r * (a[1] * ca + b[1] * sa),
                    p[2] + r * (a[2] * ca + b[2] * sa),
                ))
            rows.append(row)
        self.rows(rows, finish)


def plate(s: SkinBuilder, at, size, finish: str, chamfer: float = 0.13) -> None:
    x, y, z = at
    w, d, h = size[0] * 0.5, size[1] * 0.5, size[2] * 0.5
    cut = min(w, d) * chamfer
    edge = min(cut, h * 0.32)
    ring = [
        (w - cut, d), (-w + cut, d), (-w, d - cut), (-w, -d + cut),
        (-w + cut, -d), (w - cut, -d), (w, -d + cut), (w, d - cut),
    ]
    s.rows(
        [
            [(x + a * scale, y + b * scale, z + level) for a, b in ring]
            for level, scale in [(-h, 0.94), (-h + edge, 1.0), (h - edge, 1.0), (h, 0.94)]
        ],
        finish,
        smooth=False,
    )


def pipe(s: SkinBuilder, points, radius: float, finish: str = "steel", n: int = 10) -> None:
    s.tube(points, [radius] * len(points), finish, n)


def grand_orbital_ring(s: SkinBuilder) -> None:
    """Massive 384 m diameter orbital docking ring around the forward drydock portal (Godot Z = +206..+242)."""
    def point(a: float, r: float, y: float):
        return (r * cos(a), y, 6.0 + r * sin(a))

    for i in range(48):
        a = i * tau / 48.0
        b = a + tau / 48.0 - 0.002
        profile = [
            (155.0, -204.0),
            (153.2, -210.0),
            (153.2, -234.0),
            (158.0, -241.0),
            (186.5, -241.0),
            (192.4, -233.5),
            (192.4, -210.0),
            (187.8, -203.0),
        ]
        s.rows(
            [[point(t, r, y) for r, y in profile] for t in [a, (a + b) * 0.5, b]],
            "paint" if i % 4 else "frame",
            smooth=False,
        )
        for r, finish, width in [
            (157.5, "light", 0.38),
            (163.0, "steel", 0.58),
            (185.0, "copper", 0.85),
            (190.2, "stripe", 0.75),
        ]:
            y = -241.4 if r < 187.0 else -237.5
            pipe(s, [point(a + 0.007, r, y), point((a + b) * 0.5, r, y), point(b - 0.007, r, y)], width, finish, 8)

        for j in range(4):
            t = a + (0.19 + j * 0.19) * (b - a)
            s.rows(
                [
                    [
                        point(t + offset, r, y)
                        for r, y in [(166.0, -241.1), (166.0, -242.6), (179.5, -243.0), (180.2, -241.1)]
                    ]
                    for offset in [-0.003, 0.003]
                ],
                "glass" if (i + j) % 5 else "light",
                smooth=False,
            )
        if i % 6 == 0:
            t = (a + b) * 0.5
            inner = min(92.0 / max(abs(cos(t)), 0.001), 44.0 / max(abs(sin(t)), 0.001))
            for offset in [-0.025, 0.025]:
                pipe(s, [point(t + offset, inner, -142.0), point(t + offset, 154.0, -212.0)], 1.65, "steel", 10)
            for j in range(6):
                a0, a1 = j / 6.0, (j + 1) / 6.0
                pipe(
                    s,
                    [
                        point(t - 0.025, inner + (154.0 - inner) * a0, -142.0 - 70.0 * a0),
                        point(t + 0.025, inner + (154.0 - inner) * a1, -142.0 - 70.0 * a1),
                    ],
                    0.68,
                    "copper",
                    8,
                )


def build_expanded_terminal() -> SkinBuilder:
    s = SkinBuilder("astra_terminal", "patrol")
    s.palette.update(paint="4b697b", steel="7b8d97", frame="263544", stripe="ce9d5c", glass="214c62")
    grand_orbital_ring(s)

    #1. Cavernous Enclosed Main Hangar Hall:
    #   Blender Y = -152 .. +148 -> Godot Z = +152 (portal) back to -148 (rear bulkhead) = 300 m enclosed hall!
    #   Width: X = -84 .. +84 (168 m internal span, outer armor ±94 m!)
    #   Height: Blender Z = -26 (floor) .. +42 (ceiling) -> 68 m tall cavern!
    for side in (-1, 1):
        # Outer main hangar side pressure walls (304 m long, 74 m tall)
        plate(s, (side * 90.0, -2.0, 8.0), (14.0, 304.0, 74.0), "frame")
        # Open-top forward drydock pier side walls extending from Y=-152 out to Y=-248 (Godot Z = +152..+248)
        plate(s, (side * 86.0, -200.0, -7.0), (12.0, 98.0, 42.0), "frame")

        # Main enclosed bay structural ribs, window galleries & overhead crane rails (18 bays at 16.5 m pitch)
        for j in range(18):
            y = -142.0 + 16.5 * j
            for height_z in (-14.0, 4.0, 22.0):
                plate(
                    s,
                    (side * 82.2, y, height_z),
                    (1.2, 15.0, 14.5),
                    "paint" if (j + int(height_z)) % 3 else "steel",
                )
                for slot in range(3):
                    plate(
                        s,
                        (side * 81.4, y + (slot - 1) * 3.1, height_z + 1.8),
                        (0.32, 1.5, 5.8),
                        "glass" if (j + slot) % 3 else "light",
                    )
            # Floor & ceiling modular deck plates
            for z_plane in (-25.6, 41.6):
                for x_plate in (15.0, 44.0, 70.0):
                    plate(
                        s,
                        (side * x_plate, y, z_plane),
                        (26.5, 15.8, 0.55),
                        "paint" if (j + int(x_plate)) % 3 else "frame",
                    )
            # Heavy arched rib columns rising up walls and across the 68 m ceiling
            pipe(
                s,
                [
                    (side * 81.2, y, -25.0),
                    (side * 81.2, y, 29.0),
                    (side * 71.0, y, 41.0),
                    (side * 38.0, y, 41.0),
                ],
                0.82,
                "copper" if j % 2 == 0 else "steel",
            )
            pipe(s, [(side * 80.2, y + 0.8, -21.0), (side * 80.2, y + 0.8, 26.0)], 0.24, "light", 8)
            # Three rows of overhead ceiling work-light strips (matching deck_reflection at x=26, 52, 74)
            for x_lamp in (26.0, 52.0, 74.0):
                plate(s, (side * x_lamp, y, 40.9), (0.65, 8.4, 0.85), "light")

        # Forward open-top drydock pier ribs & deck plates (Blender Y = -242 .. -156 -> Godot Z = +242 .. +156)
        for j in range(6):
            y = -240.0 + 16.5 * j
            for x_plate in (15.0, 44.0, 70.0):
                plate(s, (side * x_plate, y, -25.6), (26.5, 15.8, 0.55), "frame" if j % 2 else "paint")
            # Cantilevered drydock crane pylons along the outer pier walls (below y_godot = +14, wide open overhead!)
            pipe(
                s,
                [(side * 79.0, y, -25.0), (side * 79.0, y, 12.0), (side * 66.0, y, 15.0)],
                0.78,
                "steel",
            )
            plate(s, (side * 78.5, y, -6.0), (1.4, 13.5, 28.0), "paint" if j % 2 else "steel")
            plate(s, (side * 68.0, y, 14.6), (3.6, 5.2, 0.8), "light")

        # Continuous floor & roof slabs for main hall + floor slab for forward drydock concourse
        plate(s, (0.0, -50.0, -29.2), (176.0, 404.0, 6.5), "frame")
        plate(s, (0.0, -2.0, 45.2), (176.0, 304.0, 6.5), "frame")

        # 4 widened Active Repair Cradles & Drydock Platforms per side (8 total, aligned 1-to-1 with StationHangar.REPAIR_SLIPS)
        # Note: Blender Y = -Z_godot, Blender Z = +Y_godot; top deck surface sits at bh + 0.82
        repair_pads = [
            (38.5, -188.0, -9.62, 29.0, 36.0),
            (37.5, -136.0, -8.82, 29.0, 36.0),
            (38.5, -84.0, -8.02, 29.0, 36.0),
            (37.5, -34.0, -8.02, 29.0, 36.0),
        ]
        for bx, by, bh, bw, bl in repair_pads:
            plate(s, (side * bx, by, bh), (bw, bl, 1.25), "steel")
            plate(s, (side * bx, by, bh + 0.68), (bw - 1.6, bl - 1.6, 0.28), "frame")
            # Yellow/amber caution hazard stripes & recessed maintenance pit rim
            for edge in (-1, 1):
                pipe(
                    s,
                    [
                        (side * bx + edge * (bw * 0.46), by - bl * 0.45, bh + 0.88),
                        (side * bx + edge * (bw * 0.46), by + bl * 0.45, bh + 0.88),
                    ],
                    0.14,
                    "stripe" if edge < 0 else "light",
                    6,
                )
                for dz_leg in (-bl * 0.34, bl * 0.34):
                    pipe(
                        s,
                        [
                            (side * bx + edge * (bw * 0.38), by + dz_leg, -25.5),
                            (side * bx + edge * (bw * 0.38), by + dz_leg, bh - 0.4),
                        ],
                        0.48,
                        "steel",
                    )
            # Side catwalk gantry frame beside each repair pad
            cat_x = side * (bx + bw * 0.44)
            pipe(
                s,
                [(cat_x, by - bl * 0.42, bh + 0.8), (cat_x, by - bl * 0.42, bh + 7.5), (cat_x, by + bl * 0.42, bh + 7.5), (cat_x, by + bl * 0.42, bh + 0.8)],
                0.28,
                "copper",
                8,
            )

        # Aft Reserve Parking Platforms (widened so 16m escort gunships sit 100% inside with generous margin)
        for x_p, y_p, h_p in [(22.0, 45.0, -8.9), (38.0, 55.0, -8.9), (22.0, 72.0, 2.1), (38.0, 72.0, 2.1), (56.0, 98.0, -6.5), (56.0, 35.0, 6.5)]:
            plate(s, (side * x_p, y_p, h_p), (19.5, 28.5, 1.1), "steel")
            plate(s, (side * x_p, y_p, h_p + 0.56), (18.2, 27.0, 0.24), "frame")
            for edge in (-1, 1):
                pipe(s, [(side * x_p + edge * 8.6, y_p - 12.6, h_p + 0.74), (side * x_p + edge * 8.6, y_p + 12.6, h_p + 0.74)], 0.11, "light", 6)
                for z_s in (-8.5, 8.5):
                    pipe(s, [(side * x_p + edge * 7.2, y_p + z_s, -25.5), (side * x_p + edge * 7.2, y_p + z_s, h_p - 0.32)], 0.38, "steel")

        # Exterior solar arrays along the widened outer station flanks
        for j in range(8):
            x_sol = side * (104.0 + j * 7.5)
            plate(s, (x_sol, 8.0, -1.8), (6.4, 84.0, 0.95), "frame")
            for k in range(14):
                plate(s, (x_sol, -32.0 + k * 5.6, -1.2), (5.8, 4.8, 0.32), "glass")

        # 400-meter Illuminated Centerline Approach & Departure Runway Guide Apron!
        pipe(s, [(side * 12.5, -250.0, -25.2), (side * 12.5, 142.0, -25.2)], 0.42, "frame")
        for y_ap in range(-248, 142, 8):
            plate(
                s,
                (side * 12.5, float(y_ap), -24.6),
                (0.82, 3.6, 0.38),
                "light" if y_ap % 3 else "green",
            )

    # Rear Pressure Bulkhead &Blast Doors at Blender Y = +148 (Godot Z = -148)
    plate(s, (0.0, 148.0, 8.0), (172.0, 2.2, 70.0), "paint")
    for x_bd in (-18.0, 18.0):
        plate(s, (x_bd, 146.8, 4.0), (28.0, 1.1, 34.0), "frame")
        for z_rib in range(-10, 20, 4):
            plate(s, (x_bd, 146.0, float(z_rib)), (22.0, 0.5, 0.9), "steel")

    # Portal Arch Header at Blender Y = -152 (Godot Z = +152, high at Z_bl = +32..+44 so launch climb has 32 m clearance!)
    plate(s, (0.0, -152.0, 38.0), (174.0, 4.5, 12.0), "stripe")
    plate(s, (0.0, -154.2, 34.0), (160.0, 1.2, 1.4), "light")
    return s


def export_glb(skin: SkinBuilder, out_path: Path) -> None:
    """Triangulate polygons, compute exact normals & colors, map Blender->glTF coords, and write .glb."""
    colors_lut = {k: linear_rgb(v) for k, v in skin.palette.items()}
    verts_bl = np.asarray(skin.vertices, dtype=np.float32)
    # Map Blender (x, y, z) -> glTF/Godot (x, z, -y)
    verts_gltf = np.empty_like(verts_bl)
    verts_gltf[:, 0] = verts_bl[:, 0]
    verts_gltf[:, 1] = verts_bl[:, 2]
    verts_gltf[:, 2] = -verts_bl[:, 1]

    pos_list = []
    nrm_list = []
    uv_list = []
    col_list = []
    idx_list = []
    cursor = 0

    for poly, fin, is_smooth in zip(skin.faces, skin.finishes, skin.smooth):
        if len(poly) < 3:
            continue
        p_coords = verts_gltf[list(poly)]
        # Compute polygon normal in glTF space
        e1 = p_coords[1] - p_coords[0]
        e2 = p_coords[2] - p_coords[0]
        fn = np.cross(e1, e2)
        fn_len = float(np.linalg.norm(fn))
        if fn_len < 1e-9:
            continue
        fn = (fn / fn_len).astype(np.float32)

        n_v = len(poly)
        pos_list.append(p_coords)
        nrm_list.append(np.broadcast_to(fn, (n_v, 3)).copy())
        uv_val = np.array([FINISH[fin], 0.5], dtype=np.float32)
        uv_list.append(np.broadcast_to(uv_val, (n_v, 2)).copy())
        c_val = np.array(colors_lut[fin], dtype=np.float32)
        col_list.append(np.broadcast_to(c_val, (n_v, 3)).copy())

        for k in range(1, n_v - 1):
            idx_list.extend((cursor, cursor + k, cursor + k + 1))
        cursor += n_v

    positions = np.vstack(pos_list).astype(np.float32)
    normals = np.vstack(nrm_list).astype(np.float32)
    uvs = np.vstack(uv_list).astype(np.float32)
    colors = np.vstack(col_list).astype(np.float32)
    indices = np.asarray(idx_list, dtype=np.uint32)

    p_min = positions.min(axis=0).tolist()
    p_max = positions.max(axis=0).tolist()
    v_count = int(positions.shape[0])
    i_count = int(indices.shape[0])

    chunks_bin = [positions.tobytes(), normals.tobytes(), uvs.tobytes(), colors.tobytes(), indices.tobytes()]
    buffer_views = []
    offset = 0
    for b in chunks_bin:
        buffer_views.append({"buffer": 0, "byteOffset": offset, "byteLength": len(b)})
        offset += len(b)
    bin_blob = b"".join(chunks_bin)
    while len(bin_blob) % 4 != 0:
        bin_blob += b"\x00"

    gltf = {
        "asset": {"version": "2.0", "generator": "Cosmic Conflict Astra Hangar Builder"},
        "scene": 0,
        "scenes": [{"name": "Astra station", "nodes": [0]}],
        "nodes": [{"mesh": 0, "name": skin.name}],
        "materials": [
            {
                "doubleSided": True,
                "name": "Flight livery",
                "pbrMetallicRoughness": {"metallicFactor": 0, "roughnessFactor": 0.5},
            }
        ],
        "meshes": [
            {
                "name": skin.name,
                "primitives": [
                    {
                        "attributes": {"POSITION": 0, "NORMAL": 1, "TEXCOORD_0": 2, "COLOR_0": 3},
                        "indices": 4,
                        "material": 0,
                    }
                ],
            }
        ],
        "accessors": [
            {"bufferView": 0, "componentType": 5126, "count": v_count, "max": p_max, "min": p_min, "type": "VEC3"},
            {"bufferView": 1, "componentType": 5126, "count": v_count, "type": "VEC3"},
            {"bufferView": 2, "componentType": 5126, "count": v_count, "type": "VEC2"},
            {"bufferView": 3, "componentType": 5126, "count": v_count, "type": "VEC3"},
            {"bufferView": 4, "componentType": 5125, "count": i_count, "type": "SCALAR"},
        ],
        "bufferViews": buffer_views,
        "buffers": [{"byteLength": len(bin_blob)}],
    }

    json_bytes = json.dumps(gltf, separators=(",", ":")).encode("utf-8")
    while len(json_bytes) % 4 != 0:
        json_bytes += b" "

    total_len = 12 + 8 + len(json_bytes) + 8 + len(bin_blob)
    header = struct.pack("<III", 0x46546C67, 2, total_len)
    chunk0 = struct.pack("<II", len(json_bytes), 0x4E4F534A) + json_bytes
    chunk1 = struct.pack("<II", len(bin_blob), 0x004E4942) + bin_blob
    out_path.write_bytes(header + chunk0 + chunk1)
    print(f"Exported {out_path} | vertices={v_count} indices={i_count} bounds_min={[round(x,1) for x in p_min]} bounds_max={[round(x,1) for x in p_max]}")


if __name__ == "__main__":
    out = Path(r"C:\temp\Cosmic_Conflict\current_dev\assets\ground\astra_terminal.glb")
    export_glb(build_expanded_terminal(), out)
