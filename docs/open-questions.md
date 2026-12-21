# Open questions (current; the historical list with all answered items is [`08-open-questions.md`](08-open-questions.md))

Keep this file short and current: **move answered items to the bottom with their answer and a reference**, add new ones with an owner.

## For the user (needs the user / the game)
| # | Question / task | Why | Where |
|---|---|---|---|
| U1 | ✅ game loads and plays `m1v3_seed3` (HQ, roads, watchtower, thumbnail OK). Still wanted: how did the map **feel** (space, trees, ore/mountains reachable and enough, anything odd, second player/AI start)? | Quality feedback drives M4 | ADR 0008 |
| U7 | ✅ **Answered 2026-11-27:** map quality first (resources, trees, mountains, animals, presets), then **bigger maps and 3–4 players**, then the Go port (Go via Homebrew OK; ask again right before installing). Remaining: what the user found good — the **skirmish thumbnail works** (other generated maps' didn't), keep it working. | Order M4a → M3 → M5 | ADR 0008 |
| U2 | In-game test of `rb08_sink` (the game accepts our files; this tells whether it recomputes flags) (map with an inconsistent water flag) | Does the game trust stored flags? | `rules/grid-state-flags.md` |
| U3 | Run the editor's **Map generator** dialog: screenshot every control, generate twice with one seed (determinism), save | Learn what "better" means; compare with the in-game generator | `14` Part 3–4 (N3) |
| U4 | Confirm the language/stack: **Go** single binary (R1, Q4); OK to install Go with Homebrew (Q9)? Licence of our own code (Q10)? | M5 | `decisions/0003` |
| U5 | What do you dislike in the built-in generator; desired features (Q7) | Scope of M4 | `08` Q7 |
| U6 | Does the invalid pre-placed start (`m1v2_seed1_P1inWater`) show P1 via Go to ▸ Player 1? What does Map Validation say? (N21) | Start validation oracle | `rules/start-positions.md` |

| U8 | **Credit:** ✅ decided 2026-12-11: Apache-2.0, credit **name only** ("Kasper Brandenburg") in `NOTICE`, README and the UI About box; no contact details. | closed |
| U9 | ✅ **Answered 2026-11-27:** C1 yes, C2 yes (only when the user is not using game/editor), C3 yes, C4 yes, **C5 NO**, C6 yes; spikes **paused at the user's request** (handoff). Original list: C1 Lua spike (copy 3 files to `~/Documents/S2/maps`, start a skirmish once), C2 let the agent launch/quit the wrapper's Wine, C3 `brew install upx` for unpacking copies, C4 `brew install go`, C5 macOS Accessibility/Screen Recording (fallback), C6 a copy of the wrapper for automation | Goal: agent runs autonomously | `decisions/0010` |

| U10 | ✅✅ **Closed 2026-11-27 by the unattended editor check:** sites/height panel values for all three m1v4 maps equal our predictions. Remaining: an in-game play test of a v4 map (doodads/forests, feel). *(earlier text:)* **E-M4a-1:** ✅ `m1v4_islands_s1` opens and the saved Statistics text matches exactly (doodads, trees, goods, patterns). ✅ continent_s2 and highlands_s3 Statistics files also match exactly. **Still wanted:** one Statistics numbers-panel screenshot (large/medium/small, height range) of any v4 map, e.g. islands_s1 (predicted 3007/1187/0, −4303..8543), and optionally a play test (doodads in the game, feel) | Validates our first doodad writer and the ore/forest tuning | `experiments/log.md` |
| U11 | ✅ **Answered 2026-11-29 (user: "3, 5, 6 players like the game supports"):** 3 = C3, 5 = C6 with one unoccupied neutral sector, 6 = C6, all exact per player (`decisions/0012`). Still open: is the neutral sixth sector acceptable for 5 players (two players border it)? Minimum sizes 101/125/125 acceptable? | N-player layouts | `rules/hex-rotation.md` |

| U12 | ✅ **Answered 2026-11-27:** binary is the product ("it has to work cross-platform, so a binary solution sounds good"); browser-tab UI is the product (**native-window shell decided against 2026-12-21, ADR 0021, issue #4**), WASM web version optional only. Still open: which **themes** besides Gold Rush/In the Woods, which **terrain type** first (Standard is the only one tested in the game). | UI shell and first presets | `app-design.md` §9, `decisions/0011` |

| U13 | **Play test of v5 maps** (the user, optional): copy `go_woods_s4`, `v5_gold_rush_s3_p2`, `v5_continent_s5_p4` (+ .bmp) from `~/Documents/s2-experiments/app/` (and the 3/5/6-player maps in `app/np/`) to `~/Documents/S2/maps/`; do the thumbnails show, does a 4-player skirmish start, do In the Woods / Gold Rush feel right? | quality of themes, 4 players in-game | `app-design.md` §10 | **Update 2026-12-11:** the project owner reports (relayed by the coordinator) that maps with ore patches, rocks and animals of an earlier algorithm version were played and commented on; the details were not logged. 3/5/6-player and 4-player maps are still **not** in-game confirmed.

| U14 | **Play test of layouts** (the user): `~/Documents/s2-experiments/app/lay/` (river, lakes, ragged, archipelago, walls; 2–6 players, one with shuffled ore): do they feel varied, fair and playable (fords/causeways reachable, passes wide enough)? Is the default forest cover (30–40 %) too much (shipped median 18 %)? | quality of layouts | `layout-design.md` |

## Technical (we can work on)
| # | Unknown | Plan |
|---|---|---|
| T1 | Exact slope demotion rule (~1150 approx.; 3 of 1232 medium nodes in `m1v3_seed1` are small, unexplained) | probe3 with uniform ramps 800–2000 per node (deferred, decision 0006); look at fine-grid geometry |
| T2 | Exact height-blocked (bit 6) and blocked (bit 0) rules; continents with blocked nodes | M2: re-save diffs of steeper maps; shipped maps as oracle |
| T3 | Whether the editor's start-validity rule = large site (+ radius?) | placement-refusal probes on a flat test map |
| T4 | ✅ **Animals block solved 2026-12-05** (`rules/animals.md`, ADR 0016); still open: respawn trailer parameters A–D, the random word, scripted (long) records; ambients | in-game test of animal respawn |
| T5 | Resizing templates for 80/170/200/255 and other player counts (M3); a 6-player template | from-scratch writer |
| T6 | Playability metrics (HQ reachability graph, resource balance, area per player) | M4 validation report |
| T7 | Vikings-2009-patch editor: does it import SWDs? Native-Windows editor? | only if Route A matters again |
| T8 | The in-game generator's algorithm | black-box via U3 |

## Answered (kept for reference)
Q1 game build (GOG, no Vikings, generator dialog exists) · Q2 editor present · Q3 Porting Kit on M5 Mac · Q5 route B · Q6 125×125, 2 players, M1 first · N1 Wine input (Retina off) · N2/N5/N9/N10 Route A dead · N8 map-id field · N11–N17 route B gates, flags, coordinates · N18 colours = player colours · N20/N22–N25 probes → site rule · **E-M1-7: generator output accepted, Statistics match, re-save identical** (`experiments/log.md`).
