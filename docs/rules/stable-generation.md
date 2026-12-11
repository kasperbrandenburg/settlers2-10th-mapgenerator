# Rule: stable generation (ADR 0018) — what each slider governs
**Status 2026-12-10, algo v8. ✅ measured:** `python3 tools/s2m_stability.py [--layout L] [--seeds 1,2] [--step 20]` (one slider changed by a step; columns = similarity of the home land (player 1's land mass: same height + pattern), and of the object sets |A∩B|/|A∪B|, 100 = identical) and the Go regression test `TestStableGeneration` (`app/internal/gen/stable_test.go`).

## Dependency table (what moves when the slider moves)
| Slider(s) | governs | must not move |
|---|---|---|
| water, ruggedness, coast, channels/fords/lakes (layout shape), mountains, mountain size | land shape, mountains (a new mountain adds, sizes rescale) and everything on them | - (the world changes) |
| ore, ore_mixing, ore_variety, ore_central | ore only (amount = nested prefix of a fixed hash order per node; patches/types follow the mountains) | land, trees, rocks, animals (test) |
| stones | rock clumps: nested prefix (raising adds clumps) | everything else |
| trees, forest clumping, forest barrier | forest: thresholds of a fixed noise field (grows in place) | land, ore, rocks |
| animals | animal groups: nested prefix | everything else |
| fish, decoration | hash thresholds (nested) | everything else |
| start clearing | tree-free radius round the starts | land (Seafaring: fixed home-radius floor) |
| Seafaring: islands, island size, sea width, harbour spots, harbour distance | the neutral islands (own terrain field, merged by `max`), the pads | the home land (>= 98 % identical; re-rolling the islands 100 %) |

## Part re-rolls (`rolls`)
Groups `land, islands, harbors, ore, forest, stones, animals, decor`; the number is mixed into the stage seeds of the group (stage→group table `ROLL_GROUPS` in `s2m_gen5.py` = `RollGroups` in `config.go`). Tests: re-rolling ore leaves land, trees, rocks, animals untouched; forest leaves land, ore, rocks; rocks leave land, ore; animals/decor leave land, trees, rocks, ore; islands leave the home land.

## Measured (seed 1, 2 players 125, `free` preset, slider +20 (+40 for the seafaring ones), before → after)
| change | home land | rocks | trees | animals |
|---|---|---|---|---|
| island size (Seafaring) | **32 → 100 %** | 32 → 100 | 39 → 72 (islands' trees) | 33 → 65 |
| sea width (Seafaring) | 96 → 100 | 90 → 98 | 85 → 71 | 84 → 74 |
| start clearing (Seafaring, +40) | 49 → 100 | 100 | 93 | - |
| rocks +20 (nested) | 100 | 70 (all old rocks kept, about 1.5x as many) | 99 | 93 → 98 |
| trees +20 | 100 | 100 | 79 (all kept) | **46 → 68** (classic), 30 → 53 (seafaring) |
| ore +20, animals +20, fish, decoration | 100 | 100 | 100 | 100 (animals: 81, all kept) |
Raising ore/rocks/animals/fish/decoration/trees by 20 keeps **100 %** of the existing objects (test: >= 99 %).
