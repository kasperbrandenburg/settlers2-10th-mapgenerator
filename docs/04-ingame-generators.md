# 04 — Map generators: in-game (10th Anniversary/Vikings), RttR, settlers2.net

## 4.1 The 10th Anniversary / Vikings generator

**Update 2026-11-26:** the GOG install contains the editor with a **"Map generator" dialog** — parameter list, presets, seed, mirroring and progress stages are recorded in [`13-install-findings.md`](13-install-findings.md) §13.4 (✅ from the editor's UI resources; the dialog has not been run).
The paragraphs below were written before the install was inspected (📖, from titles/snippets of ModDB and Wikipedia):

- The **random map generator** was introduced with the **Vikings add-on** (March 2007, German) and lives in / next
  to the **map editor** (Gold Edition 2009 files, delivered by the fan "S2DnG Vikings 2009 Patch": "the map editor with
  the map generator"). An English fan translation covers "UI, subtitles, lector's voice, **map editor and map generator**".
- ModDB "Map editor presets" (KonradAr, `presets_for_s2dngeditor_1.1.exe`, 210 KB): "23 logical editor presets and
  **2 map generator preset examples**". → The generator takes **presets** (saved parameter sets) — i.e. it is
  parameter-driven and its settings are persisted in files we could inspect once we have the game.
- A "hidden in the map editor" ModDB download unlocks items (cherry tree, big shipwreck, skulls, blocking rock,
  farmland textures) via a replacement of a game folder — shows editor content is data-driven and moddable.
- The AdK (Rise of Cultures) map tool says it "uses the map editor from The Settlers II – 10th Anniversary", and
  lists the editor's resource tab (salt, gemstones are AdK-only), animal caves, harbour and **"whole map preset can now be
  saved"** — more evidence the editor works on preset files.

❓ **Not known** — and *must* be found with the real game:
parameters exposed (map size, terrain style, mountains, water, forests, resources, player count/positions?),
whether output is a playable `.s2m` ready to use, whether it's deterministic by seed, UI vs. file-based.
No algorithm documentation for it exists in anything we found; any attempt to learn the algorithm
has to be **black-box** (generate many maps, decrypt/inspect, compare) — see "How we can learn from it" below.

### How we can learn from it (plan, needs the game)
1. Install the game (+ Vikings 2009 patch) on Windows (VM/Wine). 
2. Dump the editor's preset files and generator UI parameter list (screenshots + files).
3. Generate N maps varying one parameter at a time; copy the resulting `.s2m` out.
4. Decrypt using the MIT decrypter (or our own implementation), parse with the `s2-map-format` field list.
5. Compute statistics: land/water ratio, mountain placement, resource counts per player, HQ/portal spacing,
   forest density, height histograms; compare against parameters → infer the algorithm's structure.
6. Check whether the same seed twice gives identical output.
Legal/ethical guard: only read data files of a game the user owns; **do not modify or redistribute game files**;
publish only our own tool and tiny derived statistics (no copyrighted assets).

## 4.2 Return to the Roots (`s25client`) random map generator — ✅ read from source

Source: `libs/s25main/mapGenerator/*` (C++, **GPL-2.0-or-later**), UI: `iwMapGenerator.cpp`. We read `MapSettings.h`,
`RandomMap.cpp`, `Terrain.cpp`, `HeadQuarters.cpp`.

**Parameters (`MapSettings`)** ✅: name, author, `numPlayers` (default 2), `size` (default 128×128),
ore ratios `ratioGold 9 / ratioIron 36 / ratioCoal 40 / ratioGranite 15`, `rivers` 15, `trees` 40, `stonePiles` 5,
`islands` (Few 0 / Normal 10 / Many 30), `mountainDistance` (Close 5 / Normal 15 / Far 25 / VeryFar 30), landscape
type (Greenland/Wasteland/Winter via DescIdx), `style` (Water / Land / Mixed).

**Pipeline (`RandomMap::create`, ✅ read)**:
1. Flat map at mid height; pick a random centre. `restructure`: each node is kept with a probability that falls off
   with distance from the centre (Mixed: up to 12 %; Water: up to 15 %·w²), then heights are weighted by *distance to the
   kept points* → a random blobby land mass. Heights are smoothed repeatedly (size-dependent radius/iterations:
   64² → 10 it. / r 2 … 1024² → 15 it. / r 6) and scaled to a size-dependent max height (32 for ≤64², 64 ≤128²,
   128 ≤256², 150 ≤512², 200 ≤1024²).
2. **Sea level by quantile** (`limitFor`): Mixed = 50 % sea / 10 % mountain / 40 % land; Water style = 80 % sea, one
   island per player (+ free islands); Land style has its own variant (not read). `resetSeaLevel` sets everything below to
   minimum height and re-derives the rest from **distance to coast** (rises inland, gentle shores).
3. Rivers: from the centre, one stream per hex direction with `rivers`% chance, random split rate. Free islands up to
   `islands`% of the water nodes (size tables by map size).
4. Textures by height band (`addTextures(mountainLevel, coastline width)`), harbours (`placeHarbors`).
5. **HQ placement** (`placeHeadquarters`): largest connected buildable area, positions filtered by mountain distance,
   first try deterministic, then random retries; throws if impossible; flattens ground for castles. (Water style: one per island.)
6. Afterwards `addObjects` (trees, stone piles), `addResources` (ore ratios), `addAnimals` (not read in detail).

**Lessons for us:** (a) size-scaled constants, (b) coast-distance height re-derivation gives plausible shores,
(c) "largest connected area" + retry for HQs, (d) explicit failure when constraints can't be met.
**Licence caution:** GPL-2.0 — we may read and re-implement ideas; we cannot copy code into a non-GPL project
without making ours GPL-compatible.

Output of RttR generator: a `.SWD` file (RttR editor/generator maps may need "sanitising" via the settlers2.net
World Editor to run in the original — 📖).

## 4.3 settlers2.net web generator — ✅ inspected UI text + sample output + source tree

(`https://settlers2.net/map-generator/`, MIT-licensed site repo `Merri/settlers2`; algorithm file `src/lib/generator.ts`,
player-based variant `PlayerBasedGenerator.ts`.)

**Parameters (from UI text)** ✅: compatibility target (Balanced / RttR / The Settlers II), seed + "multiverse"
(variation of the same world), mirror (off / imperfect horizontal / imperfect vertical),
**Step 1 height map:** width, height (sample 192×192), border (10), hills (7), hill size (24), erosion strength (0),
soften-before-erosion, invert, remove flatness, noise level (keep/weak/light/medium/strong), offset X/Y.
**Step 2 textures:** terrain set (Greenland, Wetlands, Greenland Patch 1.52, New Greenland, Jungle, Wasteland,
Rusty Valley, Winter World, Polar Night), lowlands/hill/highlands elevation thresholds (20/43/80).
**Step 3 players:** same-land-area toggle, auto-assignment layouts (centre, corners, two/three/four/five/six/seven players, hexagon corners),
distance from centre (60) — "locations adjusted to closest available castle-size building spot".
**Step 4 resources:** coal 100, iron 55, granite 50, gold 20; uniformity 100; quantity 100.
**Step 5:** title, author (≤19 chars). Live statistics ("N mines / castles / harbours / fishes / well sites").
Stated roadmap: custom player placement, up to 10 players, balance report, reachability check, import from images,
player-balanced resources.

**Stated limitation (important):** "generated maps are unbalanced with the resources they provide … less ideal for
(competitive) multiplayer as some players will have a natural advantage" (Utilities page).

**Algorithm hints from source** ✅ (partial grep only): seed-map growth (`seedMap`, `expandTo`) — a
cellular/"seed expansion" land-mass approach with a per-seed likelihood table, then `createHeight` (hills with
neighbour averaging, optional noise on water), `createBaseTextures` from height thresholds, objects/resources
afterwards; uses the `random-seedable` XORShift RNG. Not a classic Perlin/simplex pipeline. Detailed reading is a
next-phase task.

Sample output analysis: [`10-sample-analysis.md`](10-sample-analysis.md).

## 4.4 Go generator by "Bartsz" — 📖 README/ARCHITECTURE read

`github.com/Bartsz/Settlers2MapGenerator` (Apache-2.0, Go, 0 stars, pushed 2026-10-20): local browser UI,
**2–6 players with symmetry** (matrix mirroring for 2/4, circular sector replication for 3/5/6, 72° whole-mask rotation
for 5), per-player **resource parity checks**, connected-mask clusters for forests/lakes/minerals, hex-ring mining-terrain halos, SWD export
**plus decode-back validation**, deterministic seeds, "Save and Run" (open with `.swd` association).
Its docs state: *"External compatibility with The Settlers II: 10th Anniversary editor has not been verified"* and
*native S2M export is not implemented*. Closest existing match to our goals; see [`05`](05-existing-tools-and-projects.md).
