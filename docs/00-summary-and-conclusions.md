# 00 — Summary and conclusions

*(Initial research phase, 2026-11-26. Tags: ✅ verified by us · 📖 sourced · ❓ unknown/assumption.)*

## Conclusions

1. **Target ambiguity resolved (important).** "The Settlers II 10th Anniversary" is the 2006 **3D remake** (map files `.s2m`),
   *not* the 1996/Gold Edition whose `.SWD/.WLD` format is well documented. 📖 (`01`)
2. **Best documented path = `.SWD`.** The remake's map editor can **import original Settlers II maps** 📖 ❓ (fidelity unverified).
   So the pragmatic route: *generate valid SWD → import with the game's editor → save `.s2m`*. SWD maps also play in Return to the
   Roots/the original, giving an extra test path that runs on macOS. (`02`, `06`)
3. **SWD format is fully documentable and we verified it on a real file** (header 2352 bytes, 14 blocks of `16 + w·h`, `0xFF` end; we
   found and recorded a **documentation error** in the end-of-header record). We have a stdlib-only parser (`tools/swd_inspect.py`) and
   a sample analysis. Several derived layers (build sites, shading, area table) are *trusted by the game* so a generator must compute
   them exactly. (`02`, `10`)
4. **`.s2m` direct writing is high-risk.** It is an encrypted + LZSS-compressed *save-game-style* serialisation; community knowledge exists
   (MIT decrypter, unlicensed format description) but is partial. Defer. (`03`)
5. **The in-game generator is a black box.** It ships with the **Vikings add-on / 2009 Gold files** (not in GOG's base package per
   PCGamingWiki), uses presets, and has no public algorithm docs. We can only learn from it by experiments with the game. (`04`)
6. **Prior art is strong:** settlers2.net generator (MIT code), a new Apache-2.0 Go generator with symmetry + resource parity,
   RttR's GPL generator (readable pipeline: noise-ish blobs → smoothing → quantile sea level → coast-distance heights → HQ placement on
   largest connected area). **None is verified against the 10th Anniversary.** (`04`, `05`)
7. **(Updated 2026-11-26 evening) The game is now installed** (Wineskin wrapper): the editor and a **map generator dialog are present**, no Vikings add-on, 36 shipped `.s2m` maps; the `.s2m` container is **verified byte-exact on all of them**; the Wine keyboard/mouse problem was caused by Retina mode and is fixed. See [`13-install-findings.md`](13-install-findings.md).
   *(Earlier text, superseded:)* Nothing of the target game was on this machine (macOS; no game, no editor, no `.s2m`). Only a settlers2.net-made SWD and a GOG
   downloader stub exist. (`01`)

## Latest results (2026-11-26 night — see [`15`](15-first-editor-results.md))
- ❗ **Route A test failed:** opening the settlers2.net-generated SWD, and its variants with 6 players, with terrain id 34 replaced, and with both, **all crash** the 10th Anniversary editor. ✅ The game's own log (`~/Documents/S2/dumps/Logfile_0.txt`) shows the same line each time: `file …swd: FCC mismatch 31565f44 != 30306372` — i.e. the editor treated the `.swd` as an `rc00` container (`D_V1` ≠ `rc00` at offset 4) and failed **before reading any map content**. So map-content differences (players, terrain 34, size) are probably *not* the problem; the question is whether this editor build can import SWDs at all (wrong file-type filter? feature missing?). Controls with unmodified original maps (`14` Part 2b) will decide. **Final (21:08): route A is DEAD in this editor build** — an unmodified original map (`OMAP02`) with the correct "Settlers II maps" filter fails identically. Output route is now **B (template-and-patch / serialise `.s2m`)**, with **C (generate height-map images and let the editor's "Import height map" build the map)** as a no-format-work early test.
- ✅ **Editor re-save of a shipped map is byte-identical except name, a GUID-like 16-byte field and a counter** ⇒ template-and-patch writing of `.s2m` (route B) looks feasible; maps also need a 128×128 `.bmp` preview.
- ✅ Editor **Statistics** numbers (sites by size, water, object counts, height range) and the text written by "Save to File" are recorded as validator reference metrics.

## Route B started (2026-11-26 21:15 — [`16-route-b-plan.md`](16-route-b-plan.md))
- **User decision: "Let's try Route B"** (write `.s2m` ourselves by template-and-patch).
- ✅ `tools/s2m_container.py` now **encodes**: 74/74 decode→encode→decode round-trips payload-identical. ✅ `tools/s2m_layout.py` parses the payload of 25/37 shipped maps (all skirmish/tutorial/multiplayer maps) and tiles it exactly; layers verified against the editor's Statistics (elevation range, pattern counts, resource totals, water, deposits). ✅ `tools/s2m_patch.py` makes patched copies.
- ✅ **Gate passed:** `rb00_reencode` (compressed) and `rb03_literal` (uncompressed) open fine ⇒ our container writer is accepted by the real editor.
- ✅ **Results (21:25): the real editor opens our patched maps** (`rb04` elevation hill, `rb05` sand patch, `rb06` moved start; no error in the game log) and shows exactly the predicted changes (e.g. sand 162→261). Build-site counts are **recomputed by the editor from elevation** (changed 825→824 large though we never touched grid states). Next: reverse-engineer derived layers offline; batch 2 of user tests (`rb07`–`rb09`) is ready. See `16` §16.7.
- 🚧 **M1 started (user decisions: size 125, 2 players, M1 first):** `tools/s2m_gen.py` writes seeded symmetric 125×125 2-player maps (`17`); three maps are ready for the user in `~/Documents/s2-experiments/m1/` — first real test of generated content in the editor.
- ✅ **Start-position test passed:** the user's editor-moved start (logic (21,27) = Fine (86,108)) is drawn **blue, labelled P1** (blue = player 1's colour, ✅ verified later: P2 red, P3 green, P4 yellow — *not* a validity signal); our decoder reads it back; Fine = (4x+2·(y&1), 4y). Milestone plan in `16` §16.11.
- ✅ **All ten test maps rb00–rb09 open in the editor** (container, rename, fresh map id, elevation/pattern/start patches).
- ✅ **Editor re-saves show: the editor recomputes grid states and continents on SAVE** (not on load). We derived two rules **exactly** (0 mismatches on 408,825 shipped-map cells): **water = elevation at (4x+2·(y&1), 4y) < −100**; **coastal = land node with a water hex-neighbour** (hex grid, odd rows shifted half a cell). `tools/s2m_derive.py`. Open: mining, height-blocked, for_building (pattern-dependent), blocked, continents. `16` §16.7.
- ✅ **Derived layers (rb07–rb09):** the editor **reads the water flag from the file** (Statistics Water stays 2925 even when ≈70 cells are lowered below sea level) but **recomputes building sites from elevation** (large/medium/small change with terrain). ⇒ **Our generator must write consistent water/grid-state flags and continents itself**; deriving the water flag exactly is the top-priority offline task (best rule so far: elevation at (4x+2,4y) < −100, 1.3 % errors).
- ✅ Editor **draws water from elevation**: `rb08_sink` (area lowered below sea level, patterns untouched) visibly floods exactly that area; `rb07_seabed` (sea-floor pattern on land, no height change) does not. Whether the Statistics' Water count and the file's water flag are recomputed is still open (needs exact numbers and re-saved files). `16` §16.7.
- First patched test maps are in `~/Documents/s2-experiments/routeB/` (not in git); the user's step-by-step is `16` §16.5. Gate: does the editor accept our container (`rb00_reencode`, `rb03_literal`)?

## Recommended direction (to be confirmed — see `08`)

- **Output:** SWD first (route A); `.s2m` later only if round-trip verified.
- **Core:** format-neutral logical map model → deterministic seeded pipeline (land mask → heights with max-step ≤ 5 → terrain bands →
  balanced HQ placement → per-player resource catchments → objects → derived layers → serialise → validate).
- **Balance:** sector symmetry (mirror/rotate) or catchment-parity checking; reachability checks; per-player metrics report.
- **Stack (requirement R1: cross-platform executable, [`11`](11-requirements.md)):** **Go** single static binary, cross-compiled for Windows/macOS/Linux from one CI
  matrix (Apache-2.0 Go SWD codec exists as reference); Rust runner-up (best if `.s2m` writing becomes real), TypeScript-compiled and .NET viable alternatives; Python only for research
  tooling/oracle, not for shipping. Detailed comparison in `06` §6.3; confirm with the user (Q4).
- **Validation:** structural checks + recompute-and-compare derived layers + gameplay metrics + seed fuzzing; in-game: RttR → original →
  10th Anniversary editor import.

## Immediate next steps

0. ✅ Game installed, inspected (`13`); first editor results (`15`). **Next: user runs Part 2b of [`14-user-experiment-guide.md`](14-user-experiment-guide.md)** (original-map control + 3 variants of our SWD), then the generator parts and leaves the resulting files in `~/Documents/s2-experiments/`.
1. User answers Q1–Q3, Q8 (what game build, access to editor/generator, Windows option, result of importing `UNTITLED.SWD`).
2. Cheap experiment: import `samples/…swd` into the S2DnG editor.
3. Implement derived-layer recomputation + round-trip test against the sample (calibrates build sites/shading/areas).
4. Read `MapClass.ts`, `generator.ts`, `PlayerBasedGenerator.ts`, Bartsz's code in depth; decide reuse.
5. With the game: collect generator presets/outputs, begin black-box analysis.

See [`08-open-questions.md`](08-open-questions.md) for the full list and [`07-dead-ends-and-rejected.md`](07-dead-ends-and-rejected.md) for what not to retry.
