# 08 — Open questions

## For the user (need your input / access)

| # | Question | Why it matters |
|---|---|---|
| **Q1** | ✅ **ANSWERED (see `13`):** GOG "The Settlers II – 10th Anniversary", build id 52350507780955890, **no Vikings add-on**; the editor includes a generator dialog. *(original question:)* | Which game exactly do you own and want to target: **GOG "The Settlers 2: 10th Anniversary"**, the retail 2006 DE/EN release, with or without **Vikings add-on / 2009 Gold patch**? | The generator (and maybe the editor) comes with Vikings, which GOG's version reportedly lacks. |
| **Q2** | ✅ **ANSWERED:** editor `bin/S2DNGEditor.exe` + generator dialog present in the Wineskin wrapper `~/Games/The Settlers II 10th Anniversary.app` (path in `13`). Still open: does the editor actually *run* (input problem, `13` §13.5)? *(original question:)* | Do you have the **map editor and the built-in generator** available? Where? (Windows install path, e.g. `C:\GOG Games\...`) | We need to inspect real output. Nothing is installed on this Mac. |
| **Q3** | ~~Can you run Windows?~~ **Update 2026-11-26:** the user is installing the GOG game on an **M5 Mac via Porting Kit** (Wine wrapper). Open: does the **editor and generator** run under it, and what is the install/wrapper path? See [`12`](12-game-inspection-checklist.md). | In-game testing may be possible on the same Mac. |
| **Q4** | **Requirement R1 (given): the generator must be a cross-platform executable.** Remaining: (a) confirm target platforms — Windows x64, macOS arm64 (+x64?), Linux x64; (b) confirm one-file-per-platform, no runtime install; (c) language preference/familiarity for contributions (Go recommended; Rust, .NET, TypeScript-compiled are alternatives; Python only for research); (d) CLI only at first, or also a local web UI? | See [`11`](11-requirements.md) and `06` §6.3. Default proposal: **Go** single binary, CLI first; Python for research tooling. |
| **Q5** | ✅ **ANSWERED (user): route B**, with a manual editor open+save acceptable for now. *(original question:)* | Is **SWD → import in the editor → `.s2m`** an acceptable workflow, or must we write `.s2m` ourselves? | Route A vs B. |
| **Q6** | ✅ **ANSWERED 2026-11-26 (user): first target = map size 125 only, 2 players** (other sizes/player counts later). Milestone order: **M1 first** (one manual open+save step in the editor is acceptable for now). *(original question:)* | Target map sizes and player counts (e.g. 2–6 players, 128–256²)? Single-player, skirmish vs. AI, multiplayer? | Drives balance work and limits. |
| **Q7** | Which parts of the built-in generator do you dislike (so we know what "better" means)? Desired features: symmetry, equal resources, seeds, biomes, preview, presets? | Scope. |
| **Q8** | Is the `UNTITLED.SWD` in Downloads (from settlers2.net's generator) something you already tried in the game? Did it import/play? **What happened?** | It is the cheapest experiment for route A; the answer might already tell us a lot. |
| **Q9** | OK for us to install toolchains with Homebrew (Go, and maybe Rust for the decrypter) on this Mac? (Wine is no longer needed if Porting Kit works.) Repository visibility / licence for our own code? | Environment changes need consent. |
| **Q10** | Anything about licence preferences (permissive vs. GPL)? | Dictates what we may reuse (`05`). |

## New open items after install inspection (2026-11-26)

| # | Question / task | Needs |
|---|---|---|
| N1 | ~~Get keyboard/mouse input working under Wine~~ ✅ **DONE 2026-11-26** — cause was Retina mode (`13` §13.5). Remaining: confirm the **editor** (`S2DNGEditor.exe`) also starts and takes input — folded into step 1 of [`14-user-experiment-guide.md`](14-user-experiment-guide.md). | — |
| N2 | ❗ **Result: the import CRASHED the editor** ([`15`](15-first-editor-results.md)). Next: run Part 2b of [`14`](14-user-experiment-guide.md) (controls + 3 variants). *(original task:)* **Unblocked →** [`14`](14-user-experiment-guide.md) Part 2. Once the editor runs: **import `samples/settlers2net-generated-192x192.swd`** (File ▸ Open ▸ file type "Settlers II Maps") and report result (Q8/D14 in the checklist). | User |
| N3 | **Now unblocked →** [`14`](14-user-experiment-guide.md) Parts 3–4. Once the editor runs: open **Edit/Tools ▸ Map generator**, screenshot every control/default/range, generate a map with a fixed seed twice (determinism) and save the `.s2m`; share the path. | User |
| N4 | May we read the shipped `.s2m` files (decoded in scratch space only, nothing committed) to study structure — and run the editor's own *Statistics*/*Map Validation* outputs as references? | User OK |

| N5 | ✅ partly answered: sample, `v1`, `v2`, `v3` crash (log: FCC mismatch). Open: do the **original-map controls** open (with each file-type filter)? Which filter had the user selected? What does the Open dialog's file-type list contain? Does the *game* have an import? (`14` Part 2b) | User; we read the log |
| N21 | `m1v2_seed1_P1inWater.s2m`: use the top-level **Go to** menu (not View) — which entries does it list, and does a Player 1 entry jump to the NW corner (start (5,5) exists but is not drawn / off-screen)? What does Tools ▸ Map Validation (errors only) say for this map? | User |
| N25 | **probe2 task** (all four screenshots + Statistics received ✅; remaining: a ramp probe with uniform slopes 800–2000/node to pin the exact slope rule) (`m1/README_probe.txt`): open `probe2.s2m`, Construction Site View on, use the top-level **Go to** menu → Player 1…4, zoom until castle/house icons show, screenshot at each pin; say which pins are missing and what the Go to menu lists. | User |
| N24 | probe1 Statistics received (4800/153/171, Water 10355 — `17` §17.8). First slope fit: large ≤ ~1350 max |Δh|, any site ≤ ~3000 (approximate). **Still needed:** the icon-zoom screenshots of the +600 and +3000 band corners, the south coast, a hillside of `m1v2_seed1`, and the icon legend (which icon = small?). | User |
| N23 | Legend: which icon = small site (hut?) — is there a 4th icon? Remaining Construction-Site-View shots: steps (+600/+3000), south coast, a hillside of `m1v2_seed1`; plus Statistics numbers of `probe1.s2m`. (`17` §17.8) | User |
| N22 | **Visual-views task** (`17` §17.7b): zoomed screenshots of *Construction Site View*, *Blocked height* and *Logical Grid* on `probe1.s2m` and `m1v2_seed1.s2m` + the views' legends (what colours/symbols mean). Replaces most of the click probe. | User |
| N20 | **Probe task** (`17` §17.7): in `m1/probe1.s2m`, try to place P1 at the 15 listed nodes (list in `m1/probe1_probes.txt`, Fine + logic coordinates) and report ACCEPTED/REFUSED for each. | User |
| N19 | Site-size rule calibration (`17` §17.5): we will generate flat empty maps with a single factor varied (one tree at a fixed fine position, one non-buildable node, one slope step) and ask for the editor's Statistics numbers (large/medium/small). Not yet requested. | later (us → user) |
| N18 | m1 colour test (`m1/README_v2.txt`): colours of the 4 markers of shipped `MP_4P_Fight` and 2 of `sp01_big_fish`; colour of P1 in `m1v2_seed1_P1inWater.s2m`; whether `m1v2_seed1..3` open; then Save as `m1v2_seed1_resaved.s2m`. Also (optional) Statistics numbers for m1_seed1 and its `m1_seed1_resaved.s2m`. | User |
| N17 | ✅ start marker test closed (marker colours are player colours, `17` §17.5). **Open for the user:** in-game test of `rb08_sink` (D2); then feedback on milestone plan `16` §16.11 (priority M1 vs M2; any map-size/player-count targets, Q6). | User |
| N16 | ✅ start-position test answered (`16` §16.10): editor Fine coords = (4x+2·(y&1), 4y). Remaining user item: the in-game test of `rb08_sink` (does the game trust the stored water flag?). | User |
| N15 | ✅ re-saves received and analysed; rb01/rb02 open fine. **Still open for the user:** where the rb06 start marker appears; the in-game test of `rb08_sink` (does the game trust the stored water flag?). | User |
| N14 | ✅ batch-2 numbers received for rb07, rb08, rb09 (`16` §16.7). **Still missing:** the `*_resaved.s2m` files (rb04, rb05, rb07, rb08, rb09 — do they show the editor rewriting grid states/continents?), where the **rb06 start marker** appears, yes/no for **rb01/rb02**, and — most valuable next — an **in-game test** of a map with an inconsistent flag (see `16` §16.8). | User |
| N13 | Batch 2 (`16` §16.7 / `routeB/README.txt`): `rb07_seabed`, `rb08_sink`, `rb09_spike` screenshots + Statistics + re-saves; also `rb04_resaved`/`rb05_resaved`, location of the `rb06` start marker, and yes/no for `rb01`/`rb02` (`rb00`, `rb03` ✅ open fine). | User |
| N11 | **Route B gate:** does the editor open `rb00_reencode.s2m` / `rb03_literal.s2m` (our encoder)? Then rename/GUID/bump/sand/start tests — `16` §16.5. | User |
| N12 | Does the game/editor **recompute** grid states (water/coast/mining/for_building) and continents on load, or trust the file? (rb04/rb05 + re-saves) | User experiments → offline diff |
| N10 | ✅ **DECIDED 2026-11-26: route B (user: "Let's try Route B").** Control answered: original map + correct filter fails ⇒ route A dead (`15`). **Decision needed from user (Q5):** go with route B (we write `.s2m` ourselves; needs more real samples — Part 4–6 of the guide) and use route C (height-map import) as interim? | User |
| N9 | Why does the editor's Open path check an `rc00` tag for `.swd` input — is there a different entry point/filter for original maps, or is the importer absent in this GOG build (editor 1.0.0.1, game build 11757)? Could the Vikings 2009 patch editor (ModDB) include it? | Controls; manual text; possibly ModDB patch (needs user consent: it overwrites game files — only in a *copy* of the wrapper) |
| N6 | (After 2b) Run the editor's **Statistics → Save to File** on each saved map; share the `stats_*.txt` files. | User |
| N7 | What are the exact definitions behind the editor's "sites for large/medium/small buildings" and "water" figures (needed to reproduce them in our validator)? | Calibrate on 36 shipped maps + `15` §15.3 |
| N8 | ✅ resolved in `16`: the 16-byte field = MapInfo "Core UUID" (map id, fresh per save); the 0→1 is the `Map Exploration` struct version. | — |

## Technical unknowns (we can resolve with the game or more reading)

| # | Unknown | How to resolve |
|---|---|---|
| T1 | S2DnG editor import rules for SWD (sizes, palettes, heights, objects, harbours) | Import the sample SWD, then a few hand-modified variants |
| T2 | Generator parameters/outputs and algorithm | Install game; presets from ModDB; black-box experiments (`04`) |
| T3 | Which SWD derived layers the original/S2DnG trust (build sites, shading, areas) | Edit-then-load experiments in RttR/original/S2DnG |
| T4 | Exact hex neighbour geometry and wrap-around | Read `MapClass.ts`, verify shading formula on sample |
| T5 | Which terrain ids are buildable/mining/impassable per climate | `WLD_reference.txt`, `textures.ts` in the MIT repo |
| T6 | Original/S2DnG max map size, max height step, area-count behaviour | docs + experiments |
| T7 | `.s2m` payload structure (map-only vs save): decoding works (✅ `13`), **field layout** still to verify against 36 real maps; `.bin` (688-byte plain float file) format | Parse decoded payloads with the `s2-map-format` field list as hypothesis |
| T8 | Whether Bartsz's generator output loads in the S2DnG editor | Run it & import (its docs say untested) |
| T9 | Whether `s25client` can load/validate SWD headless (for CI) | Read s25client tests/CLI |
| T10 | Licence status of `s2-map-format` and Merri's bundled assets | Ask authors / check repo notes |
