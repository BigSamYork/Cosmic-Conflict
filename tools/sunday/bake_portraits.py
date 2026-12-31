"""Blender: ray trace the unposed skin under each station's actual headgear."""
from array import array
from math import cos, sin, sqrt
from pathlib import Path
from struct import unpack

import bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree


def read_block(stream, kind, rows, stride):
    values = array(kind)
    values.fromfile(stream, rows * stride)
    return list(zip(*[iter(values)] * stride))


def bake(source):
    with source.open("rb") as stream:
        count, size = unpack("<II", stream.read(8))
        points = read_block(stream, "f", count, 3)
        normals = read_block(stream, "f", count, 3)
        tex = read_block(stream, "f", count, 2)
        parts = read_block(stream, "f", count, 2)
        faces = read_block(stream, "I", size // 3, 3)
        hat_size, = unpack("<I", stream.read(4))
        hat = read_block(stream, "f", hat_size, 3)
        assert not stream.read(1)
    skin = [f for f in faces if parts[f[0]][0] < .5]
    occluders = skin + [(count+i, count+i+1, count+i+2) for i in range(0, hat_size, 3)]
    # Transparent hair/eyelash cards must not bake as solid sheets over eyes.
    tree = BVHTree.FromPolygons(points + hat, occluders, all_triangles=True)
    rays = []
    for i in range(48):
        z = (i+.5)/48
        r = sqrt(1-z*z)
        rays.append((r*cos(2.39996*i), r*sin(2.39996*i), z))
    key = Vector((.59, .68, -.64)).normalized()
    sky = Vector((-.92, .27, -.12)).normalized()
    result = array("f")
    for point, normal, part in zip(points, normals, parts):
        if part[0] >= .5:
            result.extend((1., 1., 1.))
            continue
        n = Vector(normal).normalized()
        start = Vector(point) + n*.00045
        a = n.orthogonal().normalized()
        b = n.cross(a)
        ambient = warm = cold = 0.
        for x, y, z in rays:
            direction = a*x + b*y + n*z
            distance = tree.ray_cast(start, direction, .048)[3]
            ambient += 1. if distance is None else distance/.048
            for light, strength in ((key, .31), (sky, .48)):
                ray = (light + direction*strength).normalized()
                open_ray = ray.dot(n) > 0 and tree.ray_cast(start, ray, .2)[0] is None
                if light == key:
                    warm += int(open_ray)
                else:
                    cold += int(open_ray)
        result.extend((ambient/48, warm/48, cold/48))
    path = source.with_suffix(".light")
    with path.open("wb") as stream:
        result.tofile(stream)
    print(source.stem, len(skin), "skin triangles", count, "lit vertices", flush=True)


if __name__ == "__main__":
    print("Blender", bpy.app.version_string, flush=True)
    for file in sorted(Path.cwd().glob("*.bin")):
        bake(file)
