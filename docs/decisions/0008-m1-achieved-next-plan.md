# 0008 — M1 achieved; proposed plan for M2–M5
**Status:** M1 part **accepted** (evidence). **User decision 2026-11-27:** map quality first (M4a), then bigger maps and 3–4 players (M3), then the Go port (M5); Go via Homebrew OK (ask again before installing). The ordering below is therefore **accepted** (M2 on demand).

## M1 achieved (2026-11-27)
Generated `.s2m` + `.bmp` load in the **game** (skirmish list, thumbnail, playable; E-M1-7 result 5, `rules/game-integration.md`), open in the editor with exact Statistics (±3 nodes), and equal the editor's re-save. Route B is validated end to end; no editor step is needed in the pipeline.

## What is now known that changes priorities
- The riskiest unknown (will the game accept our files?) is **resolved**; the remaining risk is gameplay quality and breadth.
- Derived layers are exact for slope-limited maps, so **M2 (exact height-blocked etc.) is only needed if we want steeper terrain**; it is no longer on the critical path.
- The writer still depends on a shipped 125×125 2-start template (headers reused). Other sizes/player counts need real layout work (M3).
- The Python generator is the oracle for the Go port; porting now would freeze a still-evolving algorithm.

## Proposed order (default if the user has no preference)
1. **M4a — quality of the 2-player 125×125 generator (next):** gameplay review with the user; resources (ore amounts/clusters near mountains, fish, stone), tree variety and clearings, mountain size/shape, start-area guarantees, animals/doodads (parse shipped maps to learn the animals block and doodad records), 2–3 presets (islands, continents), seeds with per-seed validation report. Small steps, each with a prediction vs. Statistics.
2. **M3 — from-scratch writer:** sizes 80/125/170/200/255 and 2–6 players (resize all w·h layers, (4w+1)² grid, continents, deposits; a 6-player template or synthetic MapInfo); verified by editor open + game load. Needed before the Go port because it defines the final writer surface.
3. **M5 — Go executable** (CLI, one binary per OS, CI cross-compilation, determinism and byte-identity vs. the Python oracle on fixed seeds), then optional UI/preview.
4. **M2 (on demand):** height-blocked/blocked/slope rules + steep-terrain continents, only if a design needs them (probe3 ready to build).
Parallel cheap items: re-check seeds 2/3 in the editor, in-game test of `rb08_sink` (does the game trust stored flags?), explore the in-game generator dialog (compare presets and what the user likes), AI-opponent start.

## Update 2026-11-27 (after the survey `rules/shipped-map-survey.md`)
- **M3 is mostly a refactor, not a from-scratch writer:** the 2/4/6-player shipped templates of sizes 80–240 all have identical neutral player settings, our start-array rewrite supports any N, and every layer we write is computed from `W,H`. Plan: replace the module constants `W=H=125` by parameters and pick the template by size (80: `MP_4P_Fight`; 105–110: `MP_4P_DeathValley`/`crossroads`; 120: `MP_4P_black_hole`; 135: `MP_4P_Close_Frontier`; 150: `tutorial04`; 170: `MP_2P_Storm_Coast`; 200: `MP_2P_Summer_Breeze`; 240: `MP_6P_Paradise_Island`; **255: no template** — reuse the 240 one and resize, or 6P at 240 as the practical maximum). The continents/deposit/doodad headers are read from the template, so only the unique-id generator and array counts must be rewritten (already done).
- **3–4 players:** no shipped 3-player map exists; 3 starts in a 4P (or 2P) template work if the start array alone defines the count (to be tested in the editor + game). Symmetry for 3–4 players: 4 = rotational (90°) or mirror pairs; 3 = 120° rotation on a hex grid is awkward → mirror-based layouts with an asymmetric-but-balanced third player, or a 6P-template with 3 used slots (to decide with the user).
- Each new size/player count gets its own prediction-vs-Statistics test (E-M3-n).

## Questions for the user
1. How did the played map feel — space, trees, mountains/ore, anything wrong? What do you want better than the built-in generator (Q7)?
2. Priority: better 2-player maps first, or more players/sizes first, or the Go executable first?
3. Is installing Go (Homebrew) on the Mac OK (Q9), and any licence preference for our code (Q10)?
4. Which sizes and player counts matter most after 125×125/2 players?
