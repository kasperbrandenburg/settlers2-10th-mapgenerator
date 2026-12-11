# Rule: building sites (large / medium / small / flag) — candidate model

**Status:** ✅ footprint part verified against 4 maps' editor Statistics (m1v3_seed1: large exact, 3 medium→small unexplained) and 4 screenshots (≈ 40 icons) · ❓ exact slope limit (approximate: ~1150) · ❓ the 4 + 29 removed sites on probes.
Old docs: `17` §17.8 (full evidence; keep), `15` §15.3.

## Editor legend (Construction Site View)
**Castle** icon = large site · **house** icon = smaller site (medium/small; the editor does not distinguish by icon, Statistics does) · **flag** = flag-only node · no icon = nothing. No other icons seen (no "hut").

## Model (memory coordinates, `o = y&1`; implemented in `tools/s2m_sites.py: predict`)
```
ok(n)   = for_building bit set AND no deposit (bit 7) AND no large doodad (bit 10)
flag(n) = NE(n) = (x+o, y-1)            # the flag spot (editor draws it at screen lower-right because of the y-flip)
building at n possible  <=>  ok(n) AND ok(flag(n))         else: flag-only (if ok(n))
large   <=>  possible AND ok(W) AND ok(SW) AND ok(SE)      else medium
slope   : any |dh| between n and one of its six neighbours > ~1150  =>  small   (slope never creates sites, only demotes; occasionally removes)
```
- Water neighbours are simply "not ok" (coastal itself does not reduce anything): first land row at the sea → house; east coast alternates flag-only/castle by row parity (direct confirmation of the half-cell shift).
- A tree/sand/rock node: the node itself is flag-only (or nothing for a tree), and its neighbours degrade as above.
- Slopes ≤ ~600/node (terrace) and ≤ ~400/node (hill) demote nothing (probe2 P1/P4). A 3000 cliff demotes 98 of 102 touching large nodes (probe2 P2).

## Evidence (ground truth, all from the editor's Statistics; files are local, see `../data-layout.md`)
| Map | editor L/M/S (total) | model result |
|---|---|---|
| `m1_seed1` | 2887 / 1212 / 43 (4142) | footprint total 4142 **exact**; with slope thr 1150: 2885 / 1214 / 43 |
| `probe1` (flat island, tree, sand, rock, +600/+3000 steps, ramp) | 4800 / 153 / 171 (5124) | 4797 / 152 / 204 (5153) |
| `probe2` (terrace, cliff, coast, hill, 10 sand nodes) | 4880 / 161 / 94 (5135) | 4876 / 161 / 102 (5139); medium 161 exact |
Screenshots: probe1 tree/sand/rock (18 icons all fit), NE coast corner, probe2 P1–P4 (`../17-m1-generator.md` §17.8).
Unflipped footprint (flag SE) gives total 4158 on `m1_seed1`, not 4142 → the y-flip matters.

### m1v3_seed1 (slope-limited generator output; first end-to-end validation, E-M1-7)
editor 3018 / 1229 / 3 vs predicted 3018 / 1232 / 0 — large exact, 3 of 1232 medium nodes are small in the editor; cause unknown (not slope ≤ 900 by any simple measure; see experiment log). Residual 0.07 %.

## Generator policy
Keep node-to-node |Δh| ≤ **900** on buildable land (`SLOPE_LIMIT`), so the unknown slope term never triggers (predicted small = 0), and keep trees/doodads ≥ 11 nodes from starts.

## Open
Exact slope definition (probably interpolated/fine heights, per building size). Planned **probe3**: uniform ramps of 800/1000/1200/1500/2000 per node; deferred by the coordinator because the approximation suffices for the generator. Which 4 of 102 cliff nodes keep large and which 4 are removed.


## Slope rule refined (E-APP-6, 2026-11-29) ✅ (window) / ❓ (exact form)
The editor demotes a building site (large/medium → small) not by the neighbour-to-neighbour height difference alone: on five layout maps with steep river banks / lake shores / bays the Statistics panel showed 75–259 small sites although every node-to-neighbour difference was ≤ 900 (so the old "above ~1150 per neighbour" model predicted 0). The **radius-2 neighbourhood** (19 nodes) explains all five maps: the number of sites whose maximum |Δh| to a node within hex distance 2 exceeds T equals the panel's small count for every T in **2250…2750** (single-neighbour and radius-3 variants fit no map). Typical culprits: a steep drop into deep water two nodes from the site. Consequence for the generator: the layout engine limits node-to-node slopes to **550** and lifts the sea floor to the cone envelope (`lift_nodes`), so radius-2 differences stay ≤ 1100 (max−min ≤ 2200); with that all layout maps PASS with small = 0. The classic layouts keep the 900 limit (their coasts are gentle). ❓ Whether the rule is centre-vs-ring or max−min over the ring is not separated.
