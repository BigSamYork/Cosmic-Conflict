"""Pack tileable shelf relief, settled snow and loose spindrift for Cryo."""

from pathlib import Path

import numpy as np
from PIL import Image

from fleet.tile_fields import grid, lattice, smooth


def bake():
    rng = np.random.default_rng(44091)
    y, x = grid(768)
    # All grains follow one prevailing wind. Drift margins can break and
    # rejoin without curling an entire section of snow around a fixed axis.
    shift = lattice(rng, x, y, 3, 5)
    bend = y + 0.045 * shift + 0.008 * lattice(rng, x, y, 8, 13)
    bank = lattice(rng, x, bend, 4, 9)
    leeward = lattice(rng, x, bend, 9, 26)
    ridge = lattice(rng, x, bend, 15, 53)
    rough = lattice(rng, x, y, 61, 104)
    grain = lattice(rng, x, y, 319, 388)
    apron = smooth(-0.62, 0.46, 0.63 * bank + 0.26 * leeward + 0.15 * rough)
    scallop = smooth(-0.42, 0.76, leeward + 0.29 * ridge + 0.18 * bank)
    crust = 0.35 * bank + 0.65 * scallop + 0.20 * apron
    cut = np.roll(crust, -1, axis=0) - np.roll(crust, 1, axis=0)
    relief = (0.49 + 0.21 * crust + 0.055 * ridge + 0.081 * rough
              + 0.078 * grain + 0.088 * np.tanh(9.5 * cut))
    pack = 0.24 + 0.53 * apron + 0.13 * leeward + 0.074 * ridge + 0.033 * rough

    # The blue channel is independent of the relief and moves over it at
    # two speeds. Long powder trains thin into small disconnected strands.
    eddy = y + 0.023 * lattice(rng, x, y, 5, 6) + 0.004 * ridge
    gust = lattice(rng, x, eddy, 5, 14)
    streak = lattice(rng, x, eddy, 7, 41)
    strand = lattice(rng, x, eddy, 17, 93)
    envelope = smooth(-0.25, 0.66, lattice(rng, x, y, 5, 7) + 0.27 * gust)
    powder = 0.53 * gust + 0.35 * streak + 0.25 * strand + 0.12 * rough
    spindrift = smooth(-0.24, 0.65, powder) * envelope
    packed = np.dstack((relief, pack, spindrift))
    target = Path(__file__).resolve().parents[1] / "current_dev/assets/ground/cryo_snow.png"
    Image.fromarray(np.rint(np.clip(packed, 0, 1) * 255).astype("uint8")).save(target, optimize=True)


if __name__ == "__main__":
    bake()
