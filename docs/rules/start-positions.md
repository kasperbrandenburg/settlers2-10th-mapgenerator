# Rule: start positions

**Status:** ✅ storage, colours, coordinate mapping · ❓ the editor's exact validity rule (large site? radius?) · ❓ how an invalid stored start is handled.
Old docs: `16` §16.10, `17` §17.5/§17.7.

## Rules
- Stored in MapInfo as an array of 20-byte records: 12-byte version header + **logic (x, y)** (u32, u32). Number of starts = number of players on the map. The editor allows ≤ 6 players. `s2m_gen.write_map` rewrites the whole array (count + records), so any N works; the 2-start template `sp01_big_fish` has neutral player settings (all types 0).
- **Marker colours are player colours**, not validity: **P1 blue, P2 red, P3 green, P4 yellow** (user applied P3/P4 in the editor; order = MapInfo colour order Blue, Red, Green, Yellow…). The earlier text "blue = valid" was **retracted**.
- The editor UI **refuses to place** a start on an invalid node (✅ user): a free placement-time oracle — try to place P1 on a node and see accept/refuse. It is a UI-time check only.
- A **pre-placed start in the file** on a water node (`m1v2_seed1_P1inWater.s2m`) opens, but P1 is **not shown** (maybe hidden as invalid, maybe off-screen at the NW corner — unconfirmed; the Go to ▸ Player entries can settle it).
- Editor Map Validation (errors only) did **not** flag the red P2 on `m1_seed1` (colour is not an error).
- Navigation: the top-level **Go to** menu has Player entries that centre on each pin (✅ works; only existing players are listed — probe1 has 2).
- Our generator policy: starts on a flat plateau (flat radius 7.5 nodes, blend to 14), no trees within 11 nodes, start node and all nodes within hex distance 2 predicted **large**, ≥150 large sites within 20 nodes (`s2m_gen.analyse`).

## Evidence
`m1_seed1` opens, P1 blue/P2 red; P3/P4 colours; refusal to place; `P1inWater` missing P1; probe2 pins P1–P4 reachable via Go to (experiments E-M1-2 … E-M1-5 in `../experiments/log.md`).

## Open
Exact validity rule (probably large site + more); in-game HQ placement at our starts (pending m1v3 play test); behaviour of invalid pre-placed starts in the *game*.
