"""Assemble one numbered proof from the native frames produced by review_voyager.gd."""
import argparse
import json
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont, ImageOps


def plate(folder, number):
    registry = Path(__file__).resolve().parents[2] / "current_dev" / "scripts" / "voyager_registry.gd"
    roster = [json.loads(line.strip().rstrip(",")) for line in registry.read_text(encoding="utf-8").splitlines()
              if line.lstrip().startswith('["')]
    name, title, _ = roster[number - 1]
    output = Image.new("RGB", (1596, 1070), "#101a25")
    draw = ImageDraw.Draw(output)
    font = ImageFont.truetype(r"C:\Windows\Fonts\segoeuib.ttf", 23)
    small = ImageFont.truetype(r"C:\Windows\Fonts\segoeui.ttf", 17)
    draw.text((18, 12), f"{number:02}    {name}     /     {title}", fill="#f3cb91", font=font)
    draw.text((1575, 16), "COSMIC CONFLICT    /    CHARACTER REVIEW", fill="#a3cbd9", font=small, anchor="ra")

    def panel(frame, label, x, y, width, height):
        with Image.open(folder / (frame + ".jpg")) as im:
            image = ImageOps.contain(im, (width, height), Image.Resampling.LANCZOS)
            output.paste(image, (x + (width - image.width) // 2, y))
        draw.text((x + 7, y + 6), label, font=small, fill="white", stroke_width=2, stroke_fill="#172433")

    for col, (angle, label) in enumerate([(0, "Front"), (90, "Profile"), (145, "Back")]):
        panel(f"body_{angle}", label, 6 + 396*col, 55, 392, 562)
    panel("neutral", "Neutral light", 1194, 55, 392, 562)
    if (folder / "walk_00.jpg").exists():
        shots = [("walk_08", "Stride"), ("walk_24", "Step"), ("walk_36", "Bump"),
                 ("walk_52", "Reply"), ("walk_71", "Recovery")]
    else:
        shots = [("take_000", "Rest"), ("take_038", "Gesture"), ("take_052", "Reply"),
                 ("take_107", "Return"), ("hands", "Grip")]
    for col, (frame, label) in enumerate(shots):
        panel(frame, label, 6 + 317*col, 633, 313, 400)
    draw.text((16, 1033), "Native Godot views   /   Upper: imported model   /   Lower: production cantina rig",
              font=small, fill="#a3cbd9")
    output.save(folder / "Review.jpg", quality=95)
    if number == 5 and (folder / "chart_64.jpg").exists():
        title = "The old name"
        views = [("mask", "Visor and complexion"), ("harness", "Rear harness"), ("walk_52", "In the cantina")]
        beats = [("chart_50", "Acquire"), ("chart_53", "Retrace"), ("chart_56", "Hold"), ("chart_64", "Release")]
    elif number == 7 and (folder / "listen_65.jpg").exists():
        title = "The missing breath"
        views = [("neutral", "Optics and respirator"), ("turn_1", "Shoulder pickup"), ("walk_52", "In the cantina")]
        beats = [("listen_47", "Reach"), ("listen_51", "Listen"), ("listen_58", "Locate"), ("listen_65", "Release")]
    else:
        return
    output = Image.new("RGB", (1620, 1310), "#101a25")
    draw = ImageDraw.Draw(output)
    draw.text((16, 10), f"{name}   /   {title}", fill="#f3cb91", font=font)
    draw.text((1604, 15), "COSMIC CONFLICT    /    NATIVE GODOT VIEWS", fill="#a3cbd9", font=small, anchor="ra")
    for col, (frame, label) in enumerate(views):
        panel(frame, label, 6+538*col, 53, 530, 760)
    for col, (frame, label) in enumerate(beats):
        panel(frame, label, 6+403*col, 824, 397, 454)
    draw.text((14, 1281), roster[number-1][2], font=small, fill="#a3cbd9")
    output.save(folder / "Details.jpg", quality=95)


if __name__ == "__main__":
    args = argparse.ArgumentParser(description=__doc__)
    args.add_argument("number", type=int, choices=range(1, 51))
    args.add_argument("folder", type=Path)
    options = args.parse_args()
    plate(options.folder, options.number)
