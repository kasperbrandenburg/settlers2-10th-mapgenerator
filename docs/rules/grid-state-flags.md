# Rule: grid-state flag layer (u32 bit flags per node)

**Status:** ✅ **for maps without height-blocked nodes our flags and continents are bit-identical to the editor's re-save (m1v3_seed1, E-M1-7)** · ✅ water, coastal exact · ✅ deposit/large-doodad counts · ✅ for_building and mining are **pattern properties** · ❓ height-blocked and `blocked` approximated · ❓ continents approximated.
Old docs: `16` §16.2 row 5, §16.7; `17` §17.2.

## Bits
| Bit | Meaning | How we set it | Status |
|---|---|---|---|
| 0 | **blocked** | **snow pattern nodes** (1632/1632 on shipped maps; swamp `0x680004E4/5` and `decade03/08` 100 %; other patterns partly, probably near blocking doodads) — found by the unattended editor re-save of `m1v4_islands_s1` (2 snow nodes at the peaks; E-AUTO-3) | ✅ snow (exact on 3 v4 maps incl. 304 and 162 blocked nodes); ❓ the remaining partial cases |
| 1 | road | 0 | 📖 |
| 2 | **water** | elevation < −100 (see `water-and-coastal.md`) | ✅ exact |
| 3 | **coastal** | land with water neighbour | ✅ exact |
| 4 | **mining** | pattern is a rock/mining pattern (ROCK `0xDEADBEEF` in our maps) and not water | ✅ pattern-based (shipped maps) |
| 5 | border | 0 | 📖 |
| 6 | **height-blocked** | we use "max neighbour Δh > 3000"; the editor's rule is **not** a simple threshold (8 % error on shipped maps) | ❓ |
| 7 | **has deposit** | a tree/stone deposit is on the node | ✅ (count = Statistics deposits) |
| 8 | footprint | 0 | 📖 |
| 9 | **for_building** | pattern is a meadow/buildable pattern and not water | ✅ pattern-based |
| 10 | large doodad | 0 (we write no doodads) | ✅ count verified on shipped maps |
| 11, 13–15 | `sadk_*` harbour/ship-route flags | never set in any shipped map; not stored | ✅ (`harbours.md`) |
| 12 | **harbor** = pavement pattern `decade01` | = pavement node count on all 24 maps; editor recomputes on save | ✅ |

Pattern classes (ids in `deposits-resources-patterns.md`): meadow variants → buildable; sand, seaground, rock → not buildable; rock → mining.

## Behaviour
- The editor **does not rewrite** these flags on load but **recomputes them on SAVE** (rb04–rb09 re-saves). So an open+save pass in the editor is our free "exactifier" (milestone M1).
- Building-site counts in Statistics are **recomputed on load** from the stored flags + elevation (`building-sites.md`).
- Whether the *game* trusts stored flags is untested in-game (pending; `../open-questions.md`).

## Evidence / guard
Re-save diffs: `16` §16.7 table (rb04 height-blocked cleared on 1 node; rb05/rb07 for_building cleared on 90 nodes in a sand/seabed rectangle; rb08 water +66/coastal +38; rb09 height-blocked +8). `m1_seed1`: patterns/water/deposit counts equal Statistics exactly.

## Continents (verified on m1v3_seed1, 17 continents)
- ids: connected components over the 6 hex neighbours among nodes that are neither height-blocked (bit 6) nor blocked (bit 0); a component is **water** (record flag 1) or **land**; ids are assigned in scan order (row-major, first unvisited node) — **our flood fill reproduces the editor's ids exactly** (0 differing nodes).
- record: 12-byte struct header, tiles, water flag, id, bbox (x0,y0,x1,y1), positions array (0 entries), **adjacency = adjacent continents with a SMALLER id only** (sorted); trailer = total land tiles. (First shipped-template-style output listed all adjacent ids; the editor rewrote it to the smaller-id form.)
- ✅ **Blocked nodes (snow) get no continent: `build_continents` excludes bit 0/6 nodes (id `0xffffffff`) — the editor's re-save of `m1v4_highlands_s3` (304 blocked nodes) and `continent_s2` (162) is identical to our output.** Height-blocked (bit 6) is still untested (our slopes ≤ 900 never trigger it).

## Open
Exact height-blocked rule; `blocked` bit; exact continent definition (water/land components over hex neighbours; `ids` 0xffffffff for blocked nodes; shipped maps 19–530 continents). Plan: milestone M2 (derive from 24 shipped maps + re-saves as oracles); only needed for steep maps now.
