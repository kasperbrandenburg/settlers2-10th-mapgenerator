# Rule: ore distribution inside the mountains of the shipped maps (survey 2026-12-05)

**Status:** ✅ measured on the 24 parseable shipped maps (`python3 tools/s2m_ore_survey.py --md`; ore PNGs are generated locally with `--png DIR`, not committed). User observation that triggered it: *"The minerals in the mountain are super mixed … in the original maps an area of the mountain was more single-ore, and larger mountains contained 2-3 different minerals."* Confirmed.

**Definitions.** Mountain = hex-connected component (≥ 40 nodes) of nodes with the mining flag; ore nodes = coal/iron/gold/stone goods on it. *Types* = ore types with ≥ 8 % of the mountain's ore nodes; *purity* = share of the dominant type; *neighbour agreement* = share of ore-node pairs within hex distance 2 with the same ore (random mixing of 4 types ≈ 0.25–0.4); *patch* = same-ore nodes joined when ≤ 3 apart (≥ 4 nodes).

| map | mountains with ore | median types | mean purity | neighbour agreement | mean patch | single-ore mountains | amount codes (nodes) |
|---|---|---|---|---|---|---|---|
| MP_2P_Storm_Coast | 26 | 2 | 0.72 | 0.97 | 57 | 10 | [(7, 3363)] |
| MP_2P_Summer_Breeze | 34 | 1 | 0.80 | 0.95 | 87 | 19 | [(7, 5487)] |
| MP_4P_Close_Frontier | 20 | 1 | 0.95 | 0.98 | 149 | 14 | [(7, 4250)] |
| MP_4P_DeathValley | 28 | 1 | 0.87 | 0.96 | 51 | 20 | [(7, 1945)] |
| MP_4P_Fight | 6 | 2 | 0.59 | 0.82 | 17 | 0 | [(7, 442)] |
| MP_4P_Fight2 | 5 | 2 | 0.74 | 0.94 | 29 | 1 | [(7, 397)] |
| MP_4P_black_hole | 27 | 2 | 0.71 | 0.93 | 31 | 8 | [(7, 2358)] |
| MP_4P_crossroads | 38 | 1 | 0.94 | 0.98 | 48 | 28 | [(7, 2446)] |
| MP_6P_Paradise_Island | 70 | 1 | 0.79 | 0.96 | 71 | 38 | [(7, 8447)] |
| MP_6P_the_others | 31 | 2 | 0.79 | 0.94 | 48 | 10 | [(7, 3525)] |
| sp01_big_fish | 16 | 2 | 0.78 | 0.95 | 45 | 8 | [(7, 1337)] |
| sp02_the_river | 12 | 2 | 0.69 | 0.94 | 31 | 2 | [(7, 901)] |
| sp03_blazing_sun | 21 | 1 | 0.86 | 0.97 | 22 | 15 | [(7, 951)] |
| sp04_lavaland | 20 | 2 | 0.72 | 0.96 | 23 | 6 | [(7, 1328)] |
| sp05_the_forest | 19 | 2 | 0.81 | 0.94 | 30 | 9 | [(7, 1040)] |
| sp06_desert_eve | 18 | 2 | 0.71 | 0.95 | 22 | 5 | [(7, 1138)] |
| sp07_good_old_times | 15 | 2 | 0.62 | 0.91 | 15 | 1 | [(7, 636)] |
| sp08_goldfever | 14 | 2 | 0.74 | 0.93 | 22 | 5 | [(7, 1664)] |
| sp10_rat_race | 14 | 2 | 0.73 | 0.98 | 28 | 4 | [(7, 1480)] |
| sp11_southshore_attack | 20 | 1 | 0.85 | 0.98 | 64 | 13 | [(7, 3335)] |
| tutorial01 | 4 | 2 | 0.76 | 0.97 | 26 | 2 | [(7, 180)] |
| tutorial02 | 3 | 3 | 0.63 | 0.92 | 28 | 1 | [(7, 217)] |
| tutorial03 | 3 | 3 | 0.61 | 0.96 | 27 | 1 | [(7, 180)] |
| tutorial04 | 33 | 1 | 0.83 | 0.98 | 41 | 19 | [(7, 2690)] |

## Findings (all shipped maps, 497 mountains with ≥ 10 ore nodes)
| Mountain size (mining nodes) | mountains | ore types (count of mountains) | purity | agreement | ore nodes | mean patch |
|---|---|---|---|---|---|---|
| small < 150 | 353 | 1: 201 (57 %), 2: 108, 3: 42, 4: 2 | 0.83 | 0.96 | 55 | 40 |
| medium 150–350 | 110 | 1: 36 (33 %), 2: 38, 3: 25, 4: 11 | 0.72 | 0.96 | 139 | 75 |
| large 350–700 | 24 | 1: 2, **2: 13**, 3: 7, 4: 2 | 0.66 | 0.94 | 251 | 88 |
| huge > 700 | 10 | 2: 3, **3: 5**, 4: 2 | 0.51 | 0.94 | 482 | 62 |
1. **Ore is coherent.** Neighbour agreement is **0.91–0.98 on every map** (ours before this change: 0.40–0.54), i.e. an ore node's neighbours carry the same ore ≈ 95 % of the time: ore comes in **patches**, not in a mixture.
2. **Types grow with mountain size**: small mountains are single-ore (57 %), medium 1–2, large 2–3, huge 2–4 types; the dominant type holds 83 % of a small mountain's ore, 51 % of a huge one. In multi-type mountains the shares (sorted) are 2 types: 71 / 29 %; 3 types: 55 / 29 / 16 %; 4 types: 43 / 25 / 19 / 13 %.
3. **Patch size** 22–150 nodes (mean 40–88), larger on larger mountains and on the multiplayer maps; most mountains are small (median 91 mining nodes, quartiles 65 / 91 / 170).
4. **Ore density** 0.67 ore nodes per mining node (median 0.68); **every ore node has amount code 7** (no amount variation).
5. **Where:** ore lies on the rock ring (mean distance to the mountain boundary 0.5–0.6 nodes for every type; the snow cap is not mining) — no ore type prefers the core.
6. **Type mix of the whole map**: coal 53 %, iron 21 %, gold 16 %, stone (granite) 10 % of all ore nodes.

## Consequence for the generator (decision 0014)
Ore is generated as **patches**: each mountain is partitioned into 1–4 coherent regions (weighted, noise-warped Voronoi) with one ore each; number of patches by mountain size following the table; sizes following the share table; coal-heavy type draw; every player's equivalent mountains get identical patch geometry (fairness by construction); `ore_mixing` slider blends towards the old random mix; `ore_variety` shifts the *types* of the patches per player. Our own previous output: all four ores in every mountain (purity 0.37–0.40, agreement 0.40–0.54, patches 8–43 nodes).


## Free-standing stones ("rocks") — survey 2026-12-05
User: *"the map I'm playing doesn't have much stone to collect outside the mountains. There should be rocks we can carve into stone, clumped in groups around the map."* ✅ measured with `python3 tools/s2m_stone_survey.py [--md]` on the 24 parseable shipped maps. Stone deposit = deposit record with one of the terrain families' stone object ids (`s2m_gen5.FAMILIES`; standard `1dab7fd0–5`, other families `21ef5bee…`); clump = rocks linked at hex distance ≤ 2.

| map | size | pl | land | stones | clumps | single | mean clump | max | R | within R (min/med/max) | within 2R (med) | nearest (med) | near mountain % | near coast % | near trees % |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| MP_2P_Storm_Coast | 170 | 2 | 17585 | 212 | 13 | 0 | 16.3 | 29 | 27 | 22/24/25 | 60 | 3 | 81 | 9 | 86 |
| MP_2P_Summer_Breeze | 200 | 2 | 21118 | 594 | 42 | 0 | 14.1 | 44 | 32 | 78/79/80 | 238 | 4 | 99 | 30 | 60 |
| MP_4P_Close_Frontier | 135 | 4 | 12376 | 226 | 18 | 0 | 12.6 | 19 | 21 | 20/22/23 | 132 | 6 | 47 | 0 | 100 |
| MP_4P_DeathValley | 110 | 4 | 8141 | 550 | 28 | 0 | 19.6 | 49 | 17 | 49/49/49 | 136 | 3 | 88 | 33 | 85 |
| MP_4P_Fight | 80 | 4 | 2710 | 0 | 0 | 0 | - | 0 | 12 | 0/0/0 | 0 | -1 | 0 | 0 | 0 |
| MP_4P_Fight2 | 80 | 4 | 3308 | 0 | 0 | 0 | - | 0 | 12 | 0/0/0 | 0 | -1 | 0 | 0 | 0 |
| MP_4P_black_hole | 120 | 4 | 10661 | 254 | 34 | 0 | 7.5 | 14 | 19 | 24/24/25 | 75 | 3 | 83 | 22 | 67 |
| MP_4P_crossroads | 110 | 4 | 8475 | 140 | 12 | 0 | 11.7 | 13 | 17 | 13/13/13 | 35 | 3 | 91 | 14 | 100 |
| MP_6P_Paradise_Island | 240 | 6 | 25898 | 258 | 58 | 12 | 4.4 | 11 | 38 | 7/44/55 | 97 | 4 | 84 | 47 | 90 |
| MP_6P_the_others | 120 | 6 | 10866 | 341 | 26 | 0 | 13.1 | 31 | 19 | 31/36/50 | 122 | 4 | 82 | 9 | 25 |
| sp01_big_fish | 125 | 2 | 6979 | 154 | 10 | 0 | 15.4 | 29 | 20 | 21/34/48 | 76 | 4 | 85 | 10 | 95 |
| sp02_the_river | 110 | 2 | 6281 | 132 | 15 | 4 | 8.8 | 28 | 17 | 15/23/31 | 58 | 4 | 63 | 14 | 83 |
| sp03_blazing_sun | 125 | 2 | 7577 | 131 | 14 | 0 | 9.4 | 13 | 20 | 13/22/31 | 30 | 10 | 84 | 49 | 78 |
| sp04_lavaland | 105 | 2 | 6437 | 198 | 22 | 0 | 9.0 | 30 | 16 | 15/18/21 | 61 | 6 | 97 | 30 | 36 |
| sp05_the_forest | 115 | 2 | 7593 | 145 | 14 | 3 | 10.4 | 29 | 18 | 13/14/16 | 60 | 6 | 68 | 16 | 94 |
| sp06_desert_eve | 125 | 2 | 9877 | 202 | 16 | 0 | 12.6 | 23 | 20 | 0/12/24 | 52 | 14 | 97 | 49 | 66 |
| sp07_good_old_times | 125 | 2 | 7839 | 115 | 18 | 7 | 6.4 | 35 | 20 | 15/21/27 | 43 | 5 | 34 | 20 | 87 |
| sp08_goldfever | 125 | 2 | 9392 | 195 | 17 | 1 | 11.5 | 18 | 20 | 18/30/41 | 72 | 7 | 70 | 30 | 73 |
| sp10_rat_race | 115 | 2 | 8625 | 194 | 23 | 5 | 8.4 | 18 | 18 | 16/24/33 | 62 | 5 | 79 | 22 | 78 |
| sp11_southshore_attack | 170 | 2 | 18744 | 160 | 15 | 0 | 10.7 | 35 | 27 | 41/42/43 | 80 | 4 | 93 | 1 | 90 |
| tutorial01 | 80 | 1 | 3475 | 20 | 2 | 0 | 10.0 | 10 | 20 | 10/10/10 | 20 | 6 | 100 | 15 | 95 |
| tutorial02 | 80 | 1 | 3471 | 20 | 2 | 0 | 10.0 | 10 | 20 | 10/10/10 | 20 | 6 | 100 | 15 | 95 |
| tutorial03 | 80 | 2 | 3471 | 20 | 2 | 0 | 10.0 | 10 | 12 | 0/5/10 | 10 | 17 | 100 | 15 | 95 |
| tutorial04 | 150 | 4 | 11388 | 79 | 30 | 16 | 2.6 | 10 | 22 | 10/10/11 | 32 | 5 | 53 | 36 | 100 |

clump sizes (size: number of clumps, 12 = 12 or more): {1: 48, 2: 25, 3: 14, 4: 24, 5: 17, 6: 15, 7: 28, 8: 31, 9: 25, 10: 35, 11: 25, 12: 144}
stones per 1000 land nodes: median 17.8, min 0.0, max 67.6
per start: stones within R median 22 (quartiles [10.25, 21.5, 37.0]), within 2R median 62, nearest stone median 4
stone object ids: {'0x1dab7fd0': 597, '0x1dab7fd1': 514, '0x1dab7fd5': 480, '0x1dab7fd3': 470, '0x1dab7fd4': 456, '0x1dab7fd2': 454, '0x21ef5bee': 322, '0xe42ba2fe': 263, '0x9f1bd60e': 251, '0x5bb1115e': 249, '0x5d936a9e': 156, '0x1946cd8e': 128}

- **Amount:** median **17.8 rocks per 1000 land nodes** (a 125×125 map: 115–200 rocks; 170×170: 160–530; 200×200: 594), i.e. 10–60 clumps per map.
- **Per start** (R = fairness radius, 17–38): median **22 rocks within R** (quartiles 10 / 21 / 37), median **62 within 2R**, nearest rock to a start **median 4 nodes**.
- **Clumps:** sizes 1–50, median clump ≈ 10 rocks (single-link ≤ 2; 48 singletons vs 144 clumps ≥ 12 over all maps); the six rock types of a family are mixed inside a clump.
- **Placement:** **82 % within 3 nodes of a mountain** (mining flag; median over maps), 14–30 % within 2 nodes of the coast, 85 % within 3 nodes of trees — rocks sit on the meadow beside mountains, in groups, with a few clumps close to every start.
- **Ours before (v5 `pick_stones`, singles at 2.4 ‰ of nodes above z 1800):** 1.8 rocks per 1000 land nodes, median **1 rock within R**, 4 within 2R, nearest 15 nodes, 178 of 196 clumps are singles → the user's complaint is confirmed (10× too few).
- **Ours now** (ADR 0015, algo v6): median **21 within R** (min 13 in the 60-config test), 55 within 2R, 13.7 per 1000 land nodes, nearest 11, clumps of 5–11, 80 % of the extra clumps at mountains. Nearest rock is still farther than shipped (4): rocks stay off the start plateau.
