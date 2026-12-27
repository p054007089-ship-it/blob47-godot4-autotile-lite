# Blob47 Lite - free 47-tile blob autotile theme + bitmask tools

[![License: MIT code / CC0 art](https://img.shields.io/badge/License-MIT_code_%7C_CC0_art-brightgreen.svg)](LICENSE)
[![Python: 3.9+ stdlib](https://img.shields.io/badge/Python-3.9%2B_zero_deps-blue.svg)](#quick-start)

A tiny, zero-dependency Python toolkit for **47-tile minimal blob autotiling** in 2D pixel games:

* **1 free CC0 theme** (Stone Dungeon) as 47-tile PNG sheets in **16x16 and 32x32**, strictly binary alpha (`0` or `255`, no anti-aliased fringes).
* A **bitmask table** that proves how 256 neighbour combinations collapse to exactly 47 tiles.
* A **verifier** that checks any 47-tile sheet: dimensions, binary alpha, 47 unique non-empty tiles, empty 48th slot.

All pixels are deterministic integer geometry. **No generative AI art.**

<p align="center">
  <a href="https://p054007089.itch.io/blob47-godot4-autotile-studio" target="_blank" rel="noopener">
    <img src="https://img.itch.zone/aW1nLzM1MDA4MDAzLmdpZg==/original/hfAFbH.gif" alt="47-Tile Blob Autotile Studio live preview" width="630" />
  </a>
  <br />
  <strong><a href="https://p054007089.itch.io/blob47-godot4-autotile-studio" target="_blank" rel="noopener">&#9654; Paint Live in the Free Browser Studio on itch.io</a></strong>
</p>

## Why 47 and not 256?

An 8-neighbour tile mask has `2^8 = 256` combinations. A diagonal neighbour only changes the silhouette when **both** adjacent side
neighbours are solid, so every diagonal bit is cleared unless its two side bits are set. That leaves exactly **47** unique tiles.

```python
def canonical(mask):          # bits: N=1 NE=2 E=4 SE=8 S=16 SW=32 W=64 NW=128
    m = mask & 255
    if not (m & 1 and m & 4):   m &= ~2     # NE needs N and E
    if not (m & 4 and m & 16):  m &= ~8     # SE needs E and S
    if not (m & 16 and m & 64): m &= ~32    # SW needs S and W
    if not (m & 64 and m & 1):  m &= ~128   # NW needs W and N
    return m & 255
```

## Quick start

```bash
git clone https://github.com/p054007089-ship-it/blob47-godot4-autotile-lite.git
cd blob47-godot4-autotile-lite

python3 blob47_lite.py masks                      # the 47 canonical masks, in sheet order (8 columns x 6 rows)
python3 blob47_lite.py table                      # all 256 raw neighbourhoods -> mask -> tile index
python3 blob47_lite.py gen --out tiles            # regenerate the free sheets (16 and 32 px)
python3 blob47_lite.py verify tiles/16/stone_dungeon_blob47_16.png --size 16
python3 -I -m unittest discover -s tests          # run the bundled tests
```

Sheet layout: 8 columns x 6 rows, tile `i` sits at column `i % 8`, row `i // 8`; the 48th slot is empty. Tile order is the sorted
list printed by `masks`. To pick a tile in your engine, build the 8-bit neighbour mask of a cell, run it through `canonical`, and
look up its index in that list.

## Lite vs Pro

| Capability | Lite (this repo) | [Blob47 Autotile Studio Pro ($3.99 with code `LAUNCH`, regular $5.99)](https://hocheung5.gumroad.com/l/blob47-godot4-autotile-studio/LAUNCH) |
| :--- | :---: | :---: |
| 1 free CC0 theme (16 and 32 px), bitmask table, sheet verifier | Included | Included |
| 10 CC0 themes x 47 tiles in 16 and 32 px | - | Included |
| 20 Godot 4 `TileSet` `.tres` files with terrain peering bits | - | Included |
| Unity RuleTile manifests (47 rules each) + importer script | - | Included |
| Offline painter, custom-theme generator, 24-test verifier suite | - | Included |

## Honest scope

* Pixel art is deterministic procedural geometry, released as CC0 1.0 (art) and MIT (code).
* Sheets are verified by this repo's automated tests (47 unique tiles, binary alpha, generator output equals the committed PNGs).
* Lite is single-terrain only (one theme) and does not write engine files. AI coding and documentation assistants were used while authoring.

## License

Code: MIT, see [LICENSE](LICENSE). Art in `tiles/`: CC0 1.0, see [LICENSE-ART-CC0.txt](LICENSE-ART-CC0.txt).
