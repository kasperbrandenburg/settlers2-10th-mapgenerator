# 0020 Mountain sliders and island mountains (algorithm v12)

Status: accepted 2026-12 (issue #29).

**Context.** The owner: "the mountain slider doesn't do much ... selecting small mountains and lots of small mountains doesn't really produce a lot of small mountain ... islands rarely have mountain, they should have mountain (with resources)". Measured: regions merged, the smallest possible mountain was 40+ nodes, the base terrain made rock by itself, and no neutral island had ore.

**Decision.** Mountains = number of chains per start (0-10), Mountain size = hump radius (small humps from 3 nodes), chain spacing from the radii so regions do not merge, a soft cap of the base terrain below the rock height so "none" is none, shared helpers for all four generators; the free layout's mountain stage stays a separate function and its balancer only requires ore types that exist on the map; every neutral island of the layout engine gets a mountain with an ore region (steeper slope limit on the island field; the Seafaring home mountains keep their v11 count and spacing, the other layouts' default humps are calibrated so the main land keeps at least its v11 mountain area).

**Consequences.** Algorithm v12: every map changes (mountains, terrain top), earlier seeds are not reproducible; the "Mirrored (exact) = v10 hashes" pins are gone (the mirrored mode stays exact, its goldens are v12 hashes). Details and measurements: `docs/rules/mountains.md`.
