# 05 — Existing tools and projects

Licences checked via the GitHub API on 2026-11-26. "Reusable" means: can we copy code into our project?

| Project | What | Licence | Lang | Status | Reuse |
|---|---|---|---|---|---|
| [Merri/settlers2](https://github.com/Merri/settlers2) (source of settlers2.net) | Site + **map generator**, **World Editor**, `MapClass.ts` SWD/WLD codec, `PlayerBasedGenerator.ts`, `MapValidation.ts`, `hexRotate/flipX/setMapSize`, `WLD_reference.txt`, texture tables | **MIT** | TypeScript | active (pushed 2026-04) | ✅ Code reusable with attribution. Bundled `.LBM/.DAT` texture files and sample maps are **game/third-party assets — do not redistribute** (❓ licence not asserted by MIT file). |
| [Bartsz/Settlers2MapGenerator](https://github.com/Bartsz/Settlers2MapGenerator) | Local-browser **Go** generator: 2–6 players, symmetry, resource parity, SWD codec + validator, tests | **Apache-2.0** | Go | very new (0★, 2026-10) | ✅ reusable with notices. Closest match to our goals; quality unknown to us (not run). Not verified against 10th Anniversary. |
| [Return-To-The-Roots/s25client](https://github.com/Return-To-The-Roots/s25client) | Open-source game, random map generator, editor | **GPL-2.0** | C++ | very active | 📖 Read for ideas; copying forces GPL on us. |
| [Return-To-The-Roots/libsiedler2](https://github.com/Return-To-The-Roots/libsiedler2) | Reader/writer for Settlers 2 formats (SWD/WLD, LBM, BBM, DAT, …) | **GPL-3.0** | C++ | active | Reference implementation of the formats (not read in detail). |
| [Return-To-The-Roots/s25maps](https://github.com/Return-To-The-Roots/s25maps) | Official RttR map collection | GPL-3.0 | – | 2024 | Useful as **test corpus** of valid SWD/WLD maps (maps' own licences vary; not downloaded). |
| [utahwithak/map-generator](https://github.com/utahwithak/map-generator) | Old JS random map generator for S2/RttR | MIT | JS | dead (2014) | Historical; superseded. Not examined. |
| [S2-modders/S2-10th-Anniversary-decrypter](https://github.com/S2-modders/S2-10th-Anniversary-decrypter) | Decrypts/encrypts 10th Anniversary & AdK assets, incl. `.s2m` | **MIT** | Rust | active (2026-07) | ✅ Reusable; also the only public reference of the container format. |
| [S2-modders/s2-map-format](https://github.com/S2-modders/s2-map-format) | `binrw` description of the S2 AE (10th Anniv.) map/save structure | **none (no licence file)** | Rust | active (2026-10) | ⚠ Read for facts only; do not copy code. Ask the maintainers for a licence if we want to use it. |
| [S2-modders/DnG-AdK-Mapedit](https://github.com/S2-modders/DnG-AdK-Mapedit) | Converts maps made in the 10th Anniversary editor into Rise of Cultures maps (C#) | Unlicense | C# | active | 📖 Shows the editor's `.s2m` output is usable as input for tools. |
| [S2-modders/Settlers-DNG-Patches](https://github.com/S2-modders/Settlers-DNG-Patches) | Widescreen etc. patches for 10th Anniv. | GPL-3.0 | C++ | active | Not relevant for generation. |
| ModDB: *Map editor presets* (KonradAr) | 23 editor presets + 2 generator-preset examples | n/a (mod) | – | 2021 | **Study target** once game available (shows preset format). |
| ModDB: *S2DnG Vikings 2009 Patch*, *English fan translation* | Brings map editor + generator to Vikings installs | n/a | – | 2022 | Needed to get the generator at all (❓). |
| ModDB: *Settlers 2 10th Anniversary file archiver* | Closed-source decoder/encoder of encoded files | n/a | – | 2019 | Alternative to the Rust decrypter. |
| [nox7/OpenSH2](https://github.com/nox7/OpenSH2) | **Stronghold 2** engine — `.s2m` there is unrelated | Unlicense | C# | – | ✖ **Not relevant** (see dead-ends). |

## Existing generators compared

| | settlers2.net | Bartsz (Go) | RttR built-in | 10th Anniv./Vikings built-in |
|---|---|---|---|---|
| Output | SWD | SWD | SWD | `.s2m` (❓) |
| Seeded/deterministic | yes | yes | yes (seed) | ❓ |
| Player balance | no (random resources) | **yes: symmetry + parity** | basic | ❓ |
| Player count | up to 7 (preset layouts) | 2–6 | up to 7 (more in RttR) | ❓ |
| Terrain sets | 9 | Greenland(?) | 3 landscapes | ❓ |
| Validation | stats only | decode-back + resource counts | – | – |
| Verified in 10th Anniv. | not known | **no** | not known | n/a |

## What is reusable for us (summary)
1. **SWD codec + types + validation:** `Merri/settlers2` (MIT) or Bartsz (Apache-2.0) — saves weeks. Language of choice affects this
   (TypeScript vs. Go vs. port).
2. **Hex maths / flood fill / area computation / shading / build-site calculation:** `MapClass.ts` (MIT).
3. **Balanced placement ideas:** Bartsz's replicate-a-sector approach; Merri's player-based generator.
4. **Decrypt/inspect `.s2m`:** MIT decrypter.
