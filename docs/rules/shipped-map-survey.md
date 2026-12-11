# Survey of the 34 shipped maps (what "real" maps contain) — `python3 tools/s2m_survey.py`

**Status:** ✅ read from files. 24 parse; the 10 `campaign*` maps (triggers) don't. Land % = non-water nodes.

| Map | Size | Players | Land | Goods (nodes) | Deposits | Non-blocking / blocking doodads | Animals block |
|---|---|---|---|---|---|---|---|
| tutorial01–03 | 80 | 1–2 | 54 % | coal 87–108, iron 48–66, gold 22, stone 21–23, fish 550–561 | 746–771 | ~1400 / 40 | 1.7–6.2 KB |
| MP_4P_Fight / Fight2 | 80 | 4 | 42–51 % | coal 120–192, fish 306–562 | 136–180 | 546–1653 / 56–96 | 14–24 KB |
| sp04_lavaland | 105 | 2 | 58 % | coal 741, iron 325, gold 195, stone 67 | 329 | 1499 / 328 | 19 KB |
| sp02_the_river | 110 | 2 | 51 % | coal 429, iron 100, gold 228, stone 144 | 1287 | 1406 / 118 | 25 KB |
| MP_4P_DeathValley, crossroads | 110 | 4 | 67–70 % | coal 1165–1550, iron 506–586, gold 274–282 | 860–1361 | 3133–7427 / 197–264 | **0.04 KB (DeathValley: empty)**, 14 KB |
| sp05_the_forest | 115 | 2 | 57 % | coal 559, iron 146, gold 239, stone 96 | **2781** | 2637 / 98 | 27 KB |
| sp10_rat_race | 115 | 2 | 65 % | coal 896, fish 1097 | 619 | 2516 / 437 | 8 KB |
| MP_4P_black_hole / MP_6P_the_others | 120 | 4 / 6 | 74–75 % | coal 1411–2060 | 693–909 | 3956–4341 / 108–539 | 10–32 KB |
| sp01_big_fish, sp03, sp06, sp07, sp08 | 125 | 2 | 44–63 % | coal 333–919, iron 114–262, gold 120–332, stone 69–197, fish 840–1497 | 537–1680 | 1722–3455 / 108–416 | 7–24 KB |
| MP_4P_Close_Frontier | 135 | 4 | 67 % | coal 2379, iron 1127 | 1726 | 15316 / 241 | 19 KB |
| tutorial04 | 150 | 4 | 50 % | coal 522, iron 767, gold 784, stone 617, fish 2605 (+116 of an unknown good) | 1528 | 21057 / 363 | 16 KB |
| MP_2P_Storm_Coast, sp11 | 170 | 2 | 60–64 % | coal 1527–1720, iron 605–647, gold 633–697, stone 335–534 | 3212–3444 | 19–24 K / 825–867 | 64–75 KB |
| MP_2P_Summer_Breeze | 200 | 2 | 52 % | coal 2416, iron 1088, gold 880, stone 1103, fish 2973 | 3028 | 19466 / 2232 | 134 KB |
| MP_6P_Paradise_Island | 240 | 6 | 44 % | coal 4543, iron 1579, gold 1256, stone 1069, fish 4366 | 2563 | 26426 / 1906 | 197 KB |

## What this tells us
- **Resources (2P 125×125, nodes):** coal 333–919, iron 114–262, gold 120–332, stone 69–197, fish 840–1497 — **≈ 1,300–2,200 goods nodes** in total. Our v3 maps had ~550 (coal 186–202, iron ≈ 90, gold ≈ 45, stone ≈ 125, fish ≈ 105), i.e. **2–4× too little of everything**; v4 raises ore to 450–1,100 nodes per map depending on preset (still below shipped for islands). Ore lies on mining patterns only; amount is always 7.
- **Deposits:** 540–1700 on 125² maps (forest maps up to 2800); tree/stone-resource types vary (`0xE8CF2E76/77`, `0x1DAB7FD0–5` etc. in desert/lava climates; tutorial set: Fir, BroadLeaf, Birch, Alder-like ids).
- **Doodads:** thousands of **non-blocking** ground doodads (grass, flowers, stones, shells), few **blocking** doodads (rocks, signs; they set grid bit 10, `building-sites.md`). We wrote none in v3 and 700–1100 in v4.
- **Animals/respawn block:** 7–25 KB on 2P 125² maps (hundreds of animals); layout opaque to us; the empty form (44 B) exists (`MP_4P_DeathValley`).
- **Templates:** all MP maps have **neutral player settings** (types 0, colours 0..7, free teams) — identical in the 2/4/6-player maps of sizes 80–240 (`rules/payload-layout.md`). The player settings are therefore *not* what ties a template to a player count; only the start array does.
