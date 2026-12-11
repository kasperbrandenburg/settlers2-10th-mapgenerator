# 17 — M1: first generated 125×125, 2-player map (`tools/s2m_gen.py`)

Decisions (user, 2026-11-26): size **125 only**, **2 players**, **M1 first** (open+save in the editor is an acceptable manual step) — see `11` R6/R7, `08` Q5/Q6.
Tags: ✅ verified by us offline · ❓ unverified until the user opens the maps in the editor.

## 17.1 Template choice (cheapest way for size 125)
Resizing was **not needed**: five shipped maps are already 125×125 (`sp01_big_fish`, `sp03_blazing_sun`, `sp06_desert_eve`, `sp07_good_old_times`, `sp08_goldfever`), all with **2 start positions**. We use **`sp01_big_fish.s2m`** as the template because its MapInfo has neutral player settings (all player types 0, default scripted players — same as `tutorial01`/`MP_4P_Fight`; `sp08` has human/AI preset types). The tool keeps the template's struct headers and **rewrites everything else**, so no template terrain survives. Other sizes will need real resize work (all w·h layers, the (4w+1)² grid, continents) — M3.

## 17.2 What the prototype writes
| Layer | How | Status |
|---|---|---|
| Elevation `(4w+1)²` | seeded value-noise: island with irregular coast (radial falloff + noise), hills, two mountain blobs per player; **point-symmetric** (node (x,y) ↔ (124−x−(y&1), 124−y), i.e. fine (X,Y)↔(496−X,496−Y)); flat plateaus (radius 5.5 nodes) under both starts | ✅ symmetric |
| Patterns | water→seaground, beach/low→sand, high→rock big (mining), else meadow variants; mirrored | ✅ symmetry 0 violations |
| Grid states | **water, coastal exact** (`s2m_derive.py`, 0 mismatches on our output); mining/for_building from patterns (shipped-map-verified pattern properties); height-blocked guessed (slope>3000); blocked 0; deposit bit for trees | ❓ approximate — the editor recomputes on save |
| Continents | same-kind connected components over hex neighbours, unreachable nodes `0xffffffff` (copy of the observed structure; adjacency list symmetric — real files may differ) | ❓ approximate |
| Resources | ore clusters (coal 42 %, iron 20 %, gold 10 %, stone 28 %) in player-1 mountains, **mirrored to player 2**; fish near coasts (mirrored) | ✅ mirrored |
| Deposits | ~1,300–1,700 trees (FirA/FirB/BroadLeafA) on meadow, symmetric, none within 8 nodes of a start; ids unique; Logic id generator set above them | ❓ |
| Starts | logic (28,62) and (96,62) = Fine (112,248)/(384,248) | ✅ opens; marker colours = player colours (not a validity check); validity = Map Validation clean + in-game test |
| Animals / doodads / ambients | **empty** (animals: the 44-byte empty block of `MP_4P_DeathValley`) | ✅ layout parses |
| Territory / fog | reset (unowned / unexplored) | ✅ |
| Preview `.bmp` | 128×128 BGRA rendered from our pattern map using the template's bmp header | ✅ |
All outputs re-parse with `s2m_layout.Layout` (tiles exactly), decode with valid CRCs, and pass `s2m_derive.py` (0 water/coastal mismatches).

## 17.3 Run it
`python3 tools/s2m_gen.py <game>/data/maps/freeGameMaps/sp01_big_fish.s2m <outdir> --seed N --name NAME` → `NAME.s2m` + `NAME.bmp` (≈ 3 s). Keep outputs out of git (they contain game-derived structure). Three maps are in `~/Documents/s2-experiments/m1/` (`m1_seed1..3`).

## 17.4 What we expect / risks (❓ until tested)
- It may **crash or refuse to open** if a rewritten structure is wrong (continents, deposit records, empty animals block, uuid generator). The game log tells us; fallbacks: copy the template's continent block semantics more exactly, or keep template deposits.
- The start markers may be **red** if the editor's "large site" rule needs more flatness/space — then widen the plateau.
- After *Save as* the editor recomputes flags/continents (D1 ✅ in `16`); the diff `m1_seed1_resaved` vs our file is the next calibration data for M2 (mining, height-blocked, for_building, blocked, continents).

## 17.5 First editor result for `m1_seed1` (user, 22:0x) and the red-P2 investigation
- ✅ **`m1_seed1.s2m` opens in the editor** (no crash; our rewritten continents, deposit records, empty animals block, uuid generator are accepted). **Map Validation (errors only): no errors.**
- Start markers: **P1 blue, P2 red**. The user finds P2's place "perfectly buildable".
- **Our data says the two starts are identical** (✅ checked offline): the elevation grid is exactly point-symmetric (0 asymmetric points of 497²); heights in a 9×9 fine neighbourhood and in all 6 hex neighbours are 1500 at both; same pattern (`0x4545fac5`), same flags (`for_building` only), same continent id (4), no trees/resources nearby. Both start rows are even, so the odd-row half-cell shift is not involved (and the mirror formula `x' = 124−x−(y&1)` is exact: 0 pattern-symmetry violations). A geometry/terrain explanation for "P1 passes, P2 fails" is therefore **not supported**; the Validation tool also reports nothing.
- ✅ **VERIFIED (user, 22:1x): the marker colour is the PLAYER colour** — the user placed start positions P3 and P4 in the editor and got **green and yellow**, i.e. P1 blue, P2 red, P3 green, P4 yellow, exactly the MapInfo colour order. (Original hypothesis text follows.) The template's MapInfo holds per-player settings `(nation, colour, team, difficulty)`; in `sp01_big_fish` the colour field is 0,1,2,… = **Blue, Red, Green, …** (enum Blue=0, Red=1, Green=2, Yellow=3 …). That matches **P1 blue, P2 red** exactly, and also the earlier `rb06b` result (P1 blue). The manual's sentence "valid blue / invalid red" may refer to a different marker style, or the editor shows invalid starts some other way. ⇒ **Our earlier conclusion in `16` §16.10 ("blue = valid large-building site; editor colour is a validity oracle") is NOT established and must be treated as unproven.** (Corrected in `16`.)
- ✅ **Consequence:** red P2 on `m1_seed1` is **not** a validity signal; our earlier "blue = valid" statements (`16` §16.10/§16.11, `00`) are retracted. **We have still never seen the editor draw an *invalid* start** (the manual claims invalid starts are drawn differently from valid ones) — test: `m1v2_seed1_P1inWater.s2m` (P1 in the sea) vs a normal P1.
- Practical consequence: the validator is silent and the colour is not an oracle ⇒ **start validity must be judged by us** (computed large-site rule — still unknown — plus the in-game check: can the HQ be placed/does the game start). A genuinely invalid start has not yet been observed.
- Tests prepared (`~/Documents/s2-experiments/m1/README_v2.txt`): (A) shipped `MP_4P_Fight` (4 starts) and `sp01_big_fish` — expect blue/red/green/yellow if colours are player colours; (B) `m1v2_seed1_P1inWater.s2m` — P1 deliberately in the sea: blue ⇒ player colour; red ⇒ validity; (C) `m1v2_seed1..3` = regenerated maps with a larger flat start plateau (flat radius 7.5 nodes, blend to 14) and trees kept 11 nodes away.

### Statistics of `m1_seed1.s2m` as opened (user screenshot) — ground truth ✅
| Editor Statistics | Our file | Check |
|---|---|---|
| Water **7114 (45 %)** | water flag count 7114 | ✅ equal (the editor reads our flag; also = seaground count) |
| Patterns: seaground 7114, leaf 3510, meadow leaf 2186, earth 1120, sand 1028, rock big 547, meadow 106 | what we wrote (leaf=`0x4545fac4`, meadow leaf=`0x4545fac5`, earth=`0x4545fac2`) | ✅ plausible; mining nodes 547 = our mining-flag count |
| Deposits BroadLeafA 594, FirA 590, FirB 520 (= **1704**) | 1,704 trees written | ✅ exact — our deposit records are read correctly |
| Goods Coal 202, Stone 134, Fish 103, IronOre 96, Gold 46 (= **581**) | 581 resources written | ✅ exact. Ore ratio coal ≈ 2.1× iron, ≈ 4.4× gold (the manual suggests coal ≈ 2·iron + gold = 238 → a little low on coal, fine) |
| Doodads / animals / ambients: none | as designed | ✅ (the editor accepts empty ones) |
| Height −4303 … 11073 | our terrain (sea floor to mountain tops; spike = plateau) | ✅ |
| **Sites: large 2887 (18 %), medium 1212 (7 %), small 43 (0 %)** — total 4,142 of 15,625 nodes (8,511 land) | for_building flag 6,936; no deposit/doodad on node 5,232; additionally all 6 neighbours free 2,624 | ❓ **site-size rule still unknown** |

**Site-size rule — first attempts (offline, ❌ no match):** tested "node buildable and free" ∩ "neighbour subset free" for all 64 subsets of the 6 hex neighbours (ignoring slope, which is zero on most of our plateaus): the total 4,142 appears for the single-neighbour sets {NE} and {SW}, but this is **not a confirmed rule** (the counts are equal by the map's point symmetry, and the same test on `tutorial01` — where slope matters — gives 1,331 vs the editor's 1,272; no subset reproduces large = 2,887 or medium = 1,212). Conclusions: (a) *large* sites (2,887) are **more** than "node + all 6 neighbours free" (2,624), so a castle footprint is **not** the full hex ring — trees/doodads on some neighbour nodes must be allowed, or the footprint is asymmetric/uses fine-grid (4×) objects (trees sit on fine positions with jitter!); (b) the rule must involve the **fine-grid object positions** (tree `ElevationCursor`) and probably elevation differences in specific directions. Next: calibrate on **flat, empty test maps** where only one factor varies (e.g. a flat plateau with a single tree at a known fine position; a single non-buildable node), reading the editor's Statistics each time — cheap to generate with our tools.

## 17.7 Placement-time validation as a probe (user, 22:0x) — new oracle
**User:** *when I try to plant a start position at an invalid location the editor will not let me place the pin.* ✅ So the editor **validates start positions when you place them** (UI-time check; the manual's "valid/invalid drawn differently" refers to start positions that *become* invalid later, which we have not seen). A pre-placed invalid start in a *file* may still load fine (`m1v2_seed1_P1inWater.s2m` tests this) — the check is not a load-time check.
This gives a **per-node oracle for "a start position / large building may be here"**, usable as a ground truth for the large-site rule (the manual: a start is only valid on a construction site for a large building).

**Probe protocol (cheap, discriminating):** `tools/s2m_probe.py` builds `probe1.s2m` — a flat height-1500 meadow island with isolated features: one tree (30,36); one sand node (30,50); one rock/mining node (30,64); a height step of **+600** (nodes 60→61, rows 36) and **+3000** (rows 60); a south coast column x=80 (rows 92/94/96); other nodes are plain flat meadow. The user tries to place P1 with the *Starting positions* tool at 15 listed nodes (Fine coordinates + logic) and reports **accepted/refused** for each: tree node / ±1 / +2; sand node / +1; rock; both sides of each step; three coast rows; control. What each result tells us:
| Probe | Decides |
|---|---|
| tree node, +1 W/E, +2 E | does a tree block the node itself (certainly) and how far its blocking reaches (footprint radius, left/right asymmetry) |
| sand node and +1 east | non-buildable pattern at the node vs at a neighbour (is the castle footprint wider than the node?) |
| rock node | mining pattern ⇒ not for_building ⇒ refused? |
| steps 600 / 3000, low and high side | slope limit for a large site, and in which direction(s) the footprint reaches |
| coast rows | how many nodes from water/coast a large site needs |
| plain meadow | control (must be accepted) |
**Controlled alternative (kept):** flat empty maps with one factor varied (the editor's Statistics counts large/medium/small sites without any clicking); do this after the probe tells us which factors matter. Files: `~/Documents/s2-experiments/m1/probe1.s2m` + `probe1_probes.txt` (coordinates). Note: the coast ramp in `probe1` is steep (1,500 per node row) — a coast result mixes "next to water" with "steep slope"; refine later if needed.

### `m1v2_seed1_P1inWater.s2m` result (user, 22:10)
**User:** the map opens (✅ no crash — a start in the sea does not stop loading), but **only P2 is shown; there is no P1 marker.**
- ✅ The file *does* store P1 at logic (5,5) (re-decoded just now; unchanged since we wrote it; the user did not save).
- **Reading:** the editor does **not draw** a stored start position that is invalid (node (5,5) is water) — or the marker is somewhere not looked at: (5,5) = Fine (22,20) is the extreme north-west corner of a 125×125 map, so it could simply be off-screen/hidden by the border. ❓ **Not yet distinguished.** Cheap check for the user: the top-level **Go to** menu (it lists *Centre map* and Player entries; if the start were merely off-screen a Player 1 entry centres on it) and a look at the NW corner.
- If confirmed, this is a **second free oracle, in bulk**: *a start stored in a file is displayed only if valid*. A generator test can then write up to 6 candidate starts per map and let the user (or a screenshot) tell which are shown — far cheaper than clicking 15 probes by hand. Also still unknown whether Map Validation says anything about it (user did not report) — ask.
- Both oracles together: **placement** (UI refuses invalid nodes — `probe1`) and **display on load** (invalid stored starts are not drawn — this test). Neither is the manual's "red for invalid".

### Correction + a much cheaper oracle: the editor's own site/grid views (user screenshot of the menus, 22:12)
- **Menu bar (✅ user):** File, Edit, View, Edit Mode, Tools, **Go to** (a *top-level* menu), Help. Our earlier "View ▸ Go to ▸ Player 1" was wrong (it came from the string table, where the Go-to entries *Centre map, Player 1…6* sit next to the View strings). Look for the player entries in the **top-level Go to menu** and report exactly which entries it lists.
- **View menu (✅ user):** Toolbar · Status Bar · Object list | **Start positions** · Ambient sounds · **Blocked height** · Resources · **Construction Site View** · Minimap | **Logical Grid (Ctrl+G)** · Fine grid | Deposits · Doodads · Animals | Ghost object (Edit Mode 'Add') | Fog.
- **Why this matters:** *Construction Site View* very likely paints each node by building size (small/medium/large) and *Blocked height* paints the height-blocked flag; *Logical Grid* shows logic nodes with the legend categories the editor knows (from its strings: Free · Blocked · Road · Coast · Water · Mining possible · Border · Height-blocked · Deposit-blocked · Movement-blocked · **Construction possible** · Doodad-blocked · Landing position · Harbour construction site). That is **direct visual ground truth for the site-size and blocking rules** — one screenshot of a probe area replaces many click tests, and the editor's *Statistics* totals cross-check the counts.

**Visual protocol (alternative to clicking all 15 probes; ~10 min):** on `probe1.s2m` (features at known nodes) and on `m1v2_seed1.s2m` (our real map), switch on one view at a time and take **zoomed screenshots** of the listed areas (zoom so ~20 nodes fit; tell us the zoom method):
1. `probe1`: *View ▸ Construction Site View* — areas: (a) tree (logic 30,36 = Fine 120,144); (b) sand + rock nodes (30,50)/(30,64) = Fine (120,200)/(120,256); (c) the two steps (60–61, rows 36 and 60 = Fine (240–244,144) and (240–244,240)); (d) south coast (80, rows 92–98 = Fine (320,368–392)); (e) a plain meadow area (90,70) = Fine (360,280) as the baseline.
2. Same areas with *View ▸ Blocked height*, then with *View ▸ Logical Grid* (Ctrl+G).
3. `m1v2_seed1`: Construction Site View around P1's start (28,62 = Fine 112,248) and P2's (96,62 = Fine 384,248), around a forest edge, a mountain foot and a coastline.
4. **Legend:** for each view write down (or screenshot) what the colours/symbols mean (does the view have a legend, tool-tip, or does hovering a node show text/status-bar info?) and whether there are different symbols/colours for small/medium/large.
5. Send screenshots named `site_<map>_<area>.png`, `blocked_…`, `grid_…` (any folder) plus the legend text. We compare them with our node flags and derive the rule offline.
The 15-node click probe stays available as the precise check for individual nodes once the views suggest a candidate rule.

## 17.8 Construction Site View screenshots → site-size rule (user screenshots of `probe1.s2m`: tree, sand, rock; 22:2x)
Screenshots live outside git (scratch + the user's attachments); this section is our reading. Icons are drawn on logic nodes (white hex grid lines): **orange CASTLE** = large site, **yellow-roofed HOUSE** = smaller building site (medium/small — see legend note), **yellow FLAG** = flag only, *no icon* = nothing (blocked node).

**Observation (identical pattern around all three blocked nodes B = tree (30,36), sand (30,50), rock (30,64); B on an even row):**
| Node relative to B | Icon | Reading |
|---|---|---|
| B itself | **tree: no icon; sand: flag; rock: flag** | a *tree/deposit* blocks even the flag; a non-buildable pattern node still allows a flag |
| B's **NW** neighbour | **flag only** | no building possible |
| B's **W** neighbour (B is its E) | castle | still large |
| B's **NE** neighbour (B is its SW) | castle | still large |
| B's **E** neighbour (B is its W) | house | large lost, smaller building OK |
| B's **SW** neighbour (B is its NE) | house | idem |
| B's **SE** neighbour (B is its NW) | house | idem |
| all other nodes (distance ≥ 2) | castle | unaffected |
(Hex neighbours: for node (x,y), o = y&1: E=(x+1,y), W=(x−1,y), NE=(x+o,y−1), NW=(x−1+o,y−1), SE=(x+o,y+1), SW=(x−1+o,y+1).)

**Candidate rule ✅ consistent with all 18 observed icons (6 neighbours × 3 blockers):** let *ok(n)* = node n is `for_building` **and** has no deposit/blocking doodad (the tree node fails *ok*; a sand/rock node fails *ok* because its pattern is not buildable).
- a building of any size at N needs **ok(N) and ok(SE(N))** — the **flag position is the south-east neighbour**; (B at SE of N ⇒ flag only ✓);
- a **large** building additionally needs **ok(W), ok(NW), ok(NE)** of N (the classic Settlers II large footprint: node + W + NW + NE ✓: B at W/NW/NE of N degrades N to a smaller site; B at E or SW of N does not ✓);
- otherwise the site is *house/small*.
It is the footprint rule of the original game, and notably **not** point-symmetric — which explains why our "all 6 neighbours free" counts failed.

**Statistics test of the candidate rule (no slope term yet):**
| Map (editor Statistics) | model large / (medium+small) | editor | verdict |
|---|---|---|---|
| `m1_seed1` (flat plateaus, hills mild) | **2900 / 1258** | 2887 / 1255 | ✅ within 13/3 nodes (0.5 %) — the remainder must be slope |
| `tutorial01` (hills, slopes matter) | 904 / 403 | 825 / 447 | ✅ consistent: slope removes large sites (−79) and shifts them to medium (+44; the rest drop out) |
| rb08 / rb09 (lowered / spiked areas) | model ignores elevation | 786/452, 797/455 | slope/height needed |
| rb05, rb07 (pattern changed after load, stored flags unchanged) | 844/397 on the *re-saved* flags | **825/447 = baseline** | ✅ **the editor derived sites from the stored `for_building` flag at load** (it did not look at the patterns we changed) — confirms flags are inputs, elevation is a second input |
So sites = f(stored flags `for_building`, deposits/doodads, **elevation slope**), footprint as above. The remaining unknowns: the slope condition per size (and **medium vs small**: editor splits the non-large sites 1212 medium / 43 small on `m1_seed1`, 311/136 on `tutorial01`).

**Icon legend (our reading; need confirmation):** castle = large, house = (medium or small — both seem to use house/hut icons), flag = flag only. ❓ We have not seen a separate *hut* (small) icon yet, and the editor's *Statistics* separates medium and small.

**What we still need from the user (short):**
1. **One legend sentence:** which icon is *small* — is there a hut/different icon besides castle/house/flag anywhere (e.g. on slopes in `m1v2_seed1` or at the steps)? (Hover text or the editor manual may say.)
2. The remaining probe screenshots: **steps (+600/+3000)** and **coast** (these give the slope term), plus a slope area of `m1v2_seed1` (hillside).
3. **Statistics numbers for `probe1.s2m`** (large/medium/small, Water) — we predict the flat parts exactly and can isolate the step/coast contributions.

### `probe1.s2m` Statistics (user screenshot) vs the footprint rule — first slope fit
Editor: height −3000…4500 ✅ (our elevation); **sites large 4800 / medium 153 / small 171** (30 % / 0 % / 1 %); Water **10355** ✅ (= our flag count); deposits FirA 1 ✅; patterns seaground 10355, meadow 5268, rock big 1, sand 1 ✅ exact; no doodads/animals/goods/ambients ✅.
| Quantity | Value |
|---|---|
| nodes passing the *no-slope* footprint test (node ok + SE ok) | **5,153** |
| …of which the full large footprint (W, NW, NE ok) | **5,001** |
| editor total sites (L+M+S) | **5,124** → **29 nodes lose even a small site** to terrain |
| editor large | **4,800** → **201 nodes lose "large" to terrain** (and become medium/small or nothing) |
| editor medium + small | 324 (= 152 "footprint-blocked, no slope" + 201 demoted large − 29 dropped) ✅ **bookkeeping is consistent** |
So the footprint rule alone explains **all but ≈ 230 of 5,153** nodes on a flat island — the remainder is **slope** (the two bands, the coast ramp and the tree/sand/rock surroundings). The probe has neighbour height differences of exactly 0, 300, 375, 600, 750, 975, 1350, 1500, 3000, 3375, 3750.
**First fit (brute force, ❌ not exact, many equivalent solutions):** thresholds on the max |Δh| to all six neighbours — *large needs ≤ 1350, any building needs ≤ 3000* — gives large 4,807 / medium+small 326 (editor 4,800 / 324; error 9 nodes). Other combinations (footprint-only neighbours, flag neighbour included) are equally close, so **the data cannot yet pin down which neighbours enter the slope test nor the exact limits** (coast-ramp nodes and the 3000 band mix too many effects). The **medium vs small** split (153/171) is **not explained at all** yet — probably another threshold or footprint (e.g. small = flag node only? medium = node + SE + one more).
**What decides it:** the zoomed-in step/coast screenshots (icons: castle / house / hut / flag per node) *at known slopes*, not totals. The probe's flat island + two clean steps (600, 3000) was designed for exactly that; asks below stay valid.

### Zoomed-out Logical Grid screenshot (user, 06:4x) — what it shows
A zoomed-out view of the `probe1` island (≈ 20 px per node instead of ≈ 190 px in the icon shots): red dots on every logic node (the Logical Grid's node markers; **no per-node castle/house icons at this zoom**), the sea at right, a thin dark line = the edge of a raised band (the +600 or +3000 height band: bands cover rows 32–40 and 56–64 from node x=60 to the east coast) and a small grey hexagon with a blue marker (a start-position pin, P1 blue). It confirms the terrain geometry but **gives no site information** — zoom in until the icons appear (≈ 7 nodes across the window, as in the earlier shots) and make sure *View ▸ Construction Site View* is ticked.

**Navigation problem (user, 06:5x):** *"no matter how far I zoom out, Fine (240,238) is not the north-west corner, and I don't understand this +600 stuff."* Re-verified offline ✅: with Fine = (4x+2·(y&1), 4y) the **+600 band's NW corner is at Fine (244,128)** (west edge x=60/61, north edge rows 31/32) and the **+3000 band's at (244,224)** — so the numbers were right, but hovering gives the position on the *3D surface* (a raised band shifts what is under the mouse) and a ±5 Fine uncertainty is more than a node. **Lesson: do not make users navigate by coordinates.** Replaced by `probe2` (below).

**Plain-language explanation (for the user):** the test island has some patches *raised* by a fixed amount: a small raise (a gentle step, like a low terrace) and a big raise (a steep cliff), plus a smooth hill and a coast. We want to learn **how steep the ground may be before the editor stops showing a big (castle) or medium (house) building icon** — that is the rule our generator must obey so every start has room to build.

### `probe2.s2m` — four easy-to-find test places, each with a player pin
Same flat island as probe1 (height 1500), but each test place has a **player pin P1–P4 on a flat valid node right next to it**, so the editor's **top-level *Go to* menu** (Player entries) can fly there:
| Pin | Place | Feature next to the pin | Signpost (sand nodes, 6 nodes from the pin) |
|---|---|---|---|
| **P1** (logic 41,40) | **small step** | a 13×13-node block raised **600** (gentle terrace); its west edge is 3 nodes east of the pin | 1 sand node |
| **P2** (67,40) | **big step** | a 13×13-node block raised **3000** (cliff); west edge 3 nodes east of the pin | 2 sand nodes |
| **P3** (62,90) | **coast** | the south shore (steep ramp into the sea) 4–10 nodes south of the pin | 3 sand nodes |
| **P4** (52,75) | **hill** | smooth hill (height +4000, radius ≈ 12 nodes) centred 12 nodes west of the pin; slope ≈ 180/node at the pin, steeper toward the centre | 4 sand nodes |
Checks ✅: all four pin nodes are `for_building` with all six neighbours buildable, flat except P4 (neighbour Δh ≤ 181); height −3000…5500; derived water/coastal flags consistent. ❓ Whether the editor *displays* all four pins (it may hide invalid ones) — if a pin is missing, tell us which.

**Next asks (numbered, short) — screenshots at icon zoom, Fine coordinates from the status bar:** *(superseded by the probe2 task in `m1/README_probe.txt`; kept for reference)*
1. **+600 band, NW corner** — centre on Fine (240,128) (west edge x=60/61 and north edge rows 31/32 in one view).
2. **+3000 band, NW corner** — centre on Fine (240,224).
3. **South coast** — centre on Fine (320,384) (rows 92–98 of column x=80).
4. **Hillside** — `m1v2_seed1.s2m`, mountain flank at Fine (130,160) and Fine (148,124) (steepest slope ≈ 18 Fine units from the mountain centre at Fine (148,160)).
5. One **legend sentence**: is there a 4th icon (small hut) besides castle / house / flag; and on any slope do you see other icons or none?
6. **Statistics numbers** for `probe1.s2m` (large/medium/small, Water N (P %), height range).

### Coast and step screenshots from probe1 (Go to ▸ Player 1 / 2) and first probe2 result (user, 06:xx)
> **Correction (see "Orientation: the editor screen is y-flipped" below):** the editor draws map row y increasing *upwards*, so the "north shore row 29" below is really the shore at the **bottom** of the file's row range being seen at the screen top: the screen-top row of probe1's island is logic row **96**, and the flag spot is the memory-NE node `(x+o, y-1)`. The parity/water logic described below still holds with directions mirrored; the "unexplained east-end flag" is explained by the flipped model.
**Coast (probe1, Go to ▸ Player 2, NE corner) ✅ fits the footprint rule exactly — no coast-specific rule needed.** In probe1 the north shore row is logic row 29 (all nodes `coastal`+`for_building`), row 28 is water. The editor shows **house** icons along row 29 and **flag** icons only on every other east-coast row:
- Row 29 nodes: NW/NE neighbours are in row 28 = water = not ok, so the *large* footprint (W, NW, NE) fails, but the building node and its SE flag spot are fine ⇒ house. ✅
- East coast, even rows (rightmost land x=101): the SE flag spot (x=101, next row) is water ⇒ no building possible ⇒ flag only. East coast, odd rows (rightmost x=100): SE and NE are land ⇒ castle (matches the screenshot: castles right up to the shore on alternating rows). ✅
- So `coastal` itself does not reduce sites; only the water *neighbours* count as not-ok. Hex odd-row shift matters (the flag-only/castle alternation by row parity is a direct confirmation of the half-cell shift).
- ❓ One unexplained node: the east end of the top row (logic (100,29)) shows a flag although its model flags (0x208, SE (101,30) land) predict a house. Possibly a rule on the NE/E water neighbour (E=(101,29) water) rather than only the footprint; keep as an open data point.
- ❓ Orientation test: a y-flipped footprint (flag spot NE instead of SE; large needs W, SW, SE) was compared against Statistics on 4 maps; totals fit better flipped on m1_seed1 (4142 exact) but large counts fit neither exactly (e.g. tutorial01 re-save 825 vs 904/901). The screen-based orientation (flag spot to the SE on screen, north up) stays the working assumption; the slope term (not modelled in that comparison) explains much of the large-count gap.

**Step 600 (probe2, Go to ▸ Player 1) ✅ no effect on sites.** Verified in the file: logic row 40 has elevation 1500 for x ≤ 42 and 2100 from x = 44 (+600); P1 is at x=41, so the terrace edge is ~3 nodes east of the pin, exactly where the grid lines kink in the screenshot. Icons on both sides of and exactly at the edge are all **castles** ⇒ a Δh of 600 per node does not reduce large sites. This is consistent with the earlier brute-force fit (large needs max neighbour Δh ≤ ~1350, any building ≤ ~3000); it only sets a lower bound for the large threshold (> 600).
Also seen: the 1-node sand signpost (west of P1) shows a flag on the sand node itself and houses on its E / SW / SE neighbours (same pattern as probe1 sand), pin visible and valid ⇒ **probe2 P1 exists and its Go to entry works**.

**Go to ▸ Player 3/4 missing on probe1:** expected — probe1 only has 2 starts. Not yet known for probe2 P2–P4.

**Still needed:** probe2 *Go to ▸ Player 2* (cliff +3000), *3* (coast), *4* (hill) screenshots, say whether those entries exist; the probe2 Statistics numbers.

### Orientation: the editor screen is y-flipped ✅ (probe2 P3/P4 + probe1 screenshots, statistics)
- **Evidence:** probe2 P3 is at logic (62,90) and the shore is *south in memory* (rows 91–96), yet the P3 screenshot shows the sea at the **top** ~7 rows from the pin; probe1 P2 (95,90) shows sea at the top and right although its island's north rows (29–) are at the screen bottom. So screen-up = larger logic y; x is not flipped (terrace east of P1 appears to the right).
- **Footprint model, flipped (memory coordinates, `o = y&1`):** flag spot = NE `(x+o, y-1)`; large needs W, SW, SE ok. This gives **exactly** the editor's total (L+M+S) on `m1_seed1`: 4142 (unflipped 4158), and reproduces the probe1 NE-corner picture: the screen-top row (logic 96) is `H` houses ending with a flag at the east end, east-coast flags on alternate rows, castles elsewhere. (My earlier unflipped rule is retracted; totals 5153/5139 on probe1/probe2 vs editor 5124/5135 — 29 and 4 nodes fewer, all slope effects.)
- **P4 view (hill):** castles everywhere; sand signpost is *east* of the pin by design (sand at x 58–61, pin x 52; the hill is centred at x=40, 12 nodes west, just outside the ±10-node view). Slopes here are ≤ ~180–400 per node, so this only adds "slope ≤ ~400 does not reduce sites". The 5th sand blob is texture bleeding of the 4 sand nodes (4 flags are on the sand nodes). The first "player 4" screenshot was byte-identical to P3's (re-sent by mistake, md5 equal).

### Slope term — what the three Statistics tell us (probe2 Statistics: large 4880 / medium 161 / small 94, water 10355, sand 10)
Footprint-only counts (flipped): probe2 L0 4978, H0 161, total 5139; probe1 5001 / 152 / 5153; m1_seed1 2896 / 1246 / 4142. Compared with the editor:
| map | editor L/M/S | large lost | medium lost | small | total lost |
|---|---|---|---|---|---|
| probe2 | 4880 / 161 / 94 | 98 | **0** (161 = H0 exactly) | **94 = 98 − 4** | 4 |
| probe1 | 4800 / 153 / 171 | 201 | −1 | 171 | 29 |
| m1_seed1 | 2887 / 1212 / 43 | 9 | 34 | **43 = 9 + 34** | 0 |
**Verified pattern:** slope never creates new sites; it *demotes* sites to **small** (large→small, medium→small), occasionally removing a site entirely. Medium count on flat/terraced land equals the footprint count exactly. Probe2: the 3000 cliff touches 102 large nodes, 98 demoted (94 small + 4 none); +600 terrace and hills ≤ ~400/node demote nothing (P1, P4 screenshots).
**Candidate rule** (`tools/s2m_sites.py`): any |Δh| to one of the six neighbours > **~1150** ⇒ small. Result: m1_seed1 2885/1214/43 (editor 2887/1212/43), probe1 4797/152/204 (4800/153/171 + 29 removed), probe2 4876/161/102 (4880/161/94 + 4 removed). Best threshold from a grid search: 1150 (anything between ~700 and 3000 fits the cliff; m1_seed1's 43 small pins it to 1100–1150). **Not exact:** residual ≤ ~20 nodes per map. Unexplained: which 4 of the 102 cliff nodes keep large and which 4 are removed (corner nodes with 1 or ≥4 steep neighbours are the obvious candidates; direction-aware variants tried: no better), the 29 removals in probe1 (steep coast ramp / +3000 band corners / the three features?).
**To be exact we would need:** the editor's real slope definition (probably on interpolated/fine heights, not only node-to-node) — probably only reachable through more probes with *single* controlled slopes (several uniform ramps of 800/1000/1200/1500/2000 per node) or the in-game/engine docs.

## 17.9 M1 v3 generator (2026-11-27): slope-limited terrain + predicted Statistics + start validation
Changes in `tools/s2m_gen.py` (details of the rules: `docs/rules/building-sites.md`, `docs/rules/generator-constraints.md`):
- **Slope limiter** `limit_slope()`: after the terrain and start plateaus are built, the fine grid is made 900-Lipschitz over the six hex-neighbour offsets ((±4,0), (±2,±4)); only peaks are lowered (sea untouched below −400); the operation is canonical, so the point symmetry is preserved (checked by `tools/run_checks.py`). Result: **no buildable node has a neighbour |Δh| > 900** (editor demotes sites at ~1150), so the slope term of the site rule is irrelevant for v3 maps (predicted small = 0).
- **`analyse()`** (via `s2m_sites.predict()` on the generator's own flags + elevation) writes `<name>_predicted.txt`: predicted large/medium/small/flag-only, water, trees by type, goods, patterns, height range (the editor shows the *fine-grid* range), max slope on buildable nodes, and per-start validation: start node must be predicted large, all nodes within hex distance 2 large, ≥150 large sites within 20 nodes, equal large counts for both players (≤3 % difference) → `PROBLEMS: none`.
- **Fairness result:** the point-mirror of the map is exact for terrain, but the *site footprint is not point-symmetric* (flag spot NE, large needs W/SW/SE), so large counts within 20 nodes differ by ~0.5–1 % (seed1 597 vs 590, seed2 566 vs 569, seed3 624 vs 629).
- **y-flip:** the editor draws higher logic y upward. P1 (28,62) and P2 (96,62) mirror to the same row, so they stay left/right on screen; mountains at y 40/84 are mirror images, so north/south are interchangeable. The preview `.bmp` was drawn upside-down relative to the shipped ones (shipped bitmaps: BMP file row 0 = map row 0, verified by agreement 0.92–0.96 against the water flags on 3 shipped maps vs 0.59–0.78 flipped); **fixed** in `render_bmp`.
- Outputs `m1/m1v3_seed1..3.s2m` (+ `.bmp`, `_predicted.txt`); predicted: seed1 large 3018 / medium 1232 / small 0, water 7114, trees 1672, height −4303..9805; seed2 2971 / 933 / 0, water 8434; seed3 2669 / 977 / 0, water 8027. User task: `m1/README_v3.txt` (open, Go to Player 1/2 screenshots, Statistics, Save as `m1v3_seed1_resaved.s2m`, optional in-game test).
- ❓ To be confirmed by the user's Statistics: the model's large/medium split on a map without slope effects (expected exact, as probe2's medium count matched exactly).

## 17.6 Step-by-step for the user
See `~/Documents/s2-experiments/m1/README.txt` (open → check start markers → Statistics → Validate Map (errors only) → *Save as* `<name>_resaved.s2m` → optionally play it → report).
