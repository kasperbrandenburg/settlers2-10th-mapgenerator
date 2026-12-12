# Changelog

All notable changes are documented here. The format follows [Keep a Changelog](https://keepachangelog.com/en/1.1.0/); versions follow [Semantic Versioning](https://semver.org/)
(0.x: the settings and the generation algorithm may still change between minor versions; the algorithm version `algo vN` is shown in the UI and written to `_fairness.json`).

## [Unreleased]
### Added
- App icon (#12): an original map-tile hexagon, generated from SVG sources by `tools/icons/make_icons.py` (Python standard library only): embedded in the Windows executable together with version information (product, description, author name, copyright, version), `.icns` for macOS (plus an experimental `.app` bundle with `MAC_APP=1 sh app/build.sh`), PNG set and `.desktop` file in the Linux archives, favicon and header logo in the web UI.
- Windows archive: `README_FIRST.txt` with the unblock steps for the SmartScreen / Mark-of-the-Web warning, where maps go, and the Controlled-folder-access hint (#13); [docs/windows-smartscreen.md](docs/windows-smartscreen.md) explains the warning and records the signing/distribution recommendation (implementation: #16).

## [0.1.0] - first public release
### Changes since 0.1.0-rc.1
- Windows: saving maps no longer depends on administrator rights (#1): the export folder follows a redirected/OneDrive Documents folder (registry, OneDrive variables, USERPROFILE), is editable, checked for writability, remembered in `settings.json` in the user config folder, and failures name the path, the reason and the fix (Controlled folder access); the browser Download stays available as fallback.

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
- Research documentation (`docs/`), Python research tools (`tools/`), release build script and GitHub Actions workflows.

### Testing status
- Every layout, player counts 2-6 and several sizes were checked with the original map editor (Map Validation 0 items, Statistics, re-save); the editor is not run on every generated map.
- Played in the game by the project owner: 2-player 125x125 round-island maps (load, play, skirmish thumbnail), maps with ore patches, rocks and animals (earlier algorithm version), and a research test map with harbour, shipyard, ship, expedition and goods transport. **Not yet played:** 3/5/6-player maps, most other layouts and sizes, the Seafaring layout's own maps, harbour pads and building zones in the other layouts, stable generation (algo v8-v10), the newest thumbnail style, non-summer terrain families. In-game test reports are welcome.

### Known limits
- Windows and Linux binaries are cross-compiled and not yet run by the author; the macOS builds (separate Apple-silicon and Intel archives, no universal binary yet) were run by the author on a Mac. Nothing is signed or notarised.
- Seafaring: 2 and 4 players only. Non-summer terrain families are experimental.
- Algorithm version `v10`: maps from earlier development versions are not reproducible.

[Unreleased]: https://github.com/kasperbrandenburg/settlers2-10th-mapgenerator/compare/v0.1.0...HEAD
[0.1.0]: https://github.com/kasperbrandenburg/settlers2-10th-mapgenerator/releases/tag/v0.1.0
