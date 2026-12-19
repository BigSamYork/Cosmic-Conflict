"""Fuse each Xylo palm, fingertips and pads into one surface in costume pixels."""

import sys
from pathlib import Path

import numpy as np
from scipy.interpolate import PchipInterpolator
from scipy.ndimage import gaussian_filter
from scipy.spatial import cKDTree
from skimage.measure import marching_cubes


def paths(role, side):
    if role == 2:
        if side == "R":
            yield [(1070, 550, 252, 19), (1101, 527, 278, 33), (1135, 502, 305, 37),
                   (1168, 478, 331, 31), (1194, 457, 349, 29), (1211, 442, 359, 32),
                   (1237, 423, 373, 33), (1253, 417, 383, 19)]
            for i in range(4):
                x, y = 1298 - 7 * i, 399 + 17 * i
                yield [(x-68, y+12, 377, 14), (x-50, y, 398, 12), (x-26, y-4, 405, 9.3),
                       (x-6, y+1, 406, 7.8), (x+6, y+14, 400, 6.7), (x, y+25, 391, 5.3)]
        else:
            yield [(1444, 552, 204, 18), (1422, 549, 244, 29), (1406, 544, 282, 28), (1395, 538, 302, 26),
                   (1381, 532, 324, 31), (1355, 524, 351, 30), (1332, 520, 360, 21)]
            for i in range(4):
                x, y = 1297 + 17 * i, 503 - 6 * i
                yield [(x+45, y+30, 363, 13), (x+35, y+30, 391, 11), (x+17, y+21, 402, 9),
                       (x+3, y+6, 401, 7.7), (x, y-7, 391, 6), (x+4, y-13, 385, 4.8)]
    elif side == "R":
        yield [(1728, 584, 267, 13), (1758, 580, 301, 23), (1777, 573, 321, 24),
               (1794, 564, 333, 28), (1817, 553, 341, 31), (1834, 550, 344, 17)]
        for i in range(4):
            x, y = 1866 - 5 * i, 527 + 17 * i
            yield [(1802, y+12, 340, 12), (1820, y+5, 350, 11), (x-22, y, 357, 7.4),
                   (x-6, y-3, 356, 5.6), (x+5, y, 351, 6.4), (x+11, y+4, 345, 2.8)]
    else:
        yield [(1976, 568, 195, 15), (1970, 566, 244, 24), (1964, 567, 275, 26),
               (1950, 566, 305, 29), (1944, 562, 317, 21)]
        for i in range(4):
            x, y = 1923 - 4 * i, 531 + 17 * i
            yield [(1964, y+11, 303, 12), (1957, y+6, 323, 10), (x+20, y, 334, 7.3),
                   (x+5, y-2, 336, 5.6), (x-4, y+1, 332, 6.4), (x-9, y+5, 328, 2.8)]


def surface(role, side):
    curves = list(paths(role, side))
    spacing = 2.1 if role == 2 else 1.87
    samples = []
    for points in curves:
        knots = np.asarray(points, float)
        arc = np.r_[0, np.cumsum(np.linalg.norm(np.diff(knots[:, :3], axis=0), axis=1))]
        samples.append(PchipInterpolator(arc, knots)(np.linspace(0, arc[-1], 128)))
    all_points = np.vstack(samples)
    origin = np.floor((all_points[:, :3] - all_points[:, 3:]).min(0)) - 10
    end = np.ceil((all_points[:, :3] + all_points[:, 3:]).max(0)) + 10
    shape = np.ceil((end - origin) / spacing).astype(int)
    field = np.full(shape, 90., "f")
    for i, curve in enumerate(samples):
        finger = np.full_like(field, 90.)
        for x, y, z, radius in curve:
            center = np.array([x, y, z])
            lo = np.maximum(0, np.floor((center - radius - 7 - origin) / spacing).astype(int))
            hi = np.minimum(shape, np.ceil((center + radius + 7 - origin) / spacing).astype(int))
            region = tuple(slice(a, b) for a, b in zip(lo, hi))
            distance = sum(((np.arange(a, b, dtype="f") * spacing + origin[k] - center[k])
                            ** 2).reshape(tuple(-1 if axis == k else 1 for axis in range(3)))
                           for k, (a, b) in enumerate(zip(lo, hi)))
            finger[region] = np.minimum(finger[region], np.sqrt(distance) - radius)
        # A compact smooth union removes the intersection rings at the knuckles
        # but leaves air between the curled tips.
        radius = 6. if i else 3.
        field = np.minimum(field, finger) - np.maximum(radius - abs(field - finger), 0.) ** 2 / (4 * radius)
    xyz, faces, _, _ = marching_cubes(gaussian_filter(field, .76), level=0, spacing=(spacing,) * 3,
                                       allow_degenerate=False)
    xyz += origin
    edges = np.concatenate([faces[:, :2], faces[:, 1:], faces[:, [2, 0]]])
    _, counts = np.unique(np.sort(edges, 1), axis=0, return_counts=True)
    if not np.all(counts == 2):
        raise ValueError("Non-manifold hand")
    distances, candidates = cKDTree(all_points[128:, :3]).query(xyz, k=10)
    nearest = candidates[:, 0]
    tip_distance = distances[:, 0]
    weights = np.exp(-.8 * (distances - tip_distance[:, None]))
    weights /= weights.sum(axis=1, keepdims=True)
    t = ((candidates % 128) * weights).sum(axis=1) / 127.
    radial = xyz - all_points[nearest + 128, :3]
    strength = np.clip((16. - tip_distance) / 6, 0, 1) * np.clip((t - .09) / .37, 0, 1)
    # Move the entire knuckle with the palm and feather into the thumb bone.
    joint = strength * (weights * (candidates < 128)).sum(axis=1) if role == 3 and side == "R" else np.zeros(len(xyz))
    if role == 2:
        # Fade towards the forearm bone across the wrist instead of moving
        # the whole palm as a rigid piece resting on top of a sleeve.
        pivot = [1196, 467, 329] if side == "R" else [1390, 538, 294]
        axis = np.array([-.7, .55, -.45] if side == "R" else [.56, .16, -.81])
        fraction = np.clip(.46 + (xyz - pivot) @ axis / 83., 0., 1.)
        joint = fraction ** 2 * (3 - 2 * fraction)
        scale = .45 * np.sin(t * 18 * np.pi) * strength
        xyz += scale[:, None] * radial / np.maximum(tip_distance[:, None], 1)
    data = np.column_stack([xyz, t, strength, joint]).astype("<f4")
    return data, faces.astype("<i4")


if __name__ == "__main__":
    target = Path(sys.argv[1])
    target.mkdir(exist_ok=True)
    for role in [2, 3]:
        for side in ["R", "L"]:
            vertices, faces = surface(role, side)
            with (target / f"hand_{role}_{side}.bin").open("wb") as file:
                np.array([len(vertices), faces.size], dtype="<i4").tofile(file)
                vertices.tofile(file)
                faces.tofile(file)
            print(role, side, len(vertices), "vertices", len(faces), "triangles")
