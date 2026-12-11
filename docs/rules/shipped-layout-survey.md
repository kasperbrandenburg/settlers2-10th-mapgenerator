# Rule: layout of the shipped maps (survey 2026-11-29)

**Status:** ✅ measured on the 24 parseable shipped maps (`python3 tools/s2m_layout_survey.py --md`; the 10 campaign maps do not parse, `rules/payload-layout.md`). Gallery PNGs (land masks) are generated locally (`--png DIR`), not committed (game-derived).

## Metrics (all from the stored grid flags/patterns/deposits)
IQ = isoperimetric quotient of the land mask (1 = disc, 0.91 = regular hexagon); rough = coastline length / circumference of the equal-area disc; fill = land area / bounding box of the land; margin = nodes between land and the array edge; sym = water-mask agreement with point reflection / mirror-x / mirror-y / 120° rotation; start r = distance of the starts from the centre as a fraction of the half size; coast = start distance to the nearest water; path = shortest start-to-start land path / straight distance; mount = % rock+snow of the land, number of mountain components (≥ 30 nodes), median/max elongation; trees = tree nodes as % of buildable nodes.

| map | size | pl | land% | comps(largest%) | lakes | IQ | rough | fill | margin | sym P/MX/MY/R120 | start r | coast | path | mount% n el | trees% |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| MP_2P_Storm_Coast | 170 | 2 | 61 | 1(100) | 0 | 0.12 | 2.85 | 0.73 | 6 | 0.86/1.00/0.86/0.72 | 0.73 | 7 | 1.00-1.00 | 42 32 1.9/3.1 | 35 |
| MP_2P_Summer_Breeze | 200 | 2 | 53 | 22(60) | 0 | 0.02 | 7.00 | 0.58 | 4 | 0.65/1.00/0.65/0.56 | 0.31 | 12 | 2.26-2.26 | 47 42 1.4/2.9 | 24 |
| MP_4P_Close_Frontier | 135 | 4 | 68 | 1(100) | 0 | 0.16 | 2.53 | 0.77 | 4 | 1.00/1.00/1.00/0.73 | 0.44 | 28 | 1.00-1.00 | 45 20 1.7/4.2 | 23 |
| MP_4P_DeathValley | 110 | 4 | 67 | 5(96) | 6 | 0.04 | 5.15 | 0.79 | 4 | 0.92/1.00/0.92/0.75 | 0.75 | 7 | 1.00-1.13 | 27 32 1.6/2.5 | 14 |
| MP_4P_Fight | 80 | 4 | 42 | 6(81) | 1 | 0.08 | 3.60 | 0.54 | 3 | 0.94/1.00/0.94/0.76 | 0.47 | 9 | 1.00-1.24 | 32 11 1.9/2.0 | 11 |
| MP_4P_Fight2 | 80 | 4 | 52 | 1(100) | 0 | 0.29 | 1.87 | 0.75 | 6 | 0.97/1.00/0.97/0.72 | 0.48 | 10 | 1.00-1.00 | 42 5 1.2/1.6 | 8 |
| MP_4P_black_hole | 120 | 4 | 74 | 3(97) | 4 | 0.10 | 3.19 | 0.86 | 3 | 0.96/1.00/0.96/0.77 | 0.48 | 2 | 1.00-1.02 | 35 27 1.7/2.9 | 7 |
| MP_4P_crossroads | 110 | 4 | 70 | 5(93) | 4 | 0.05 | 4.67 | 0.82 | 2 | 0.93/1.00/0.93/0.73 | 0.61 | 11 | 1.00-1.02 | 35 38 1.7/4.2 | 15 |
| MP_6P_Paradise_Island | 240 | 6 | 45 | 8(64) | 7 | 0.01 | 9.54 | 0.52 | 6 | 0.92/0.94/0.95/0.63 | 0.60 | 6 | 1.00-1.43 | 47 72 1.8/3.1 | 22 |
| MP_6P_the_others | 120 | 6 | 75 | 5(91) | 6 | 0.05 | 4.42 | 0.84 | 2 | 0.94/1.00/0.94/0.81 | 0.60 | 8 | 1.00-1.00 | 40 31 2.1/9.4 | 9 |
| sp01_big_fish | 125 | 2 | 45 | 5(85) | 1 | 0.09 | 3.38 | 0.54 | 0 | 0.71/0.77/0.68/0.61 | 0.66 | 8 | 1.00-1.00 | 25 18 2.3/4.5 | 31 |
| sp02_the_river | 110 | 2 | 52 | 6(83) | 0 | 0.06 | 4.00 | 0.65 | 4 | 0.79/0.83/0.77/0.69 | 0.46 | 8 | 1.57-1.57 | 23 14 2.7/3.9 | 29 |
| sp03_blazing_sun | 125 | 2 | 48 | 4(72) | 2 | 0.04 | 5.32 | 0.58 | 3 | 0.69/0.62/0.58/0.49 | 0.80 | 8 | 1.01-1.01 | 28 21 2.3/4.3 | 21 |
| sp04_lavaland | 105 | 2 | 58 | 3(93) | 0 | 0.05 | 4.49 | 0.68 | 3 | 0.71/0.73/0.71/0.60 | 0.54 | 5 | 1.87-1.87 | 45 22 2.9/4.9 | 4 |
| sp05_the_forest | 115 | 2 | 57 | 3(89) | 1 | 0.10 | 3.15 | 0.61 | 0 | 0.81/0.79/0.78/0.66 | 0.42 | 14 | 1.00-1.00 | 21 20 2.5/4.7 | 52 |
| sp06_desert_eve | 125 | 2 | 63 | 3(86) | 4 | 0.04 | 5.25 | 0.73 | 3 | 0.76/0.75/0.75/0.64 | 0.68 | 5 | 1.12-1.12 | 23 26 2.2/3.8 | 9 |
| sp07_good_old_times | 125 | 2 | 50 | 2(92) | 2 | 0.06 | 3.98 | 0.65 | 4 | 0.75/0.77/0.80/0.64 | 0.62 | 9 | 1.00-1.00 | 18 16 2.3/3.8 | 29 |
| sp08_goldfever | 125 | 2 | 60 | 2(99) | 0 | 0.05 | 4.46 | 0.71 | 4 | 0.79/0.81/0.82/0.69 | 0.66 | 10 | 1.00-1.00 | 49 19 2.1/3.5 | 9 |
| sp10_rat_race | 115 | 2 | 65 | 3(91) | 1 | 0.06 | 4.24 | 0.76 | 3 | 0.74/0.75/0.76/0.69 | 0.76 | 8 | 1.23-1.23 | 43 19 1.9/5.3 | 10 |
| sp11_southshore_attack | 170 | 2 | 65 | 1(99) | 0 | 0.12 | 2.91 | 0.75 | 4 | 0.81/0.84/0.82/0.71 | 0.58 | 16 | 1.00-1.00 | 38 29 2.1/3.6 | 34 |
| tutorial01 | 80 | 1 | 54 | 1(100) | 1 | 0.10 | 3.09 | 0.70 | 3 | 0.76/0.75/0.74/0.65 | 0.13 | 9 | 0.00-0.00 | 14 4 2.1/4.2 | 31 |
| tutorial02 | 80 | 1 | 54 | 1(100) | 1 | 0.10 | 3.15 | 0.69 | 2 | 0.76/0.75/0.74/0.64 | 0.13 | 9 | 0.00-0.00 | 15 3 3.0/4.2 | 30 |
| tutorial03 | 80 | 2 | 54 | 1(100) | 1 | 0.10 | 3.15 | 0.69 | 2 | 0.76/0.75/0.74/0.64 | 0.38 | 10 | 1.00-1.00 | 15 3 3.0/4.2 | 30 |
| tutorial04 | 150 | 4 | 51 | 17(48) | 0 | 0.01 | 8.40 | 0.57 | 0 | 0.92/1.00/0.92/0.55 | 0.49 | 6 | 1.00-1.71 | 37 35 1.7/4.2 | 25 |

## Findings
1. **Nothing is round.** Shipped IQ is 0.01–0.29 (median 0.06), coast roughness 1.9–9.5 (median 4.1) times that of a disc, land often split into several components (median 3, up to 22 incl. islets) and 0–7 inland lakes/channels. Our v5 maps: IQ 0.12–0.51 (4-player continent 0.51, 3-player 0.41), roughness 1.4–2.9, **one** landmass, 0–6 tiny lakes. A land mask of a shipped map looks like an irregular blot with deep bays, channels, islets and mountain walls; ours is a disc with a fuzzy edge.
2. **The square array is fully used.** Land fills 52–86 % of its bounding box (median 0.72); the sea margin is 0–6 nodes — **several shipped maps (sp01, sp05, tutorial04) have land on the array edge (margin 0)**, most have 3–4 nodes. Our rule "never touch the border" (≥ 4 nodes) is stricter than the originals; it costs little.
3. **Symmetry:** every multiplayer map (`MP_*`, 2/4/6 players) is **exactly mirror-symmetric about the vertical axis** (mirror-x agreement 0.94–1.00; the 4-player ones also about the horizontal axis = D2, the 2-player ones are *mirror*, not point-symmetric: `MP_2P_Storm_Coast` P 0.86 / MX 1.00); `MP_6P_Paradise_Island` is mirror-x 0.94 with six starts in two columns of three. The ten skirmish maps `sp*` are **not symmetric** (agreement 0.6–0.8 = just what two similar-sized random masks give): they are hand-balanced, 2 players, usually one very large landmass.
4. **Starts** sit at 0.3–0.8 of the half size from the centre (median 0.6) and close to water (median 8.5 nodes to the coast, 2–28), i.e. players start **on bays and coasts**, not in the middle of an island (ours: 16–22). Start-to-start land paths are almost always straight (ratio 1.0); detours (1.2–2.3) appear only on river/channel maps (`sp02_the_river` 1.57, `MP_2P_Summer_Breeze` 2.26 with 22 land components, `sp04` 1.87).
5. **Mountains** make up 18–49 % of the land (median 36 %; ours 14–42 %) in 14–72 components, usually **elongated ridges** (median elongation 1.4–2.9, maxima up to 9.4) that wall off home regions (see the 4-player maps: ridges between the players, a mountain "ring" around the centre, snow only on a few peaks). Ours: 3–7 round blobs.
6. **Forests** cover 4–52 % of buildable land (median 18 %); several maps are nearly treeless (4–9 %) with the trees in dense patches, `sp05_the_forest` 52 %. Ours 32–43 % evenly scattered.
7. **Water features:** rivers/channels 2–4 nodes wide that cut across the land with a few land bridges (sp02, Summer Breeze, Crossroads), central lakes (Close Frontier, Death Valley, black hole), moats around the home regions, small islands off the coast as decoration.
8. **How the originals stay balanced:** the multiplayer maps by exact mirror symmetry (a mirror is an exact lattice symmetry, our 2/4-player layouts use a point reflection or both mirrors, equivalent); the skirmish maps by hand (not reproducible).

## Consequences for the generator (decision 0013, `docs/layout-design.md`)
- Shape variety is not limited by the symmetry for 2 and 4 players: any mirror/point-symmetric mask may use the whole square (corners included).
- For 3, 5, 6 players the lattice rotation needs a rotation-invariant playable area; the largest one in a square array is the **hexagon of lattice radius (size−1)/2** (74 % of the array), not the inscribed circle we use now (59 %): a hexagon with ragged bays, lakes, channels and mountain walls looks far less like a disc.
- Our metrics to match the originals' character: roughness ≥ 3, several land components allowed (islets) with the starts on one landmass, 1–5 lakes/channels, starts ≈ 8–15 nodes from the coast, mountains as ridges ≥ 30 % of the land with passes, trees in patches (10–30 %).

## Fairness of the originals, measured with our ruler (2026-11-29; `tools/s2m_fairness_survey.py`)
User: "the original maps are not very balanced. Make sure to push emphasis on that more than the original authors did." Same metrics for every map (`tools/s2m_fairness.py`): per player within R of the start (R = max(10, min(20·size/125, 55 % of the smallest start distance))): large and large+medium sites, trees, goods within 2R, **home land** (buildable nodes nearer to this start than to any other), start-to-coast distance, start-to-centre distance, land path to the neighbours and narrowest passage. Numbers in the table are the **imbalance in %** = (max − min)·100/max(max, 20) over the players (coast/centre/bottleneck in nodes); `imbalance` = largest of the percentage columns, `score` = 100 − 5·imbalance.

| map | pl | R | large | buildable | trees | coal | iron | gold | stone | fish | home | path | coast Δ | centre Δ | bottleneck min | imbalance % | score |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| MP_2P_Storm_Coast | 2 | 27 | 0 | 2 | 1 | 3 | 0 | 2 | 1 | 1 | 0 | 0 | 0 | 1 | 5 | 12 | 40 |
| MP_2P_Summer_Breeze | 2 | 32 | 3 | 1 | 0 | 3 | 4 | 0 | 0 | 0 | 1 | 0 | 0 | 1 | 3 | 4 | 81 |
| MP_4P_Close_Frontier | 4 | 21 | 6 | 9 | 6 | 2 | 6 | 8 | 8 | 16 | 2 | 2 | 0 | 1 | 9 | 16 | 18 |
| MP_4P_DeathValley | 4 | 17 | 6 | 9 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 2 | 1 | 9 | 57 |
| MP_4P_Fight | 4 | 12 | 3 | 6 | 8 | 7 | 15 | 0 | 0 | 1 | 3 | 7 | 0 | 1 | 9 | 15 | 26 |
| MP_4P_Fight2 | 4 | 12 | 3 | 4 | 0 | 0 | 0 | 2 | 0 | 0 | 1 | 0 | 0 | 1 | 11 | 4 | 80 |
| MP_4P_black_hole | 4 | 19 | 6 | 10 | 12 | 2 | 2 | 1 | 2 | 2 | 1 | 2 | 0 | 2 | 3 | 12 | 42 |
| MP_4P_crossroads | 4 | 17 | 10 | 7 | 0 | 1 | 0 | 8 | 0 | 2 | 5 | 2 | 1 | 1 | 5 | 10 | 52 |
| MP_6P_Paradise_Island | 6 | 38 | 37 | 26 | 33 | 34 | 43 | 25 | 26 | 7 | 18 | 11 | 3 | 10 | 5 | 87 | 0 |
| MP_6P_the_others | 6 | 19 | 27 | 29 | 28 | 11 | 7 | 54 | 54 | 44 | 25 | 11 | 3 | 8 | 5 | 54 | 0 |
| sp01_big_fish | 2 | 20 | 20 | 35 | 45 | 47 | 25 | 16 | 85 | 30 | 19 | 0 | 4 | 20 | 5 | 85 | 0 |
| sp02_the_river | 2 | 17 | 7 | 15 | 34 | 19 | 11 | 70 | 7 | 15 | 25 | 0 | 1 | 11 | 1 | 70 | 0 |
| sp03_blazing_sun | 2 | 20 | 31 | 17 | 41 | 10 | 43 | 9 | 67 | 29 | 13 | 0 | 3 | 2 | 5 | 67 | 0 |
| sp04_lavaland | 2 | 16 | 15 | 31 | 9 | 46 | 61 | 11 | 27 | 50 | 76 | 0 | 4 | 46 | 3 | 76 | 0 |
| sp05_the_forest | 2 | 18 | 46 | 57 | 48 | 23 | 41 | 88 | 52 | 38 | 84 | 0 | 8 | 54 | 5 | 88 | 0 |
| sp06_desert_eve | 2 | 20 | 19 | 37 | 87 | 46 | 15 | 0 | 75 | 3 | 29 | 0 | 4 | 20 | 3 | 100 | 0 |
| sp07_good_old_times | 2 | 20 | 25 | 12 | 61 | 17 | 26 | 49 | 60 | 32 | 43 | 0 | 4 | 15 | 5 | 61 | 0 |
| sp08_goldfever | 2 | 20 | 62 | 49 | 33 | 19 | 58 | 68 | 68 | 28 | 37 | 0 | 9 | 14 | 3 | 68 | 0 |
| sp10_rat_race | 2 | 18 | 29 | 20 | 26 | 23 | 30 | 58 | 47 | 30 | 6 | 0 | 1 | 9 | 3 | 58 | 0 |
| sp11_southshore_attack | 2 | 27 | 24 | 28 | 32 | 20 | 60 | 53 | 22 | 14 | 27 | 0 | 8 | 5 | 3 | 60 | 0 |
| tutorial03 | 2 | 12 | 25 | 22 | 60 | 40 | 32 | 40 | 100 | 33 | 62 | 0 | 1 | 23 | 11 | 100 | 0 |
| tutorial04 | 4 | 22 | 2 | 4 | 13 | 8 | 11 | 2 | 13 | 1 | 2 | 3 | 1 | 1 | 7 | 13 | 33 |

* **Shipped maps (22 with ≥ 2 starts): imbalance min 4 %, median 60 %, max 100 %.** The mirror-symmetric multiplayer maps are the best (4–16 % for 2/4 players: terrain is mirrored, but trees, goods and deposits are not exactly), the 6-player maps 54–87 %, the hand-made skirmish maps `sp01…sp11` 58–100 % (e.g. `sp06_desert_eve`: one player has no gold within 40 nodes, `sp04_lavaland`: 76 % difference in home land, `sp08_goldfever` 62 % in large sites). Start-to-centre distances differ by up to 54 nodes. Narrowest passage to the nearest opponent: 1–11 nodes (`MP_4P_DeathValley`: 1).
* **Ours:** every layout and player count that passes the gate has **0 % imbalance in everything built by construction** (trees, stones, ore, fish, home land, coast, centre, path) and **≤ 4 % in the large/buildable site counts** (the only residual: the game's site rule is not invariant under reflection/rotation). Samples (seed 3, continent preset, 2–6 players × 6 layouts): imbalance 0–4 %; the three unfair samples (3 players, fish 37–42 %) are **rejected by the gate and cannot be exported** ("Find a fair seed" skips them).
* Our gate (`SITE_TOL` 4 %, exact 0 for everything else, shuffled ore ≤ 20 %, passage ≥ 3 nodes, one land component) is therefore **15–25× stricter than the median shipped map** and at least as strict as the best shipped map on every metric.
