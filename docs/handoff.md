# Handoff — start here

## ▶ GitHub Actions Free-plan review (2026-12-21, issue #37 / PR #38)
The repository is public; current GitHub billing docs say standard hosted runners are free for public repos. CI no longer duplicates the Go build cache (`setup-go@v5` caches it by default), and Windows tests now run on PRs too (previously suppressed for private-minute savings). `docs/release.md` records current Free-plan limits and why the remaining tests/builds are retained. Issue #37 and PR #38 target the v0.2.1 patch milestone; no app version changes until release tagging. Changes are on `issue-37-avoid-duplicate-go-cache`. This workspace contains only the public clone, so the private-source exporter cannot be used; publish as a normal public PR and let the owner decide whether to merge. Go vet/full tests, quick Python golden, YAML parse, publication scan, and all four PR checks passed. Native macOS CI remains issue #5.

## ▶ Mountains (2026-12-19, algo v12, issue #29)
Mountain sliders rebuilt (amount = chains 0-10 per start, size = hump radius 3-13 nodes, spacing from the radii, soft cap of the base terrain => "none" is none) in all four blob makers via shared helpers (`mt_*`, `cap_base`); neutral Seafaring islands get a mountain + ore region (steeper slope limit on the island field, home mountains only on the home land). Free layout: separate `free_blobs`, balancer requires only ore types that exist. Python = Go on 60 golden configs (all hashes new). See `docs/rules/mountains.md`. Owner feedback on #31 (2026-12-19) folded into algo v12: **start distance default far** (#32: starts maximise the land path, 2p 74-119 nodes apart on 125) and **main-land mountains kept at the defaults** (calibrated against v11, `TestMainLandMountainsKeptAtDefaults`, `docs/rules/mountains.md`). Open: in-game play-test; 3 players with few small mountains are often rejected (Mountains 25 / size 0: 9/20); neutral islands of other layouts have no resource islands.

## ▶ Free layout (2026-12-18, algo v11, issue #28 / PR #30)
Owner redesign after the first "varied" attempt: asymmetric land, free start positions, access-balanced fairness for 2/3 players on Ragged continent (`land_shape` Free default / Mirrored exact = v10 byte-identical; new sliders `start_dist`, `res_variety`; Water = land share). Oracle block "free layout" in `tools/s2m_gen5.py` = Go `app/internal/gen/free.go`, 60 golden configs identical; model, gates, balancer and numbers in `docs/rules/free-layout.md`, ADR 0019. Open: in-game play-test (set in `~/Documents/s2-experiments/varied`), 3P on size 101 / Water 75 often rejected, other layouts and 4-6 players still exact copies, ore totals depend on the mountains (issue #29, algo v12 on top).

## ▶ Harbours in every layout (2026-12-11, algo v10)
Pads (with continent positions, 8-node cleared zone, building room, symmetric home options, sea deepening) are placed in every layout/preset/player count; sliders `harbors`/`harbor_dist` in an always-visible "Harbours" group. Kit `~/Documents/s2-experiments/harbor7/` (12 maps, README_play). `rules/harbours.md`, E-APP-19. v9 maps are not reproducible.

## ▶ Large preview restyled (2026-12-10)
The main preview canvas renders with the thumbnail model (`preview.base` + `treekind`, `renderBase` in index.html); ore/rocks/animals/fish overlays are off by default. See `rules/preview-bitmap.md`, E-APP-18.

## ▶ Harbour pads always have room to build (2026-12-10, algo v9)
8-node cleared zone + building-room filter + gate (`pad_sites_min` >= 6 within 10 nodes, >= 2 within 5) for every pad; islands without a usable pad stay bare. Kit `~/Documents/s2-experiments/harbor6/` (trees 100 and woods variants) waits for the user's check at the island pads. `rules/harbours.md`, E-APP-17.

## ▶ Stable generation (2026-12-10, algo v8)
Sliders change only what they govern (nested rocks/animals/ore/trees/fish/doodads; Seafaring islands are a separate terrain field, home land fixed), `rolls` re-roll one part (UI dice per section, "highlight what changed", CLI `--roll group=N`). ADR 0018, `rules/stable-generation.md`, `tools/s2m_stability.py`, `TestStableGeneration`. v7 maps are not reproducible (documented). Seafaring minimum sizes are now 121 (2p) / 201 (4p); the harbor5 kit was made with v7 (still valid files).

## ▶ Seafaring layout implemented (2026-12-09)
Expeditions confirmed in the game (h4_a). `layout=seafaring` is in the oracle + Go (algo v7, goldens 40-43), UI, gates, tests. Kit `~/Documents/s2-experiments/harbor5/` (README_play.txt): please play sf_a/sf_b/sf_c/sf_d and `sf_a_near_p2_centrepos` (generator-only positions). Open: the editor's centre/NE choice for positions, 3/5/6 players, in-game confirmation. See `rules/harbours.md`, E-APP-15.

## ▶ Harbours: probable cause found — missing positions in the continent records (2026-12-09)
Continent records hold the harbour positions (20-byte entries on pad nodes); shipped maps have them, our writer wrote none; the editor adds them on save. Test kit `~/Documents/s2-experiments/harbor4/` (control Storm_Coast, ours with positions, Storm_Coast stripped). If arrows work: write positions in the generator (`tools/s2m_posedit.py`, rule centre/NE unknown) and implement Seafaring (ADR 0017). Details `rules/harbours.md`, E-APP-14.

## ▶ Harbours: kit v3 with purpose-built sea (2026-12-09)
Old h3_a failed (no arrow clickable): pond, terraces, shelf. Probe v3 + kit `harbor3/` a–e rebuilt per the design rules in `rules/harbours.md` (large deep connected sea, A to B, islands apart, resource islands, equal opportunity at home not on islands). Waiting for the user's per-map result (README_play.txt); then decide the Seafaring implementation (ADR 0017).

## ▶ Harbours: round 1 diagnosed (2026-12-09)
Compass greyed because our sea is shallow (2 % deep nodes vs 72–87 % in shipped maps). Kit `~/Documents/s2-experiments/harbor3/` (5 variants, HQ next to the harbour spot) waits for the user's result; then implement per ADR 0017 with a deep-sea profile (and the Seafaring mode). See `rules/harbours.md`.

## ▶ Thumbnails (2026-12-09)
New renderer `tools/s2m_preview.py` = `app/internal/gen/preview.go`, colours fitted to shipped bitmaps (deep blue sea, lush trees with dark dots); E-APP-11, `rules/preview-bitmap.md`. **Next (user):** copy `~/Documents/s2-experiments/app/thumb/new_*` to the maps folder and check the skirmish menu.

## ▶ Harbours: feasibility study done (2026-12-05)
Not implemented on purpose. Findings in `rules/harbours.md`, proposal ADR 0017, log E-APP-10; probe maps + user test list in `~/Documents/s2-experiments/harbor/`. **Next (needs user):** play the 3 probe maps (anchors? ships? expeditions?), then implement stamps + Seafaring per ADR 0017.

## ▶ Animals (2026-12-05)
Generator writes animals now (slider `animals`, default ≈ shipped median 14 within R); format verified by editor re-save (ADR 0016, `rules/animals.md`, E-APP-9). Open: in-game play of ore/rock/animal maps; meaning of the respawn trailer parameters and the random word; elk/scripted animals.

## ▶ Rock clumps (2026-12-05)
Slider `stones` = rocks in clumps (≈ 22 within R at the default, shipped median 22; ADR 0015, log E-APP-8). Animals are next (user: too few animals/meat).

## ▶ Ore patches (2026-12-05)
Algo **v6**: ore comes in coherent patches like the shipped maps (agreement 0.9 vs 0.45), new slider `ore_mixing`, `ore_variety` rotates patch types per player with exact totals (ADR 0014, `rules/ore-distribution.md`, log E-APP-7). 38 goldens Python = Go; editor loop PASS on 5 maps (`~/Documents/s2-experiments/app/ore/`). **Next:** in-game play of the ore maps (does the economy feel right? patch sizes), ore on every mountain size distribution vs shipped (ours have fewer, larger mountains), animals, native window/CI.

## ▶ LAN mode (2026-12-05)
Demo runs `s2mapgen-demo --lan --port 18765`; Windows PC opens http://192.168.1.221:18765/ (download button), or uses `~/Documents/s2-experiments/app/dist/s2mapgen-windows-amd64.exe`. See `app/README.md`.

## ▶ Layouts, strict fairness, shuffled ore (2026-11-29 ~22:00) — read this first
Layout engine (ragged, river, archipelago, lakes, walls) for 2–6 players, strict fairness gate (exact + site 4 %), `ore_variety` shuffled slots, UI (layout dropdown, fairness score, coloured deltas); 34 goldens Python = Go; regression test 540 configs; editor loop PASS on 10 layout maps (log E-APP-6). New rule: the editor demotes sites by a **radius-2** height difference (`rules/building-sites.md`). Shipped-vs-ours fairness table in `rules/shipped-layout-survey.md`. **Next:** in-game play of layout maps (U13), reduce the 25 % gate rejections (site residual), tree defaults (ours 26–42 % vs shipped 18 %), animals, native window/CI, more layouts (crescent, twin continents).

## ▶ 3/5/6 players done (2026-11-29 ~20:50)
`players` 2–6 in oracle, Go core, UI (Δ column, colours); goldens 22/22 identical; Python and Go maps for 3/5/6 PASS the editor loop (E-APP-5, ADR 0012, `rules/hex-rotation.md`). Demo server restarted on http://127.0.0.1:18765/. **Next:** in-game play of a 3p/5p/6p map (U13 list extended), animals, native window/CI, even sizes, nicer 6p mountain/ore layout.

## ▶ App vertical slice done (2026-11-27 ~21:20) — read this first
**What exists:** `app/` (Go, pure, cross-compiles to 6 targets) = headless CLI + local web UI (sliders, live preview ≈ 45 ms, fairness panel, Export, Quit/idle exit). Oracle `tools/s2m_gen5.py` (v5, integer-only, template-free writer) and Go are **byte-identical** on `tests/golden/golden.json` (15 configs, arm64 + amd64). v5 maps for 2/4 players, Gold Rush, In the Woods **PASS** the unattended editor loop (E-APP-2). Docs: `docs/app-design.md` §9–10, ADR 0011, `app/README.md`, rules `climate-families.md`.
**Pending / blocked:** (1) ~~editor loop for Go-written maps~~ DONE 2026-11-29: both PASS (E-APP-4 resolution). Was: `python3 tools/s2m_editor_check.py ~/Documents/s2-experiments/app/go/go_woods_s4.s2m --validate` and `…/go_cont_s5_p4.s2m` (Go-written files). (2) the user's play test of v5 maps (U13). (3) no CI yet.
**Next (suggested order):** (native-window shell: decided against 2026-12-21, ADR 0021); release CI (3 OS: `go test`, `build.sh`, golden); animals block; 3 players (U11) then 6; mediterranean/desert/lava in-game verification; terrain/ore aesthetics (ore ring, snow caps); reachability validator; wire `go test` + `s2m_golden.py` into `run_checks.py`.
**Rules of the road:** change generation in Python first, update goldens, make Go pass, verify in the editor; bump `ALGO` for intentional output changes. Never commit game assets (`s2m_format_consts.py`/`s2m_catalog.py` hold only header constants and id/class tables).


*Last updated: 2026-11-27 ~07:45. Update this file at the end of every working session (state, next 3 actions, how to resume).*

## State in one paragraph
**M1 achieved (2026-11-27): the game itself loads and plays our generated maps.** `tools/s2m_gen.py` (Python, research oracle) writes **125×125, 2-player, point-symmetric `.s2m`** + `.bmp`; copied to `~/Documents/S2/maps/` they appear in the skirmish menu with our thumbnail, and the user played several minutes (HQ, roads, watchtower) on `m1v3_seed3`. In the editor `m1v3_seed1` Statistics match our prediction exactly except 3 of 1232 medium sites; the editor's re-save is byte-identical to our output except the map id (decision 0007). **Not yet done:** gameplay-quality work (variety, resources, animals/doodads), other sizes/player counts, exact slope/height-blocked rules, the Go product. Proposed plan: `docs/decisions/0008-m1-achieved-next-plan.md` (awaiting user answers).

## Current work (2026-11-27 08:xx)
M4a started: generator v4 (presets, ore/forest/doodad quality, sea border, validation) → `m1/m1v4_*` + `README_v4.txt`; **E-M4a-1 result 1 received:** `m1v4_islands_s1` opens and its saved Statistics (doodads, trees, goods, patterns) match exactly; still wanted: sites/height panel, the other two presets, an in-game play test. Licence added (Apache-2.0 + NOTICE, ADR 0009: confirm name/credit U8). Survey of shipped maps: `rules/shipped-map-survey.md`, `rules/pattern-table.md`. Next: bigger sizes + 3–4 players (refactor `W,H` to parameters, template per size; ADR 0008 update).

## ▶ RESUMED 2026-11-27 19:48 — status 20:15
**The agent can now get editor verdicts unattended:** `python3 tools/s2m_editor_check.py MAP.s2m` (~25 s, small virtual-desktop window; run only when no other wine process exists and the user is not busy) → PASS/FAIL incl. Statistics panel values, saved text, re-save diff. PASS on the three m1v4 maps. Lua/in-game autoplay (S4/S6) is still open (no-go so far). Details: `test-automation.md` §4c, log E-AUTO-3. **Next:** (1) wire `s2m_editor_check` into the generator workflow for new sizes/player counts (M3 tests); (2) M3 refactor (W,H parameters, template per size, 3–4 players) — not started; (3) reachability validator (S1); (4) in-game verdict idea: UI-less options only (Lua failed; the game renders with Direct3D so Win32 button driving won't work) — maybe read `Autosave.sav` after a user play test.

## Latest (20:35): Validate Map assessed (log E-AUTO-4, `rules/editor-behaviour.md`), size parameter added and verified at 170 (E-M3-1)
Always run `python3 tools/s2m_editor_check.py MAP --validate` for new sizes/presets. **Next:** more sizes (200, 240; 105–135 odd sizes), then 3–4 players (start array + symmetry layouts), then the reachability validator; Lua/in-game autoplay stays open.

## (earlier) STOPPED 2026-11-27 ~08:41 at the user's request (needs the computer for work)
**Where I stopped:** automation spikes S3 (done), S4/S4a (partly) — details `docs/test-automation.md` §4b and log E-AUTO-2. **Nothing is running** (checked: no wine/wineserver processes); `~/Documents/S2/maps/` holds only the user's `m1v3_seed3.*`; the automation wrapper copy `~/Games-automation/S2Editor-auto.app` is pristine; no temp files left. **Installed (announced, consented):** `upx` 5.3.1, `go` 1.27.4 via Homebrew. **Consents:** C1 yes, C2 yes (only when the user is not using game/editor; check processes first; never kill the user's session), C3 yes, C4 yes, **C5 NO (no macOS UI scripting/permissions)**, C6 yes.
**Next steps when resumed (ask the user to be away from the machine: the game window opens fullscreen on their display):**
1. **S4 properly:** put `m1v4_islands_s1.{s2m,bmp,lua}` in `~/Documents/S2/maps/` and find a path where game logic really starts (a normal skirmish start needs UI; alternatives: shipped-script control with `-start:`; try `menu.addResource`/`createBuilding` effects, longer wait). Always keep the map in `~/Documents/S2/maps/` for `-start:` (otherwise the game crashes). Clean up afterwards.
2. **S4a:** wire `python3 tools/s2m_wine.py run -- -start:<map> -log_info` + `tools/s2m_logcheck.py` into a "game load verdict" step (needs the user away).
3. **S2:** launch `S2DNGEditor.exe` (with a map argument) in the copy; **S5:** Windows-side Go driver (`GOOS=windows GOARCH=386`), now possible (Go installed).
4. Mine the `-log_info` log (pattern id↔name lines) to complete `rules/pattern-table.md`.
M3 (sizes/players) and the reachability validator were **not** started during this stop; the generator and docs are committed and consistent.

## Test automation (2026-11-27, priority task with M3)
Plan: `docs/test-automation.md` + ADR 0010. Done read-only: wrapper/wine32on64 headless run, exe UPX-packed, Lua container + API decoded (`rules/lua-scripts.md`), new tools `s2m_compare_stats.py`, `s2m_logcheck.py`, `s2m_lua.py`; Lua spike staged in `~/Documents/s2-experiments/m1/lua_spike/`. **Waiting for the user's consent items C1–C6 (U9).** Top recommendation: S4 (Lua spike) + S2 (CLI launch), then S5 (Windows-side driver in Go).

## Next 3 actions
1. **Get the user's answers** to the questions in ADR 0008 / `open-questions.md` (priorities: map quality vs player counts/sizes vs Go port; Go install OK; what they felt about the played map — resources, trees, mountains, space). Then fix the milestone order in `AGENTS.md` and `decisions/0004`.
2. **Start the chosen M2/M3/M4 work** — default if no answer: quality v4 of the 2-player generator (mountain/ore balance, tree variety, animals/doodads via parsed shipped maps) while the from-scratch writer (needed for 4/6 players and other sizes) is prototyped from `rules/payload-layout.md`.
3. Compare seeds 1–3 `_predicted.txt` with the editor Statistics when the user opens seeds 2/3; log in `experiments/log.md`.

## How to resume
1. Read `AGENTS.md`, then `docs/rules/README.md` (rules), `docs/experiments/log.md` (history), `docs/open-questions.md`.
2. `python3 tools/run_checks.py --generated ~/Documents/s2-experiments/m1` (≈ 1.5 min, needs the game folder; see `data-layout.md`) must PASS before and after any change to tools.
3. Regenerate: `python3 tools/s2m_gen.py "<game>/data/maps/freeGameMaps/sp01_big_fish.s2m" ~/Documents/s2-experiments/m1 --seed 1 --name m1v3_seed1`; compare with `_predicted.txt`.
4. For a new experiment: add a *planned* entry to the log, write a numbered user task (`README_*.txt` in `~/Documents/s2-experiments/…`), send it via the coordinator, record the result (see AGENTS.md "user-in-the-loop").
5. Commit docs and tools together; never commit game assets or user maps.

## Do not forget
- Everything the user's machine shows comes through screenshots/numbers relayed by the coordinator; ask for exact numbers (Statistics) rather than prose.
- The editor draws **y upward** (memory N = screen bottom): see `rules/coordinates-and-hex-grid.md`.
