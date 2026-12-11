# 03 — The 10th Anniversary (`S2DnG`) map format: `.s2m`

**Status (updated 2026-11-26):** the **container** (§3.1 "Container format") is now ✅ **verified by us on all 36 shipped maps** (see [`13-install-findings.md`](13-install-findings.md) §13.3 and `tools/s2m_container.py`).
The **payload structure** below is still 📖 secondhand (third-party `s2-map-format`); we only confirmed that map dimensions appear early and that the elevation grid is (4·w+1)².
Source quality is noted per item.

## 3.1 What we know

### Files and tools around a map (📖)
- Map files: `name.s2m`; the German editor manual (via a search snippet — the page itself returned HTTP 403 to us)
  says weather settings are stored beside it as `name.bin` (e.g. `meinekarte.s2m` → `meinekarte.bin`),
  and the game loads them automatically. Preview `.bmp` with the same base name is needed when converting
  a map for Rise of Cultures (per the AdK map tool README).
- The remake's map editor can **create maps and import original Settlers II maps**, converting the 2D isometric
  map into the 3D style (Wikipedia/Wikiwand, citing reviews). This is our most promising bridge — **what exactly
  it accepts (SWD? WLD? both?) has not been verified**.
- Game assets are encrypted/compressed. A community decrypter/encrypter exists
  (`S2-modders/S2-10th-Anniversary-decrypter`, **MIT**, Rust) and ModDB hosts a closed-source
  "Settlers 2 10th Anniversary file archiver" (xml, dds, lua, gr2, cfg).

### Container format (✅ verified; algorithm from the MIT decrypter source, independently re-implemented and checked against file CRCs)
A `.s2m`/`.sav` file is:

```
u32 magic = 0x06091812
u32 game  = "rc00" (10th Anniversary) | "sadk" (Rise of Cultures) | "demo"
u32 crc32(decrypted+decompressed payload)
u32 crc32(key derived from file name)
u32 payload size
...  payload: XOR-"encrypted" (PRNG keystream seeded from a per-game UUID/key) + LZSS-compressed
```
For `.s2m` and `.sav` the key is the fixed per-game constant (not file-name dependent; ✅ the key CRC `0xD7E4A7F3` is identical in every map); other asset types
mix the lowercased file name in (📖). The LZSS variant uses a 0x400 window pre-filled with spaces, 3–18 byte matches; ✅ **initial ring write position 1008** (our finding). `.lua` and editor scripts use the same `rc00` container ✅.
Re-implementing this in our tool is feasible (the code is ~150 lines), **or** we can avoid it entirely by
letting the game's own editor produce `.s2m` from our SWD (see recommendation).

### Payload content (📖 from `S2-modders/s2-map-format`, a Rust `binrw` description — **no licence file**, so we may read it for facts but not copy code)
The decrypted `MapFile` is essentially a **versioned serialisation of the whole simulation state**, the same
structure as a save game, with an optional "save game info" section (players, villages, settlers, transport,
military, navy, net graph, AI, stats, Lua state) present only when `file_type == SaveGame`.
Map-relevant parts in order: `MapInfo`, `Logic`, **`MapSys`**, `Resources`, `Doodads`, `Ambients`.

`MapSys` (the terrain), per that repository:

| Field | Type | Meaning |
|---|---|---|
| width, height | u32 | map dimensions |
| elevations | `Map<i32>` + `min_elevation` | integer height per node |
| pattern_map | array of u32 pattern ids | **terrain texture** per cell — ids are 32-bit constants (e.g. Water `0xfe6bd1b3`, Meadow `0xbfe4e8e3`, Rock `0xd00faffe`, Snow `0x0fade0ff`, Swamp `0x680004e4`, Sand `0xbadeb00d` …) |
| gird_state_map | u32 bit-flags | blocked, road, water, coastal, for_mining, territory_border, height_blocked, has_deposit, building_footprint, for_building, large_doodad, harbour flags … |
| resource_map | (count ≤7, optional good) | ore/water/fish deposits per cell |
| territory_map, exploration_map | per-player | |
| continent id map + continent data | u32 ids + regions | connected-region info (like SWD's passable areas) |

`Resources`: trees/stones/fields as "deposits" with 32-bit type ids (`Tree01…`, `Stone01…`, `MedStone…`,
`Field01`) and growth/age; animals (Deer, Rabbit, Elk).

Heights in the file are `i32` and the playable map is a 2D grid (cell topology ❓ not examined; Hex vs. square unknown).
For comparison, a Stronghold 2 `.s2m` document (OpenSH2 repo, Unlicense) says its height layer is a 256×256
primary plane plus three corner planes — **that is a different game's format that shares the `.s2m`
extension** (see dead-ends); do not mix them up.

## 3.2 What we do NOT know (❓)

1. ~~Whether the GOG build includes the map editor and generator~~ — ✅ yes, both are present (`13`).
2. Exact import rules: SWD→S2DnG (size limits, which of 3 climates, how heights are rescaled, which objects map to which,
   whether harbours/HQ become portals/starting points).
3. The `.s2m` file's *map-only* variant (`file_type == Map`) vs. save game; whether a fresh generated map needs
   the whole simulation-state prelude with valid UUID/trigger state, or can be minimal.
4. Whether `MapSys` bit-flags (`for_building`, `for_mining`…) are recomputed on load or trusted.
5. Lua map-script requirements (the editor writes a script; Settlers DEdK wiki notes for HoK/Settlers 5
   that the editor wizard generates an auto-script — **not necessarily applicable**).
6. The generator's own parameter set and any output files it writes (see [`04`](04-ingame-generators.md)).

## 3.3 Consequence for the project

| Route | Description | Risk |
|---|---|---|
| **A. SWD → game's own editor import → `.s2m`** | We emit a valid SWD; the user imports it in the 10th Anniversary editor and saves `.s2m`. | Low format risk (SWD documented + we can validate). Manual step, unknown import fidelity. |
| **B. Write `.s2m` directly** | Implement container + serialiser. | **High**: format is a save-game dump, only partially reverse-engineered by others, unlicensed spec, sample-free for us, crashes on a bad field are likely (the AdK tool README mentions maps "crashing randomly"). Only worth it if A fails. |
| **C. Drive the editor/generator itself** (automation / parameter presets) | Use in-game generator outputs. | Unknown; the generator may only be inside the editor GUI. |

Recommendation in [`06`](06-design-options-and-recommendation.md): **A first**, keep B as a stretch goal behind a verified
round-trip test (decrypt a real editor-made `.s2m` → parse with our model → re-encode byte-identical).
