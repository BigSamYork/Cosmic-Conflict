"""Rasterize the helper's Blender light samples onto the existing moving skin UVs."""
from pathlib import Path
import struct
import sys

import cv2 as cv
import numpy as np


FRONTIER = Path(__file__).resolve().parents[2] / "current_dev" / "assets" / "frontier"


def shade(name):
    with name.open("rb") as data:
        n, count = struct.unpack("<II", data.read(8))
        data.seek(24*n, 1)
        uv = np.fromfile(data, "<f4", n*2).reshape(-1, 2)*512
        part = np.fromfile(data, "<f4", n*2).reshape(-1, 2)[:, 0]
        faces = np.fromfile(data, "<u4", count).reshape(-1, 3)
    light = np.fromfile(name.with_suffix(".light"), "<f4").reshape(n, 3)
    if not np.isfinite(light).all() or light.min() < 0 or light.max() > 1:
        raise ValueError(name)
    output = np.zeros((512, 256, 3), np.float32)
    covered = np.zeros(output.shape[:2], np.uint8)
    for face in faces[part[faces[:, 0]] == 0]:
        triangle = uv[face]
        x0, y0 = triangle.min(0).astype(int)
        x1, y1 = triangle.max(0).astype(int)
        if x0 >= 256 or x1 >= 256 or y1 >= 512:
            continue
        a, b, c = triangle
        dx, dy = b-a
        ex, ey = c-a
        area = dx*ey - dy*ex
        if abs(area) < .0001:
            continue
        y, x = np.ogrid[y0:y1+1, x0:x1+1]
        x = x+.5-a[0]
        y = y+.5-a[1]
        u, v = (x*ey-y*ex)/area, (y*dx-x*dy)/area
        inside = (u >= 0) & (v >= 0) & (u+v <= 1)
        ca, cb, cc = light[face]
        output[y0:y1+1, x0:x1+1][inside] = ca + u[inside, None]*(cb-ca) + v[inside, None]*(cc-ca)
        covered[y0:y1+1, x0:x1+1][inside] = 1
    for _ in range(5):
        output = np.where(covered[..., None], output, cv.dilate(output, np.ones((3, 3), np.uint8)))
        covered = cv.dilate(covered, np.ones((3, 3), np.uint8))
    if covered.sum() < 30000:
        raise ValueError(f"Insufficient raster coverage: {name}")
    return np.clip(output, 0, 1)


def astra_detail():
    # Transfer the frequency and contrast of the painted cheeks, not facial features.
    source = cv.imread(str(FRONTIER / "cantina.png"), cv.IMREAD_GRAYSCALE)
    if source is None:
        raise FileNotFoundError(FRONTIER / "cantina.png")
    rng = np.random.default_rng(42)
    detail = np.zeros((512, 256), np.float32)
    for box in [(231, 217, 266, 243), (1745, 235, 1787, 262), (1219, 294, 1259, 320)]:
        x, y, right, bottom = box
        patch = source[y:bottom, x:right].astype(np.float32)
        patch -= cv.GaussianBlur(patch, (0, 0), 2.)
        detail += np.tile(patch/max(patch.std(), 1.), (22, 8))[:512, :256]
    return np.clip(128 + 19*detail + rng.normal(0, 8, detail.shape), 0, 255).astype(np.uint8)


if __name__ == "__main__":
    jobs = sorted(Path(sys.argv[1]).glob("*.bin"))
    if len(jobs) != 24:
        raise ValueError("Expected six stations of four portraits")
    detail = astra_detail()
    for i, path in enumerate(jobs):
        sector, role = path.stem.split("_")
        image = np.dstack([np.rint(255*shade(path)[:, :, ::-1]).astype(np.uint8), np.roll(detail, 17*i, 0)])
        dst = FRONTIER / sector / f"portrait_{role}.png"
        if not cv.imwrite(str(dst), image):
            raise OSError(dst)
        print(path.stem, "bytes", dst.stat().st_size, flush=True)
