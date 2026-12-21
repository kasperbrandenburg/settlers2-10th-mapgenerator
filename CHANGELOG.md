# Changelog

All notable changes are documented here. The format follows [Keep a Changelog](https://keepachangelog.com/en/1.1.0/); versions follow [Semantic Versioning](https://semver.org/)
(0.x: the settings and the generation algorithm may still change between minor versions; the algorithm version `algo vN` is shown in the UI and written to `_fairness.json`).

## [Unreleased]

## [0.2.0] - 2026-12-21
Generator algorithm **v12**. **Every map changes: seeds of earlier versions do not reproduce** (for 2 and 3 players on Ragged continent and for the mountains of every layout; "Land shape = Mirrored (exact)" keeps the mirrored layouts exact, but with the new mountains).
### Added
- **Free layout for 2 and 3 players** (#28, #30): on "Ragged continent" the map is no longer a mirror or rotation copy. Asymmetric land (the Water slider sets the share of land), start positions searched on the land, and fairness by an **access model** instead of identical copies: for every player the path distance to the nearest patch of coal, iron, gold, granite, rocks, trees, animals/fish and the coast, the amounts within 25/40/60 path nodes and a weighted value (gold 3, iron 2, coal 2, the rest 1); hard gates (every ore and stone reachable, equal start plateau, value within 10-22 %, set by the new "Resource variety" slider), a deterministic balancer that retypes, grows and thins ore patches, and an access table with a balance score and a mirror similarity in the fairness panel. New controls: **Land shape** (Free is the default; Mirrored (exact) reproduces the mirrored maps), **Start distance**, **Resource variety**. River land, archipelago, lake district, mountain borders, round island, Seafaring and 4-6 players are unchanged (still exact copies). `docs/rules/free-layout.md`, ADR 0019.
- `tools/s2m_mountain_survey.py` measures the effect of the mountain sliders.
### Changed
- **Start positions far apart by default in the free layout** (#32): the starts are chosen to maximise the land path between them (3 players: the smallest pairwise path), near the opposite ends of the land. 125x125, 30 seeds: 2 players 63-119 nodes apart, 3 players 52-65; "Start distance" = Close still gives about 30. Balanced seeds 30/30 (2 and 3 players), a map takes 0.07 s (2p) / 0.22 s (3p) in the median.
- **The mountain sliders work** (#29): "Mountains" is the number of mountains (0 = none: the base terrain no longer makes rock by itself), "Mountain size" the size of each one (small mountains of 10-60 nodes exist, up to 350+), regions no longer merge, so lots of small mountains give lots of small mountains. The free layout works with whatever mountains exist (an ore type that exists nowhere is not required). `docs/rules/mountains.md`, ADR 0020.
- **Neutral islands get a mountain with ore** (Seafaring, #29): every resource island has rock and ore (66 of 66 in the survey, before 0 of 68), the ore types vary between islands; the fairness panel lists the mountain nodes and ore per type per island.
- **The players' land keeps its mountains** (#29): at the default sliders the land of the players has at least as much rock and ore as in 0.1.1 in every layout (the Seafaring home mountains keep their old count and spacing; the island mountains come on top). Test `TestMainLandMountainsKeptAtDefaults`.
### Status
Editor-verified (Map Validation 0 items, statistics, re-save) and **play-tested by the project owner** with sets of free-layout, mountain and Seafaring maps, judged "good enough for a new release"; there is no detailed in-game log, and 3-6 players, other sizes than 125 and the harbours of the generator layouts are still not formally confirmed in the game (#3). Known limits: the free layout makes one landmass; 3 players on size 101 or with very high Water are sometimes refused ("find a fair seed" helps); the "Contested centre" slider has no effect in the free layout.

## [0.1.1] - 2026-12-14 - first public release
Version 0.1.0 (2026-12-12) was only used in the private repository and has been withdrawn; its content is part of this release.
### Fixed since the withdrawn 0.1.0
- Web UI header logo and favicon (#23): the logo and favicons are inlined into the page as data: URIs (no second request that can fail), the icon files keep absolute URLs with explicit content types (not the Windows MIME registry), the logo hides itself with a console warning if it cannot be shown; regression test on the real handler (served bytes equal `assets/icons/*`) and a CI/release smoke test that fetches the icon files from the built server. New diagnostics for bug reports: `http://127.0.0.1:<port>/debug/assets` (self-test page), `--debug` (access log and environment), a message that names the version of an instance that is already running. (The v0.1.0 macOS binary renders the logo correctly; the broken image seen on a Windows Server with Edge is not understood yet.)
- A second start tells which version is already running at which address instead of silently reopening its page.

### Added
- Single cross-platform executable (Windows, macOS, Linux; amd64 and arm64) with a local web UI (live preview, sliders, fairness report, export/download) and a headless
  `generate` command; `--version`; About box with credit and licence; optional LAN mode.
- Seeded, deterministic map generation for 2-6 players, sizes 81-255, seven layouts (round island, ragged continent, river land, archipelago, lake district, mountain borders,
  seafaring), presets, 20+ sliders and four terrain families (summer is the only family played in the game; the others are experimental). Go output is byte-identical to the Python reference implementation (45+ golden configurations).
- Fairness by construction (mirror and rotation symmetry) with a strict gate; maps that are not fair are refused.
- Mountains with coherent ore patches, rock clumps, animals, fish, trees; start areas with guaranteed room to build.
- Harbour pads in every layout (with positions in the continent records, so expeditions work), cleared and buildable zones around every pad, deep seas, and the Seafaring
  layout with neutral resource islands.
- Stable generation: independent random streams per stage, nested sampling, and per-part re-rolls (land, islands, harbours, ore, forests, rocks, animals, decoration).
- Skirmish-menu thumbnails in the shipped style (never revealing ore, rocks, animals or fish); a preview in the same style with optional author overlays.
- Saving maps does not need administrator rights (#1): the export folder follows a redirected/OneDrive Documents folder (registry, OneDrive variables, USERPROFILE), is editable, checked for writability, remembered in `settings.json` in the user config folder, and failures name the path, the reason and the fix (Controlled folder access); the browser Download stays available as fallback.
- App icon (#12): an original map-tile hexagon, generated from SVG sources by `tools/icons/make_icons.py` (Python standard library only): embedded in the Windows executable together with version information (product, description, author name, copyright, version), `.icns` for macOS (plus an experimental `.app` bundle with `MAC_APP=1 sh app/build.sh`), PNG set and `.desktop` file in the Linux archives, favicon and header logo in the web UI.
- Windows archive: `README_FIRST.txt` with the unblock steps for the SmartScreen / Mark-of-the-Web warning, where maps go, and the Controlled-folder-access hint (#13); [docs/windows-smartscreen.md](docs/windows-smartscreen.md) explains the warning and records the signing/distribution recommendation (implementation: #16).
- Research documentation (`docs/`), Python research tools (`tools/`), release build script, GitHub Actions workflows and the issue → pull request → release workflow (#14, #17).

### Testing status
- Every layout, player counts 2-6 and several sizes were checked with the original map editor (Map Validation 0 items, Statistics, re-save); the editor is not run on every generated map.
- Played in the game by the project owner: 2-player 125x125 round-island maps (load, play, skirmish thumbnail), maps with ore patches, rocks and animals (earlier algorithm version), and a research test map with harbour, shipyard, ship, expedition and goods transport. **Not yet played:** 3/5/6-player maps, most other layouts and sizes, the Seafaring layout's own maps, harbour pads and building zones in the other layouts, stable generation (algo v8-v10), the newest thumbnail style, non-summer terrain families. In-game test reports are welcome.

### Known limits
- Runtime tests: the project owner ran the Windows executable on their Windows PC (starts, UI, export without administrator rights, icon) and reports the Windows runtime test as done; the author ran the macOS builds on a Mac. The Linux binaries and Windows on ARM have not been run by anyone yet (CI runs the Go tests on Linux and Windows and the arm64 golden test under emulation). The macOS builds are separate Apple-silicon and Intel archives (no universal binary yet). Nothing is signed or notarised: Windows SmartScreen and macOS Gatekeeper warn (see `README_FIRST.txt` and docs/windows-smartscreen.md).
- Seafaring: 2 and 4 players only. Non-summer terrain families are experimental.
- Algorithm version `v10`: maps from earlier development versions are not reproducible.

## [0.1.0] - 2026-12-12 - withdrawn
Used only in the private repository and never published; everything it contained is part of 0.1.1 above (without the fixes listed there).

[Unreleased]: https://github.com/kasperbrandenburg/settlers2-10th-mapgenerator/compare/v0.2.0...HEAD
[0.2.0]: https://github.com/kasperbrandenburg/settlers2-10th-mapgenerator/releases/tag/v0.2.0
[0.1.1]: https://github.com/kasperbrandenburg/settlers2-10th-mapgenerator/releases/tag/v0.1.1
