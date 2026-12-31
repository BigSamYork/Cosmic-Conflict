"""Offline Mara hood / clothing interference study (NumPy + SciPy).

Run without arguments for current v06, or --before for Contact\\before.glb.
Input: [{action, frame, matrix: 12 row-major Head-to-Chest values}]. Optional
hood_xyz overrides skinning: N x 3 Chest-local metres, in Hood POSITION order.
stdout is a JSON receipt; exit 0 clear, 1 interference, 2 invalid or static only.

Intersection counts are contacting triangle pairs (touching included), not
contact area. Depth is sampled at hood vertices: distance radially OUT from
Chest's Y-axis to the actual garment at the same height and azimuth, not
shortest distance or a continuous maximum. The open cowl has no invented caps
or filled seam. Only shirt shell and cowl cloth, not body, straps, sleeves or
cowl piping. Poses are discrete; no inference about motion between samples.
"""

import argparse
import json
import struct
import sys
from pathlib import Path

import numpy as np
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
from scipy.spatial import cKDTree


ROOT = Path(__file__).resolve().parents[2]
REVIEW = ROOT.parent / r"Sunday_Pay_Studio\FlightCut\ConsistencyReview\Voyagers\06_Mara"
CURRENT = ROOT / r"current_dev\assets\voyagers\v06.glb"
EPS = 1e-8  # metres
REST = np.array([0., .57, 0.])


def require(ok, message):
    if not ok:
        raise ValueError(message)


def load_glb(path):
    data = path.read_bytes()
    magic, version, size, n, kind = struct.unpack_from("<4sIII4s", data)
    require((magic, version, size, kind) == (b"glTF", 2, len(data), b"JSON"), "not a GLB 2.0")
    doc = json.loads(data[20:20+n])
    length, kind = struct.unpack_from("<I4s", data, 20+n)
    binary = memoryview(data)[28+n:]
    require(kind == b"BIN\0" and length == len(binary), "invalid GLB binary chunk")

    def read(index, xyz):
        a = doc["accessors"][index]
        v = doc["bufferViews"][a["bufferView"]]
        dtype = np.dtype({5121: "u1", 5123: "<u2", 5125: "<u4", 5126: "<f4"}[a["componentType"]])
        cols = 3 if xyz else 1
        require(a["type"] == ("VEC3" if xyz else "SCALAR") and
                dtype.kind == ("f" if xyz else "u") and v["buffer"] == 0 and
                "sparse" not in a and not a.get("normalized"), "unsupported GLB accessor")
        start = v.get("byteOffset", 0)
        stride = v.get("byteStride", cols*dtype.itemsize)
        require(stride >= cols*dtype.itemsize and 0 < a["count"] < 500_000, "bad accessor size")
        return np.ndarray((a["count"], cols), dtype, binary[start:start+v["byteLength"]],
                          a.get("byteOffset", 0), (stride, dtype.itemsize))

    meshes = {}
    for node in doc["nodes"]:
        name = node.get("name")
        if name not in ("Chest", "Head", "Hood"):
            continue
        require(name not in meshes, f"duplicate {name} node")
        primitive, = doc["meshes"][node["mesh"]]["primitives"]
        require(primitive.get("mode", 4) == 4, "triangles required")
        v = read(primitive["attributes"]["POSITION"], True).astype(float)
        f = read(primitive["indices"], False).reshape(-1, 3).astype(np.intp)
        require(np.isfinite(v).all() and f.max() < len(v), f"invalid {name} geometry")
        meshes[name] = (v, f, np.array(node["translation"]))
    require(np.allclose(meshes["Head"][2] - meshes["Chest"][2], REST), "unexpected Head pivot")
    if "Hood" in meshes:
        require(np.allclose(meshes["Head"][2], meshes["Hood"][2]), "unexpected Hood pivot")
    return meshes


def pieces(v, f):
    # Weld coincident UV/cap splits for connectivity only; keep original vertex IDs.
    _, inv = np.unique(v, axis=0, return_inverse=True)
    edges = inv[f]
    graph = coo_matrix((np.ones(f.size), (edges.ravel(), np.roll(edges, 1, axis=1).ravel())))
    _, ids = connected_components(graph, directed=False)
    labels = ids[inv]
    faces = labels[f[:, 0]]
    return labels, faces, np.bincount(labels), np.bincount(faces)


def select(parts, nv, nf, expected=1):
    _, faces, vertices, triangles = parts
    ids = np.flatnonzero((vertices == nv) & (triangles == nf))
    require(len(ids) == expected, f"expected {expected} piece(s) with {nv} vertices, {nf} faces")
    return np.isin(faces, ids)


def dot(a, b):
    return np.einsum("...i,...i->...", a, b)


def contacts(a, b):
    """Triangle SAT: face normals, edge cross products, coplanar in-plane axes."""
    ea = np.roll(a, -1, axis=1) - a
    eb = np.roll(b, -1, axis=1) - b
    na = np.cross(ea[:, 0], ea[:, 1])
    nb = np.cross(eb[:, 0], eb[:, 1])

    def overlap(axis):
        x = np.einsum("nki,ni->nk", a, axis)
        y = np.einsum("nki,ni->nk", b, axis)
        tol = EPS * np.sqrt(dot(axis, axis))
        return (x.min(1) <= y.max(1)+tol) & (y.min(1) <= x.max(1)+tol)

    mask = overlap(na) & overlap(nb)
    if not mask.any():
        return np.flatnonzero(mask)
    a, b, ea, eb, na, nb = (q[mask] for q in (a, b, ea, eb, na, nb))
    hit = np.ones(len(a), dtype=bool)
    for i in range(3):
        hit &= overlap(np.cross(na, ea[:, i])) & overlap(np.cross(nb, eb[:, i]))
        for j in range(3):
            hit &= overlap(np.cross(ea[:, i], eb[:, j]))
    return np.flatnonzero(mask)[hit]


class Garment:
    def __init__(self, tri):
        self.tri = tri
        self.low, self.high = tri.min(1), tri.max(1)
        self.y0, self.y1 = self.low[:, 1].min()-EPS, self.high[:, 1].max()+EPS
        self.tree = cKDTree((self.low+self.high)/2)
        self.radius = (self.high-self.low).max()/2
        # All non-cap garment faces are outward, single-valued in (azimuth, y).
        e1, e2 = tri[:, 1]-tri[:, 0], tri[:, 2]-tri[:, 0]
        normals = np.cross(e1, e2)
        radial = dot(normals[:, ::2], tri[:, 0, ::2])
        require((radial >= 0).all() and (dot(normals, normals) > 0).all(), "invalid garment winding")
        self.side = np.flatnonzero(radial > 0)
        a = np.unwrap(np.arctan2(tri[:, :, 2], tri[:, :, 0]), axis=1)[self.side]
        # Circumference scaled to roughly metres just for the search index.
        self.period = 2*np.pi*.15
        angular = ((a.min(1)+a.max(1))*.075) % self.period
        self.span = max((a.max(1)-a.min(1)).max()*.075, (self.high-self.low)[:, 1].max()/2)
        self.rays = cKDTree(np.column_stack((angular, self.tree.data[self.side, 1])),
                            boxsize=(self.period, 0))

    def intersections(self, cloth):
        y = cloth[:, :, 1]
        ids = np.flatnonzero((y.min(1) <= self.y1) & (y.max(1) >= self.y0))
        t = cloth[ids]
        lo, hi = t.min(1), t.max(1)
        groups = self.tree.query_ball_point((lo+hi)/2, (hi-lo).max(1)/2+self.radius+EPS, p=np.inf)
        if not len(groups):
            return 0, None
        i = np.repeat(np.arange(len(ids)), list(map(len, groups)))
        j = np.concatenate(groups).astype(np.intp)
        keep = ((lo[i] <= self.high[j]+EPS) & (hi[i] >= self.low[j]-EPS)).all(1)
        i, j = ids[i[keep]], j[keep]
        hits = contacts(cloth[i], self.tri[j])
        if not len(hits):
            return 0, None
        k = hits[0]
        return len(hits), {"hood_triangle": int(i[k]), "garment_triangle": int(j[k])}

    def penetration(self, points, original):
        ids = np.flatnonzero((points[:, 1] >= self.y0) & (points[:, 1] <= self.y1))
        if not len(ids):
            return 0, 0., None
        p = points[ids]
        phi = np.arctan2(p[:, 2], p[:, 0])*.15 % self.period
        groups = self.rays.query_ball_point(np.column_stack((phi, p[:, 1])), self.span+EPS, p=np.inf)
        i = np.repeat(ids, list(map(len, groups)))
        j = self.side[np.concatenate(groups).astype(np.intp)]
        keep = (points[i, 1] >= self.low[j, 1]-EPS) & (points[i, 1] <= self.high[j, 1]+EPS)
        i, j = i[keep], j[keep]
        # Möller–Trumbore on outward rays. Do not extrapolate an open hem.
        origin = points[i]
        direction = origin * [1., 0., 1.]
        direction /= np.linalg.norm(direction, axis=1, keepdims=True)
        a, b, c = self.tri[j].transpose(1, 0, 2)
        h = np.cross(direction, c-a)
        det = dot(b-a, h)
        q = np.cross(origin-a, b-a)
        u, v, dist = dot(origin-a, h)/det, dot(direction, q)/det, dot(c-a, q)/det
        hit = (dist > EPS) & (u >= -EPS) & (v >= -EPS) & (u+v <= 1+EPS)
        if not hit.any():
            return 0, 0., None
        k = np.argmax(np.where(hit, dist, -1.))
        return len(np.unique(i[hit])), round(float(dist[k])*1000, 6), {
            "vertex": int(original[i[k]]), "hood_m": origin[k].round(7).tolist(),
            "surface_m": (origin[k]+direction[k]*dist[k]).round(7).tolist(),
            "garment_triangle": int(j[k])}


class Study:
    def __init__(self, meshes):
        self.node = "Hood" if "Hood" in meshes else "Head"
        v, f, _ = meshes[self.node]
        parts = pieces(v, f)
        fabric = select(parts, 49*64, 48*63*2)
        if self.node == "Head":
            # outrider_head: grid, both paired bindings and their 26 stitches.
            f = f[fabric | select(parts, 222, 360, 2) | select(parts, 166, 256, 2)
                  | select(parts, 28, 26, 26)]
        self.ids, inv = np.unique(f, return_inverse=True)
        self.f = inv.reshape(-1, 3)
        self.v = v[self.ids]
        self.lower = self.v.copy()
        self.lower[:, 1] = .56 + .65*self.v[:, 1]
        t = np.clip((self.v[:, 1]-.035)/(.195-.035), 0., 1.)[:, None]
        self.weight = t*t*(3-2*t)
        v, f, _ = meshes["Chest"]
        parts = pieces(v, f)
        self.targets = {"shirt": Garment(v[f[select(parts, 331, 500)]]),
                        "cowl": Garment(v[f[select(parts, 49*96, 48*95*2)]])}

    @np.errstate(divide="raise", invalid="raise", over="raise")
    def measure(self, pose):
        m = np.asarray(pose["matrix"])
        require(m.shape == (12,) and m.dtype.kind in "iuf" and np.isfinite(m).all(), "bad matrix")
        m = m.reshape(3, 4)
        require(.25 < np.linalg.det(m[:, :3]) < 4 and np.linalg.norm(m[:, 3]-REST) < .25,
                "invalid Head-to-Chest transform")
        points = self.v @ m[:, :3].T + m[:, 3]
        if "hood_xyz" in pose:
            points = np.asarray(pose["hood_xyz"])
            require(self.node == "Hood" and points.shape == self.v.shape and
                    points.dtype.kind in "iuf" and np.isfinite(points).all(), "bad hood_xyz")
            points = points.astype(float)
        elif self.node == "Hood":
            points = self.lower + self.weight * (points-self.lower)
        cloth = points[self.f]
        require(np.isfinite(points).all() and np.abs(points).max() < 2 and
                np.linalg.norm(points.mean(0)-[0., .72, 0.]) < .35, "invalid Chest-local hood")
        if "hood_xyz" in pose:
            edges = cloth[:, 1:] - cloth[:, :1]
            areas = np.cross(edges[:, 0], edges[:, 1])
            require((dot(areas, areas) > 1e-24).all() and np.abs(edges).max() < .15,
                    "collapsed or misordered hood_xyz")
        row = {"action": pose["action"], "frame": pose["frame"]}
        for name, target in self.targets.items():
            pairs, pair = target.intersections(cloth)
            count, depth, worst = target.penetration(points, self.ids)
            result = {"pairs": pairs, "inside_vertices": count, "max_radial_mm": depth}
            if worst or pair:
                result["location"] = worst or pair
            row[name] = result
        return row


def run(args):
    model = REVIEW / r"Contact\before.glb" if args.before else args.glb or CURRENT
    study = Study(load_glb(model))
    require(not args.before or study.node == "Head", "expected original rigid Head")
    static = args.static or not args.poses.exists()
    if static:
        poses = [dict(action="static_calibration", frame=0,
                      matrix=[1,0,0,0, 0,1,0,.57, 0,0,1,0])]
    else:
        require(args.poses.stat().st_size < 256*1024**2, "pose input exceeds 256 MiB")
        poses = json.loads(args.poses.read_text(encoding="utf-8-sig"))
    require(isinstance(poses, list) and 0 < len(poses) <= 12000, "expected 1 to 12000 poses")
    seen = set()
    for pose in poses:
        key = pose["action"], pose["frame"]
        require(isinstance(key[0], str) and key[0].strip() and type(key[1]) is int and
                key[1] >= 0 and key not in seen, f"bad or duplicate action/frame: {key}")
        seen.add(key)
    if args.action:
        poses = [p for p in poses if p["action"] in args.action]
        require(set(args.action) == {p["action"] for p in poses}, "unknown action")
    if args.jobs > 1 and len(poses) > 1:
        from multiprocessing import Pool
        with Pool(args.jobs) as workers:
            rows = workers.map(study.measure, poses, chunksize=128)
    else:
        rows = list(map(study.measure, poses))
    actions = {}
    affected = 0
    worst = None
    for row in rows:
        action = actions.setdefault(row["action"], {"poses": 0, "affected": 0})
        action["poses"] += 1
        if any("location" in row[name] for name in study.targets):
            action["affected"] += 1
            affected += 1
        for name in study.targets:
            s = action.setdefault(name, dict(affected=0, total_pairs=0, max_pairs=0,
                                             max_inside_vertices=0, max_radial_mm=0.))
            r = row[name]
            if "location" not in r:
                continue
            s["affected"] += 1
            s["total_pairs"] += r["pairs"]
            s["max_pairs"] = max(s["max_pairs"], r["pairs"])
            s["max_inside_vertices"] = max(s["max_inside_vertices"], r["inside_vertices"])
            if "frame" not in s or r["max_radial_mm"] > s["max_radial_mm"]:
                s.update(frame=row["frame"], max_radial_mm=r["max_radial_mm"], location=r["location"])
            if worst is None or r["max_radial_mm"] > worst["max_radial_mm"]:
                worst = dict(action=row["action"], frame=row["frame"], target=name, **r)
    status = "STATIC_ONLY" if static else "HOLD" if affected else "PASS"
    bind = "lerp((x,.56+.65*y,z),matrix*xyz,smoothstep(.035,.195,y))"
    result = dict(status=status, glb=str(model), poses=str(args.poses), node=study.node,
                  bind=bind if study.node == "Hood" else "rigid Head matrix",
                  tested=len(rows), affected=affected, worst=worst, actions=actions,
                  supplied_xyz=sum("hood_xyz" in p for p in poses),
                  basis="Chest local XYZ, metres; sampled radial overlap, triangle-pair contacts")
    if static:
        result["reason"] = "requested calibration" if args.static else "missing poses file"
    if not args.summary:
        result["frames"] = rows
    print(json.dumps(result, allow_nan=False, separators=(",", ":")))
    return 2 if static else int(affected > 0)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    source = parser.add_mutually_exclusive_group()
    source.add_argument("--glb", type=Path)
    source.add_argument("--before", action="store_true")
    parser.add_argument("--poses", type=Path, default=REVIEW / "poses.json")
    parser.add_argument("--static", action="store_true")
    parser.add_argument("--action", action="append", help="one named clip; repeatable")
    parser.add_argument("--summary", action="store_true", help="omit individual frames")
    parser.add_argument("--jobs", type=int, choices=range(1, 9), default=1)
    try:
        np.seterr(divide="raise", invalid="raise", over="raise")
        sys.exit(run(parser.parse_args()))
    except (ValueError, OSError, KeyError, IndexError, TypeError, FloatingPointError, struct.error) as exc:
        print(json.dumps({"status": "INVALID", "error": f"{type(exc).__name__}: {exc}"}))
        sys.exit(2)
