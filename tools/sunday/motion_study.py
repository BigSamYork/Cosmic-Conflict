"""Compare the approved and corrected edits on the same clock; measure the actual Blender rig."""
import csv
import os
import subprocess
import sys
from pathlib import Path

import bpy
import cv2 as cv
import numpy as np
from mathutils.bvhtree import BVHTree
from PIL import Image, ImageDraw, ImageFont

from trunk_motion import COUNTS, FPS, pose, quads, surface


ROOT = Path(sys.argv[1]).resolve()
START = {"C1": 48, "C2": 264}
INK = "#08151e"
GOLD = "#ffba70"
MINT = "#83e2d4"
PAPER = "#f4ece0"
FONTS = Path(os.environ["WINDIR"]) / "Fonts"
MONO = ImageFont.truetype(str(FONTS / "consolab.ttf"), 26)
TITLE = ImageFont.truetype(str(FONTS / "georgiab.ttf"), 41)
TEXT = ImageFont.truetype(str(FONTS / "calibrib.ttf"), 34)


def measure():
    bpy.ops.wm.open_mainfile(filepath=str(ROOT / "Sol_motion.blend"))
    scene = bpy.context.scene
    graph = bpy.context.evaluated_depsgraph_get()
    ivory = [scene.objects[name] for name in ("Ivory", "Ivory.001")]
    bind = [obj.matrix_world.copy() for obj in ivory]
    tusks = []
    for obj in ivory:
        evaluated = obj.evaluated_get(graph)
        mesh = evaluated.to_mesh()
        tusks.append(BVHTree.FromPolygons([obj.matrix_world @ v.co for v in mesh.vertices],
                                         [p.vertices[:] for p in mesh.polygons]))
        evaluated.to_mesh_clear()
    points = np.empty((103*32, 3), "f4")
    trajectories = {}
    with (ROOT / "Sol_motion.csv").open("w", newline="") as dest:
        csvout = csv.writer(dest)
        csvout.writerow(["clip", "local_frame", "rig_frame", "tip_x_m", "tip_y_m", "tip_z_m",
                         "centerline_m", "ivory_intersections", "max_rig_error_m"])
        frame = 0
        for code, count in COUNTS.items():
            curves = []
            for i in range(count):
                frame += 1
                scene.frame_set(frame)
                assert all(obj.matrix_world == origin for obj, origin in zip(ivory, bind))
                obj = scene.objects["Sol | muscular trunk"].evaluated_get(graph)
                obj.data.vertices.foreach_get("co", points.ravel())
                predicted = surface(code, i/FPS)
                delta = np.max(np.abs(points - predicted.reshape(-1, 3)))
                assert delta < 1e-5, (code, i, delta)
                if frame == 1:
                    base = points[:32].copy()
                assert np.allclose(points[:32], base, atol=1e-6)
                tree = BVHTree.FromPolygons(points.tolist(), quads())
                hits = sum(len(tusk.overlap(tree)) for tusk in tusks)
                assert not hits, (code, i, hits)
                path = pose(code, i/FPS)[0]
                length = np.linalg.norm(np.diff(path, axis=0), axis=1).sum()
                csvout.writerow([code, START[code]+i, frame, *path[-1], length, hits, delta])
                curves.append(path)
            trajectories[code] = np.stack(curves)
            print(code, "tip span (m)", np.ptp(trajectories[code][:, -1], axis=0), flush=True)
    return trajectories


def open_movie(folder, code):
    path, = (folder / "Masters").glob(f"??_{code}_*.mp4")
    movie = cv.VideoCapture(str(path))
    assert movie.isOpened() and movie.get(cv.CAP_PROP_FPS) == FPS
    movie.set(cv.CAP_PROP_POS_FRAMES, START[code])
    return movie


def panel(draw, curve, tips, pos):
    x, y = pos
    def project(p):
        return (x+int(380*p[0]), y+int(380*(1.104-p[2])))
    draw.line([project(p) for p in tips], fill="#365462", width=3)
    draw.line([project(p) for p in curve], fill=MINT, width=5)
    for p, color in ((curve[0], PAPER), (curve[-1], GOLD)):
        a, b = project(p)
        draw.ellipse((a-7, b-7, a+7, b+7), fill=color)


def compare(paths):
    temp = ROOT / "Sol_comparison.partial.mp4"
    command = [os.environ["SUNDAY_FFMPEG"], "-v", "error", "-y", "-f", "rawvideo",
               "-pix_fmt", "rgb24", "-s", "1920x1080", "-r", "24", "-i", "pipe:0",
               "-ss", "2", "-t", "4", "-i", str(ROOT.parent / "Sound" / "C1.wav"),
               "-ss", "11", "-t", "3", "-i", str(ROOT.parent / "Sound" / "C2.wav"),
               "-filter_complex", "[1:a][2:a]concat=n=2:v=0:a=1[vo]", "-map", "0:v", "-map", "[vo]",
               "-c:v", "libx264", "-preset", "veryfast", "-threads", "2", "-crf", "16", "-pix_fmt",
               "yuv420p", "-c:a", "aac", "-b:a", "224k", "-movflags", "+faststart", str(temp)]
    sheet = Image.new("RGB", (1920, 1150), INK)
    label = ImageDraw.Draw(sheet)
    label.text((46, 30), "Sol Brega    /    Articulation study", PAPER, TITLE)
    label.text((1870, 58), "SUNDAY PAY    /    24 FPS    /    168 POSES", GOLD, MONO, anchor="rm")
    cv.setNumThreads(1)
    with subprocess.Popen(command, stdin=subprocess.PIPE) as encoder:
        for row, (code, curves) in enumerate(paths.items()):
            old, new = open_movie(ROOT.parent, code), open_movie(ROOT, code)
            beat = ("01   MEMORY   /   Tip gathers, holds, releases." if not row
                    else "02   TUESDAY   /   Reach across the receipt, then turn back.")
            caption = ("Sol: My mother owned everything in that cockpit except the ship." if not row
                       else "Sol: What did we charge him for Tuesday?")
            keys = [0, 15, 33, 54, 78, 95] if not row else [0, 12, 24, 36, 49, 71]
            top = 120 + row*490
            label.text((48, top), beat, MINT, MONO)
            for i, curve in enumerate(curves):
                frame = Image.new("RGB", (1920, 1080), INK)
                draw = ImageDraw.Draw(frame)
                draw.text((44, 30), "Sol Brega    /    Motion study", PAPER, TITLE)
                draw.text((1880, 58), beat, MINT, MONO, anchor="rm")
                for x, film, title in [(44, old, "01  /  ORIGINAL"), (836, new, "02  /  ARTICULATED")]:
                    ok, img = film.read()
                    assert ok and img.shape == (1080, 1920, 3)
                    view = Image.fromarray(cv.cvtColor(img[105:975, 572:1442], cv.COLOR_BGR2RGB))
                    frame.paste(view.resize((766, 766), Image.Resampling.LANCZOS), (x, 145))
                    draw.text((x, 104), title, GOLD if x == 836 else PAPER, MONO)
                if i in keys:
                    left = 48 + keys.index(i)*306
                    sheet.paste(view.resize((294, 294), Image.Resampling.LANCZOS), (left, top+48))
                    label.text((left, top+352), f"{code}   {START[code]+i:03d}   +{i/FPS:.2f}s", PAPER, MONO)
                draw.text((1640, 165), f"{code}    {START[code]+i:03d}", GOLD, MONO)
                draw.text((1640, 230), "FRONT VIEW", PAPER, MONO)
                panel(draw, curve, curves[:, -1], (1752, 315))
                draw.text((1640, 670), "ROOT  /  FIXED", PAPER, MONO)
                draw.text((1640, 721), "TIP   /  LIVE", GOLD, MONO)
                draw.text((1640, 803), "TUSKS", MINT, MONO)
                draw.text((1640, 840), "RIGID IVORY", PAPER, MONO)
                if not row or .39 <= i/FPS < 2.91:
                    draw.text((44, 945), caption, PAPER, TEXT)
                draw.rectangle((44, 1024, 1875, 1028), "#294650")
                draw.rectangle((44, 1024, 44+int(1831*(i+1)/len(curves)), 1028), GOLD)
                encoder.stdin.write(frame.tobytes())
            old.release()
            new.release()
        encoder.stdin.close()
        if encoder.wait():
            raise RuntimeError("Comparison encode failed")
    temp.replace(ROOT / "Sol_comparison.mp4")
    label.text((48, 1083), "RIG CHECK    /    Fixed root    /    0 tusk intersections    /    Same lenses, cut points and dialogue", GOLD, MONO)
    sheet.save(ROOT / "Sol_study.jpg", quality=96)


if __name__ == "__main__":
    compare(measure())
