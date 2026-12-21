# Free layout: asymmetric land, free start positions, access-balanced fairness (algorithm v11)

Status: ✅ implemented in the oracle (`tools/s2m_gen5.py`, block "free layout") and in Go (`app/internal/gen/free.go`), byte-identical on the golden configs; ✅ gate and metrics measured; ✅ editor-checked (see the pull request); ❓ in-game: play-test set prepared, not played yet. Issue #28; the first attempt (symmetric terrain blended with independent noise, PR #30 draft) was rejected by the owner: "the land layout is still way too mirrored, and start positions dont have to be across from each other, they dont have to have the same resources available".

## What it is
For **2 and 3 players on the "Ragged continent" layout with Land shape = Free** (the default) the map is no copy of itself:
- **Terrain** from an ordinary asymmetric process: a union of 2-3 off-centre, sheared, differently sized rounded squares, warped by noise (bays, peninsulas), lakes, scattered mountain chains. The share of land is exactly what the **Water** slider asks for (land = 70 - water/2 per cent, a quantile of the land-value field, so it does not depend on the seed): about 64 % at Water 20, 52 % at 45, 37 % at 75 (after mountains and start plateaus).
- **Start positions** (#32, algorithm v12) are searched on the finished base land: a pool of 56 hash-ranked candidates with a dry flat disc round them; every feasible set (pairwise air distance between 20+40·sd/100 and 40+100·sd/100 nodes on 125x125, 85 % of the lower bound for 3 players; connected by land, land path <= 2·air+12) is scored by its **smallest pairwise land path**, and the set whose score is nearest the wanted path (30+110·sd/100 nodes) is drawn by hash among the near-best (within 4 nodes). **Start distance default = far (100): the starts end up near the opposite ends of the land** (measured, 20 seeds, 125x125: 2 players 74-119 nodes apart, always >= 59 % of the longest land path; 3 players 52-65 nodes apart, the minimum pairwise distance is maximised); close (0) gives about 30 nodes. A land without a feasible set is redrawn. Then an identical flat start plateau is carved. They are never opposite by rule, but far starts are mostly at different ends of the land.
- **Mountains**: half of the chains lie 20-36 nodes from a start (every player gets some, random angles), the rest anywhere inland; nobody owns them, the ore types are assigned over all of them (the mountain size/count tuning is issue #29 and does not touch the balance code).
- **Content** with the normal pickers (rocks and animals per nearest start, trees, fish, harbour pads); **ore** then goes through the balancer.
- Not free (still exact mirror/rotation copies, unchanged): river, archipelago, lakes, walls, round island, Seafaring, and 4-6 players. **Land shape = Mirrored (exact)** reproduces the v10 maps of every layout byte for byte (pinned golden configs).
- The *Contested centre* slider has no effect in the free layout (the balancer places the gold).

## The access model (what is balanced)
"Equal opportunity, not equal outcome." For every player the generator measures, with **path distances** over passable land (not hex distance):
- **reach**: distance to the nearest patch of a type that is *owned* (at least as near to him as to any opponent) - types coal, iron, gold, granite, rocks (stone deposits), fish, animals, trees, coast;
- **amount** within 25 / 40 / 60 path nodes, and the number of **contested** patches (an opponent reaches them within 6 nodes of the owner);
- **value** (0-1000) = weighted saturating sum of what lies within 40 path nodes: per type `sat = e / (e + 2*half)` with `e` = twice the patch nodes (a contested patch counts half, one the opponent reaches clearly first not at all), weights gold 3, iron 2, coal 2, granite / rocks / fish / animals / trees 1, half-saturation amounts coal 25, iron 15, gold 14, granite 10, rocks 14, fish 25, animals 8, trees 60 (documented in `AccessModel()` and shown in the UI).

**Hard gates** (a map that fails them after 48 draws of the land is reported "not balanced", cannot be exported, and "Find a fair seed" skips it):
1. every player owns coal and iron within 45 nodes, gold and granite within 50, rocks within 32, trees within 14, the coast within 40, and animals within 40 *or* fish within 45;
2. the value of what each player can use differs by at most 10 % ("Resource variety" 0) ... 22 % ("Resource variety" 100), default 16 %;
3. the start plateau is identical: large building sites within 10 nodes of a start differ by at most 6 %, large sites within R by at most 25 %;
4. start sites are large, one land mass, a land path to the neighbours (passage >= 3), home harbour pads (if any) within 45 path nodes of every start, pad rooms as in every layout, and the usual minimum numbers of rocks / animals / building sites near every start.
**Reported, not gated**: contested patches, nearest distances, mirror similarity (chance-corrected kappa of land and mountains between the map and its point reflection / rotation: 100 = copy, about 0 = unrelated; trees = share of trees whose image carries a tree), balance score = 100 - 2 x value spread in per cent.

## The balancer
Deterministic, integer, hash priorities (`balance` stream, part of the ore re-roll group): while a gate fails - **retype** the nearest patch that is the player's own to the missing ore type (never the last patch of a type), else **start a new patch** (up to 14 nodes) on the nearest free rock nodes in his reach, for a value gap **grow** a patch of the poorer player's scarcest ore (up to 10 rock nodes) or **thin** the richer player's most saturated ore (6 nodes, never his nearest). Ore only, 60 steps; if it still fails the land is drawn again (`_try`: the land stages `freeland`, `starts`, `blobs`, `detail`, ... are re-seeded), up to 48 times; the first passing draw wins, otherwise the draw with the fewest problems is returned.

## Controls
Land shape (Free / Mirrored exact), Start distance, Resource variety (only shown for 2-3 players on Ragged continent; Water honoured as land share). UI: per-player access table (reach, amount within 40, value, limits), balance score, mirror similarity, contested patches.

## Measured (Go, 125x125, 30 seeds x presets)
| | 2 players | 3 players |
|---|---|---|
| balanced maps | 30/30 in every variant, 29/30 at size 101 | 26-30/30; Water 75: 27/30, size 101: 22/30 |
| draws needed (mean) | 2.3 | 5.7 (up to 16 at Water 75) |
| time per map (mean / max) | 0.11 s / 0.5 s (size 171: 0.22 s / 0.8 s) | 0.3 s / 1.7 s (3 players) |
| mirror similarity (kappa) land / mountains | 41 / 5 | 26 / 2 |
(for comparison the first attempt had 87-95 % raw land agreement; the Python oracle needs about 6 s per 2-player map.) Known limits: 3-player maps on small sizes (101) and very high water are often rejected; ore totals are what the mountains offer (the balancer only moves ore); the landmass is one connected piece by construction (separate islands are not generated in the free layout).

## Stable generation
Part re-rolls of ore / forests / rocks / animals / decoration keep the land in about 95 % of the cases (the land is re-drawn only when the changed content makes an earlier draw fail the gate); the `land` roll changes the land and the starts. Raising a density slider keeps existing objects only where no balancer step is needed.

## Tests
`TestFreeLayoutGates`, `TestFreeDeterministicAndSliders`, `TestFreeStableGeneration` (Go), goldens (4 free configs + the ragged 2/3-player configs pinned with Land shape 0 to their v10 hashes), the v10 goldens of every other layout.
