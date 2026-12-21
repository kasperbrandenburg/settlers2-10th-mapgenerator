# Decisions (ADR-style)

One short file per decision: **Context · Decision · Consequences · Status**. Never delete a decision; mark it `superseded by NNNN`.
New decision → next number, add it to this table.

| # | Decision | Date | Status |
|---|---|---|---|
| [0001](0001-route-a-abandoned.md) | Route A (SWD import through the editor) abandoned | 2026-11-26 | accepted |
| [0002](0002-route-b-template-and-patch.md) | Route B: write `.s2m` ourselves by template-and-patch | 2026-11-26 | accepted (user) |
| [0003](0003-cross-platform-executable-go.md) | Cross-platform single executable; Go for the product, Python for research | 2026-11-26 | accepted (R1); Go recommended, language confirmation pending |
| [0004](0004-milestones-and-first-target.md) | Milestones M1–M5; first target 125×125, 2 players | 2026-11-26 | accepted (user) |
| [0005](0005-docs-and-memory-structure.md) | Documentation/memory structure (AGENTS.md, rules, experiments, decisions) | 2026-11-27 | accepted (user) |
| [0006](0006-site-model-and-slope-policy.md) | Generator keeps slopes ≤ 900/node instead of waiting for the exact slope rule | 2026-11-27 | accepted (coordinator) |
| [0007](0007-drop-manual-resave-step.md) | Manual editor open+save no longer required for slope-limited maps | 2026-11-27 | accepted |
| [0008](0008-m1-achieved-next-plan.md) | M1 achieved (game loads/plays our maps); proposed order M4a → M3 → M5, M2 on demand | 2026-11-27 | M1 accepted; order proposed |
| [0009](0009-licence-apache-2.md) | Licence: Apache-2.0 with NOTICE credit | 2026-11-27 | proposed (applied provisionally; confirm U8) |
| [0010](0010-test-automation-direction.md) | Test automation: offline oracle + Lua in-game spike + Windows-side Wine driver | 2026-11-27 | proposed (spikes need consent) |
| [0011](0011-app-stack-go-local-web-ui.md) | The app: Go single binary + embedded local web UI; standalone writer; deterministic oracle v5; fairness as hard constraint | 2026-11-27 | proposed (user may overrule shell) |
| [0013](0013-layout-engine.md) | Layout engine: node-level shape potential for all player counts (ragged continent, river land, archipelago, lake district, mountain borders) | 2026-11-29 | accepted |
| [0012](0012-n-player-rotational-layouts.md) | 3/5/6 players: C3/C6 rotations on the node lattice (5 = C6 with an empty sector), node-level elevation + barycentric fine grid | 2026-11-29 | accepted |
| [0014](0014-ore-patches.md) | Ore as coherent patches (1 ore per small mountain, 2–3 per large), `ore_mixing` slider, variety = rotation of patch types with exactly equal patches (algo v6) | 2026-12-05 | accepted |
| [0015](0015-rock-clumps.md) | Rocks as symmetric clumps (home budget ≥ 10 within R, extra clumps beside mountains), stones before trees | 2026-12-05 | accepted |
| [0016](0016-animals.md) | Animals: 244-byte records written and verified, symmetric groups beside forests, `animals` slider | 2026-12-05 | accepted |
| [0017](0017-harbours-seafaring.md) | Harbours + Seafaring mode (**proposal**, awaits in-game tests) | 2026-12-05 | proposed |
| [0018](0018-stable-generation.md) | Stable generation: per-stage hashed random streams, part re-rolls, nested sampling (algo v8) | 2026-12-10 | accepted |
| [0019](0019-free-layout.md) | Free layout for 2-3 players: asymmetric land, free start positions, access-balanced fairness; Mirrored (exact) kept (algo v11) | 2026-12 | accepted |
| [0020](0020-mountain-sliders.md) | Mountain sliders (amount, size, none = none) and mountains with ore on neutral islands (algo v12) | 2026-12 | accepted |
| [0021](0021-browser-ui-only.md) | Browser UI only; no native window shell (issue #4: decided against) | 2026-12-21 | accepted |
