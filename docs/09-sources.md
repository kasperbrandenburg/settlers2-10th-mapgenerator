# 09 — Sources

All consulted 2026-11-26 unless noted. "Fetched" = we read the page/repo ourselves; "Snippet" = only a search-result excerpt.

## Format documentation
- settlers2.net — *WLD/SWD file format* (2015, mod. 2023): https://settlers2.net/documentation/map-files/wld-and-swd/ — fetched
- settlers2.net — *World Map File Format (WLD/SWD)* (2011, older, more detail on textures/blocks): https://settlers2.net/documentation/world-map-file-format-wldswd/ — fetched
- settlers2.net — Technical documentation index (game file overview, `S2EDIT.EXE`, `MAPS*` dirs): https://settlers2.net/documentation/ — fetched
- `WLD_reference.txt` (Xaser) in https://github.com/Merri/settlers2 (`public/WLD_reference.txt`) — **not read**, listed only
- Pre-v1.51 / savegame notes: settlers2.net "Map files" overview — not read

## Generators and tools
- settlers2.net Map Generator: https://settlers2.net/map-generator/ — fetched (UI text)
- settlers2.net Utilities (Map Generator, World Editor, Text Utility): https://settlers2.net/utilities/ — fetched
- Source of settlers2.net (MIT): https://github.com/Merri/settlers2 — tree + `generator.ts`/`MapClass.ts`/`index.tsx` partially grepped
- Bartsz/Settlers2MapGenerator (Apache-2.0): https://github.com/Bartsz/Settlers2MapGenerator — README + ARCHITECTURE.md fetched
- Return to the Roots client (GPL-2): https://github.com/Return-To-The-Roots/s25client — `mapGenerator/MapSettings.h`, `RandomMap.cpp`, `Terrain.cpp`, `HeadQuarters.cpp` read
- libsiedler2 (GPL-3): https://github.com/Return-To-The-Roots/libsiedler2 — licence only
- RttR maps: https://github.com/Return-To-The-Roots/s25maps — licence only
- Old JS generator (MIT): https://github.com/utahwithak/map-generator — listing only

## 10th Anniversary (S2DnG / S2AE)
- Wikipedia — The Settlers II (10th Anniversary): https://en.wikipedia.org/wiki/The_Settlers_II_(10th_Anniversary) — fetched (partial)
- Wikiwand copy (editor imports original maps; Vikings adds random map generator): https://www.wikiwand.com/en/The_Settlers_II_(10th_Anniversary) — snippet
- PCGamingWiki: https://www.pcgamingwiki.com/wiki/The_Settlers_II:_10th_Anniversary — snippet ("GOG.com: does not include the Vikings expansion pack")
- GOG store page: https://www.gog.com/en/game/the_settlers_2_10th_anniversary — fetched (no technical info)
- ModDB downloads: https://www.moddb.com/games/the-settlers-ii-10th-anniversary/downloads — fetched
  - Map editor presets: https://www.moddb.com/games/the-settlers-ii-10th-anniversary/downloads/map-editor-presets — fetched
  - Vikings 2009 Patch (map editor + generator): https://www.moddb.com/games/the-settlers-ii-10th-anniversary/downloads/2009-patch-s2dng-vikings — fetched
  - Hidden in editor / English translation / file archiver: same downloads page
- Decrypter (MIT): https://github.com/S2-modders/S2-10th-Anniversary-decrypter — `lib.rs` read
- Map structure (no licence): https://github.com/S2-modders/s2-map-format — `main.rs`, `map.rs`, `resources.rs`, `logic.rs` read
- Rise of Cultures map tool (Unlicense): https://github.com/S2-modders/DnG-AdK-Mapedit — README read
- S2-modders org: https://github.com/S2-modders
- German editor manual (via search snippet; page 403): https://doczz.net/doc/6095035/handbuch-karteneditor — **snippet only**
- DEdK wiki (Settlers 5 — *different game*, mentioned only because it came up): https://dedk.de/wiki/doku.php?id=scripting:tutorials:level1:editor_interface

## Misleading
- OpenSH2 (Stronghold 2 `.s2m`, **not** Settlers): https://github.com/nox7/OpenSH2

## General
- Wikipedia — The Settlers II: https://en.wikipedia.org/wiki/The_Settlers_II
- GameSpot Gold Edition review (30 maps, up to 6 AI, editor): https://www.gamespot.com/reviews/settlers-ii-gold-edition-review/1900-2532949/ — snippet
- r/Settlers thread on Gold vs 10th Anniversary: https://www.reddit.com/r/Settlers/comments/hytv9z/ — snippet (opinion)

## Local evidence
- `~/Downloads/UNTITLED.SWD` → `samples/settlers2net-generated-192x192.swd` (md5 `c6ae14cbab36c0d2b44d52653507ab4d`)
- `~/Downloads/GOG_Galaxy_The_Settlers_2_10th_Anniversary.exe` (stub; inspected with `file` only)
