# 16 — Route B: writing `.s2m` by template-and-patch (plan, verified layout, first experiments)

**Decision (user, 2026-11-26 21:10): "Let's try Route B."** (Route A, SWD import through the editor, is dead in this build — see `15`.)
Tags: ✅ verified by us · 📖 third-party description (`S2-modders/s2-map-format`, no licence: facts only) · ❓ unknown/hypothesis.

## 16.1 What we can already do (all ✅, tools in `tools/`)
| Capability | Evidence |
|---|---|
| Decode any `.s2m` container (`rc00`) | `s2m_container.py`: payload CRC + size valid on all 36 shipped maps and the user's re-save |
| **Encode** a container from a payload | **74/74 decode→encode→decode round-trips are payload-identical** (37 maps × {literal-only, compressed}). Our compressor output is *valid but not byte-identical* to the game's (361,242 vs 361,791 bytes for `tutorial01` — same ballpark); payloads are padded with zeros to a multiple of **128** like the editor does |
| Parse the payload layout | `s2m_layout.py`: parses **25 of 37** maps and tiles each payload **exactly** (every versioned struct is checked against crc32(name)); the 12 failures are the 10 campaign maps + `Presentation` + `X_MediterranDemo` (contain triggers/scripts or other MapInfo/Logic variants — not needed for generated skirmish maps) |
| Patch a template and re-encode | `s2m_patch.py`: rename, new GUID, elevation bump, pattern change, start-position move; result re-parses and re-decodes |

## 16.2 Payload map (MapInfo version 7; offsets for `tutorial01` 80×80; ✅ unless marked)
| # | Section | Layout / size | What we understand | Unknown / risk |
|---|---|---|---|---|
| 1 | **MapInfo** (262 B) | `Version("MapInfo", v7)`; `Array<PatternCursor>` **start positions** (20 B each: 12 B version header + x,y u32 in *pattern-cell* coordinates); **map name** (u32 len + UTF-8; stored once); **width,height** (u32,u32); 8×player type (u32); 8×(nation,colour,team,difficulty) (4×u32); mission target (u32, 0=none); idk (u32); **file type** (u32, 10 = map, 1 = savegame); **`Core UUID`** = `VersionI`(16 B)+**u128 id** | ✅ start positions, name, dims, GUID. ✅ the "random 16 bytes" that changes on every editor save is this id | player/nation/team u32 values are copied from the template (semantics 📖). The 📖 description is for MapInfo v9 (newer game); v7 ends right after the id |
| 2 | **Logic** (60 B) | `LogicSystem` v7; uuid-generator `u64`; init; 3×`f32` times; `TriggerSystem` array (0 entries in skirmish maps); tick `u32` | ✅ (skirmish maps have 0 triggers) | triggers/scripts for campaign maps (parse fails there) |
| 3 | **Elevation** (412,216 B) | `MapSystem`, w,h; `ElevationMap`: `min_elevation` (i32, −100 in all samples), then a grid **(4w+1)×(4h+1) of i32**, row-major | ✅ min/max (−22890…24015 for tutorial01) **equals the editor's Statistics** exactly. Heights are corner samples at 4× the pattern resolution; sea level 0 | unit scale vs. gameplay slope limits (what makes a site non-buildable) ❓ |
| 4 | **Patterns** (25,620 B) | `PatternMap`: `u32 count` then **w·h u32 terrain-pattern ids** (e.g. seaground `0xbabeb00b`, meadow `0xbfe4e8e3`, rock `0xd00faffe`, sand `0xbadeb00d`) | ✅ counts equal the editor Statistics (seaground 3194, meadow 1190). 📖 id list in `03` | which ids are allowed in which "graphics set" (Standard/Mediterran), transitions between patterns |
| 5 | **Grid states** (25,620 B) | `GridStatesMap`: `u32 count`, w·h **u32 bit-flags**. Verified bits (✅ by comparing counts with the editor): **bit2 water = 2925** (= editor "Water"), **bit7 has_deposit = 771** (= number of deposits), **bit10 large_doodad = 40** (= blocking doodads). Other bits per 📖: 0 blocked, 1 road, 3 coastal, 4 mining, 5 border, 6 height-blocked, 8 footprint, **9 for_building**, 11+ harbour flags | partly ✅ | ❗ **derived data**: it is a function of elevation/patterns/objects. Does the game **recompute it on load, or trust the file?** — decided by experiments rb04/rb05 |
| 6 | **Resources** (51,224 B) | `Map Resources`: w·h × (u32 amount 0–7, u32 good-or-`0xffffffff`). Goods ids: fish `0x4012e5a3`, coal `0x7068dcd3`, iron ore `0xec5020be`, gold `0x4f41c633`, stone `0x55e952d3` | ✅ totals equal the editor Statistics (Fish 550, Coal 87, IronOre 48, Stone 23, Gold 22); amount is 0 or 7 in tutorial01 | semantics of amount 1–6; water wells ("Water" good) |
| 7 | **Territory** (25,624 B) | `Map Territory`: w·h × u32, `0xffffffff` = nobody | ✅ all unowned in a fresh map | — |
| 8 | **Exploration/fog** (204,824 B) | `Map Exploration`: w·h × 8 players × u32 bool | ✅ **its `VersionI` version is 0 in all shipped files and 1 in the editor re-save** — that is the "0→1 counter" we saw (a *format version*, not a counter) | what the editor does with unexplored state at game start |
| 9 | **Continents** (28,216 B) | `Map Continents` v1: w·h × u32 continent id; array of continents (tile count, init, id, bounding region 4×u32, **positions array**, **adjacent-continent ids**); total tiles | ✅ parse; counts vary (19–530 per map) | ❗ derived (flood-fill regions like SWD's passable-area table). Must be recomputed for new terrain: exact definition (water/land/blocked? hex vs square adjacency?) ❓ |
| 10 | **Deposits** (83,288 B) | `resources` v4: array of 108-byte records: type id (trees `0x7e99ce73`…, stones, fields), version, **uuid** (u64, unique), **pattern-cell pos**, building ref, **elevation-cursor pos** (4× scale), growth f32, age, lifetime | ✅ record size; count = editor "Deposits" total (771) | need unique ids; tree growth/age semantics; type id list is 📖 |
| 11 | **Animals + respawn** (1,660 B) | `Resources Animal` records with a movement/path sub-struct (variable) + respawn struct | opaque to us (we only locate its end via the next section's version header) | movement struct layout (📖 exists) — a generator may be able to write **zero animals** (❓ unverified: needs the empty-array layout of the respawn struct; try on a template) |
| 12 | **Doodads** (81,564 B) | `DoodadsSystem`: 3 arrays (non-blocking, lifetime, blocking) of records (type id, version, uuid, elevation-cursor pos; resource signs add a u32 lifetime) | ✅ record sizes: 56 B (60 B for signs); counts ≈ editor "Doodads" | which types exist per graphics set |
| 13 | **Ambients** (260 B) | `Logic Ambients`: array of (type id, pattern-cursor) = 24 B | ✅ | — |
| — | zero padding | to a multiple of 128 | ✅ | whether the loader needs it |

The *whole* payload is covered by these sections; nothing is unexplained except the opaque animal block (✅ tiling check).
Also: the **preview `<name>.bmp`** (128×128, 32-bit BGRA, 65,592 B) must sit beside the map (editor writes it on save; 📖 the AdK map tool says maps crash without it). We copy the template's preview — a generator should render its own.

## 16.3 What a generated map needs (from the layout above)
Per map: (a) MapInfo with name, dims, ≥1 start positions; (b) elevation grid `(4w+1)²`; (c) pattern ids w·h; (d) **grid states** (water/coast/mining/for_building/height-blocked/deposit/large-doodad bits) recomputed from (b)(c)(f)(g); (e) resources w·h; (f) deposits (trees, stone/ore signs?) with unique ids; (g) doodads; (h) **continents** recomputed; (i) ambients (can be 0); (j) animals (can be 0); (k) preview bmp; (l) fresh GUID. The editor itself shows how derived data should look (Statistics + logical views *Free / Blocked / Water / Coast / Mining possible / Construction possible / Height-blocked …*), and 36 shipped maps are the calibration set.

## 16.4 Prioritised experiments (cheap first)
| Pri | Experiment | Status | Decides |
|---|---|---|---|
| 1 | **Payload layout tiles exactly** on all skirmish maps | ✅ done (25/37) | layout is trustworthy |
| 2 | **decode→encode→decode identity** on all maps | ✅ done (74/74) | container writer is correct *as far as our decoder is concerned* |
| 3 | **Game/editor accepts our container**: `rb00_reencode` (identical payload, same name) and `rb03_literal` (uncompressed stream) | **user test** | whether the real loader accepts our encoder (compressor, padding, size/CRC fields) — **the gate for everything else** |
| 4 | Rename: `rb01_renamed`; new GUID: `rb02_newguid` | **user test** | name = file name needed? GUID must be unique/valid? |
| 5 | **Patched elevation**: `rb04_bump` (+2,500 hill over 10×10 cells, grid states untouched) | **user test** | does the editor show the hill (loader uses our elevations) and does the editor/game *recompute* grid states/sites on load? Compare Statistics before/after; re-save and diff (`<name>_resaved.s2m`) |
| 6 | **Patched terrain**: `rb05_sand` (100 cells → sand) | **user test** | same question for patterns; Statistics pattern counts |
| 7 | **Moved start**: `rb06_start` (start (45,38)→(40,33)) | **user test** | start position semantic; HQ placement in game |
| 8 | Calibrate **derived-layer rules** offline: re-derive `gridstates` (water, coast, mining, for_building, height-blocked) and `continents` from elevation+patterns+deposits on 25 maps; target 100 % match | next (offline) | lets us generate consistent maps without trusting loader recomputation |
| 9 | **Resize** a template (e.g. 80→100): needs all w·h layers, the (4w+1)² grid, continents, positions, deposits within bounds | later | variable map size |
| 10 | Empty-slate generator: from the smallest shipped map, clear deposits/doodads/animals, write our own terrain; load in editor; play | later | first real generated map |

Order logic: 3 → 4 → (5,6,7 in parallel); if 3 fails, **stop and debug the encoder** (compare our stream with the game's: token statistics, ring start, padding, size field) — possible causes: the game's loader expects the exact trailing/padding size, a block-aligned compressed stream, or another header field.

## 16.5 Step-by-step for the user (≈ 10 min)
Files are in `~/Documents/s2-experiments/routeB/` (each `.s2m` has its `.bmp` preview beside it). In the editor's dialogs that is **My Documents ▸ s2-experiments ▸ routeB**. Use **File ▸ Open** with the **default file type "Maps Settlers II DNG"**. Restart the editor after a crash. **One attempt per file, in this order**:
1. Open `rb00_reencode.s2m`. Opens? (Yes/No/Crash.) If it opens: **Statistics** window → click **Save to File** → `stats_rb00.txt` in `routeB`; screenshot the numbers (usable area, water %, height range) as `shot_rb00_stats.png`.
2. Open `rb03_literal.s2m` (same map, differently compressed). Yes/No/Crash.
3. **If 1 or 2 failed, stop here and tell us** (we debug the encoder). Otherwise continue:
4. Open `rb01_renamed.s2m` → Yes/No/Crash.
5. Open `rb02_newguid.s2m` → Yes/No/Crash.
6. Open `rb04_bump.s2m`. Is there a **hill** in the bottom-left land area (around map cells x 7–16, y 48–57)? Screenshot `shot_rb04.png`. Statistics ▸ Save to File `stats_rb04.txt` + screenshot of numbers. Then **File ▸ Save as** `rb04_resaved.s2m` in `routeB`.
7. Open `rb05_sand.s2m`. Is the same area now **sand**? Screenshot `shot_rb05.png`; Statistics ▸ Save to File `stats_rb05.txt`; **Save as** `rb05_resaved.s2m`.
8. Open `rb06_start.s2m`. Switch the editor to **Start positions** mode / view start positions: is the marker at about **(40,33)** (originally (45,38))? Screenshot `shot_rb06.png`.
9. *(Optional)* Try to start any file that opened as a **skirmish/free-game map in the game** (you may have to copy it into the game's map folder — tell us where) and say whether it loads and whether you can build.
10. Report: a line per file `rbNN: opens / no / crash — notes`. **We read the game log ourselves** (`~/Documents/S2/dumps/Logfile_0.txt`), no need to copy errors.

What we do with the results: `rb04/rb05` + `…_resaved` tell us whether the editor recomputes derived data (diff of grid states between our file and the editor's re-save); that decides how much of the derived layers we must reproduce exactly.

## 16.7 Results so far (2026-11-26 21:17–21:25; user opened the files, screenshots of the editor's Statistics window)

| File | Result | Check against what we predicted |
|---|---|---|
| `rb04_bump` | ✅ **opens** (editor session started 21:16:32; **no error line in `Logfile_0.txt`**) | Height range **−22890…24015 unchanged — expected** ✅: the hill (peak +2,500, 1,521 corner values changed) sits on land whose heights are ≤ 6,525 after the bump, far below the global maximum 24,015 (at grid (257,195)), and nothing touches the minimum. Sites: **large 825→824, small 136→137** (medium 311, water 2925, patterns/objects unchanged). |
| `rb05_sand` | ✅ **opens, no log error** | Sand **162→261** — exactly our prediction (100 cells set; one was already sand ⇒ +99 ✅); meadow 1190→1143, meadow-dark-small 477→448, seaground 3194→3185, other pattern counts shift by the cells we overwrote. Sites 825/311/136 and water 2925 **unchanged**. |
| `rb06_start` | ✅ **opens, no log error**; Statistics identical to the baseline (expected: a start position is not in the statistics) | Marker position in the editor not yet reported (❓ asked) |
| `rb00_reencode`, `rb03_literal` | ✅ **both open fine** (user report, 21:2x) | **GATE PASSED:** the real editor accepts our container — compressed stream (rb00) **and** literal-only/uncompressed stream (rb03), with the payload unchanged and the original map name. |
| `rb01_renamed`, `rb02_newguid` | ✅ **both open fine** (user, 21:3x) | renaming and a **fresh random map id** are accepted ✅ — **all of rb00–rb09 now confirmed to open** |

### Batch 2, first observation — `rb07_seabed` (user, 21:23; qualitative, no numbers yet)
User: *"between rb06 and rb07 the sea level doesn't seem to change much, the earth types seem to change a bit."* (baseline = `rb06`, identical statistics to `tutorial01`.)
**Our prediction for `rb07` (✅ computed from the file we wrote):** the 100 edited land cells (x 7–16, y 48–57; **none** of them has the water flag) get the sea-floor pattern, no elevation change:

| Pattern | baseline | predicted rb07 |
|---|---|---|
| seaground | 3194 | **3285** (+91; 9 cells were already seaground) |
| meadow | 1190 | 1143 |
| meadow dark small | 477 | 448 |
| meadow yellow flowers | 123 | 117 |
| meadow leaf | 154 | 148 |
| leaf | 196 | 194 |
| sand | 162 | 161 |

Water: **2925 if water comes from elevation** (we changed no height), **≈ 3016–3025 if the editor derived water from the sea-floor pattern**.
Interpretation of the user's words: pattern counts changed ("earth types change a bit") ✅ consistent with the prediction; the "sea level" looked about the same, i.e. **no visible flooding**. That fits "water is defined by elevation (below sea level 0), not by the sea-floor pattern", but a +91-cell change out of 2925 could also be "not much", so this is **suggestive, not conclusive** ❓ — we need the exact Water number (see below).
Why it matters: if water ⇐ elevation, a generator must make *heights* consistent with the water/land it wants, and the seaground pattern is only the texture under water (the editor's own `CreateSeaground` preset "generates sea beds at positions located below zero height" — 📖 manual — points the same way).

**Please send exact numbers** for every comparison from now on (screenshots are fine if the figures are readable, but the **Save to File text + the Usable-Area/Water/height-range block** is better): `Water: N (P %)`, large/medium/small sites, height min/max, and the pattern counts. "About the same" cannot separate +0 from +91.

### `rb07_seabed` — exact numbers (user screenshot, 21:27) ✅
| Metric | baseline | predicted | **observed** |
|---|---|---|---|
| seaground | 3194 | 3285 | **3285** ✅ exact |
| meadow | 1190 | 1143 | **1143** ✅ |
| meadow dark small | 477 | 448 | **448** ✅ |
| leaf | 196 | 194 | **194** ✅ |
| sand | 162 | 161 | **161** ✅ |
| other patterns (rock big 209, earth 191 …) | — | unchanged | unchanged ✅ |
| **Water** | 2925 (45 %) | 2925 *if not pattern-derived* | **2925 (45 %) — unchanged** |
| sites large/medium/small | 825/311/136 | unchanged | **825/311/136** ✅ |
| height min…max | −22890…24015 | unchanged | **unchanged** ✅ |

**Conclusion:** a pattern-only edit shifts the pattern counts *exactly* as predicted (the editor reads our pattern layer faithfully, to the cell) and **does not change the Statistics Water count** ⇒ **Water does not follow the sea-floor pattern** ✅. The remaining candidates are (W1) *derived from elevation at load* and (W2) *taken from the water flag stored in the file*.
**`rb08_sink` is now the discriminator** (elevation lowered, file's water flag untouched): Water **rises (≈2995–3010)** ⇒ W1 (editor recomputes from elevation); **stays 2925** ⇒ W2 (flag read from file; then visual flooding is drawn from elevation but statistics/gameplay use the stored flag, and a generator **must write consistent flags**). Sites are unaffected by patterns (rb05, rb07) and respond to elevation (rb04).

### `rb08_sink` and `rb09_spike` — exact numbers (user screenshots, 21:27–21:30) ✅
| Map | Water | large / medium / small sites | height min…max | patterns |
|---|---|---|---|---|
| baseline | 2925 (45 %) | 825 / 311 / 136 | −22890…24015 | seaground 3194, meadow 1190, sand 162 |
| `rb08_sink` (10×10 area lowered by up to 6,000, below sea level) | **2925 — unchanged** | **786 / 301 / 151** (−39 / −10 / +15) | unchanged | identical to baseline |
| `rb09_spike` (4×4 area raised by up to 9,000; peak value 10,188) | **2925 — unchanged** | **797 / 306 / 149** (−28 / −5 / +13) | unchanged (peak 10,188 < 24,015) | identical |
(Log: still **no error line** in `Logfile_0.txt`; no complaint from the editor reported. Note the spike is *not* extreme by the standards of the template: the largest neighbour step in the map is 8,590 both before and after.)

**Conclusions ✅**
1. **The Statistics Water count (and therefore the water flag the editor reports) is read from the file, not recomputed from elevation** (rb08: ≈70 cells now lie below sea level in the elevation data and are drawn as water, yet the stored water-flag count is still 2925 — we verified the flag layer of our file is unchanged, 2925 cells). Together with rb07 (not pattern-derived) this settles **W2**. **W1 refuted.**
2. **Building sites *are* recomputed from elevation on load** (S1 ✅✅): rb04 (−1 large/+1 small), rb08 (−39/−10/+15), rb09 (−28/−5/+13) — all with the grid-state layer byte-identical to the template. The relative changes look sensible (steeper/lower terrain demotes large→medium→small, sites under water vanish).
3. **Visual water is drawn from elevation** (rb08 flooding) while **Statistics water follows the stored flag** ⇒ an inconsistent file renders one thing and counts another. **Our generator must write the water flag (bit 2) and, almost certainly, the other stored grid-state bits and the continents consistently with its own elevation/pattern data** — the editor will not fix them for us. Whether the *game* trusts the stored flags for pathing/building (vs the editor's view) is the remaining open question (D2).
4. The editor **tolerates** a steep spike and a partially submerged area without error (rb08/rb09 open, no log error) ⇒ no hard slope validation on load.

### Re-saves = ground truth for the derived layers (user saved all five via *Save as*, 21:29–21:30) ✅
Each `rbNN_resaved.s2m` was decoded and diffed section by section against its source file (our patched map):

| Section | What the editor did on save |
|---|---|
| MapInfo | name changed (new file name) — expected |
| Logic, elevation, patterns, resources, territory, exploration, deposits, animals, doodads, ambients | **byte-identical** to our patched input (✅ the editor does not touch them; our patched values survive) |
| **GridStates** | **rewritten (recomputed)** — see table |
| **Continents** | **rewritten when the terrain changed** (rb04, rb08, rb09: section length differs by −48/+52/+48 bytes = different continent set; rb05, rb07: identical) |
| fog/exploration version | unchanged (already 1) |

GridStates diff of each re-save against the grid states we had written (= the template's):
| File | cells changed | which bits |
|---|---|---|
| `rb04_resaved` (hill) | 1 | height-blocked **cleared** at node (9,56) |
| `rb05_resaved` (sand patch) | 90 (all inside the 10×10 rect) | **for_building cleared** on 90 nodes (all buildable nodes in the rect lost it; the other 10 had none) |
| `rb07_resaved` (seabed pattern) | 90 (same rect) | **for_building cleared** on the same 90 nodes |
| `rb08_resaved` (area lowered below sea level) | 105 | **water set on 66** (2925→**2991**), **coastal set on 38**, height-blocked cleared on 2 and set on 1 |
| `rb09_resaved` (spike) | 8 (x 11–13, y 52–54) | **height-blocked set on 8** |

**Findings ✅**
1. **D1 confirmed: the editor recomputes grid states and continents when it SAVES a map** (not when it loads one — the Statistics before saving still showed 2925). So *an editor round-trip normalises our file*: open → Save as ⇒ consistent flags/continents "for free". This gives us (a) an **oracle for the derived-layer rules** and (b) a **fallback pipeline**: generate with approximate flags, let the editor open+save once. (We still need exact rules for a one-click generator and for the *game* if it trusts the stored flags — D2 open.)
2. **`for_building` depends on the terrain pattern**: sand and sea-floor patterns are not buildable, so changing 100 meadow-ish nodes to sand/seaground clears the flag — while the editor's *Statistics* "sites" did **not** change for these edits (825/311/136), so the Statistics site counts and the `for_building` flag are different computations (Statistics: geometry/elevation only; flag: geometry + pattern).
3. **Height-blocked (bit 6)** reacts to elevation changes (spike sets it, a hill change cleared one node) — the rule is *not* a simple "max neighbour difference > T" (tested: best single threshold still wrong on 33,433 of 421,277 nodes) ❓.

### Exact derivation results (✅, `tools/s2m_derive.py`)
**Node geometry:** the logical grid is a **hex grid with odd rows shifted right by half a cell**: node (x,y) sits at elevation-grid point **(4x + 2·(y&1), 4y)**; neighbours: (x±1,y), (x+o,y∓1), (x−1+o,y∓1) with o = y&1.
- **Water flag (bit 2) = elevation at the node's grid point < −100** (−100 = the file's `min_elevation`). **0 mismatches on 408,825 cells of 24 shipped maps** and on the editor re-saves (incl. the sunken area of rb08: 2925→2991 exactly as the rule predicts).
- **Coastal flag (bit 3) = node is not water and ≥ 1 of its 6 hex neighbours is water.** **0 mismatches on the same 408,825 cells** (incl. rb08's +38).
- Open: **mining (bit 4)**, **height-blocked (bit 6)**, **for_building (bit 9)** (pattern-dependent), **blocked (bit 0)** (101 nodes in tutorial01), **continents**. Oracles now exist for all of them: 24 shipped maps + 5 re-saves.

### Top-priority offline task (remaining): derive the other grid-state bits and continents
(Previously: *derive the water flag* — now done.) (and other grid-state bits) exactly
Progress so far (✅ computed on the baseline map, 6,400 cells, flag stored in the file):
- Sampling one point of the (4w+1)² elevation grid against a threshold gets within **86–92 cells (1.3–1.4 %)**; the best fit is **elevation at grid point (4x+2, 4y) < −100** (86 errors; (4x,4y) < −100 gives 92; threshold 0 is clearly worse). **−100 equals the file's `min_elevation` field** (−100 in every map), so the true sea-level threshold is probably that value ❓ (to confirm on 25 maps).
- Cross-tab (rule × "pattern = seaground" × stored water flag): 3,040 land/land, 2,733 water/water; the 86 errors are 6 + 36 + 10 + 34 + … cells: 44 flagged *coastal*, 42 not. The pattern alone (seaground) disagrees on 581 cells, so water ≠ pattern, but patterns may break ties at the coast ❓.
- Next steps: test **hex-neighbour corner sets** (the logical cell is a hex node whose 6 neighbours/triangles sample the 4× grid), a threshold of −100 on min/mean of the cell's corner samples, and per-map consistency on all 25 maps; then the same for `coastal` (bit 3), `for_mining` (bit 4), `height_blocked` (bit 6), `for_building` (bit 9) and the continent partition. Oracles: the stored bits themselves (bit-exact target) and the editor Statistics (sites by size).

### Pending-hypothesis list (updated)
| ID | Hypothesis | Status |
|---|---|---|
| W0 | Statistics Water follows the sea-floor pattern | ❌ **refuted** (rb07) |
| W1 | Water flag/count recomputed from elevation on load | ❌ **refuted** (rb08: Water stays 2925 although ≈70 cells were submerged) |
| W2 | Water flag read from the file | ✅ **supported** (rb08, rb09) — a generator must write it |
| S1 | Site sizes recomputed from elevation on load | ✅✅ supported (rb04, rb08, rb09 — all with unchanged grid-state bytes) |
| S2 | Site sizes independent of meadow/sand/seaground pattern | ✅ supported (rb05, rb07: unchanged) |
| D1 | The editor rewrites grid states/continents on re-save | ✅ **confirmed** (rb04–rb09 re-saves; derived layers recomputed on *save*, not on load) |
| D2 | The *game* (not the editor) recomputes grid states on load | ❓ open — needs in-game test |

### Batch 2, second observation — `rb08_sink` (user, 21:24; qualitative)
User: *"for rb08 the outer sea didn't change but the same area on the map changed."* Prediction: the 10×10-cell area (x 7–16, y 48–57; elevations 0…5,967 before) was lowered by up to 6,000 with a cosine falloff (elevations −5,427…5,395 at the sampled corners afterwards) and **no pattern change** — so part of it goes below sea level. ✅ **Matches: the main sea is untouched and exactly the patched area looks different in the editor view** — i.e. **the editor draws water from the elevation data**, not from the sea-floor pattern (rb07 showed no flooding with a pattern-only change).
What we still cannot say is whether the *Statistics* "Water" number follows: that number is computed from the grid-state water flag (✅ bit 2 = 2925 in the baseline). If the editor recomputes that flag from elevation on load, **Water should rise**; our estimate from the best available elevation rules is **+≈70…85 cells (≈ 2995–3010)**; if the flag is read from our file it stays **2925**. No `*_resaved.s2m` files exist yet (checked 21:24), so we cannot yet see whether the editor *rewrites* grid states.

**Side finding (✅, offline, for the derived-layer work):** the water flag is **not** a simple "elevation sample < 0" rule. Testing single samples of the (4w+1)² grid at every offset against the baseline's flag (6,400 cells), the best candidates (grid point (4x+2,4y) or (4x,4y) < 0) still disagree on **121–122 cells (1.9 %)**, mostly cells flagged *coastal*; "centre < 0", "all 25 < 0", "any < 0", "mean < 0" and "all 4 corners < 0" are worse (209–410 mismatches). The pattern is not the rule either (seaground ≠ water: 581 cells differ). So the real rule involves the hex/triangle geometry of the cell's corners and/or the coast handling — to be reverse-engineered with the 25 maps.

### Exact numbers still needed (please)
- `rb08_sink`: Statistics **Water N (P %)**, large/medium/small sites, height min/max (note: a −6,000 area could also change the height *minimum* only if it goes below −22,890 — it does not, so expect −22890…24015).
- `rb07_seabed`: Water N (expected 2925 if elevation-derived).
- `rb09_spike`: all of the above; also whether the editor complains.
- **`rb07_resaved.s2m`, `rb08_resaved.s2m`, `rb04_resaved.s2m`, `rb05_resaved.s2m`**: File ▸ Save as — these are the files that show whether the editor rewrites the water flag / grid states / continents.

### What this tells us about derived layers
1. ✅ **The editor reads our patched layers.** Elevation patch (rb04) and pattern patch (rb05) are both reflected in Statistics. Route B works end-to-end for terrain edits: *template + patched layers → valid map in the real editor.*
2. ✅ **Build-site statistics are computed by the editor from elevation, not read from the file.** Evidence: we did **not** touch the grid-state layer in rb04 (verified: identical bytes), yet the number of large/small sites changed (825→824, 136→137). The file's grid states only carry a single `for_building` bit — they cannot encode *large/medium/small* — so this is a load-time computation (✅ strong inference). We therefore **do not need to generate site-size data**; but the rule behind it (slope/neighbour height limits per building size) is what we must *respect* to produce playable starts (❓ to be reverse-engineered from the 36 maps, see below).
3. ✅ **Sites do not depend on pattern type among meadow/sand** (rb05 changed 99 cells' pattern and sites stayed 825/311/136, with the patch covering both buildable land and the existing mix). Limits: both are buildable terrains; patterns like rock/swamp/water may matter (not tested: that is rb07).
4. ❓ **Water:** unchanged in both tests, but neither touched water. rb07/rb08 (batch 2) separate the two candidate sources: pattern vs elevation.
5. ❓ **Are the file's `gridstates` and `continents` recomputed by the *game* on load, or trusted?** Not yet answered. The editor's re-save of rb04/rb05 (`…_resaved.s2m`) will show whether the editor *rewrites* the grid-state/continent layers (if the re-saved grid states differ from ours, the editor recomputes and stores them ⇒ we can learn the rules from the diff; if identical, the file is trusted/passed through).

### Overall Route B status
| Milestone | State |
|---|---|
| Container decode/encode | ✅ 74/74 round-trips **and accepted by the real editor** (compressed `rb00`, literal-only `rb03`, plus patched/renamed rb04–rb06) — **gate passed** |
| Payload layout | ✅ for skirmish/tutorial/multiplayer maps (25/37 parsed exactly); animals block opaque |
| Terrain patching (elevation, patterns) | ✅ proven in the editor |
| Start-position patching | ✅ proven both ways: our patch opens; the editor's own start edit round-trips through our decoder (logic cell coordinates; Fine = 4x+2·(y&1), 4y) |
| Derived layers (grid states, continents) | ❓ rules unknown; editor recomputes sites on load |
| Resize, from-scratch maps, objects/resources placement | not started |

### Next offline step
**Reverse-engineer the derived layers from the 25 parsed maps** (+ editor re-saves): (a) gridstates bits 0/2/3/4/6/9 (blocked, water, coast, mining, height-blocked, for_building) as functions of elevation + pattern + deposit/doodad occupancy; (b) continents as connected components over a passability predicate; (c) the large/medium/small site rule using the editor's Statistics as the oracle (tutorial01: 825/311/136; `rb04` changes: −1 large, +1 small — a precise, tiny test of any candidate rule). Target: 100 % bit-exact for (a)(b) on all maps; for (c) reproduce all published totals. Also decode the animals block (📖 struct exists) so a generator can write animals.

### Next user test batch (batch 2; files in `routeB/`, see its README.txt)
`rb07_seabed` (pattern → sea floor on land, no elevation change), `rb08_sink` (land lowered below sea level, no pattern change), `rb09_spike` (4×4 area +9,000: very steep). For each: editor screenshot + Statistics (Save to File) + **Save as `<name>_resaved.s2m`**. Plus from batch 1: **Save as `rb04_resaved.s2m` and `rb05_resaved.s2m`**, report where the start marker is in `rb06`, and a yes/no for `rb00`, `rb01`, `rb02`, `rb03`.

## 16.8 Next user test batch (proposal, after the re-saves)
1. **Re-saves** (cheapest, highest value): open each of `rb04`, `rb05`, `rb07`, `rb08`, `rb09` → *File ▸ Save as* `<name>_resaved.s2m` (same folder). We decode and diff: does the editor rewrite the water flag/grid states/continents (D1)?
2. **In-game test of a flag-inconsistent map (D2):** `rb08_sink` (area submerged in elevation, flag says land): load it as a skirmish/free game (copy the `.s2m` + `.bmp` into the game's user map folder `My Documents\S2\maps`; tell us if you had to put it elsewhere) → can you build/walk in the submerged area? Do workers path through it? (Tells whether the game trusts the stored flags.)
3. **Start marker:** where does `rb06`'s start marker appear (expected ≈ cell (40,33))?
4. Yes/no: `rb01_renamed`, `rb02_newguid` open?

## 16.9 The start-position test (`rb06`) — clarification and replacement (2026-11-26 21:40)
- The user reported that cell (40,33) looked like "a very small rock in the water". Our check ✅: in the file, (40,33) is a **land** node (grid-state `for_building` set, elevation 821, meadow pattern), so the target was not water. The likely cause of the confusion is the **editor's coordinate display**: the View menu has **"Coordinate Display (Status Bar)" with the options "Logic" and "Fine (default)"** (✅ from the editor's UI strings), and the *Fine* numbers are in the 4× elevation resolution — **(40,33) in Fine units is cell ≈ (10,8)**, which in `tutorial01` is open water. Our `start_positions` are **logic (cell) coordinates**.
- The manual (📖, read from `EditorManual.pdf`): start positions are shown when **View ▸ Start positions** is ticked; they are set/removed in the *Starting positions* edit mode; the manual says **valid start positions are drawn blue, invalid ones red** and that a start is only valid on a **construction site for a large building** — ⚠ **but in practice the marker colour is the player colour (P1 blue, P2 red, P3 green, P4 yellow — verified, see `17` §17.5); the manual's valid/invalid colouring has not been observed**; numbered in order (first = player 1).
- Our original target (40,33) was never verified to be a *large-building* site, so the marker might legitimately show **red**. Replacement file **`rb06b_start.s2m`**: start moved to (44,29) — a node inside a perfectly flat, fully buildable area (all neighbours and their neighbours have `for_building`, slope 0), 10 cells from the original (45,38).
- **User task (2 sentences):** *Set View ▸ Coordinate Display ▸ "Logic" and tick View ▸ "Start positions"; open `rb00_reencode.s2m` (marker should be near X=45 Y=38) and then `rb06b_start.s2m` (marker should be near X=44 Y=29) and tell us the X/Y shown in the status bar when hovering the marker and whether it is blue or red (screenshot).* Same text is in `routeB/README.txt`.

## 16.10 Start-position test — result and the editor's coordinate units (user report 21:54) ✅

**File housekeeping:** the user's editor-saved file overwrote our generated `rb06b_start.s2m` (same name; ours was 361,241 bytes, theirs 361,790). Preserved: the user's as `routeB/rb06b_start_USER_editor_saved.s2m` (+`.bmp`), ours regenerated as `routeB/rb06c_ours_start44_29.s2m` (start (44,29)). **Naming rule from now on: our files use the prefix `rbNN_`; files saved from the editor must get a `_resaved` / `_USER` suffix.**

**What the user did and saw:** the marker already in `rb06_start` (we stored logic **(40,33)**) was displayed as **x 163, y 135**. They moved start 1 to a buildable spot displayed as **x 86, y 108** and saved. Decoding their file ✅: the stored start position is now logic **(21, 27)**; **every other section is byte-identical** to the template (elevation, patterns, grid states, continents, deposits, …), only map name and start changed.

**Coordinate mapping ✅ (matches both data points):** the status bar showed the editor's **Fine** coordinates, which are the elevation-grid coordinates:

> displayed (Fine) = ( 4·x + 2·(y & 1) , 4·y ) for logic node (x, y)   — and conversely  y = ⌊Y/4⌋ , x = ⌊(X − 2·(y&1)) / 4⌋

| Logic node stored in file | predicted Fine | user saw |
|---|---|---|
| (21, 27) (odd row) | (4·21+2, 108) = **(86, 108)** | **(86, 108)** ✅ exact |
| (40, 33) (odd row) | (162, 132) | (163, 135) — hover/click was a pixel or two off the marker centre; ⌊163/4⌋=40, ⌊135/4⌋=33 ✅ same node |

This is the same node↔elevation-grid geometry we derived from the water rule (`s2m_derive.py`: node (x,y) ↔ grid point (4x+2·(y&1), 4y)), now confirmed for the *editor's own display and for start positions* (start-position cells are **logic cells**, odd rows shifted half a cell). It also explains the earlier "rock in the water" remark: our "(40,33)" was a **logic** coordinate, the user read the same position as **Fine** (163,135) — consistent — and the earlier mix-up came from entering/reading numbers in the other unit.
The user's start (21,27) is in a buildable large-building area (they chose it as "a buildable spot"; the editor accepted it — marker colour not reported ❓).

**Confirmed by the user (21:55): the status bar was on "Fine (Default)"** for both readings (163,135) and (86,108) — so the mapping above is settled ✅ (it is a *verified* mapping, not a hypothesis).
Clarification of a possible mix-up: (163,135) is the marker of **`rb06_start`, whose stored start we had moved to logic (40,33)** — *not* tutorial01's original start. The original tutorial01 start is logic **(45,38)** = Fine **(182,152)** (45·4+2, 38·4); it was never what the user read. Hence no offset problem: (163,135) ↔ (40,33) and (86,108) ↔ (21,27) both fit `Fine = (4x + 2·(y&1), 4y)` within hover error.

> ⚠ **CORRECTION (22:1x, see `17` §17.5): the conclusion below that blue means "valid" is NOT established.** On `m1_seed1` P1 was blue and P2 red although both starts have identical surroundings and Map Validation reports no errors; the colours match the per-player colours in MapInfo (P1 Blue, P2 Red). Treat the marker colour as the *player colour* until a colour-test (`17` §17.5) says otherwise.

**Marker colour (user, 21:56): the moved start (logic (21,27)) is drawn BLUE with the label "P1" in the middle** (✅ observation; the "valid" reading is retracted, see above). Start-position test **passed**: a start written/edited at a logic cell is shown, numbered, and judged valid by the editor. Per the manual, blue = the node is a construction site for a large building; **the editor's red/blue colouring is therefore a free validity oracle for generated start positions** (we should still compute large-site validity ourselves, since the exact rule isn't known — the `for_building` flag alone is *not* the same as "large site").

**Takeaway for the generator:** write start positions as **logic cell coordinates**; to compare with what the editor shows, multiply by 4 (+2 on odd rows for X). Switching **View ▸ Coordinate Display** between *Logic* and *Fine* removes any doubt; please tell us which one was active if you report coordinates again.

## 16.11 Where we are (2026-11-26 21:57)

**Proven for route B ✅** (real editor as the judge): decode **and write** `.s2m` containers (compressed and literal); parse the whole payload of 25/37 shipped maps (all skirmish/tutorial/multiplayer); patch elevation, patterns, start positions, name, map id and have them accepted (rb00–rb09, rb06b); layers verified against the editor's Statistics; the editor **recomputes grid states + continents on save** (so one open+save normalises a file); exact rules for **water** (elevation at (4x+2·(y&1),4y) < −100) and **coastal** (land with a water hex-neighbour) on 408,825 cells; hex geometry and editor Fine/logic coordinates; start positions written/edited and read back (marker colours are *player* colours, not validity).

**Unknown / open ❓**
| Area | State | How to close |
|---|---|---|
| Flags: **mining** (bit 4), **height-blocked** (bit 6), **for_building** (bit 9, pattern-dependent), **blocked** (bit 0) | rules unknown (a max-slope threshold fails on 8 % of nodes) | fit on 24 maps + 5 re-saves (oracles); then verify with fresh editor re-saves of patched maps |
| **Continents** | structure parsed, derivation unknown | connected components of passable nodes; compare ids/regions/adjacency with stored data |
| **Animals/respawn block** | opaque | parse with the third-party struct; test an empty-animal map |
| **Does the game trust stored flags?** (D2) | unknown | in-game test of `rb08_sink`, plus a one-save-through-editor fallback |
| **Resizing / new map size** | not tried | patch w/h and all w·h layers, (4w+1)² grid, continents; check editor |
| **From-scratch generation** | not tried | empty-slate writer: MapInfo + layers + deposits/doodads/ambients; start from the smallest map |
| Deposits/doodads placement rules; resource semantics | layout known, rules not | learn from shipped maps; editor *Statistics*/validation as oracle |
| Playability metrics (site counts, balance) | editor Statistics give oracle numbers, site-size rule unknown | calibrate on 36 maps |

### Proposed milestone plan
1. **M1 — "Open+save" pipeline (days 0–1):** a generator writes *approximate* flags; the user opens it once in the editor and saves (`_resaved`) → consistent map. Immediate end-to-end product path (even with manual step). *Done when:* a fully generated terrain (heights+patterns+starts) from our code opens, saves, and plays.
2. **M2 — Exact derived layers (offline):** mining, height-blocked, for_building, blocked, continents reproduced bit-exactly on all shipped maps and re-saves; removes the manual step. Tools: `s2m_derive.py` extended + a `verify` command.
3. **M3 — From-scratch writer:** empty-slate `.s2m` (any size 80–255): resize + object/animal/resource blocks; preview `.bmp` renderer; validate against editor.
4. **M4 — Generator v1:** seeded noise/continent generator for 2/4-player symmetric maps, balanced starts/resources, validation report (site counts, resource parity, reachability using our own continents).
5. **M5 — Product:** cross-platform executable (Go recommended, `11`), CLI + presets; port `s2m_*` Python to Go with golden-file tests against the Python oracle on the 36 maps.
In parallel: user in-game test (D2) and keeping `docs/` current.

## 16.6 Not in git
All maps in `routeB/` are derived from the user's own editor-saved copy of a shipped map (game asset): they stay in `~/Documents/s2-experiments/`, **not in git**. Only tools and findings are committed.
