# Rule: decoded payload layout (MapInfo v7)

**Status:** ✅ the payload of 24 of 34 shipped maps (all skirmish/tutorial/multiplayer maps) tiles exactly; the 10 campaign/demo maps (triggers/scripts) do not parse.
Full byte-level table with sizes and evidence: [`../16-route-b-plan.md`](../16-route-b-plan.md) §16.2 (keep it; this file is the short form).

## Order (all multi-byte values little-endian; sizes for 125×125 where useful)
| # | Section | Content |
|---|---|---|
| 1 | MapInfo | versioned struct: **start positions** (array, 20 B each: 12 B version header + logic x,y u32), **name** (u32 len + UTF-8), width, height, 8× player type, 8×(nation, colour, team, difficulty), mission target, file type (10 = map), **Core UUID** (16 B map id) |
| 2 | Logic | `LogicSystem` v7: unique-id generator (u64 — must be above every uuid we write), trigger array (0 in skirmish maps) |
| 3 | Elevation | `min_elevation` i32 (−100), then **(4w+1)×(4h+1) i32** row-major |
| 4 | Patterns | u32 count + w·h u32 pattern ids |
| 5 | Grid states | u32 count + w·h u32 bit flags (derived data, see `grid-state-flags.md`) |
| 6 | Resources | w·h × (u32 amount 0–7, u32 good id or `0xffffffff`) |
| 7 | Territory | w·h u32, `0xffffffff` = nobody |
| 8 | Exploration | w·h × 8 players × u32; struct version 0 in shipped files, 1 in editor output |
| 9 | Continents | w·h u32 ids + continent records (tiles, water flag, id, bbox, adjacency) + total land tiles; derived |
| 10 | Deposits | array of 108-byte records (trees, stones, …) |
| 11 | Animals + respawn | `u32 count` + count × 244-byte records + 40-byte trailer — **solved**, see `animals.md`; empty block = 44 bytes |
| 12 | Doodads | 3 arrays; 56-byte records (60 for resource signs); we write none |
| 13 | Ambients | array of 24-byte records; we write none |
| — | zero padding | to a multiple of 128 |

## Rules of writing (what our generator must do)
- Keep every versioned struct header of a shipped template (they are checked against crc32 of the struct name by `s2m_layout.py`).
- Rewrite elevation, patterns, grid states, resources, deposits, continents, start positions, name; reset territory (`0xff`) and exploration (`0`).
- Give each map a **fresh Core UUID** and bump the Logic unique-id generator above all deposit uuids.
- After patching, re-parse with `s2m_layout.Layout` (self-check: everything tiles).
- Size: so far only 125×125 via a shipped 125×125 2-start template (`sp01_big_fish`). Other sizes need real resizing of every w·h layer (milestone M3).

## Evidence / guard
`tools/s2m_layout.py` (parser), `tools/run_checks.py` (layout), editor Statistics equal to what we wrote (E-M1-1). Experiments in [`../experiments/log.md`](../experiments/log.md).

## Open
- Animals/respawn block layout (a generator writes an empty block; non-empty unknown).
- 10 campaign maps' Logic/MapInfo variants (triggers).
- Whether a 6-player template is needed for >2 players (editor allows ≤ 6 players).
