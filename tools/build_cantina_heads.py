"""Sculpt adult crew heads and expression deltas from the CC0 MPFB assets."""

import argparse
import io
from functools import lru_cache
from pathlib import Path
from zipfile import ZipFile

import numpy as np
from PIL import Image, ImageDraw, ImageFilter


FRONTIER = Path(__file__).resolve().parents[1] / "current_dev" / "assets" / "frontier"
# Macro blend, age, face contour, jaw, nose, lip width, hairstyle, tint, iris.
PEOPLE = {
    "ignis": [
        ("ac", .33, "square", .31, .42, .20, "short04", "301719", "brownlight"),
        ("ca", .56, "triangular", -.37, .45, -.25, "short02", "1f191e", "grey"),
        ("sc", .87, "rectangular", .25, -.30, .25, "short04", "8d7868", "brown"),
        ("cs", .13, "oval", -.19, -.15, -.21, "ponytail01", "823524", "green"),
    ],
    "cryo": [
        ("sa", .12, "round", -.12, -.39, .31, "bob02", "241b22", "grey"),
        ("cs", .35, "diamond", -.33, .23, .17, "short01", "703522", "blue"),
        ("ca", .93, "square", .32, .60, -.12, "short02", "aaa390", "bluegreen"),
        ("ac", .54, "invertedtriangular", -.26, .22, .15, "braid01", "392021", "brown"),
    ],
    "vespera": [
        ("sc", .18, "invertedtriangular", -.19, -.12, .26, "braid01", "552249", "deepblue"),
        ("as", .12, "rectangular", .42, .25, -.26, "short04", "31375b", "brownlight"),
        ("sa", .57, "round", .24, .39, -.06, "short01", "292430", "brown"),
        ("ca", .31, "triangular", -.24, .07, .24, "short02", "843654", "ice"),
    ],
    "xylo": [
        ("as", .19, "oval", .14, -.23, .32, "afro01", "261c18", "green"),
        ("sa", .48, "square", .14, -.42, .22, "short03", "41522c", "brown"),
        ("ac", .74, "diamond", -.21, .45, .37, "short04", "635948", "grey"),
        ("sc", .44, "rectangular", .13, .24, -.33, "ponytail01", "53261b", "bluegreen"),
    ],
    "thalassa": [
        ("ca", .57, "diamond", -.37, .42, -.16, "short01", "79442d", "blue"),
        ("ac", .27, "round", .32, .46, .31, "short04", "142230", "brown"),
        ("cs", .66, "oval", -.20, -.34, .23, "short02", "605b55", "deepblue"),
        ("sa", .24, "triangular", .18, -.31, -.06, "bob02", "243246", "brownlight"),
    ],
    "kharon": [
        ("cs", .27, "rectangular", .12, .34, -.19, "braid01", "462420", "brown"),
        ("sc", .20, "oval", -.17, .28, -.22, "short04", "80452c", "green"),
        ("as", .83, "triangular", .35, -.21, .27, "short02", "9e8878", "brownlight"),
        ("ca", .65, "square", .26, -.39, .20, "short01", "cebfa1", "grey"),
    ],
}
MACRO = {"a": "african", "c": "caucasian", "s": "asian"}
EXPRESSIONS = [
    "eye-left-closure", "eye-right-closure", "eyebrows-left-up", "eyebrows-right-up",
    "mouth-open", "mouth-pursing", "mouth-retraction", "mouth-corner-puller", "mouth-depression",
]


def obj(text, body=False):
    vertices, uv, faces, groups = [], [], [], {}
    group = ""
    for line in text.splitlines():
        row = line.split()
        if not row:
            continue
        if row[0] == "v":
            vertices.append(row[1:4])
        elif row[0] == "vt":
            uv.append(row[1:3])
        elif row[0] == "g":
            group = row[1]
        elif row[0] == "f":
            corners = [tuple(int(k) - 1 for k in item.split("/")[:2]) for item in row[1:]]
            if body and group != "body":
                groups.setdefault(group, set()).update(c[0] for c in corners)
                continue
            for j in range(2, len(corners)):
                faces.append([corners[0], corners[j - 1], corners[j]])
    vertices = np.asarray(vertices, float)
    faces = np.asarray(faces, int)
    if body:
        xyz = vertices[faces[:, :, 0]]
        faces = faces[(xyz[:, :, 1].min(1) > 5.87) & (abs(xyz[:, :, 0]).max(1) < 1.16)]
    return vertices, np.asarray(uv, float), faces, groups


def unit(vectors):
    return vectors / np.maximum(np.linalg.norm(vectors, axis=1, keepdims=True), 1.e-10)


def normals(points, triangles):
    a, b, c = points[triangles].transpose(1, 0, 2)
    ns = np.cross(b - a, c - a)
    result = np.zeros_like(points)
    for index in triangles.T:
        np.add.at(result, index, ns)
    return unit(result)


@lru_cache(maxsize=64)
def morph(path):
    data = np.loadtxt(path)
    return data[:, 0].astype(int), data[:, 1:]


def sculpt(base, targets, gender, pair, age, contour, jaw, nose, lips):
    poses = np.zeros((1 + len(EXPRESSIONS) + 2, len(base), 3))
    poses[0] = base
    for letter, influence in zip(pair, (.77, .23)):
        macro = MACRO[letter]
        for stage, amount in (("young", 1 - age), ("old", age)):
            ix, delta = morph(targets / "macrodetails" / f"{macro}-{gender}-{stage}.target.gz")
            poses[0, ix] += influence * amount * delta
        for i, name in enumerate(EXPRESSIONS, 1):
            ix, delta = morph(targets / "expression" / "units" / macro / f"{name}.target.gz")
            poses[i, ix] += influence * delta
    for key, value in [(f"head/head-{contour}", .56), ("chin/chin-width", jaw),
                       ("nose/nose-scale-horiz", nose), ("mouth/mouth-scale-horiz", lips),
                       ("nose/nose-scale-depth", .65 * jaw), ("chin/chin-height", -.8 * lips)]:
        suffix = "" if key.startswith("head/") else ("-incr" if value > 0 else "-decr")
        ix, delta = morph(targets / (key + suffix + ".target.gz"))
        poses[0, ix] += abs(value) * delta
    return poses


def proxy(pack, key, poses):
    prefix = key + "/" + key.split("/")[-1]
    verts, uv, faces, _ = obj(pack.read(prefix + ".obj").decode())
    lines = pack.read(prefix + ".mhclo").decode().splitlines()
    scale = np.ones(3)
    links = []
    for line in lines:
        row = line.split()
        if not row:
            continue
        if row[0] in ("x_scale", "y_scale", "z_scale"):
            axis = "xyz".index(row[0][0])
            scale[axis] = abs(poses[0, int(row[1]), axis] - poses[0, int(row[2]), axis]) / float(row[3])
        if len(row) == 9 and row[0].isdigit():
            links.append(row)
            if len(links) == len(verts):
                break
    if len(links) != len(verts):
        raise ValueError(f"Invalid fitting data: {prefix}")
    data = np.array(links, dtype=float)
    fitted = np.einsum("tvkc,vk->tvc", poses[:, data[:, :3].astype(int)], data[:, 3:6])
    fitted[0] += data[:, 6:9] * scale
    return fitted, uv, faces


def material(pack, key):
    name = next(n for n in pack.namelist() if n.startswith(key + "/") and n.endswith(".mhmat"))
    filename = next(row.split()[1] for row in pack.read(name).decode().splitlines() if row.startswith("diffuseTexture "))
    return Image.open(io.BytesIO(pack.read(key + "/" + filename))).convert("RGBA")


def dye(im, tint):
    pixels = np.asarray(im, float)
    colour = np.array(list(bytes.fromhex(tint)))
    luma = pixels[:, :, :3].mean(axis=2, keepdims=True)
    ref = np.percentile(luma[pixels[:, :, 3] > 100], 80)
    pixels[:, :, :3] = (luma / max(16, ref)) ** .8 * colour + luma * .13
    return Image.fromarray(pixels.clip(0, 255).astype("uint8"))


def millinery():
    """Tileable fabric height, discolouration and scratched metal height."""
    rng = np.random.default_rng(86261)
    y, x = np.mgrid[:1024, :1024].astype("f")

    def noise(n):
        cells = rng.normal(size=(n, n)).astype("f")
        padded = Image.fromarray(np.pad(cells, 1, mode="wrap"))
        return np.array(padded.resize((1024, 1024), Image.Resampling.BICUBIC, (1, 1, n + 1, n + 1)))

    fine, warp, drape = noise(256), noise(16), noise(6)
    crests = y + 7 * warp + 1.6 * noise(48) + 15 * drape
    relief = 128 + 15 * np.cos(2 * np.pi * crests / 64)
    relief -= 55 * np.exp(-((crests % 64 - 19) / 5) ** 2) * np.clip(drape + .6, .08, 1)
    relief += 12 * np.sin(np.pi * (x + y) / 2) + 8 * np.sin(np.pi * (x - y) / 2)
    relief += 10 * fine + 15 * warp + 17 * drape
    stain = 22 + 12 * fine + 15 * noise(66) + 24 * warp
    metal = 128 + 8 * fine + 6 * noise(36)
    for _ in range(160):
        u, v = rng.uniform(0, 1024, 2)
        radius = rng.uniform(2., 21.)
        dx, dy = (x - u + 512) % 1024 - 512, (y - v + 512) % 1024 - 512
        bulb = np.exp(-np.square(np.hypot(dx, dy) / radius + .11 * fine))
        stain += rng.uniform(80, 230) * bulb
        metal -= rng.uniform(28, 90) * bulb
    scratches = Image.new("L", (1024, 1024))
    draw = ImageDraw.Draw(scratches)
    for _ in range(230):
        u, v = rng.integers(0, 1024, 2)
        dx, dy = rng.integers(-53, 54, 2)
        draw.line((u, v, u + dx, v + dy), int(rng.integers(65, 218)), int(rng.integers(1, 4)))
    cuts = np.asarray(scratches.filter(ImageFilter.GaussianBlur(.62)), "f")
    metal += cuts * .81 - np.roll(cuts, 2, axis=0) * .55
    packed = np.dstack([relief, stain, metal]).clip(0, 255).astype("uint8")
    Image.fromarray(packed).save(FRONTIER / "millinery.webp", lossless=True)


def complexion(atlas, sector, role, age):
    # The MPFB head island is sideways. The origin here is the bridge of
    # the nose, with the eyelids at (+/-48, 0). This UV space follows all poses.
    rng = np.random.default_rng(int.from_bytes(f"{sector}:{role}".encode(), "little"))
    pixels = np.array(atlas.crop((0, 0, 512, 976)))
    pixels[:, :, 3] = 186
    patch = pixels[357:625, 180:445]
    x, y = np.mgrid[-134:134, -113:152].astype(np.float32)
    skin = patch[:, :, :3].astype(np.float32)
    height = np.zeros_like(x)
    grain = rng.normal(size=x.shape).astype(np.float32)
    strength = rng.uniform(.78, 1.2)
    wear = (.3 + age * .82) * strength

    def fade(t):
        t = np.clip(t, 0, 1)
        return t * t * (3 - 2 * t)

    def mark(cx, cy, size, mole=False):
        radius = np.hypot(x - cx, (y - cy) * rng.uniform(.86, 1.25)) / size + grain * .075
        centre = np.exp(-radius ** 2)
        if mole:
            pigment = fade((1.34 - radius) * 1.42) * rng.uniform(.58, .86)
            skin[:] *= 1 - pigment[:, :, None] * np.array([.83, .96, 1.])
            height[:] += 34 * centre
        else:
            flush = np.exp(-.38 * radius ** 2) * rng.uniform(.06, .19)
            skin[:] *= 1 + flush[:, :, None] * np.array([.31, -.94, -.75])
            height[:] += 10 * centre

    def crease(distance, taper, width, contrast):
        offset = distance / width
        line = np.exp(-offset ** 2) * taper * contrast
        edge = np.exp(-((offset - 1.45) * .87) ** 2) * taper * contrast
        skin[:] *= (1. - .34 * line + .13 * edge)[:, :, None]
        height[:] += 11 * edge - 34 * line

    # Small variations in capillaries, sun spots and raised nevi, avoiding
    # eyes, lips, the nostrils and the independently moving hair cards.
    for _ in range(rng.integers(6, 16)):
        mark(rng.choice([-1, 1]) * rng.uniform(35, 90), rng.uniform(25, 79), rng.uniform(2., 6.))
    for _ in range(rng.integers(1, 4)):
        mark(rng.choice([-1, 1]) * rng.uniform(42, 80), rng.uniform(22, 87), rng.uniform(1.5, 3.8), True)
    for _ in range(rng.integers(10, 55)):
        cx, cy = rng.uniform(-86, 86), rng.uniform(15, 45)
        dot = np.exp(-((x - cx) ** 2 + (y - cy) ** 2) / rng.uniform(.6, 4.4))
        skin *= 1 - dot[:, :, None] * rng.uniform(.055, .29)

    for i in range(2 + round(age * 3)):
        centre = rng.uniform(-21, 21)
        span = rng.uniform(32, 62)
        line = -37 - 8 * i + 2.3 * np.sin(x * .085 + i * .54) + .0012 * (x - centre) ** 2
        crease(y - line + grain * .15, fade((span - abs(x - centre)) / 20), .9 + age, wear * .82)
    for side in [-1, 1]:
        u = side * x - 65
        for i in range(2 + round(age * 2)):
            angle = rng.uniform(-.4, -.14) + .32 * i
            crease(y - 1 - angle * u - 1.5 * np.sin(u * .15) + grain * .2,
                   fade(u / 8) * fade((rng.uniform(21, 40) - u) / 16), 1., wear)
        crease(y - 15 + .012 * (u + 17) ** 2, fade((23 - abs(u + 17)) / 9), 1.4, wear * .68)
        crease(side * x - 24 - .48 * (y - 51) + .005 * (y - 66) ** 2,
               fade((y - 43) / 12) * fade((95 - y) / 22), 1.8, wear * .68)

    if rng.random() < .62:
        # A healed scar has a tapered seam, broken pigment and two uneven ridges.
        side = rng.choice([-1, 1])
        start = rng.uniform(12, 34)
        length = rng.uniform(25, 62)
        t = (y - start) / length
        distance = side * x - rng.uniform(54, 86) + t * rng.uniform(-6, 24)
        distance += 1.3 * np.sin(t * 7) + .57 * np.sin(t * 21) + grain * .24
        taper = fade(t * 5) * fade((1 - t) * 6)
        width = rng.uniform(1.2, 2.7) * (.87 + .2 * np.sin(t * 15))
        ridge = np.exp(-(distance / width) ** 2) * taper
        crease(abs(distance) - width * 1.2, taper, 1.25, .81)
        skin[:] += ridge[:, :, None] * (np.array([231, 181, 157]) - skin * .73) * .59
        height += ridge * 41

    area = fade((125 - abs(x)) / 25) * fade((120 - abs(y - 10)) / 22)
    original = patch[:, :, :3].astype(np.float32)
    patch[:, :, :3] = np.clip(original + area[:, :, None] * (skin - original + grain[:, :, None] * 2.25), 0, 255)
    patch[:, :, 3] = np.clip(186 + area * (height + grain * 2.8), 118, 251)
    atlas.paste(Image.fromarray(pixels), (0, 0))


def fan_ears(poses, targets, scale):
    # Expand the auricle itself, keeping every original temple vertex shared.
    for side in ("l", "r"):
        ids, delta = morph(targets / "ears" / f"{side}-ear-flap-incr.target.gz")
        ear = poses[0, ids]
        outward = np.sign(ear[:, 0])
        reach = np.clip(abs(delta[:, 0]) / .142, 0., 1.)
        reach[delta[:, 0] * outward < 0] = 0.
        span = reach ** .78
        centre = np.average(ear[:, 1], weights=span)
        rise = (ear[:, 1] - centre) * scale
        ear[:, 0] += outward * (.105 * span + .32 * rise * span) / scale
        ear[:, 1] += ((rise * 3.45 + .027) * np.sqrt(span) + .015 * span ** 2) / scale
        ear[:, 2] += (.032 * np.sin(span * np.pi) - .038 * span ** 2
                      + .009 * np.sin(rise * 280.) * span) / scale
        poses[0, ids] = ear


def smooth_patch(data, faces, influence, steps):
    """Relax the sculpt without splitting vertices or moving the fixed border."""
    ids = np.flatnonzero(influence > 0)
    region = faces[(influence[faces] > 0).any(axis=1)]
    edge = np.vstack((region[:, :2], region[:, 1:], region[:, [2, 0]]))
    edge = np.unique(np.vstack((edge, edge[:, ::-1])), axis=0)
    counts = np.bincount(edge[:, 0], minlength=len(data))
    # A small reverse pass preserves the volume along the outer helix.
    for _ in range(steps):
        for weight in (.59, -.33):
            summed = np.zeros_like(data[:, :3])
            np.add.at(summed, edge[:, 0], data[edge[:, 1], :3])
            movement = summed[ids] / counts[ids, None] - data[ids, :3]
            data[ids, :3] += movement * influence[ids, None] * weight
    for slot in [0] + list(range(9, 75, 6)):
        pos = data[:, :3] if slot == 0 else data[:, :3] + data[:, slot:slot + 3]
        ns = normals(pos, faces[:, ::-1])
        if slot:
            ns -= data[:, 3:6]
        data[ids, slot + 3:slot + 6] = ns[ids]


def round_ears(data, faces):
    # Split only the ear patch. Its pinned border keeps its original edge
    # count, so every adjacent temple triangle remains watertight.
    extent = abs(data[:, 0]) * 880
    mask = ((extent[faces] > 59).all(1) & (data[faces[:, 0], 8] == 0)
            & (abs(data[faces, 1]) < .13).all(1))
    patch = faces[mask]
    edges = np.sort(np.vstack([patch[:, :2], patch[:, 1:], patch[:, [2, 0]]]), axis=1)
    unique, count = np.unique(edges, axis=0, return_counts=True)
    shared = unique[count == 2]
    mids = {tuple(edge): i + len(data) for i, edge in enumerate(shared)}
    extra = data[shared].mean(axis=1)
    refined = []
    for a, b, c in patch:
        corners = [a, b, c]
        mid = [mids.get(tuple(sorted((x, y)))) for x, y in [(a, b), (b, c), (c, a)]]
        if None not in mid:
            ab, bc, ca = mid
            refined.extend([[a, ab, ca], [ab, b, bc], [ca, bc, c], [ab, bc, ca]])
        else:
            anchor = mid.index(None)
            ring = []
            for j in range(3):
                i = (anchor + j) % 3
                ring.append(corners[i])
                if mid[i] is not None:
                    ring.append(mid[i])
            # A centroid fan cannot introduce a degenerate boundary triangle.
            centre = len(data) + len(extra)
            extra = np.vstack((extra, data[corners].mean(0)))
            refined.extend([[x, y, centre] for x, y in zip(ring, ring[1:] + ring[:1])])
    data = np.vstack((data, extra))
    faces = np.vstack((faces[~mask], refined)).astype("<i4")
    influence = np.clip((abs(data[:, 0]) * 880 - 60) / 25, 0, 1) * (data[:, 8] == 0)
    smooth_patch(data, faces, influence, 7)
    return data, faces


def extend_nose(data, triangles):
    """Extrude Moss Ivo's own nasal boundary, sharing vertices with the cheeks."""
    xyz = data[:, :3] * 880
    centres = xyz[triangles].mean(axis=1)
    cut = ((data[triangles[:, 0], 8] == 0) & (data[triangles[:, 0], 7] * 1024 < 700)
           & (centres[:, 2] < -74) & (np.hypot(centres[:, 0], (centres[:, 1] + 17) * .92) < 18))
    removed = triangles[cut]
    edges = np.vstack([removed[:, [0, 1]], removed[:, [1, 2]], removed[:, [2, 0]]])
    _, indices, counts = np.unique(np.sort(edges, axis=1), axis=0, return_index=True, return_counts=True)
    boundary = edges[indices[counts == 1]]
    links = dict(boundary)
    loop = [boundary[0, 0]]
    while links[loop[-1]] not in loop:
        loop.append(links[loop[-1]])
    if len(loop) != len(boundary) or links[loop[-1]] != loop[0]:
        raise ValueError("Expected one closed nasal loop")
    base = xyz[loop]
    angle = np.unwrap(np.arctan2(base[:, 1] + 17, base[:, 0]))
    if np.min(np.diff(angle)) <= 0:
        raise ValueError("Folded nose seam")
    ring_angle = np.linspace(angle[0], angle[0] + 2 * np.pi, len(loop), endpoint=False)
    blocks, faces = [data], [triangles[~cut]]
    previous = np.array(loop)
    count = len(data)
    # Rest path: the first 12 units are fixed to the face. Subsequent
    # rings use the same 15 x 8.6 unit chain as cantina_trunk.gd.
    for row in range(1, 124):
        u = min(1., max(0., (row - 8) / 112))
        t = min(row / 8, 1.)
        ease = t * t * (3 - 2 * t)
        a = angle + (ring_angle - angle) * ease
        radial = np.column_stack((np.cos(a), np.sin(a)))
        r = 15.8 - 8.6 * u ** .7 + 2.1 * np.clip((u - .86) / .14, 0., 1.) ** 2
        r += .32 * np.sin(38 * np.pi * u) * min(1., u * 7)
        z = -94. - u * 129.
        if row > 120:
            r, z = [(8.4, -224.4), (6.2, -224.6), (3., -223.2)][row - 121]
        ring = np.zeros_like(data[loop])
        ring[:, :2] = (1 - ease) * base[:, :2] + ease * (radial * r + [0., -17.])
        ring[:, 2] = (1 - t) * base[:, 2] + t * z
        ring[:, :3] /= 880
        # Fade the nasal UVs and local expression deltas out together.
        swatch = np.column_stack((340. + radial[:, 1] * 9 + 24 * u, 443. + radial[:, 0] * 13))
        ring[:, 6:8] = data[loop, 6:8] * (1 - ease) + swatch / 1024 * ease
        ring[:, 8] = 5. + u
        ring[:, 9:] = data[loop, 9:] * (1 - ease)
        current = np.arange(count, count + len(ring))
        faces.extend([np.column_stack((previous, np.roll(previous, -1), current)),
                      np.column_stack((np.roll(previous, -1), np.roll(current, -1), current))])
        blocks.append(ring)
        previous = current
        count += len(ring)
    centre = blocks[-1].mean(0, keepdims=True)
    centre[0, 2] = -222.6 / 880
    blocks.append(centre)
    faces.append(np.column_stack((previous, np.roll(previous, -1), np.full(len(loop), count))))
    vertices = np.vstack(blocks)
    triangles = np.vstack(faces)
    influence = np.zeros(len(vertices), dtype=np.float32)
    influence[loop] = 1.
    influence[len(data):] = np.linspace(1, 0, len(vertices) - len(data)).clip(.003, 1.)
    influence[len(data) + len(loop) * 11:] = .003
    smooth_patch(vertices, triangles, influence, 7)
    used, remap = np.unique(triangles, return_inverse=True)
    return vertices[used].astype("<f4"), remap.reshape(-1, 3).astype("<i4")


def bake(pack, base_data, targets, sector, role, person, out):
    base, tex, faces, groups = base_data
    pair, age, contour, jaw, nose, lips, hair, tint, iris = person
    gender = "female" if role in [0, 3] else "male"
    poses = sculpt(base, targets, gender, pair, age, contour, jaw, nose, lips)
    head = poses[0, faces[:, :, 0]]
    pivot = poses[0, list(groups["joint-l-eye"] | groups["joint-r-eye"])].mean(0)
    height = (.207, .218, .225, .211)[role]
    scale = height / np.ptp(head[tex[faces[:, 0, 1], 0] > .64, :, 1])
    if sector == "xylo" and role == 3:
        fan_ears(poses, targets, scale)
    pivot[2] = head[:, :, 2].min() + .48 * np.ptp(head[:, :, 2])
    level = (.011, .003, .019, .008)[role]
    atlas = Image.new("RGBA", (1024, 1024), "#482829")
    stage = "young" if age < .3 else "middleage" if age < .7 else "old"
    skin = material(pack, f"skins/{stage}_{MACRO[pair[0]]}_{gender}")
    # Pack only the head UV island. The neck and inner-mouth islands get separate swatches.
    def crop(x, y, w, h):
        return skin.crop((round(x * skin.width), round((1 - y - h) * skin.height),
                          round((x + w) * skin.width), round((1 - y) * skin.height)))

    atlas.paste(crop(.64, .145, .36, .68).resize((512, 976), Image.Resampling.LANCZOS)
                .filter(ImageFilter.UnsharpMask(1.2, 110, 2)), (0, 0))
    complexion(atlas, sector, role, age)
    atlas.paste(crop(.26, .89, .24, .09).resize((256, 96)), (512, 784))
    atlas.paste(crop(.75, .01, .18, .13).resize((256, 164)), (768, 784))
    arrays, indices = [], []
    count = 0

    def add(points, uv, triangles, kind):
        nonlocal count
        pairs, idx = np.unique(triangles.reshape(-1, 2), return_inverse=True, axis=0)
        vertex, coord = pairs.T
        positions = points.copy()
        positions[0] -= pivot
        positions *= [-scale, scale, -scale]
        positions[0, :, 1] += level
        model = positions[0]
        triangles = triangles[:, :, 0]
        normal = normals(model, triangles)
        block = [model[vertex], normal[vertex], uv[coord], np.full((len(vertex), 1), kind)]
        for delta in positions[1:]:
            dn = normals(model + delta, triangles) - normal if delta.any() else delta
            block.extend([delta[vertex], dn[vertex]])
        arrays.append(np.column_stack(block))
        indices.append(idx.reshape(-1, 3)[:, ::-1] + count)
        count += len(vertex)

    skin_uv = tex.copy()
    for region, source, extent, origin, size in [
            (tex[:, 0] >= .64, (.64, .145), (.36, .68), (0, 0), (512, 976)),
            (tex[:, 0] < .64, (.26, .89), (.24, .09), (512, 784), (256, 96)),
            (tex[:, 1] < .14, (.75, .01), (.18, .13), (768, 784), (256, 164))]:
        local = ((tex[region] - source) / extent).clip(.002, .998)
        local[:, 1] = 1 - local[:, 1]
        skin_uv[region] = (origin + local * size) / 1024
    add(poses, skin_uv, faces, 0)
    brow = 1 + (list(PEOPLE).index(sector) * 5 + role * 3) % 12
    for kind, key, origin, size in [(1, f"hair/{hair}", (512, 0), 512),
                                    (2, "eyes/high-poly", (512, 512), 256),
                                    (3, f"eyebrows/eyebrow{brow:03d}", (768, 512), 256),
                                    (4, "teeth/teeth_base", (512, 886), 136)]:
        points, uv, triangles = proxy(pack, key, poses)
        if kind == 2:
            picture = Image.open(io.BytesIO(pack.read(f"eyes/materials/{iris}_eye.png"))).convert("RGBA")
            # The high-poly model includes a transparent corneal shell.
            # Preserve its alpha; the eye shader supplies the catchlight.
            points[1:] = 0.
            for eye in (-1, 1):
                where = points[0, :, 0] * eye > 0
                offsets = points[0, where] - points[0, where].mean(0)
                points[-2, where] = np.cross([0, .25, 0], offsets)
                points[-1, where] = np.cross([.20, 0, 0], offsets)
        elif kind == 4:
            picture = material(pack, key)
        else:
            picture = dye(material(pack, key), tint)
            if kind == 1:
                points[1:] = 0.
                if sector in ("cryo", "ignis", "kharon"):
                    top = pivot[1] + (.079 - level) / scale
                    points[0, :, 1] = np.minimum(top, points[0, :, 1])
        atlas.paste(picture.resize((size, size), Image.Resampling.LANCZOS), origin)
        uv[:, 1] = 1 - uv[:, 1]
        add(points, (origin + np.clip(uv, .003, .997) * size) / 1024, triangles, kind)

    data = np.vstack(arrays).astype("<f4")
    elements = np.vstack(indices).astype("<i4")
    if sector == "xylo" and role == 2:
        data, elements = extend_nose(data, elements)
    elif sector == "xylo" and role == 3:
        data, elements = round_ears(data, elements)
    if not np.isfinite(data).all() or data.shape[1] != 75:
        raise ValueError("Invalid character mesh")
    atlas.save(FRONTIER / sector / f"head_{role}.webp", quality=94)
    with (out / f"{sector}_{role}.bin").open("wb") as stream:
        np.array([len(data), elements.size], dtype="<i4").tofile(stream)
        data.T.copy().tofile(stream)
        elements.tofile(stream)
    print(sector, role, len(data), "vertices", flush=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("data", type=Path, help="MPFB src/mpfb/data directory")
    parser.add_argument("assets", type=Path, help="makehuman_system_assets_cc0.zip")
    parser.add_argument("out", type=Path, help="Temporary mesh data for pack-cantina-heads.gd")
    args = parser.parse_args()
    args.out.mkdir(exist_ok=True)
    millinery()
    base_data = obj((args.data / "3dobjs" / "base.obj").read_text(encoding="utf-8"), True)
    with ZipFile(args.assets) as pack:
        for world, crew in PEOPLE.items():
            for role, person in enumerate(crew):
                bake(pack, base_data, args.data / "targets", world, role, person, args.out)
