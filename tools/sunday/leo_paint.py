"""Paint Leo's 4×3 Voyager dye sheet from local Frontier swatches only.

Run with the sunday-render interpreter: leo_paint.py <Voyagers\\10_Leo>
"""
from pathlib import Path

import cv2
import numpy as np
from PIL import Image

if __package__:
    from . import voyager_leo as leo
else:
    import voyager_leo as leo


SIZE = 512


def _sample(image, u, v):
    return cv2.remap(image, u.astype("f4"), v.astype("f4"), cv2.INTER_CUBIC,
                     borderMode=cv2.BORDER_REFLECT_101)


def _grain(image, u, v):
    # Fold repeated negative coordinates into the swatch before interpolation.
    h, w = image.shape[:2]
    u = abs((u+w-1) % (2*w-2) - (w-1))
    v = abs((v+h-1) % (2*h-2) - (h-1))
    patch = _sample(image, u, v).mean(axis=2)
    return patch - cv2.GaussianBlur(patch, (0, 0), 2.4)


def _ramp(a, b, t):
    r = np.clip((t-a)/(b-a), 0, 1)
    return r*r*(3-2*r)


def _wash(rgb, pigment, weight):
    return rgb + weight[..., None]*(pigment-rgb)


def _portrait(u, v, skin, scalp, iris, resting, speaking, rng):
    # Invert Sculpt.save's UV gutter at texel centres. Both expression plates
    # use one pigmentation pass; never resample the jaw or brows during speech.
    x, y = (u-.5)*leo.UV_SPAN*1000/.93, (v-.5)*leo.UV_SPAN*1000/.93
    a = abs(x)
    upper, lower = np.array([leo.lids(i) for i in x[0]]).T
    arch = np.array([leo.brow(i) for i in x[0]])
    seam = np.array([leo.mouth(i) for i in x[0]])
    grit = rng.normal(size=x.shape)
    blotch = cv2.GaussianBlur(grit, (0, 0), 4)*12

    def spot(cx, cy, w, h):
        return np.exp(-((a-cx)/w)**2 - ((y-cy)/h)**2)

    def fold(d, weight, width):
        t = (d+.22*blotch+.08*grit)/width
        return weight*(.37*np.exp(-((t-1.8)/1.4)**2)-np.exp(-t*t))

    # Use the high frequencies of clean jaw and temple skin, not the
    # source head's painted eye, mouth or hairline.
    pores = _grain(scalp[358:412, 337:388], x*.87+6*np.sin(y*.08), y*.86+x*.13)
    value = (1 + .027*grit + .023*blotch + .005*np.clip(pores, -12, 12)
             - .20*_ramp(62, 130, a) - .12*_ramp(107, 159, y)
             - .17*_ramp(44, 94, -y) - .39*spot(44, -9, 37, 20)
             + .076*spot(54, 20, 35, 16) - .11*spot(79, 61, 19, 28)
             - .24*spot(16, 19, 9, 27) + .085*spot(0, 22, 10, 36)
             + .11*spot(0, 38, 9, 5) - .21*spot(0, 51, 23, 6)
             - .105*spot(0, 63, 5, 10) - .2*spot(0, 103, 25, 6)
             + .075*spot(0, 121, 32, 13) - .11*spot(0, 131, 4, 9))
    crease = 24 + .45*(y-48) + 5*np.sin((y-48)*.067) + .02*x
    value += fold(a-crease, .17*spot(37, 68, 36, 23), 1.42)
    value += fold(a-24+.014*(y-40)**2, .25*spot(22, 44, 12, 8), 1.54)
    value += fold(a-7+.17*(y+28), .16*spot(7, -34, 11, 13), 1.62)
    value += fold(y-lower-7, .19*spot(48, 7, 27, 13), 1.5)
    for j in range(2):
        value += fold(y+49+7*j+.006*x*x+1.3*np.sin(.13*x+j),
                      .11*spot(22, -56, 32, 25), 1.07)
        value += fold(y+7-(.2+.24*j)*(a-72)-.04*x,
                      .14*spot(78, -4, 12, 16), .96)
    flush = spot(45, 32, 29, 19) + .68*spot(0, 41, 25, 12)
    face = skin*value[..., None]*(1 + flush[..., None]*[.052, -.034, -.037])
    nostril = ((a-12.4)/5.6)**2 + ((y-47.7+.23*(a-13)-.036*(a-13)**2)/2.8)**2
    face = _wash(face, np.array([42, 22, 16]), _ramp(2.7, .06, nostril))
    face *= (1-.18*spot(13, 48, 10, 5)+.11*spot(18, 41, 5, 4))[..., None]

    # Burnt umber stubble: a close shave at the cheeks, thicker around
    # the cleft, a deliberate break between moustache and lower lip.
    stubble = _grain(scalp[165:350, 75:170], 1.15*x+.08*y, 1.17*y+.1*a)
    whiskers = _ramp(87, 122, a+.75*(y-31)+2*blotch)
    whiskers = np.maximum(whiskers, _ramp(103, 125, y+1.4*blotch))
    whiskers = np.maximum(whiskers, .83*spot(17, 71+.006*a*a, 22, 8))
    whiskers = np.maximum(whiskers, .78*spot(0, 104, 15, 6))
    whiskers *= _ramp(0, 37, y+.2*a)*(1-.72*spot(0, 85, 40, 12))
    face = _wash(face, np.array([47, 37, 35]),
                 whiskers*np.clip(.36-.0048*stubble+.053*grit, .1, .9))

    d = a - 46
    extent = _ramp(29, 21, abs(d))
    brow_weight = _ramp(9, 18, a)*_ramp(81, 55, a)
    stroke = y-arch + .7*blotch + .47*grit
    fibers = np.sin(y*3.8 + 2*np.sin(x*.25) + a*(2.4-.024*a))
    strands = np.exp(-(stroke/(3.1+3.6*brow_weight))**2)
    face = _wash(face, np.array([45, 28, 21]), np.clip(
        (1.18+.14*fibers+.11*grit)*strands*brow_weight, 0, .99))
    crease = fold(y-upper+5.7, .30*extent, 1.27)
    face *= (1 + crease + .12*extent*np.exp(-((y-upper+2.5)/1.8)**2))[..., None]
    # Warm limbus and tear duct. The shader adds a moving pupil and catchlight
    # at p = (±.1394,-.0212), hence no light painted onto the shut plate.
    slit = _ramp(-1.1, .9, np.minimum(y-upper, lower-y))
    slit *= _ramp(27, 23, abs(d))
    eye = _sample(iris, 693+3.05*d, 588+3.05*(y+7))
    eye *= (.83-.32*_ramp(9, 26, abs(d))-.33*np.exp(-((y-upper)/4.6)**2))[..., None]
    eye *= np.array([1., .94, .89])
    eye = _wash(eye, np.array([136, 71, 56]), _ramp(-16, -26, d))
    open_eyes = _wash(face, eye, slit)
    open_eyes = _wash(open_eyes, np.array([39, 22, 17]),
                      .93*extent*np.exp(-((y-upper+.15)/1.5)**2))
    open_eyes *= (1 + fold(y-lower-.45, .32*extent, 1.24))[..., None]
    shut_line = lower - 1.6 - .003*d*d
    closed = face*(1+.12*spot(46, -10, 21, 6))[..., None]
    closed = _wash(closed, np.array([48, 25, 17]),
                   .97*extent*np.exp(-((y-shut_line+.13*grit)/1.79)**2))

    def lips(base, image, talk):
        # Undo the foreshortening and sloped seam of the counter swatch.
        dx = .49*x
        if talk:
            top = 252.8 + .24*dx + .003*dx*dx
            height = 18.9
        else:
            top = 246.9 + .15*dx + .012*dx*dx
            height = 9.9
        patch = _sample(image, 286+dx, top + (y-seam)*.88)
        patch = patch*[1.02, 1.06, 1.03] + [8, 5, 4]
        falloff = ((y-seam)/height)**2 + (x/40)**4
        weight = _ramp(1.64, .37, falloff)
        return _wash(base, patch*(1+.024*grit)[..., None], weight)

    return lips(open_eyes, resting, False), lips(closed, speaking, True)


def build(folder):
    assets = Path(__file__).resolve().parents[2] / "current_dev" / "assets" / "frontier"

    def swatch(name):
        with Image.open(assets / name) as image:
            return np.asarray(image.convert("RGB"), dtype=np.float32)

    rng = np.random.default_rng(1010)
    v, u = (np.mgrid[:SIZE, :SIZE]+.5)/SIZE
    codes = leo.PALETTE.split() + [leo.TILE_OVERRIDES[i] for i in range(5, 12)]
    colors = [np.array(list(bytes.fromhex(code)), dtype=float) for code in codes]
    counter, talk = swatch("cantina.png"), swatch("cantina_dialogue.png")
    cloth, scalp = swatch("uniforms.png"), swatch(Path("cryo") / "head_1.webp")
    neutral, dialogue = _portrait(u, v, colors[3], scalp,
                                   swatch(Path("ignis") / "head_0.webp"), counter, talk, rng)

    def material(tile, source, rect, contrast, weave=0):
        x, y, w, h = rect
        sample = _sample(source, x+u*w, y+v*h).mean(axis=2)
        grain = rng.normal(0, .022, u.shape)
        twill = np.cos(622*u + 3*np.sin(27*v))*np.sin(620*v)
        wear = np.clip((sample+17)/(sample.mean()+17)-1, -.86, 1.55)
        return colors[tile]*(1+contrast*wear+grain+weave*twill)[..., None]

    tiles = [
        material(0, cloth, (1672, 511, 50, 69), .32, .048),
        material(1, cloth, (1695, 563, 34, 17), .22, .011),
        material(2, counter, (278, 473, 55, 22), .29),
        neutral,
        np.broadcast_to(colors[4], (*u.shape, 3)),
        material(5, counter, (322, 489, 16, 40), .37),
        material(6, cloth, (1792, 532, 50, 95), .28, .029),
        material(7, cloth, (1810, 426, 42, 46), .36, .043),
        material(8, scalp, (629, 66, 127, 107), .62),
        material(9, counter, (1147, 410, 22, 25), .22),
        material(10, cloth, (1584, 593, 42, 49), .31, .036),
        dialogue,
    ]
    atlas = np.vstack([np.hstack(tiles[i:i+4]) for i in (8, 4, 0)])
    folder = Path(folder)
    folder.mkdir(exist_ok=True, parents=True)
    Image.fromarray(np.clip(atlas, 0, 255).astype("uint8")).save(folder / "leo_dye.png")


if __name__ == "__main__":
    import sys
    build(sys.argv[1])
