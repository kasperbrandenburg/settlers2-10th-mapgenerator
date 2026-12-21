<p align="right"><img src="assets/icons/icon-128.png" width="96" alt="s2mapgen icon: a map tile with a mountain, meadow and sea"></p>

# Settlers II 10th Anniversary — Map Generator

[![CI](https://github.com/kasperbrandenburg/settlers2-10th-mapgenerator/actions/workflows/ci.yml/badge.svg?branch=main)](https://github.com/kasperbrandenburg/settlers2-10th-mapgenerator/actions/workflows/ci.yml) [![Latest release](https://img.shields.io/github/v/release/kasperbrandenburg/settlers2-10th-mapgenerator)](https://github.com/kasperbrandenburg/settlers2-10th-mapgenerator/releases/latest) [![License: Apache-2.0](https://img.shields.io/badge/license-Apache--2.0-blue)](LICENSE)

A seeded, **fair** map generator for **The Settlers II (10th Anniversary)**. It writes the game's own `.s2m` map files (plus the thumbnail the skirmish menu shows)
and runs as **one small executable** for Windows, macOS and Linux — no installer, no runtime, no game files inside.

> **Unofficial fan project.** Not made, endorsed or supported by Blue Byte, Ubisoft or the owners of the game. "The Settlers" and "The Settlers II" are
> trademarks of their owners. This program contains no game assets; you need your own copy of the game (tested with the GOG edition) to play the maps.

![The generator: sliders, live preview, fairness report](docs/images/ui-seafaring.png)

## What it does
* **Fair by construction or by measurement.** In the mirrored layouts every player gets the same land, mountains, forests, rocks, ore, fish, animals and harbour options — mirrored (2 and 4 players) or rotated
  (3, 5, 6 players). A strict gate measures it (the original maps are 4–100 % unbalanced, median 60 %; ours are 0–4 %) and refuses to export a map that is not fair.
  *Equal opportunity, not equal outcome:* neutral islands may differ, the home land never.
* **Free layout for 2 and 3 players (new in 0.2.0).** On the ragged continent the land is *not* a mirror copy: asymmetric coasts, bays and mountains, start positions far apart (a *Start distance* slider), and fairness by an access model — every player reaches every ore, stone, wood, fish/animals and the coast within a distance and gets a comparable weighted value, shown as a per-player table and a balance score. *Land shape = Mirrored (exact)* gives the strict copies back.
* **2–6 players, sizes 81–255**, seven layouts (round island, ragged continent, river land, archipelago, lake district, mountain borders, seafaring) and presets
  (Islands, Continent, Highlands, Gold Rush, In the Woods …), 20+ sliders (the *Mountains* and *Mountain size* sliders set the number and size of the mountains; neutral islands of the Seafaring layout get mountains with ore), four terrain families (only the summer family has been played in the game; the others are experimental).
  How much of this has been tried in the game itself is listed honestly under [Status](#status-and-known-limits).
* **Harbours and seafaring.** Every layout gets anchor pads on the coast (the game's harbour sites) with a cleared, buildable area around each; the *Seafaring* layout adds neutral
  islands with resources and a deep sea. The harbour data the generator writes was confirmed in the game on a research test map (harbour, shipyard, ship, expedition, goods shipped to
  another island); maps made by the generator's own layouts have not been played yet.
* **Ore, rocks and animals** modelled on the statistics of the shipped maps: coherent ore patches, rock clumps, hunting animals, fish.
* **Stable generation.** Changing one slider changes only what it governs; you can re-roll just the forests, just the ore, just the islands — and keep the land you like.
  A "highlight what changed" switch shows the difference.
* **Reproducible.** Same version + seed + settings = the same files, byte for byte: the Go program is checked against a Python reference implementation (CI: Linux amd64, Linux arm64 under emulation and Windows; the author also
  checks macOS arm64 and Intel locally before each release).
* **Honest thumbnails.** The thumbnail in the skirmish menu never reveals ore, rocks, animals or fish.

| Round island, 4 players | River land, 3 players | Overlays for the map author |
|---|---|---|
| ![](docs/images/preview-classic-4p.png) | ![](docs/images/preview-river-3p.png) | ![](docs/images/preview-overlays.png) |

## Quick start (download)
1. Download the archive for your system from the [Releases](https://github.com/kasperbrandenburg/settlers2-10th-mapgenerator/releases) page and unpack it
   (Windows `.zip`, Linux/macOS `.tar.gz`; on a Mac take `darwin-arm64` for Apple silicon or `darwin-amd64` for Intel; `SHA256SUMS` lets you verify the download).
2. Start `s2mapgen` (double-click on Windows; keep the console window open while you work). Your browser opens the generator.
   *The binaries are not code-signed yet:* on **macOS** right-click → Open (or `xattr -d com.apple.quarantine s2mapgen`). On **Windows** the download carries the Internet "Mark of the Web" and SmartScreen warns: right-click the **zip** → Properties → **Unblock** *before* unpacking (or PowerShell `Unblock-File .\s2mapgen.exe`), or click "More info" → "Run anyway". The Windows archive contains these steps as `README_FIRST.txt`; background and the plan for code signing: [docs/windows-smartscreen.md](docs/windows-smartscreen.md).
3. Pick a preset, layout, player count and size, move the sliders, press the dice for a new seed. The right-hand panel tells you whether every player gets the same.
4. **Export map** writes `<name>.s2m` and `<name>.bmp` into the game's maps folder `Documents\S2\maps` (it follows a redirected or OneDrive Documents folder; the folder is shown, can be changed, is checked and remembered). **Download map (.zip)** always works too: the browser saves it in your Downloads folder, no special rights needed; unpack it and copy the two files into the maps folder.
   *Windows:* administrator rights are not needed. If saving into Documents fails with "access denied", Windows Security → Virus & threat protection → Ransomware protection → *Controlled folder access* is probably blocking the unsigned program: allow `s2mapgen.exe` there, choose another folder, or use Download.
5. In the game: start a skirmish, choose your map in the list, play. Tip: choose "lots of goods" to try harbours and ships quickly.

Headless use: `s2mapgen generate OUTDIR --preset gold_rush --seed 7 --players 4 --layout river --set ore=70` (add `--hash` to print checksums,
`--roll ore=3` to re-roll one part, `--help` for everything). `s2mapgen --version` shows the build.

## Build from source
Needs Go 1.22 or newer (CI uses the current stable release).
```
cd app
go test ./...                    # unit tests + byte-for-byte parity with the Python reference (tests/golden)
go run ./cmd/s2mapgen            # start the generator
sh build.sh                      # release archives for all platforms + SHA256SUMS in app/dist
```
The Python reference implementation (`tools/s2m_gen5.py`, standard library only) is the specification; `python3 tools/s2m_golden.py` checks it against the golden hashes.

## Status and known limits
Version 0.2.0 (algorithm v12). **It has only been partly tested in the game itself** — here is exactly what is known.

**How maps are checked.** The generator validates every map it writes (symmetry and fairness gate, building sites, resources, harbour room). On top of that the author has run representative
maps — every layout, player counts 2–6, several sizes, the harbour and seafaring features — through the **original map editor** (Map Validation: 0 items; Statistics compared with the
generator's prediction; re-saving keeps every field). The editor is *not* run on every map you generate.

**Confirmed in the game** (by the project owner, GOG 10th Anniversary, on their own gaming computer):
* 2-player 125×125 maps of the round-island layout load, start and play, and the skirmish-menu thumbnail bitmap is shown (first generator versions).
* Maps with ore patches, rocks and animals (an earlier algorithm version) were played and commented on.
* On a research test map built from the same data the generator writes now: harbour, shipyard, ship, expedition to another island, goods shipped across. Test maps of the archipelago layout were played in the same series.

* The free layout (2 and 3 players), the far start positions and the new mountain sliders (0.2.0) were **play-tested by the project owner** with sets of maps and judged good enough for a release; no detailed per-map in-game log exists, so treat this as an approval, not a verified list. Editor checks (Map Validation 0 items, statistics, re-save) were done on representative maps.

**Not yet confirmed in the game** (they pass the editor checks and may well work; reports welcome — see below): 3-, 5- and 6-player maps; the river, lake, ragged and mountain-border layouts and most
sizes other than 125; maps made by the Seafaring layout itself and the harbour pads, clearings and building room in the other layouts; stable generation and the other changes of algorithm
versions v8–v10; the newest thumbnail style in the skirmish menu; terrain families other than summer.

**Other limits**
* All executables are cross-compiled from the same code. The project owner ran the Windows build on their Windows PC (starts, UI, export, icon) and reports the Windows runtime test as done; the author ran the macOS builds on a Mac. The Linux binaries and Windows on ARM have not been run by anyone yet. CI runs the Go tests on Linux and Windows and the arm64 golden test under emulation (see [docs/release.md](docs/release.md)).
* Seafaring is available for 2 and 4 players; 3/5/6 players are on the roadmap.
* Maps made by an older version number are not reproducible by a newer one (the algorithm is versioned: the UI shows `algo vN`); 0.2.0 (algo v12) changes every map.
* The free layout makes one landmass; 3 players on small sizes or with very much water are sometimes refused (try another seed); the river, archipelago, lake and wall layouts are mirrored-only.
* **LAN mode** (`--lan`) has no authentication — use it on trusted home networks only ([SECURITY.md](SECURITY.md)).

## Help us test
The most useful thing you can do is **play a generated map and tell us how it went** — especially 3–6 players, the other layouts and sizes, and the harbours. Pick a map, start a skirmish
(with "lots of goods" to try ships quickly) and check: does the map load and start, is there room to build around the HQ and at the harbour pads, can you build a harbour, shipyard and ships,
does an expedition find another coast, does the game feel fair? Then open an **[in-game test report](https://github.com/kasperbrandenburg/settlers2-10th-mapgenerator/issues/new?template=ingame_test_report.yml)**
(the template asks for the version, your game edition and what worked or not). Bug reports: [template](https://github.com/kasperbrandenburg/settlers2-10th-mapgenerator/issues/new?template=bug_report.yml).

## How it was built (provenance)
The `.s2m` format was learned from the author's own legally owned copy of the game and from public work of the Settlers modding community, by comparing files, decoding them
and testing the assumptions in the game's map editor and, for the key steps, in the game itself. The research is documented — verified facts, hypotheses and dead ends — in [docs/](docs/README.md)
(start with [docs/rules/](docs/rules/README.md) and [docs/experiments/log.md](docs/experiments/log.md)). No game file is shipped or needed by the generator; the repository holds
only code, documents and small derived facts (file-format headers, pattern/deposit ids). Details: [docs/publication-audit.md](docs/publication-audit.md).

## Credits and licence
Copyright 2026 Kasper Brandenburg. Licensed under the [Apache License 2.0](LICENSE); if you use or redistribute this work you must keep [NOTICE](NOTICE) (credit "Based on the Settlers II 10th Anniversary map generator by Kasper Brandenburg").

Standing on the shoulders of: [S2-modders/S2-10th-Anniversary-decrypter](https://github.com/S2-modders/S2-10th-Anniversary-decrypter) (MIT — the `.s2m` container method) and
[S2-modders/s2-map-format](https://github.com/S2-modders/s2-map-format) (format notes), [Merri/settlers2](https://github.com/Merri/settlers2) (MIT, settlers2.net — the classic web generator),
[Bartsz/Settlers2MapGenerator](https://github.com/Bartsz/Settlers2MapGenerator) (Apache-2.0 — symmetry ideas), and the
[Return to the Roots](https://github.com/Return-To-The-Roots) project (GPL — studied for ideas only; no code was taken). Thank you.

## Contributing
Bug reports with the seed and settings (the **Download** zip contains a `_fairness.json` with the full configuration) and in-game test reports are the most useful help.
See [CONTRIBUTING.md](CONTRIBUTING.md). Contributors working with AI agents: start with [AGENTS.md](AGENTS.md).
