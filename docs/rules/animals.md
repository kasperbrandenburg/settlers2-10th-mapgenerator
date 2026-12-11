# Rule: animals (the animals + respawn block, and how shipped maps use them)
**Status:** ✅ format derived from 24 shipped maps (3157 records) and **verified by the editor**: maps written by our generator (86–308 animals) load, and the editor's re-save is byte-identical in the animals section (E-APP-9, 2/3/4/6 players). ❓ meaning of the small random word and of the respawn trailer parameters. Survey tool: `python3 tools/s2m_animal_survey.py [--md]`.

## Block layout (`Resources.animals+respawn`)
`u32 count` · `count ×` **244-byte record** · **40-byte respawn trailer**. (Single-player maps contain a few longer records of 300–400 bytes = scripted animals with extra sub-structs; the count still counts them. We write only the standard record.)
Record = 61 little-endian words (`s2m_format.animal_record`, Go `format.animalRecord`):
| word | content |
|---|---|
| 0 | animal type id: **deer `4a9bef83`**, **rabbit `41797b76`**, elk `706e7c94` (campaign/tutorial maps only; 26 of 3191) |
| 1–6 | `2`, struct header `6a528ae4`/16, `0`, struct header `c5fd2ddd`/14 (object id) |
| 7–8 | unique object id (u64); shipped maps count up from a base after all deposits/doodads; `Logic.uid_next` = last id + 1 |
| 11–15 | struct header `5449fea2`/13 (position), **node x, y** (words 13, 14), `1` |
| 28–29, 36–37, 41–42 | the same node (x, y) again (home / target positions, in position structs) |
| 55 | small random number (0–170), no visible meaning |
| rest | constant structure words and `ffffffff` placeholders |
Trailer (40 bytes) = `u32 0` · struct header `85bfbf79`/23 · `1, A, B, C, D, 0, 0` (shipped: A 0–991, B 8–75, C/D 0–13; `1,0,16,0,0,0,0` occurs in maps with 56–77 animals, so the parameters are optional). The editor writes an **empty** block as `0, 0, hdr, 0, 0x10, 0…` (44 bytes) and keeps our non-empty form unchanged. The editor's Statistics panel does not list animals (View ▸ Animals shows them).

## Shipped maps (animals)
| map | size | pl | land | animals | per 1000 land | deer/rabbit/elk | clumps (<=3 apart) | mean clump | R | within R (min/med/max) | within 2R (med) | nearest (med) | near water % | near trees % | near mountain % |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| MP_2P_Storm_Coast | 170 | 2 | 17585 | 261 | 14.8 | 191/70/0 | 183 | 1.4 | 27 | 27/32/36 | 68 | 2 | 3 | 96 | 75 |
| MP_2P_Summer_Breeze | 200 | 2 | 21118 | 550 | 26.0 | 311/239/0 | 240 | 2.3 | 32 | 82/83/84 | 242 | 0 | 13 | 81 | 88 |
| MP_4P_Close_Frontier | 135 | 4 | 12376 | 78 | 6.3 | 78/0/0 | 66 | 1.2 | 21 | 11/12/12 | 32 | 0 | 0 | 69 | 82 |
| MP_4P_Fight | 80 | 4 | 2710 | 56 | 20.7 | 24/32/0 | 12 | 4.7 | 12 | 14/14/14 | 18 | 4 | 7 | 100 | 67 |
| MP_4P_Fight2 | 80 | 4 | 3308 | 100 | 30.2 | 60/40/0 | 8 | 12.5 | 12 | 16/16/16 | 26 | 4 | 14 | 100 | 30 |
| MP_4P_black_hole | 120 | 4 | 10661 | 40 | 3.8 | 0/40/0 | 26 | 1.5 | 19 | 4/6/7 | 20 | 2 | 27 | 62 | 87 |
| MP_4P_crossroads | 110 | 4 | 8475 | 56 | 6.6 | 0/56/0 | 34 | 1.6 | 17 | 4/5/5 | 20 | 2 | 16 | 98 | 78 |
| MP_6P_Paradise_Island | 240 | 6 | 25898 | 809 | 31.2 | 425/384/0 | 317 | 2.6 | 38 | 101/114/121 | 236 | 2 | 30 | 91 | 87 |
| MP_6P_the_others | 120 | 6 | 10866 | 130 | 12.0 | 38/92/0 | 66 | 2.0 | 19 | 16/17/25 | 35 | 1 | 12 | 92 | 52 |
| sp01_big_fish | 125 | 2 | 6979 | 94 | 13.5 | 21/73/0 | 65 | 1.4 | 20 | 8/12/15 | 37 | 4 | 4 | 98 | 58 |
| sp02_the_river | 110 | 2 | 6281 | 102 | 16.2 | 21/64/17 | 63 | 1.6 | 17 | 19/20/21 | 44 | 2 | 3 | 92 | 48 |
| sp03_blazing_sun | 125 | 2 | 7577 | 96 | 12.7 | 12/84/0 | 72 | 1.3 | 20 | 6/8/9 | 18 | 4 | 19 | 96 | 75 |
| sp04_lavaland | 105 | 2 | 6437 | 77 | 12.0 | 4/73/0 | 40 | 1.9 | 16 | 7/11/15 | 30 | 2 | 18 | 61 | 94 |
| sp05_the_forest | 115 | 2 | 7593 | 109 | 14.4 | 22/82/5 | 76 | 1.4 | 18 | 12/30/47 | 64 | 7 | 3 | 98 | 57 |
| sp06_desert_eve | 125 | 2 | 9877 | 84 | 8.5 | 7/77/0 | 65 | 1.3 | 20 | 15/17/19 | 31 | 2 | 13 | 60 | 79 |
| sp07_good_old_times | 125 | 2 | 7839 | 70 | 8.9 | 23/45/2 | 46 | 1.5 | 20 | 8/15/22 | 24 | 2 | 4 | 94 | 44 |
| sp08_goldfever | 125 | 2 | 9392 | 30 | 3.2 | 0/30/0 | 19 | 1.6 | 20 | 2/4/6 | 10 | 14 | 26 | 96 | 90 |
| sp10_rat_race | 115 | 2 | 8625 | 32 | 3.7 | 0/32/0 | 13 | 2.5 | 18 | 3/4/5 | 10 | 12 | 6 | 93 | 56 |
| sp11_southshore_attack | 170 | 2 | 18744 | 308 | 16.4 | 189/119/0 | 92 | 3.3 | 27 | 25/33/41 | 86 | 4 | 1 | 99 | 68 |
| tutorial01 | 80 | 1 | 3475 | 6 | 1.7 | 6/0/0 | 2 | 3.0 | 20 | 6/6/6 | 6 | 5 | 33 | 100 | 0 |
| tutorial02 | 80 | 1 | 3471 | 25 | 7.2 | 7/16/2 | 13 | 1.9 | 20 | 24/24/24 | 24 | 3 | 8 | 84 | 16 |
| tutorial03 | 80 | 2 | 3471 | 17 | 4.9 | 14/3/0 | 10 | 1.7 | 12 | 0/2/3 | 8 | 10 | 11 | 100 | 5 |
| tutorial04 | 150 | 4 | 11388 | 61 | 5.4 | 30/31/0 | 54 | 1.1 | 22 | 4/6/8 | 19 | 12 | 24 | 98 | 68 |

maps with animals: 23 of 24; animals per 1000 land nodes: median 12.0 (min 1.7, max 31.2)
per start: within R median 14 (quartiles [6.0, 14.0, 23.5]), within 2R median 26, nearest median 3
types: {'deer': 1483, 'rabbit': 1682, 'elk': 26}
clump sizes (8 = 8 or more): {1: 1031, 2: 254, 3: 124, 4: 57, 5: 29, 6: 16, 7: 11, 8: 60}

- **Amount:** median **12.0 animals per 1000 land nodes** (1.7–31); a 125×125 2-player map has 30–110. Types: 1483 deer, 1682 rabbits, 26 elk — mixed deer/rabbit in most maps (some only rabbits).
- **Per start:** median **14 animals within R** (quartiles 6 / 14 / 23), **26 within 2R**, nearest animal to a start **median 3 nodes**.
- **Groups:** mostly singles and pairs (single-link ≤ 2: 1031 singles, 254 pairs, 124 triples, 60 groups ≥ 8); **92 % within 3 nodes of trees**, 50–90 % within 3 nodes of a mountain, ≤ 30 % beside water.
- **Ours before (v5): none** (empty block) — user: "same goes for animals to kill and meat… too few per default".
- **Ours now** (ADR 0016): median **13 within R** (min 7 over 60 configs), 39 within 2R, 13.2 per 1000 land nodes, nearest animal 6 nodes; deer 40 %, rabbits 60 %.
