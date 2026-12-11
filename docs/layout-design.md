# Layout shapes — design (2026-11-29)

Request (user): "research the original maps, and see if we can get a bit more variety into the map layout. They are a little too much of a circle. Still honor the fairness and our other rules." Evidence: [`rules/shipped-layout-survey.md`](rules/shipped-layout-survey.md). Decision: [`decisions/0013-layout-engine.md`](decisions/0013-layout-engine.md).

## 1. What is (im)possible — honest answers
| Player count | Symmetry group | Playable area | What is possible |
|---|---|---|---|
| 2 | point reflection (the shipped 2P maps use a *mirror*, same fairness) | **the whole square**, corners included | any shape: ragged continent, rivers, lakes, archipelago, walls; the "circle" is purely our base function |
| 4 | both mirrors (D2) | **the whole square** | same |
| 3, 6 (5 = 6 with an empty sector) | C3 / C6 lattice rotation | rotation-invariant subset of the square: the **hexagon of lattice radius (size−1)/2** (74 % of the array; we use the inscribed circle, 59 %, today) | any shape *inside the hexagon*; the outline can be a ragged hexagon with deep bays, lakes, channels, islands, ridges, **but the whole map is 3-/6-fold patterned by construction** (the group acts on the noise too). The array corners stay sea. Mirror groups (D3) would give snowflake-like instead of pinwheel patterns; not planned. |
Nothing in the editor's derived layers restricts the layout: flags, continents, sites are recomputed from elevation/patterns/objects.

## 2. Layout engine (new pipeline stage, node level for every player count)
`classic` (today's round island, kept bit-exact: goldens, algo v5) + new layouts that share one elevation builder:
1. **Geometry-agnostic fields** per node, all invariant under the symmetry group because they only use lattice distances: `rn` (domain radius: squircle of the fine coordinates for 2/4 players, lattice distance from the centre over `(size−1)/2 − 3` for the hexagon of 3/5/6 players), `d1`/`d2` (lattice distance to the nearest / second-nearest start, using all group images of the start), `dc` (distance to the centre set), Eisenstein distance for mountain bumps, symmetric noise (`canonical node` evaluation for reflections, group-averaged `sfbm` for rotations).
2. **Shape potential** `S` (land where `base·S + noise > 0`): domain-warped radius (coast roughness) minus bays; layout specific terms below.
3. **Elevation per node → slope limit on the node graph → barycentric interpolation to the fine grid** (the rotation machinery of decision 0012, now for every layout). Start plateaus, mountain bumps, sea border as before.
Layouts (first five): 
| Layout | Shape | Key sliders | Fairness by construction |
|---|---|---|---|
| **Ragged continent** | one large landmass filling the domain, coast warped by two noise octaves, deep bays | coast roughness | all terms from invariant fields |
| **River land** (divided) | ragged continent cut by 2–5-node channels along the Voronoi boundaries between players, **fords at the midpoint between every neighbouring pair** (+ noise fords) | channel width, ford width | channel/ford geometry from `d1`,`d2`,`d1+d2−sep` |
| **Archipelago** | one home island per player + central island + islets; optional causeways start→centre | islands, ford width (0 = pure island map, reachability gate skipped) | islands from `d1`, `dc`, symmetric noise |
| **Lake district** | ragged continent with a central lake + ponds in the sectors | lakes | lakes from `dc` and orbit images of one pond centre |
| **Mountain borders** | ragged continent; the Voronoi boundaries are **ridges** (height bump → rock/snow) with passes at the pair midpoints; ore on the ridges | ruggedness, mountains | ridge profile from `|d1−d2|`, passes from `d1+d2` |
Mountains become **chains of blobs** (ridges) for all layouts when `ridges` is set; ore regions follow the blobs (as now) plus the ridge midpoints for *Mountain borders*.

## 3. New controls
`layout` dropdown (+ `classic` = "Round island"); sliders `coast` (Smooth ↔ Ragged), `channels` (Narrow ↔ Wide), `fords` (Few/narrow ↔ Many/wide), `lakes` (None ↔ Big), `islands` (Few ↔ Many); the UI shows only the sliders that the chosen layout uses. Presets stay themes (Gold Rush, In the Woods, …) and combine with any layout; Gold Rush disables the central lake and relies on the centre of the layout.

## 4. Fairness and reachability additions (all layouts)
- Report per player: **home land** (buildable nodes nearer to this start than to any other = expansion area), **coast distance**, **path length** and **bottleneck width** (widest-path clearance, union-find over the clearance map) to every neighbouring start. Gate: starts on one land component (unless a pure island map), bottleneck width ≥ 3 nodes between neighbours, plus all existing equal-per-player metrics (6 %).
- Rules unchanged: sea border ≥ 3 nodes, slope ≤ 900, deposits ≥ 2 nodes from water, start = large site on the 1500 plateau with a tree-free ring, trees/doodads on meadow only.

## 5. Verification plan
Python oracle first (goldens per layout × player count), Go port byte-identical (arm64 + amd64), `symmetry_errors == 0` for every layout, survey metrics of our layouts vs the shipped ranges (IQ, roughness, components, lakes), editor loop `--validate` on each layout and 2/3/4/5/6 players.

## 6. Implementation status and what is exact (2026-11-29)
Implemented: layouts `ragged, river, archipelago, lakes, walls` (+ `classic`), sliders `coast, channels, fords, lakes, islands, ore_variety`, UI dropdown (the UI shows only the shape sliders of the chosen layout), fairness score and coloured deltas, shipped-vs-ours comparison. Python oracle `tools/s2m_gen5.py` = Go `app/internal/gen/layout.go` on 34 goldens.
**Exact by construction (all layouts, 2–6 players, tolerance 0.5 %):** terrain/elevation of land and coast, patterns, trees, stones, ore, fish, doodads (positions), home land, coast distance of the starts, centre distance, land path lengths to the neighbours (rank-wise; with 5 players the two players beside the empty sector have one neighbour fewer), narrowest passage. **Approximate:** large/medium site counts (≤ 4 %, residual of the game's non-invariant site rule); with `ore_variety` only the *nearest ore of a kind* (≤ 6 nodes, ADR 0014) — the ore totals within 2R stay exact (equal-size patches, rotation only inside mountains that lie wholly inside/outside every fairness disc); deep-sea floor near the array edge (not compared). **Per layout:** river — channels follow the Voronoi borders between the players, one ford at the midpoint of every neighbouring pair is guaranteed (the gate additionally requires a ≥ 3-node passage); archipelago — a causeway start→centre always exists (pure island maps are not offered: the maps have no harbours, ships cannot be used); lakes — the central lake is dropped when the Gold Rush centre is on; walls — ridges follow the borders, passes at the midpoints; ore on the ridge midpoints.
Rotational maps stay 3-/6-fold patterned (hexagon of radius (size−1)/2); the noise amplitude is doubled to compensate for the averaging over the rotations (IQ 0.35–0.46 for ragged 3–6 players vs 0.56 before).
Resource variety: see log E-APP-6; since algo v6 (ADR 0014) the slots are the ore patches of a mountain and their types rotate per player; Gold Rush central gold, fish and shared resources stay mirrored.

## 7. Seafaring (2026-12-09, ADR 0017)
One shared home land (archipelago shape + bridge), neutral islands as mirrored/rotated sets, gap >= 6 water nodes, deep connected sea, pavement-stamp harbour spots (home options gated: exact by symmetry; islands: outcomes reported only). Exact vs approximate: terrain, islands, spots, resources = exact by construction; the editor's choice of the position node (centre vs NE) = open. Details `rules/harbours.md`.
