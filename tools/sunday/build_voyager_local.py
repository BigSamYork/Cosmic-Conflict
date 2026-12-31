"""Standalone local glTF 2.0 (.glb) compiler for Cosmic Conflict voyagers (no local Blender/bpy needed).

Runs the exact same voyager_cXX.py / voyager_*.py / voyagers.py Sculpt geometry modules
(with a pure-Python mathutils.Vector shim), builds unified photorealistic PBR Albedo +
Tangent-Space Normal + ORM textures (supporting drop-in GIMP 3.2 / Nano Banana PNGs),
generates glTF 2.0 Morph Targets for flowing cloth ('Flow', 'Sway'), Apex-7 tentacles
('Wave', 'Curl'), and Tavi's lifeline ('PaidOut'), and writes a Godot-ready .glb file.

Also provides Sculpt.import_obj(path, tile, scale=1.0, offset=(0,0,0), smooth=True) so
teams can bring precision FreeCAD 26.3 CAD meshes straight into any character group.
"""
from collections import defaultdict
from importlib import import_module
import io
import json
from math import cos, pi, sin, sqrt, tau
from pathlib import Path
import struct
import sys
import types

import numpy as np
from PIL import Image

SUNDAY_DIR = Path(__file__).resolve().parent
REPO_ROOT = SUNDAY_DIR.parents[1]
if str(SUNDAY_DIR) not in sys.path:
    sys.path.insert(0, str(SUNDAY_DIR))


# --- Pure-Python mathutils.Vector shim (100% compatible with Blender mathutils) ---
class _Vector:
    __slots__ = ("x", "y", "z")

    def __init__(self, coords=(0.0, 0.0, 0.0)):
        if isinstance(coords, _Vector):
            self.x, self.y, self.z = coords.x, coords.y, coords.z
        else:
            self.x = float(coords[0])
            self.y = float(coords[1])
            self.z = float(coords[2])

    def __iter__(self):
        yield self.x
        yield self.y
        yield self.z

    def __len__(self):
        return 3

    def __getitem__(self, idx):
        return (self.x, self.y, self.z)[idx]

    def __add__(self, other):
        o = other if isinstance(other, _Vector) else _Vector(other)
        return _Vector((self.x + o.x, self.y + o.y, self.z + o.z))

    def __radd__(self, other):
        return self.__add__(other)

    def __sub__(self, other):
        o = other if isinstance(other, _Vector) else _Vector(other)
        return _Vector((self.x - o.x, self.y - o.y, self.z - o.z))

    def __rsub__(self, other):
        o = other if isinstance(other, _Vector) else _Vector(other)
        return _Vector((o.x - self.x, o.y - self.y, o.z - self.z))

    def __neg__(self):
        return _Vector((-self.x, -self.y, -self.z))

    def __mul__(self, s):
        return _Vector((self.x * s, self.y * s, self.z * s))

    def __rmul__(self, s):
        return _Vector((self.x * s, self.y * s, self.z * s))

    def __truediv__(self, s):
        return _Vector((self.x / s, self.y / s, self.z / s))

    @property
    def length(self):
        return sqrt(self.x * self.x + self.y * self.y + self.z * self.z)

    def normalized(self):
        l = self.length
        if l < 1e-12:
            return _Vector((0.0, 0.0, 1.0))
        return _Vector((self.x / l, self.y / l, self.z / l))

    def dot(self, other):
        o = other if isinstance(other, _Vector) else _Vector(other)
        return self.x * o.x + self.y * o.y + self.z * o.z

    def cross(self, other):
        o = other if isinstance(other, _Vector) else _Vector(other)
        return _Vector((
            self.y * o.z - self.z * o.y,
            self.z * o.x - self.x * o.z,
            self.x * o.y - self.y * o.x,
        ))

    def lerp(self, other, t):
        o = other if isinstance(other, _Vector) else _Vector(other)
        return _Vector((
            self.x + (o.x - self.x) * t,
            self.y + (o.y - self.y) * t,
            self.z + (o.z - self.z) * t,
        ))

    def orthogonal(self):
        ax, ay, az = abs(self.x), abs(self.y), abs(self.z)
        if ax <= ay and ax <= az:
            return _Vector((0.0, -self.z, self.y))
        if ay <= az:
            return _Vector((-self.z, 0.0, self.x))
        return _Vector((-self.y, self.x, 0.0))

    def copy(self):
        return _Vector((self.x, self.y, self.z))


def _install_shims():
    """Install lightweight shims for bpy and mathutils so voyagers.py and voyager_*.py import cleanly."""
    if "mathutils" not in sys.modules:
        m = types.ModuleType("mathutils")
        m.Vector = _Vector
        sys.modules["mathutils"] = m
    if "bpy" not in sys.modules:
        b = types.ModuleType("bpy")
        b.data = types.SimpleNamespace(images=None, materials=None, meshes=None, objects=None)
        b.context = types.SimpleNamespace(collection=None, preferences=None)
        b.ops = types.SimpleNamespace(wm=None, export_scene=None)
        sys.modules["bpy"] = b


_install_shims()
import voyagers  # noqa: E402
import voyager_pbr  # noqa: E402


def _import_obj_into_sculpt(self, obj_path, tile, scale=1.0, offset=(0.0, 0.0, 0.0), smooth=True, flip_yz=False):
    """Load a FreeCAD-exported .obj mesh directly into the current Sculpt group."""
    p = Path(obj_path)
    raw_verts, raw_uvs, faces, uvs = [], [], [], []
    ox, oy, oz = offset
    piv = self.pivots[self.part]
    for line in p.read_text(encoding="utf-8", errors="ignore").splitlines():
        line = line.strip()
        if line.startswith("v "):
            parts = line.split()
            vx, vy, vz = float(parts[1]) * scale, float(parts[2]) * scale, float(parts[3]) * scale
            if flip_yz:
                vy, vz = -vz, vy
            raw_verts.append((vx + ox - piv.x, vy + oy - piv.y, vz + oz - piv.z))
        elif line.startswith("vt "):
            parts = line.split()
            raw_uvs.append((float(parts[1]) % 1.0, float(parts[2]) % 1.0))
        elif line.startswith("f "):
            toks = line.split()[1:]
            poly = []
            poly_uv = []
            for tok in toks:
                pieces = tok.split("/")
                vi = int(pieces[0])
                vi = vi - 1 if vi > 0 else len(raw_verts) + vi
                poly.append(vi)
                if len(pieces) >= 2 and pieces[1]:
                    ti = int(pieces[1])
                    ti = ti - 1 if ti > 0 else len(raw_uvs) + ti
                    poly_uv.append(raw_uvs[ti])
                else:
                    v = raw_verts[vi]
                    poly_uv.append(((v[0] * 4.0 + 0.5) % 1.0, (v[2] * 4.0 + 0.5) % 1.0))
            faces.append(tuple(poly))
            uvs.extend(poly_uv)
    if raw_verts and faces:
        self.groups[self.part].append((raw_verts, faces, uvs, tile, smooth))


# Attach helper to Sculpt so both local and Blender modules can use it
if not hasattr(voyagers.Sculpt, "import_obj"):
    voyagers.Sculpt.import_obj = _import_obj_into_sculpt


def _pil_from_float_rgba(arr):
    """Convert float [0,1] HxWx4 array (bottom-to-top Blender convention) to PNG bytes (top-to-bottom)."""
    rgb = np.clip(arr[::-1, :, :3] * 255.0 + 0.5, 0.0, 255.0).astype(np.uint8)
    buf = io.BytesIO()
    Image.fromarray(rgb, mode="RGB").save(buf, format="PNG", optimize=True)
    return buf.getvalue()


def _load_png_bytes(candidates):
    for p in candidates:
        path = Path(p)
        if path.is_file():
            img = Image.open(path).convert("RGB")
            buf = io.BytesIO()
            img.save(buf, format="PNG", optimize=True)
            return buf.getvalue()
    return None


def _build_pbr_pngs(colors, index, design=None, tile_size=256):
    """Return (albedo_png, orm_png, normal_png) bytes using drop-in GIMP/Nano Banana PNGs or voyager_pbr."""
    vid = f"v{index:02d}"
    portraits = {5: "zephyr", 6: "mara", 10: "leo", 26: "mira"}
    tex_dir = SUNDAY_DIR / "textures"
    studio_dir = REPO_ROOT.parent / "Sunday_Pay_Studio" / "FlightCut" / "ConsistencyReview" / "Voyagers"

    albedo_cands = [
        tex_dir / f"{vid}_albedo.png",
        SUNDAY_DIR / f"{vid}_albedo.png",
        tex_dir / f"{vid}_dye.png",
        SUNDAY_DIR / f"{vid}_dye.png",
    ]
    if index in portraits:
        pname = portraits[index]
        albedo_cands.extend([
            tex_dir / f"{pname}_dye.png",
            SUNDAY_DIR / f"{pname}_dye.png",
            studio_dir / f"{pname}_dye.png",
        ])
    normal_cands = [tex_dir / f"{vid}_normal.png", SUNDAY_DIR / f"{vid}_normal.png"]
    orm_cands = [tex_dir / f"{vid}_orm.png", SUNDAY_DIR / f"{vid}_orm.png"]

    albedo_png = _load_png_bytes(albedo_cands)
    normal_png = _load_png_bytes(normal_cands)
    orm_png = _load_png_bytes(orm_cands)

    if albedo_png is None or normal_png is None or orm_png is None:
        surface_kinds = getattr(design, "SURFACE_KINDS", None) if design is not None else None
        a_tiles, o_tiles, n_tiles = [], [], []
        for tile, code in enumerate(colors):
            a, o, nm = voyager_pbr._generate_tile_pbr(tile, code, index, tile_size, surface_kinds)
            a_tiles.append(a)
            o_tiles.append(o)
            n_tiles.append(nm)
        if albedo_png is None:
            albedo_png = _pil_from_float_rgba(np.vstack([np.hstack(a_tiles[j:j + 4]) for j in (0, 4, 8)]))
        if orm_png is None:
            orm_png = _pil_from_float_rgba(np.vstack([np.hstack(o_tiles[j:j + 4]) for j in (0, 4, 8)]))
        if normal_png is None:
            normal_png = _pil_from_float_rgba(np.vstack([np.hstack(n_tiles[j:j + 4]) for j in (0, 4, 8)]))

    return albedo_png, orm_png, normal_png


def _blender_to_gltf_xyz(arr):
    """Blender Z-up (+X right, +Y back, +Z up) -> glTF Y-up (+X right, +Y up, -Z back -> (x, z, -y))."""
    out = np.empty_like(arr)
    out[:, 0] = arr[:, 0]
    out[:, 1] = arr[:, 2]
    out[:, 2] = -arr[:, 1]
    return out


def _compute_cloth_deltas(rest_blender, group_name):
    """Pure-NumPy equivalent of voyager_pbr.add_cloth_shape_keys -> [('Flow', d0), ('Sway', d1)]."""
    z = rest_blender[:, 2]
    z_top = float(np.max(z))
    z_bot = float(np.min(z))
    span = max(z_top - z_bot, 0.05)
    t = np.clip((z_top - z) / span, 0.0, 1.0)
    pin = t * t * (3.0 - 2.0 * t)
    x = rest_blender[:, 0]
    y = rest_blender[:, 1]

    ripple = np.sin(x * 16.0 + t * 5.2) * 0.014 * pin
    if group_name in ("Cape", "Cloak", "Veil"):
        dy = (0.145 * pin + 0.035 * t * t * np.sin(x * 11.0)) + ripple
        dz = 0.042 * pin * t + 0.010 * np.cos(x * 14.0 + t * 4.0) * pin
        dx = 0.022 * np.sign(x) * (np.abs(x) / max(float(np.max(np.abs(x))), 0.05)) * pin
    elif group_name.startswith("Flap"):
        side = 1.0 if (group_name.endswith("1") or float(np.mean(x)) >= 0.0) else -1.0
        dx = side * 0.036 * pin + 0.008 * np.sin(y * 14.0 + t * 4.0) * pin
        dy = 0.048 * pin + ripple * 0.7
        dz = 0.018 * pin * t
    else:
        dy = 0.075 * pin + ripple
        dz = 0.024 * pin * t
        dx = 0.015 * np.sin(t * 6.0) * pin
    flow_delta = np.column_stack((dx, dy, dz))

    s_amp = 0.115 if group_name in ("Cape", "Cloak", "Veil") else 0.048
    sx = s_amp * pin * (0.75 + 0.25 * np.cos(t * 4.5))
    sy = 0.028 * pin * np.sin(x * 12.0 + t * 5.0)
    sz = 0.016 * pin * np.abs(np.sin(t * 3.14))
    sway_delta = np.column_stack((sx, sy, sz))
    return [("Flow", flow_delta), ("Sway", sway_delta)]


def _compute_tendril_deltas(rest_blender, index):
    """Exact match to voyager_apex.wave_keys."""
    t = np.clip((-rest_blender[:, 1] - 0.09) / 0.165, 0.0, 1.0)
    angle = tau * (index + 0.5) / 8.0
    out = []
    for phase, label in ((0.0, "Wave"), (tau / 4.0, "Curl")):
        along = 0.032 * (t ** 1.4) * np.sin(5.0 * t + phase)
        across = 0.027 * (t ** 1.6) * np.cos(4.0 * t + phase)
        bend = np.column_stack((
            along * cos(angle) - across * sin(angle),
            0.018 * t * t * np.cos(3.0 * t + phase),
            along * sin(angle) + across * cos(angle),
        ))
        out.append((label, bend))
    return out


class _DummyShapeKeyData:
    def __init__(self, n):
        self.arr = np.zeros((n, 3), dtype=np.float32)

    def foreach_set(self, attr, flat):
        self.arr = np.asarray(flat, dtype=np.float32).reshape((-1, 3))


class _DummyShapeKey:
    def __init__(self, name, n):
        self.name = name
        self.slider_min = 0.0
        self.slider_max = 1.0
        self.data = _DummyShapeKeyData(n)


class _DummyObj:
    def __init__(self, n):
        self.n = n
        self.keys = []

    def shape_key_add(self, name="Key", from_mix=False):
        k = _DummyShapeKey(name, self.n)
        self.keys.append(k)
        return k


def _export_glb(actor, title, out_path, design=None, tile_size=256):
    i = actor.i
    colors = (
        voyagers.PALETTES[i - 1].split()
        + [voyagers.IRON, voyagers.INK, voyagers.HIDE, voyagers.PEARL, "152736",
           voyagers.PALETTES[i - 1].split()[0], "e8ffff"]
    )
    if i == 7:
        colors[5:8] = ["484454", "242433", "554438"]
        colors[11] = "ba78cc"
    if design is not None:
        if hasattr(design, "PALETTE"):
            colors[:5] = design.PALETTE.split()
        if hasattr(design, "FINISH"):
            colors[5:5 + len(design.FINISH)] = design.FINISH
        if hasattr(design, "TILE_OVERRIDES"):
            for k, v in design.TILE_OVERRIDES.items():
                colors[int(k)] = v

    albedo_png, orm_png, normal_png = _build_pbr_pngs(colors, i, design=design, tile_size=tile_size)

    bin_chunks = []
    bin_len = 0
    buffer_views = []
    accessors = []

    def add_bytes(raw, target=None):
        nonlocal bin_len
        pad = (4 - (bin_len % 4)) % 4
        if pad:
            bin_chunks.append(b"\x00" * pad)
            bin_len += pad
        offset = bin_len
        bin_chunks.append(raw)
        bin_len += len(raw)
        bv = {"buffer": 0, "byteOffset": offset, "byteLength": len(raw)}
        if target is not None:
            bv["target"] = target
        buffer_views.append(bv)
        return len(buffer_views) - 1

    def add_accessor(arr, comp_type, acc_type, target=None, include_minmax=False):
        raw = np.ascontiguousarray(arr).tobytes()
        bv_idx = add_bytes(raw, target=target)
        acc = {
            "bufferView": bv_idx,
            "componentType": comp_type,
            "count": int(arr.shape[0]),
            "type": acc_type,
        }
        if include_minmax and arr.shape[0] > 0:
            acc["min"] = [float(x) for x in np.min(arr, axis=0)]
            acc["max"] = [float(x) for x in np.max(arr, axis=0)]
        accessors.append(acc)
        return len(accessors) - 1

    # Embed 3 PNG images (0: Albedo, 1: ORM, 2: Normal)
    img_bvs = [add_bytes(b) for b in (albedo_png, orm_png, normal_png)]
    images = [
        {"bufferView": img_bvs[0], "mimeType": "image/png", "name": "Dye and wear"},
        {"bufferView": img_bvs[1], "mimeType": "image/png", "name": "Weave and alloy"},
        {"bufferView": img_bvs[2], "mimeType": "image/png", "name": "Surface normal"},
    ]
    samplers = [{"magFilter": 9729, "minFilter": 9987, "wrapS": 10497, "wrapT": 10497}]
    textures = [
        {"sampler": 0, "source": 0},
        {"sampler": 0, "source": 1},
        {"sampler": 0, "source": 2},
    ]

    def _lin_rgb(hexcode):
        c = voyagers.rgb(hexcode)
        return [float(x ** 2.2) for x in c]

    em_strength = 1.05 if i == 7 else 2.7
    materials = [
        {
            "name": "Station enamel",
            "pbrMetallicRoughness": {
                "baseColorTexture": {"index": 0},
                "metallicRoughnessTexture": {"index": 1},
                "metallicFactor": 1.0,
                "roughnessFactor": 1.0,
            },
            "occlusionTexture": {"index": 1, "strength": 0.85},
            "normalTexture": {"index": 2, "scale": 0.85},
            "doubleSided": True,
        },
        {
            "name": "Pilot light",
            "pbrMetallicRoughness": {
                "baseColorTexture": {"index": 0},
                "metallicFactor": 0.0,
                "roughnessFactor": 0.2,
            },
            "emissiveFactor": _lin_rgb(colors[4]),
            "extensions": {"KHR_materials_emissive_strength": {"emissiveStrength": em_strength}},
            "doubleSided": True,
        },
    ]
    if i == 7:
        materials.append({
            "name": "Recessed optics",
            "pbrMetallicRoughness": {
                "baseColorTexture": {"index": 0},
                "metallicFactor": 0.0,
                "roughnessFactor": 0.2,
            },
            "emissiveFactor": _lin_rgb(colors[11]),
            "extensions": {"KHR_materials_emissive_strength": {"emissiveStrength": em_strength}},
            "doubleSided": True,
        })

    extension = actor.groups.pop("PaidOut", None)
    meshes = []
    child_nodes = []
    nodes = [{"name": f"Voyager{i:02d}", "children": child_nodes, "extras": {"traveller": title}}]

    for group, parts in actor.groups.items():
        # Flatten parts into indexed vertices & polygons (exact same order as voyagers.py)
        raw_verts = []
        raw_polys = []
        raw_uv_per_loop = []
        raw_mat_per_poly = []
        raw_smooth_per_poly = []

        for points, polys, coords, tile, soft in parts:
            start = len(raw_verts)
            raw_verts.extend(points)
            uv_cursor = 0
            for poly in polys:
                raw_polys.append(tuple(start + k for k in poly))
                mat_idx = 2 if (i == 7 and tile == 11) else int(tile == 4)
                raw_mat_per_poly.append(mat_idx)
                raw_smooth_per_poly.append(bool(soft))
                for _ in poly:
                    u, v = coords[uv_cursor]
                    uv_cursor += 1
                    au = (tile % 4 + 0.035 + 0.93 * u) / 4.0
                    av = (tile // 4 + 0.035 + 0.93 * v) / 3.0
                    # glTF flips V relative to Blender UV (1 - v)
                    raw_uv_per_loop.append((au, 1.0 - av))

        if not raw_verts or not raw_polys:
            continue

        rest_b = np.asarray(raw_verts, dtype=np.float64)

        # Resolve shape keys in Blender local coordinates (per raw vertex)
        shape_deltas = []  # list of (name, Nx3 blender delta)
        if group == "Lifeline" and extension is not None:
            paid_pts = np.asarray([p for part in extension for p in part[0]], dtype=np.float64)
            if paid_pts.shape == rest_b.shape:
                shape_deltas.append(("PaidOut", paid_pts - rest_b))
        elif group.startswith("Tendril") and design is not None and hasattr(design, "wave_keys"):
            shape_deltas.extend(_compute_tendril_deltas(rest_b, int(group[-1])))
        elif design is not None and hasattr(design, "cloth_keys") and group in ("Cape", "Cloak", "Veil", "Sash", "Flap0", "Flap1", "Hood"):
            dummy = _DummyObj(len(raw_verts))
            design.cloth_keys(dummy, raw_verts, group)
            for k in dummy.keys[1:]:
                shape_deltas.append((k.name, k.data.arr.astype(np.float64) - rest_b))
        elif group in ("Cape", "Cloak", "Veil", "Sash", "Flap0", "Flap1"):
            shape_deltas.extend(_compute_cloth_deltas(rest_b, group))

        # Compute face normals and smooth-vertex normals in Blender space
        rest_g = _blender_to_gltf_xyz(rest_b)
        smooth_nrm = np.zeros_like(rest_g)
        face_nrms = []
        for poly in raw_polys:
            if len(poly) < 3:
                face_nrms.append(np.array([0.0, 1.0, 0.0]))
                continue
            v0, v1, v2 = rest_g[poly[0]], rest_g[poly[1]], rest_g[poly[2]]
            fn = np.cross(v1 - v0, v2 - v0)
            ln = float(np.linalg.norm(fn))
            if ln > 1e-12:
                fn = fn / ln
            else:
                fn = np.array([0.0, 1.0, 0.0])
            face_nrms.append(fn)
            for vi in poly:
                smooth_nrm[vi] += fn
        lens = np.linalg.norm(smooth_nrm, axis=1, keepdims=True)
        smooth_nrm = np.where(lens > 1e-12, smooth_nrm / np.maximum(lens, 1e-12), np.array([0.0, 1.0, 0.0]))

        # Group triangulated loops by material index
        by_mat = defaultdict(lambda: {"pos": [], "nrm": [], "uv": [], "idx": [], "deltas": [[] for _ in shape_deltas]})
        loop_cursor = 0
        for p_idx, poly in enumerate(raw_polys):
            m_idx = raw_mat_per_poly[p_idx]
            is_smooth = raw_smooth_per_poly[p_idx]
            fn = face_nrms[p_idx]
            bucket = by_mat[m_idx]
            k_len = len(poly)
            poly_uvs = raw_uv_per_loop[loop_cursor:loop_cursor + k_len]
            loop_cursor += k_len
            if k_len < 3:
                continue
            base_v = len(bucket["pos"])
            for loc_j, vi in enumerate(poly):
                bucket["pos"].append(rest_g[vi])
                bucket["nrm"].append(smooth_nrm[vi] if is_smooth else fn)
                bucket["uv"].append(poly_uvs[loc_j])
                for s_idx, (_, d_arr) in enumerate(shape_deltas):
                    dg = d_arr[vi]
                    bucket["deltas"][s_idx].append((dg[0], dg[2], -dg[1]))
            # Fan triangulation
            for t_j in range(1, k_len - 1):
                bucket["idx"].extend((base_v, base_v + t_j, base_v + t_j + 1))

        primitives = []
        for m_idx, bucket in sorted(by_mat.items()):
            pos_arr = np.asarray(bucket["pos"], dtype=np.float32)
            nrm_arr = np.asarray(bucket["nrm"], dtype=np.float32)
            uv_arr = np.asarray(bucket["uv"], dtype=np.float32)
            idx_arr = np.asarray(bucket["idx"], dtype=np.uint32)

            pos_acc = add_accessor(pos_arr, 5126, "VEC3", target=34962, include_minmax=True)
            nrm_acc = add_accessor(nrm_arr, 5126, "VEC3", target=34962)
            uv_acc = add_accessor(uv_arr, 5126, "VEC2", target=34962)
            idx_acc = add_accessor(idx_arr, 5125, "SCALAR", target=34963)

            prim = {
                "attributes": {"POSITION": pos_acc, "NORMAL": nrm_acc, "TEXCOORD_0": uv_acc},
                "indices": idx_acc,
                "material": m_idx,
            }
            if shape_deltas:
                targets = []
                for s_idx in range(len(shape_deltas)):
                    d_arr = np.asarray(bucket["deltas"][s_idx], dtype=np.float32)
                    d_acc = add_accessor(d_arr, 5126, "VEC3", target=34962, include_minmax=True)
                    targets.append({"POSITION": d_acc})
                prim["targets"] = targets
            primitives.append(prim)

        mesh_def = {"name": group, "primitives": primitives}
        if shape_deltas:
            mesh_def["weights"] = [0.0] * len(shape_deltas)
            mesh_def["extras"] = {"targetNames": [name for name, _ in shape_deltas]}
        mesh_idx = len(meshes)
        meshes.append(mesh_def)

        piv = actor.pivots[group]
        node_idx = len(nodes)
        nodes.append({
            "name": group,
            "mesh": mesh_idx,
            "translation": [float(piv.x), float(piv.z), float(-piv.y)],
        })
        child_nodes.append(node_idx)

    # Pad binary buffer to 4-byte boundary
    pad = (4 - (bin_len % 4)) % 4
    if pad:
        bin_chunks.append(b"\x00" * pad)
        bin_len += pad
    bin_bytes = b"".join(bin_chunks)

    gltf = {
        "asset": {"version": "2.0", "generator": "Cosmic Conflict Local PBR Voyager Compiler"},
        "extensionsUsed": ["KHR_materials_emissive_strength"],
        "scene": 0,
        "scenes": [{"name": "Scene", "nodes": [0]}],
        "nodes": nodes,
        "meshes": meshes,
        "materials": materials,
        "textures": textures,
        "images": images,
        "samplers": samplers,
        "accessors": accessors,
        "bufferViews": buffer_views,
        "buffers": [{"byteLength": len(bin_bytes)}],
    }

    json_bytes = json.dumps(gltf, separators=(",", ":")).encode("utf-8")
    jpad = (4 - (len(json_bytes) % 4)) % 4
    if jpad:
        json_bytes += b" " * jpad

    total_len = 12 + 8 + len(json_bytes) + 8 + len(bin_bytes)
    out_path = Path(out_path)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    with out_path.open("wb") as fh:
        fh.write(struct.pack("<III", 0x46546C67, 2, total_len))
        fh.write(struct.pack("<II", len(json_bytes), 0x4E4F534A))
        fh.write(json_bytes)
        fh.write(struct.pack("<II", len(bin_bytes), 0x004E4942))
        fh.write(bin_bytes)
    print(f"LOCAL_GLB_BUILT v{i:02d} {title!r} -> {out_path} ({total_len:,} bytes, {len(meshes)} groups)", flush=True)


def build_one(number, out_path=None, tile_size=256):
    # Read names from voyager_registry.gd directly so no external names.json is needed
    registry = REPO_ROOT / "current_dev" / "scripts" / "voyager_registry.gd"
    roster = [
        json.loads(line.strip().rstrip(","))[0]
        for line in registry.read_text(encoding="utf-8").splitlines()
        if line.lstrip().startswith('["')
    ]
    title = roster[number - 1]
    actor = voyagers.Sculpt(number)
    design = voyagers._resolve_design(number)
    if design is not None:
        design.build(actor)
    else:
        actor.torso()
        actor.limbs()
        actor.head()
    if out_path is None:
        out_path = REPO_ROOT / "current_dev" / "assets" / "voyagers" / f"v{number:02d}.glb"
    _export_glb(actor, title, out_path, design=design, tile_size=tile_size)
    return out_path


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("numbers", nargs="+", type=int, help="Voyager IDs (1..50)")
    parser.add_argument("--out", type=Path, default=None, help="Optional single output .glb path")
    parser.add_argument("--tile-size", type=int, default=256, help="Procedural PBR tile size (default 256 -> 1024x768 atlas)")
    opts = parser.parse_args()
    for num in opts.numbers:
        build_one(num, out_path=opts.out if len(opts.numbers) == 1 else None, tile_size=opts.tile_size)
