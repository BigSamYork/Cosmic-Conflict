"""Build the station travellers' atlases using the game's facial and garment swatches."""
from pathlib import Path
import sys

import cv2
import numpy as np
from PIL import Image


def zephyr_complexion(x, y):
    # Both speech swatches share the same sun damage and expression lines.
    rng = np.random.default_rng(503)
    n = x.shape[0]
    dx = (x-.5)*330
    down = (y-.5)*330
    cheek = np.abs(dx)
    pores = rng.normal(size=x.shape)
    mottling = cv2.GaussianBlur(pores, (0,0), 6) * 18
    pigment = np.zeros_like(x)
    for _ in range(104):
        u = rng.choice((-1,1)) * rng.uniform(22,82)
        v = rng.normal(39,14) + .19*(abs(u)-44)
        r = rng.uniform(.52,2.1)
        cv2.ellipse(pigment, (round(n*(.5+u/330)), round(n*(.5+v/330))),
                    (round(r*n/330),round(r*n/420)), rng.uniform(-55,55), 0,360,rng.uniform(.14,.46),-1)
    pigment = cv2.GaussianBlur(pigment, (0,0), .8)
    shade = 1 + .025*mottling + .027*pores

    def crease(distance, length, width, depth):
        d = (distance + .22*mottling + .12*pores)/width
        return length * depth * (.48*np.exp(-((d-1.65)/1.25)**2) - np.exp(-d*d))

    t = (down - 42)/56
    fold = cheek - (22 + 26*t + 6*np.sin(3.1*t) + .035*dx)
    shade += crease(fold, np.sin(np.pi*np.clip(t,0,1)), 1.85+.44*np.sin(t*8), .19)
    shade += crease(fold-5.6, np.exp(-((t-.48)/.22)**2), .96, .09)
    shade += crease(cheek-39-.29*(down-88), np.exp(-((down-96+.07*dx)/11)**2), 1.48, .17)
    shade += crease(down-110+.006*dx**2, np.exp(-(dx/23)**2), 1.86, .16)
    for j in range(3):
        curve = 20 + 4.7*j + .18*(cheek-54) - .007*(cheek-57)**2 + .03*dx
        shade += crease(down-curve, np.exp(-((cheek-53-6*j)/20)**2), .86, .24-.035*j)
    flush = np.exp(-((cheek-47)/27)**2-((down-45)/18)**2)
    return (shade[...,None] * (1-pigment[...,None]*[.72,.97,1.03])
            * (1+flush[...,None]*[.063,-.012,-.023]))


def build(folder, mira=False, zephyr=False):
    assets = Path(__file__).resolve().parents[2] / "current_dev" / "assets" / "frontier"
    counter, blink, jackets, sides = [
        np.asarray(Image.open(assets / name).convert("RGB"), dtype=np.float32)
        for name in ("cantina.png", "cantina_dialogue.png", "uniforms.png", "profiles.png")
    ]
    rng = np.random.default_rng(6005 if zephyr else 6026 if mira else 6006)
    n = 512 if mira or zephyr else 320
    y, x = np.mgrid[:n, :n] / (n - 1)
    grain = rng.normal(0, .037, (n, n))
    weave = np.sin(474*x + 5*np.sin(28*y)) * np.cos(477*y)
    complexion = zephyr_complexion(x,y) if zephyr else None

    def sample(image, u, v):
        return cv2.remap(image, u.astype("f4"), v.astype("f4"), cv2.INTER_CUBIC,
                         borderMode=cv2.BORDER_REFLECT_101)

    def fabric(image, rect, tint, strength, texture=.05):
        left, top, width, height = rect
        rgb = sample(image, left + width*x, top + height*y)
        luma = rgb @ [.32, .57, .11]
        variation = np.clip((luma + 13)/(luma.mean() + 13), .19, 2.23)
        shade = 1 + strength*(variation - 1) + grain + texture*weave
        return np.asarray(tint) * shade[..., None]

    def orbital(image):
        # Flatten the source's oblique eye line onto the new, symmetric face UVs.
        dx = (x-.5)*.33
        h = (.5-y)*.33
        if mira or zephyr:
            # Use the nearer eye for both sockets, then move the mouth and
            # nose to the new face's midline. Exclude the old fringe entirely.
            u = 1779 - (np.abs(dx)-.046)*546
            v = 217 + (.007-h)*604 + .18*(u-1779)
            nose = np.clip((.0-h)/.035,0,1)
            u += (1805 - np.abs(dx)*537-u)*nose
            v += (222 - h*598 + .18*(u-1805)-v)*nose
            lips = np.clip((-h-.05)/.024,0,1)[...,None]
            lip_map = sample(image,1799+dx*470,272-(h+.084)*578+.21*dx*470)
            patch = sample(image, u, v)*(1-lips)+lip_map*lips
            weight = np.clip((.089-np.abs(dx))/.027,0,1)*np.clip((.055-h)/.018,0,1)*np.clip((h+.141)/.023,0,1)
            skin = np.array([178,110,74])*(1+grain[..., None]*.65)
            patch = skin + weight[..., None]*(patch-skin)
            patch *= np.array([.97,1.04,1.15])
            if complexion is not None:
                patch *= np.array([.96,.90,.85])
                patch *= (1.-.38*np.clip((h+.024)/.065,0.,1.))[...,None]
                patch *= complexion
            return patch * (1.01 - 14*dx**2 + grain*.48)[...,None]
        u = 260 + (np.abs(dx)-.046)*530
        u += 2.1*np.sin(32*h) + .9*np.sin(53*dx)
        v = 199 - (h-.007)*480 + 2*np.sin(29*dx)
        patch = sample(image, u, v)
        skin = np.array([129, 74, 46]) * (1 + grain[..., None])
        weight = np.clip((.106-np.abs(dx))/.025, 0, 1) * np.clip((.102-np.abs(h))/.041, 0, 1)
        patch = skin + (patch-skin)*weight[..., None]
        occlusion = np.clip(1.04 - np.maximum(0,h-.02)*8 - 31*dx**2, .24, 1.)
        return patch * [1.08, 1.19, 1.28] * (occlusion + grain*.3)[..., None]

    tiles = [
        fabric(jackets, (730, 179, 66, 24), (154, 106, 56), .55),
        fabric(sides, (116, 370, 118, 191), (126, 110, 85), .72),
        fabric(counter, (278, 473, 55, 22), (171, 131, 78), .48, 0),
        orbital(counter),
        np.broadcast_to([107, 235, 215], (n, n, 3)),
        fabric(jackets, (749, 242, 72, 73), (81, 80, 74), .52, .01),
        fabric(counter, (368, 587, 39, 32), (34, 33, 32), .49, .01),
        fabric(jackets, (639, 465, 66, 101), (91, 58, 37), .55),
        fabric(jackets, (610, 373, 66, 55), (200, 169, 113), .54),
        fabric(counter, (322, 489, 16, 40), (44, 52, 51), .36, 0),
        fabric(jackets, (641, 382, 182, 31), (143, 93, 44), .66),
        orbital(blink)
    ]
    if mira:
        tiles[0] = fabric(jackets, (723,380,82,61), (43,53,69), .38)
        tiles[1] = fabric(jackets, (639,465,66,101), (67,78,94), .48)
        tiles[6] = fabric(counter, (368,587,39,32), (31,24,22), .37, .01)
        tiles[10] = fabric(jackets, (641,382,182,31), (50,60,75), .49)
    if zephyr:
        tiles[0] = fabric(jackets, (730,179,66,24), (179,114,53), .54)
        tiles[1] = fabric(sides, (116,370,118,191), (119,103,83), .46)
        tiles[4] = np.broadcast_to([63,173,201], (n,n,3))
        tiles[6] = fabric(jackets, (639,465,66,101), (73,62,52), .58)
        tiles[9] = fabric(counter, (322,489,16,40), (19,46,61), .24, 0)
    atlas = np.vstack([np.hstack(tiles[i:i+4]) for i in (8, 4, 0)])
    name = "zephyr" if zephyr else "mira" if mira else "mara"
    Image.fromarray(np.clip(atlas, 0, 255).astype("uint8")).save(folder / f"{name}_dye.png")


if __name__ == "__main__":
    build(Path(sys.argv[1]), "--mira" in sys.argv[2:], "--zephyr" in sys.argv[2:])
