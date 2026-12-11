# Glossary

| Term | Meaning |
|---|---|
| **S2DnG / 10th Anniversary** | "The Settlers II 10th Anniversary" (2006, Funatics, 3D remake). Executables `S2DNG.exe` (game) and `S2DNGEditor.exe` (map editor). Map files `.s2m`. **Not** the 1996 game. |
| **SWD / WLD** | Map formats of the 1996 original / Gold / Return to the Roots. Documented (`02`) but **not importable** by this editor build (decision 0001). |
| **`.s2m`** | 10th Anniversary map/save container (`rc00`), payload described in `rules/payload-layout.md`. |
| **rc00** | Game tag in the container header (bytes 4–7). |
| **Payload** | Decoded (decrypted + decompressed) content of an `.s2m`. |
| **Node / logic node / cell** | One point of the w×h logical hex grid (x, y). Start positions, grid states, patterns, resources, territory are per node. |
| **Fine grid / fine point** | The (4w+1)×(4h+1) elevation grid; node (x,y) = fine point (4x+2·(y&1), 4y). The editor status bar shows **Fine** coordinates by default. |
| **Logic coordinates** | (x, y) node indices as stored in the file. |
| **Odd-row shift** | Odd rows are shifted right by half a node (hex layout). Neighbour formulas in `rules/coordinates-and-hex-grid.md`. |
| **Memory direction** | N/S/NE/… defined by the stored y (N = smaller y). The editor draws **y upward**, so screen directions are vertically mirrored (y-flip). |
| **Pattern** | Terrain texture id per node (meadow, sand, rock, seaground …). |
| **Grid state** | Per-node u32 bit flags (water, coastal, mining, height-blocked, deposit, for_building, large doodad …). Derived data. |
| **for_building** | Grid-state bit 9: node's terrain allows buildings (meadow patterns). |
| **Mining node** | Rock pattern node where ore can lie (bit 4). |
| **Height-blocked** | Bit 6: too steep (exact rule unknown). |
| **Deposit** | Tree / stone resource object placed on a node (108-byte record); sets bit 7. |
| **Resource layer** | Per-node (amount 0–7, good id): coal, iron, gold, stone, fish. |
| **Continent** | Connected region (water or land) of the map, derived layer (`MapSys.continents`). |
| **Building site** | Per node: large / medium / small / flag-only, computed by the editor from flags + elevation (`rules/building-sites.md`). |
| **Footprint rule** | Our model: flag spot NE, large needs W/SW/SE, nodes must be ok (buildable, no deposit/doodad). |
| **Construction Site View** | Editor View menu item drawing castle (large) / house (smaller) / flag icons per node. |
| **Statistics** | Editor Tools ▸ Statistics dialog: ground truth for counts. |
| **Map Validation** | Editor Tools ▸ Map Validation (errors only). |
| **Go to ▸ Player N** | Top-level editor menu entry that centres the view on a start pin. |
| **Template** | A shipped `.s2m` whose struct headers we reuse (`sp01_big_fish`, 125×125, 2 starts). |
| **Route A / B / C** | A: SWD import (dead). B: write `.s2m` by template-and-patch (chosen). C: height-map image import in the editor (untested fallback). |
| **M1–M5** | Milestones (`decisions/0004`). |
| **Probe map** | Synthetic map with isolated features to calibrate the editor's rules (`probe1`, `probe2`). |
| **`_resaved` / `_USER`** | Suffix of files the user saved from the editor (ground truth). `_USER` = hand-edited by the user in the editor. |
| **Porting Kit / Wineskin** | macOS wrapper (Wine 6.0.2 CX 21.2) that runs the GOG Windows game; Retina mode must be off. |
| **Verified / sourced / hypothesis** | ✅ checked by us against real files/editor · 📖 from a named external source · ❓ unknown/assumption. |
