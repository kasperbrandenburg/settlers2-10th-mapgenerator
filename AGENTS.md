# AGENTS.md — settler2-10y-mapgenerator

Entry point for any agent (or human) continuing this project. **Read this file, then [`docs/handoff.md`](docs/handoff.md).** Keep both current: when a fact changes, update the rule file, the experiment log and this file in the same commit.

## 1. Goal and requirements
Build a **map generator for The Settlers II 10th Anniversary** (2006 3D remake by Funatics; maps are `.s2m`; GOG edition) — a seeded, balanced, playable map generator better than the in-game one. Full list: [`docs/11-requirements.md`](docs/11-requirements.md).
- **R1** the generator is a **cross-platform executable** (user): one binary per OS (Windows x64, macOS arm64/x64, Linux x64), no runtime to install, deterministic per (version, seed, params). Recommended: **Go** (decision 0003). **Python in `tools/` is research tooling and the oracle** the Go port must match.
- **R2** output loads in the game · **R3** automatic validation before writing · **R4** never modify/redistribute game files; only our code and small derived data in git.
- **R6** first target **125×125, 2 players** · **R7** milestone order M1 → M5.

## 2. Status (2026-11-27) — see [`docs/handoff.md`](docs/handoff.md) for the next actions
| Milestone | State |
|---|---|
| M1 generator with derived layers | ✅ **ACHIEVED 2026-11-27:** `m1v3_seed*` open in the editor (Statistics exact except 3 medium→small nodes; re-save byte-identical, decision 0007) **and the game loads and plays them** (seed3 in a skirmish, thumbnail OK; `rules/game-integration.md`) |
| M2 exact derived layers | water, coastal, mining, for_building, deposit, continents ✅ (for slope-limited maps); height-blocked, blocked ❓; site slope rule approximate |
| M3 from-scratch writer, sizes 80–255 | ✅ implemented (one code path for every size and 2–6 players); golden configs for sizes 81/101/125/151/171/255; editor-checked at 125, 151, 170, 201 and others; **in the game only 125×125 has been played** |
| M4a map quality | ✅ presets, mountains with coherent ore patches, rocks, animals, forests, doodads, sea border, validation, stable generation (algo v10). In-game: earlier ore/rock/animal maps were played by the owner (feedback not logged in detail); v5+ layouts, 3/5/6 players, sizes ≠ 125 and the v8–v10 changes are **editor-verified only** (open questions U13, U14) |
| Seafaring (ADR 0017) | ✅ 2026-12-09: expeditions confirmed in the game (research test map `h4_a`) once continent records carry **harbour positions**; layout `seafaring` (2/4 players) in oracle + Go + UI; **2026-12-11 harbour pads in every layout (algo v10)**; in-game test of the new maps pending |
| Mountains (#29, ADR 0020) | ✅ algo v12 (PR pending): Mountains = chains per start (0 = none), Mountain size = hump radius (small mountains exist), no merging, base terrain capped below rock; neutral Seafaring islands get a mountain with ore (114/114 resource islands); `docs/rules/mountains.md`, `tools/s2m_mountain_survey.py`; editor-checked; owner play-tested (approval only) |
| Free layout (#28, ADR 0019) | ✅ merged (PR #30, algo v11; v12 in PR #31, released as v0.2.0; owner play-tested: "good enough for a release", no detailed in-game log): 2/3 players on Ragged continent get asymmetric land (Water slider = land share), free start positions (Start distance) and **access-balanced fairness** (path reach per resource type, weighted saturating value, hard gates, ore balancer; `docs/rules/free-layout.md`); Land shape = Mirrored (exact) = v10 byte-identical (pinned goldens). Python = Go byte-identical (60 golden configs). 2P 97-100 % of seeds balanced (0.1 s/map in Go), 3P 73-100 % (0.3 s); **start distance default far (#32, folded into v12 with the #29 main-land-mountain calibration)**; editor-checked; owner play-tested (approval only) |
| M5 app (Go executable + GUI) | ✅ **published v0.2.0 (2026-12-21, algo v12: free layout 2-3 players with far starts, working mountain sliders, island mountains; owner play-tested, "good enough for a release"; no detailed in-game log) on top of v0.1.1 (2026-12-14, public repository, Apache-2.0):** Go single binary (CLI + local web UI), byte-identical to the Python oracle (50 golden configs; arm64 + amd64 run locally, Linux/Windows in CI), release workflows (issue → PR → squash merge → release, `docs/release.md` §4b), About box, icon. Windows runtime: owner ran it (a Windows Server 2025 showed a broken logo with relative image URLs, root cause unknown, fixed by inlining the images; `--debug` and `/debug/assets` diagnostics stay). Open: Linux/ARM runtime tests, in-game tests of the newer maps (#3), native window shell decided against (#4, ADR 0021), code signing (#6, #16: SignPath after the public release) |

## 3. Where things are
| Path | What |
|---|---|
| `docs/rules/` | **One file per verified rule** (container, payload, coordinates/y-flip, water/coastal, grid flags, building sites, starts, patterns/goods, editor behaviour, generator constraints, preview bmp) |
| `docs/experiments/log.md` | Every experiment: question, method, files, result, conclusion (E-00, E-A, E-B, E-RB, E-M1) |
| `docs/decisions/` | ADRs 0001–0021 (0021: browser UI only, no native window) |
| `app/` | **the app** (Go): `app/README.md`; oracle = `tools/s2m_gen5.py`, golden fixtures `tests/golden/golden.json` |
| `docs/layout-design.md` | **layout engine** (shapes, exact vs approximate, ADR 0013) |
| `docs/app-design.md` | **The app** (GUI, sliders, fairness, themes, Go port plan) — decision 0011 |
| `docs/test-automation.md` | **staged plan to run tests autonomously** (offline oracle, wrapper CLI, Windows-side Wine driver, Lua in-game spike; consent items) — decision 0010 |
| `docs/dead-ends.md`, `docs/open-questions.md`, `docs/glossary.md`, `docs/data-layout.md`, `docs/handoff.md` | cross-cutting |
| `docs/00`–`17` | evidence archive (old numbers → new homes: table in `docs/README.md`) |
| `tools/` | Python research tools; see [`tools/README.md`](tools/README.md) |
| `samples/` | tiny sample; see [`samples/README.md`](samples/README.md) |

## 4. How to run
Python 3, standard library only (screenshot analysis uses a temp venv with Pillow/scipy, never committed).
```
python3 tools/run_checks.py --generated ~/Documents/s2-experiments/m1      # regression checks (~1.5 min)
python3 tools/s2m_gen.py "<game>/data/maps/freeGameMaps/sp01_big_fish.s2m" OUTDIR --seed 1 --name m1v3_seed1
python3 tools/s2m_gen.py TEMPLATE OUTDIR --seed 2 --preset continent|islands|highlands [--no-doodads]   # v4, template-based (legacy)
python3 tools/s2m_gen5.py OUTDIR --seed 7 --preset gold_rush --players 4 [--size 151] [--set ore=70]   # v5 oracle, template-free
python3 tools/s2m_golden.py                   # Python vs golden hashes; Go: cd app && go test ./...
python3 tools/s2m_layout_survey.py --md       # shape metrics of the shipped maps;  tools/s2m_fairness_survey.py --md --ours  # their (im)balance vs ours
cd app && go run ./cmd/s2mapgen              # the GUI
python3 tools/s2m_editor_check.py map.s2m   # UNATTENDED editor verdict (opens a window ~25 s; needs no other wine process)
python3 tools/s2m_compare_stats.py map.s2m STATS.txt   # predicted vs the editor's Statistics text
python3 tools/s2m_logcheck.py                # read Logfile_N.txt verdicts
python3 tools/s2m_lua.py encode|decode ...   # game Lua scripts
python3 tools/s2m_survey.py                  # survey of shipped maps (goods, deposits, doodads, templates)
python3 tools/s2m_sites.py map.s2m          # predicted large/medium/small
python3 tools/s2m_diff.py ours.s2m resaved.s2m
python3 tools/s2m_container.py map.s2m      # decode header; --selftest map.s2m for round trip
```
User maps for the game: copy `<name>.s2m` + `<name>.bmp` to `~/Documents/S2/maps/`.
Game folder: `~/Games/The Settlers II 10th Anniversary Editor.app/Contents/SharedSupport/prefix/drive_c/GOG Games/The Settlers II - 10th Anniversary/` (never modify). Details: [`docs/data-layout.md`](docs/data-layout.md).

## 5. Key verified facts (short form — evidence in `docs/rules/`)
- **Container:** magic `0x06091812`, tag `rc00`, payload CRC, key CRC `0xD7E4A7F3`, size; XOR keystream over LZSS (ring 1024, write pos **1008**); payload zero-padded to ×128. Our encoder is accepted by the editor.
- **Harbour positions (✅ game-confirmed):** the continent records' `positions` array (20-byte entries `0, 1414135458, 13, x, y`) lists one pad node per harbour spot; without it the compass of an expedition ship has no targets even though harbours/shipyards/ships work. The editor writes it on save (centre of the stamp in ~64 %, NE neighbour ~28 %, rule unknown, none for lake stamps); the generator writes the centre (`rules/harbours.md`).
- **Payload order:** MapInfo(starts, name, w,h, players, map UUID) · Logic(uuid generator) · elevation (4w+1)² i32 · patterns · grid states · resources · territory · exploration (version 1 in editor output) · continents · deposits (108 B) · animals (count + 244-byte records + trailer; `rules/animals.md`) · doodads · ambients.
- **Geometry:** hex grid, odd rows shifted right half a node; node (x,y) ↔ elevation point (4x+2·(y&1), 4y); neighbours E(x+1,y) W(x−1,y) NE(x+o,y−1) NW(x−1+o,y−1) SE(x+o,y+1) SW(x−1+o,y+1), o=y&1. **Editor Fine coords = (4x+2·(y&1), 4y); status bar default is Fine and shows the 3D-surface position (a few units off) — never navigate by typed coordinates; use Go to ▸ Player N.** **The editor draws higher y UPWARD** (all repo directions are memory directions).
- **Water** = elevation at the node's point < −100; **coastal** = land with a water neighbour (exact, 0/408,825 mismatches).
- **Grid flags:** bit2 water, 3 coastal, 4 mining (rock pattern), 6 height-blocked (❓), 7 deposit, 9 for_building (meadow patterns), 10 large doodad. **Continents:** 6-neighbour flood fill of water/land components in scan order; adjacency lists only smaller ids (exact on m1v3_seed1).
- **Building sites (Construction Site View: castle=large, house=smaller, flag=flag only):** ok(n)=for_building ∧ no deposit/doodad; flag spot = NE `(x+o,y−1)`; building needs ok(n)∧ok(NE); **large** also needs W, SW, SE ok; slope demotes to small above ~1150 per neighbour (approx.). Exact on footprint; ±3 nodes on slope-limited maps.
- **Start positions:** stored as logic (x,y), 20-byte records; **marker colours are player colours** (P1 blue, P2 red, P3 green, P4 yellow), *not* validity; the editor **refuses to place** invalid starts in the UI (a free oracle); a stored in-water start opens but P1 isn't shown.
- **Editor behaviour:** reads water flag/patterns/deposits as stored; **recomputes site counts on load**; **recomputes grid flags and continents on SAVE**; Statistics percentages are truncated, height range is the fine-grid min..max; tolerates steep spikes; SWD import is dead (log: `FCC mismatch 31565f44 != 30306372`).
- **Stable generation (ADR 0018, algo v8):** every stage has its own hashed stream, `rolls` re-roll one group (land, islands, harbors, ore, forest, stones, animals, decor); rocks/animals/ore are nested (raising a slider adds, never moves); Seafaring islands are a separate terrain field. Check with `tools/s2m_stability.py` and `TestStableGeneration` after any change to a stage.
- **Generator policy:** point symmetry (x,y)↔(124−x−(y&1), 124−y); node-to-node |Δh| ≤ 900; plateau 1500 at starts (flat r 7.5, blend 14); trees ≥ 11 nodes from starts; ore as coherent patches on rock nodes of own mountains (ADR 0014; 1 ore per small mountain, 2–3 per large; `ore_mixing` slider); validation report `_predicted.txt`.

## 5b. Standing design principle: fairness first
The user asked (2026-11-29) that balance be pushed **harder than the original map authors did** (the shipped maps are 4–100 % unbalanced, median 60 %, measured with `tools/s2m_fairness_survey.py`). Take *variety* from the originals, never their imbalances: every layout/option must be symmetric by group action, pass the strict gate (`tools/s2m_fairness.py` ≙ `app/internal/gen/fairness.go`: exact for everything built by construction, sites ≤ 4 %, passage ≥ 3, one land component) and the regression test `TestLayoutsSymmetryAndFairnessGate`; state per feature what is exact vs approximate (ADR 0013, `docs/layout-design.md` §6).

**Seafaring (user, 2026-12-09): equal opportunity, not equal outcome.** Every player gets comparable harbour options and sea access near home (gated); neutral islands may differ in size/resources (reported, never gated); islands must be usable (resources + harbour) unless tiny; each harbour must have a purpose (A to B). See `docs/rules/harbours.md`.

## 6. Conventions
- **Issue → pull request → merge → release (user rule, 2026-12-11/12):** every improvement, bug or task starts with a GitHub issue in `kasperbrandenburg/settlers2-10th-mapgenerator` (private repository; always `env -u GH_TOKEN -u GITHUB_TOKEN gh`, check `gh auth status -h github.com` shows `kasperbrandenburg`): title, problem with the user's own words, acceptance criteria, labels (`enhancement bug fairness harbours ui release docs in-game-test research`) and a milestone (one per release). Work on a **private branch** `issue-N-<slug>` that starts from the private `main`; commits say `refs #N`. Publish with `tools/release/publish_pr.sh N` (sanitised one-commit branch on top of public main + pull request with `Closes #N`, labels and milestone from the issue; body = the PR template, filled in honestly: unit tests / editor / in-game). One small PR per issue; **squash merge only** (`<title> (#PR)`, linear main); CI must be green; **the owner decides when to merge** (never merge without their go-ahead). After the merge: comment on the issue with what was verified and how (say what was NOT done), then `tools/release/publish_pr.sh --sync` and rebase other open branches onto the private main. A release bundles the merged PRs of its milestone (`docs/release.md` §4b). Nothing is committed straight to the public `main` any more (cut-over: after public commit `1bbfc31`).
- **Docs:** numbered archive docs `00`–`17` are never deleted; new knowledge goes into `docs/rules/` (verified rule), `docs/experiments/log.md` (history), `docs/decisions/` (ADR), `docs/dead-ends.md`, `docs/open-questions.md`. Update `docs/handoff.md` at the end of each session.
- **Tags:** ✅ verified by us against real files/editor · 📖 from a named source · ❓ hypothesis/unknown. Never write a hypothesis as a fact; retract wrong claims visibly (see "blue = valid" retraction).
- **Evidence first:** compare with ground truth (editor Statistics, screenshots, re-saves, shipped maps) and put numbers in the log. When something fails, **read the game log `~/Documents/S2/dumps/Logfile_0.txt` first**.
- **Never commit** game assets (shipped `.s2m`/`.bmp`, decoded payloads), user-made maps, screenshots, or secrets. `.gitignore` covers `data/`, `__pycache__`. Only code, docs, and tiny derived numbers.
- **File naming:** `<name>.s2m` (ours) · `<name>_resaved.s2m` (user re-saved in editor) · `<name>_USER…` (user-edited) · `<name>_predicted.txt` · `README*.txt` (user tasks). Experiment ids `E-<series>-<n>`; decisions `NNNN-title.md`; doc numbering `NN-title.md` only for the archive.
- **Our licence:** Apache-2.0 (`LICENSE`) with the requested credit in `NOTICE` (decision 0009, provisional until the author confirms name/wording, open question U8). Keep `NOTICE` intact.
- **Licences of prior art:** reuse MIT (Merri/settlers2, S2-10th-Anniversary-decrypter) and Apache-2.0 (Bartsz Go generator) code; GPL (s25client, libsiedler2) read-only; `s2-map-format` unlicensed → facts only (`docs/05`).
- **Commits:** logical commits, imperative message; tools and docs for one finding together; trailer `Co-authored-by: Copilot App <223556219+Copilot@users.noreply.github.com>` when committing as the agent. No pushes unless asked. Never run `pkill`.
- **Code style:** Python stdlib only in `tools/`; comments only where non-obvious; keep algorithms integer/hash based so they port exactly to Go.

## 7. User environment
Mac with Apple silicon (M5), macOS; game via **Porting Kit/Wineskin** (Wine 6.0.2 CX 21.2, 32-bit prefix, **Retina mode must be off**). Editor = `bin/S2DNGEditor.exe` v1.0.0.1, build 11757. Python 3.15, `git`, `gh`; **no Go/Rust/Node installed** (ask before installing, Q9). User folder for experiments: `~/Documents/s2-experiments/` (see `docs/data-layout.md`). The in-game map generator dialog exists but is not yet explored.

## 8. User-in-the-loop protocol
The user runs the editor/game; we read files and logs. We communicate through the coordinator session. Rules that worked:
1. **Plan the experiment in the log** (`planned`), state what we *predict* (numbers) so the result is a test, not an anecdote.
2. Give the user a **short numbered task** (≤ 10 steps, plain language, no jargon like "+600 band" and **no typed coordinates**; use menus: View ▸ Start positions/Construction Site View/Logical Grid, Go to ▸ Player N, Tools ▸ Statistics/Map Validation, File ▸ Save as). Put it in `~/Documents/s2-experiments/<series>/README_*.txt`.
3. Ask for **numbers** (Statistics dialog), **screenshots** at icon zoom, and yes/no/crash; ask for re-saves as `<name>_resaved.s2m`.
4. Analyse offline: decode with `tools/`, diff with `s2m_diff.py`, compare with `_predicted.txt`; check images with scratch scripts; verify duplicates by md5 (a "player 4" screenshot was a copy of player 3).
5. Record result → rule file → handoff; ask only what is still unknown, in one short list.
6. Never assume what the user sees; the editor is a Wine app with quirks (menus, coordinates, y-flip).

## 9. Roadmap
M1 ✅ → next-milestone plan in `docs/decisions/0008-m1-achieved-next-plan.md` (proposed order: quality/variety of the 2-player generator → 4/6 players and sizes via the from-scratch writer → Go port) → **M2** exact height-blocked/blocked + continents with blocked nodes, exact slope rule (probe3 if needed) → **M3** from-scratch writer for sizes 80–255 and 2–6 players (resize all w·h layers, (4w+1)² grid, deposits in bounds) → **M4** richer generator (layouts, resource balance, HQ reachability checks, validation report, presets) → **M5** Go port: single binary per OS, CI cross-compilation, byte-identical to the Python oracle per seed. Also: explore the in-game generator (U3), game-side playtests.
