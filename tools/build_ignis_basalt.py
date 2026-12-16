"""Pack a tileable aperture, surface relief and aggregate map for Ignis."""

from pathlib import Path

import numpy as np
from PIL import Image

from fleet.tile_fields import cells, grid, lattice, smooth


def bake():
    rng = np.random.default_rng(90831)
    y, x = grid(1024)

    # Broad fault blocks shear along two directions. Use a deformed
    # fracture network, interrupt its shorter branches with old crust
    # and cut a narrower second set of joints through a few younger flows.
    shear = lattice(rng, x, y, 4, 3)
    mantle = lattice(rng, x, y, 7, 6)
    curl = lattice(rng, x, y, 14, 16)
    chips = lattice(rng, x, y, 51, 55)
    u = x + 0.064 * shear + 0.013 * curl + 0.0023 * chips
    v = y + 0.042 * mantle + 0.007 * lattice(rng, x, y, 23, 27)
    _, fault, block = cells(rng, u, v, 6, 4)
    _, second, _ = cells(rng, v + 0.018 * shear, -u + 0.006 * chips, 12, 15)
    bridge = lattice(rng, u, v, 17, 19) + 0.25 * chips
    field = 0.54 * mantle + 0.31 * curl + 0.15 * shear
    aperture = 0.021 + 0.094 * smooth(-0.38, 0.49, field + 0.39 * bridge)
    edge = 0.82 * np.exp(-(fault / aperture) ** 1.42)
    gap = smooth(-0.42, 0.01, bridge + 0.31 * shear)
    sliver = np.exp(-(second / 0.059) ** 1.5)
    sliver *= smooth(-0.12, 0.47, field + 0.28 * bridge - 1.1 * fault)
    clast, seam, iron = cells(rng, u, v, 48, 53)
    tile = smooth(0.02, 0.16, seam) * (1 - smooth(0.19, 0.52, clast))
    lid = smooth(0.48, 0.84, tile * iron + 0.24 * chips)
    openings = np.maximum(edge * gap * 1.26, 0.66 * sliver) * (1 - 0.90 * lid)

    # A vesicle field gathers in pockets, with a shallow raised lip and
    # shadowed interior. Lighting direction comes from the in-game sky.
    vesicle, _, scatter = cells(rng, x, y, 198, 187)
    porous = smooth(-0.52, 0.56, field + 0.28 * chips)
    pit = 1 - smooth(0.05, 0.15 + 0.21 * scatter, vesicle)
    pit *= 0.18 + 0.82 * porous
    grit = lattice(rng, x, y, 311, 307)
    joint = np.exp(-fault * 6.4)
    lip = np.exp(-((fault - aperture * 1.36) / 0.078) ** 2)
    relief = (0.59 + 0.17 * field + 0.084 * chips + 0.085 * grit + 0.07 * block
              + 0.10 * lip - 0.25 * joint - 0.21 * openings - 0.14 * sliver
              - 0.23 * pit + 0.12 * (tile - 0.5))
    aggregate = (0.42 + 0.24 * field + 0.12 * chips + 0.10 * curl
                 + 0.23 * iron + 0.13 * grit - 0.31 * pit)
    packed = np.dstack((openings, relief, aggregate))
    target = Path(__file__).resolve().parents[1] / "current_dev/assets/ground/ignis_basalt.png"
    Image.fromarray(np.rint(255 * np.clip(packed, 0, 1)).astype("uint8")).save(target, optimize=True)


if __name__ == "__main__":
    bake()
