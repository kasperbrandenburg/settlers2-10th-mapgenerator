# Rule: what our generator does (design constraints, all implemented in `tools/s2m_gen.py`)

**Status:** ✅ implemented and statistically verified in the editor for m1_seed1 (counts); ❓ playability not yet tested in-game (m1v3 test pending).
Design background and alternatives: [`../06-design-options-and-recommendation.md`](../06-design-options-and-recommendation.md), M1 design [`../17-m1-generator.md`](../17-m1-generator.md).

1. **Size/players:** 125×125, 2 players (user requirement R6). Template = shipped `sp01_big_fish.s2m` (neutral player settings); no template terrain survives.
2. **Point symmetry:** elevation, patterns, trees, ore and fish are generated for one half and mirrored: node (x,y) ↔ (124−x−(y&1), 124−y); fine (X,Y) ↔ (496−X, 496−Y). Checked by `run_checks.py --generated` (point-symmetric elevation). The *site footprint* is not point-symmetric, so P1/P2 large-site counts differ by ~0.5–1 %.
3. **Terrain:** radial island falloff + fbm noise coast, noisy land relief, two mountain blobs per player (mirrored), start plateaus at height 1500 (flat radius 7.5 nodes, blended to 14), sea floor ≥ −9000.
4. **Slope limit:** after building the height field, `limit_slope()` enforces node-to-node |Δh| ≤ **900** (editor demotes sites at ~1150), canonical and symmetric. Therefore every buildable node can be a large site. Peaks are slightly cut.
5. **Patterns:** water → seaground; coastal or z < 260 → sand; z > 4800 → rock (mining); else meadow variants by noise; copy canonical half to the mirror.
6. **Trees:** only on buildable, non-coastal nodes, ≥ 11 nodes from any start, fbm-clustered; mirrored; tree nodes are not building sites.
7. **Ore:** only on mining (rock) nodes near the player's mountains (coal 42 %, iron 20 %, gold 10 %, stone 28 %), mirrored to P2; fish on water near coast.
8. **Flags/continents:** water/coastal exact, mining/for_building pattern-based, height-blocked approximated, continents computed from our own flags; the editor fixes them on SAVE.
9. **Validation report** (`<name>_predicted.txt`): predicted editor Statistics; max slope; per start: node large, radius-2 large, ≥150 large within 20, ore nearby, equal large counts (≤3 %). Any failure is listed under `PROBLEMS`.
10. **Determinism:** pure-Python seeded integer hash noise (`_h32`), no OS RNG; same seed ⇒ same file (map id derived from the seed). To be preserved in the Go port (R1d).

## v4 additions (2026-11-27, E-M4a-1 pending the user's test)
- **Presets** `islands | continent | highlands` (`PRESETS`): land radius/height, coast noise, mountain count (2–5) and size, tree density, doodad and fish density, ore fill.
- **Mountains:** random centres per seed 17–30 nodes from the P1 start (14 ≤ x ≤ 54, 14 ≤ y ≤ 110, ≥ 14 apart), mirrored for P2. Rock ladder by height: rocky earth (> 3600) → rock big/rock/rock small (> 4800) → snow (> 8400); all mining except snow (`pattern-table.md`).
- **Ore:** per mountain a dominant good (rotating mixes coal/iron/stone/gold), proportions 40/26/20/14 % by **quantile split of a cluster noise**, so every mountain has all four; mirrored; fish on coastal water. Validation: ≥ 250 ore nodes within 40 nodes of each start (islands seed 4 fails: 161).
- **Forests:** clustered (noise threshold per preset) with clearings, none within 11 nodes of a start; species zone noise: fir (FirA/FirB), broadleaf (BroadLeafA/B/C), birch (BirchA/B/C) — 8 tree types.
- **Doodads:** ~1000 non-blocking ground doodads (7 types from `tutorial01`, weights = counts) on meadow patches outside trees, written by reusing the template's first record (type, uuid u64 at +28, fine x,y at +48) — ✅ **the editor reads them correctly: all 7 type counts equal the Statistics (E-M4a-1 result 1)**; game test pending; `--no-doodads` is the fallback.
- **Sea border:** `h ≤ 150·(d_edge − 16)` guarantees water at the lattice edge (land touching the border broke point symmetry through the slope limiter's out-of-lattice fine points 497–500).
- Not done: animals (opaque block; shipped maps have 7–25 KB), blocking doodads/rocks, other climates, harbour logic.

## Sizes (E-M3-1, 2026-11-27)
`python3 tools/s2m_gen.py TEMPLATE OUT --size N …` (`configure(N)`): feature sizes scale with N/125; P1 start at x = 28/125·N, row N/2 (even); **template = a shipped map of exactly that size with ≥ 2 starts** (170: `MP_2P_Storm_Coast`/`sp11_southshore_attack`, 200: `MP_2P_Summer_Breeze`, 125: `sp01_big_fish`, …; only the start array and headers are reused). **Even sizes have no exact lattice point symmetry** (the reflection of an even row falls half a node off the odd rows): terrain/elevation are reflected exactly in the fine grid, per-node layers (patterns, trees, ore, doodads) use `x' = W−1−x` ⇒ P1/P2 are balanced to ≈ 1 % but not bit-symmetric. Verified in the editor: 125 (3 presets) and 170 (1 map) PASS incl. Validate Map.

## Ideas not done yet
More symmetric layouts (rotational for 3–4 players), bigger sizes (M3), exact height-blocked/continents (M2), animals, forests with real tree types per climate, harbours/islands logic, an HQ-reachability graph check (continents of start nodes equal).
