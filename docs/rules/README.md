# Rules — the hard-won facts, one file per rule

Each file has the same shape: **Status** · **Rule** · **Evidence** · **Implemented in** · **Guarded by** (check/ground truth) · **Open**.
Tags: ✅ verified by us against real files/editor output · 📖 third-party source, not independently verified · ❓ hypothesis/unknown.
If you learn something new, edit the rule file (and keep the evidence), then add an entry to [`../experiments/log.md`](../experiments/log.md).

| Rule file | What it pins down | Status | Implemented in | Guarded by |
|---|---|---|---|---|
| [`s2m-container.md`](s2m-container.md) | `.s2m` outer format: header, key, XOR keystream, LZSS, padding | ✅ exact | `tools/s2m_container.py` | `run_checks.py` container; editor accepts our files |
| [`payload-layout.md`](payload-layout.md) | Order and structure of the decoded payload (MapInfo … Ambients) | ✅ (25 % of sections opaque: animals) | `tools/s2m_layout.py`, `tools/s2m_gen.py` `write_map` | `run_checks.py` layout; editor Statistics |
| [`coordinates-and-hex-grid.md`](coordinates-and-hex-grid.md) | Logic nodes vs Fine coords, hex neighbours, odd-row shift, **editor y-flip**, mirror formula | ✅ | `tools/s2m_derive.py`, `s2m_gen.py` | derive check (0 mismatches / 408,825 cells) |
| [`water-and-coastal.md`](water-and-coastal.md) | Water and coastal flags | ✅ exact | `s2m_derive.py` | `run_checks.py` derive |
| [`grid-state-flags.md`](grid-state-flags.md) | All bits of the grid-state layer, which we derive and which we approximate | ✅ partly; ❓ blocked/height-blocked/continents | `s2m_gen.py` `flags_for`, `build_continents` | editor re-save diffs (`16` §16.7) |
| [`building-sites.md`](building-sites.md) | Large/medium/small/flag site model incl. y-flip and slope | ✅ footprint · ❓ exact slope limit | `tools/s2m_sites.py` | editor Statistics on 3 maps (see file) |
| [`start-positions.md`](start-positions.md) | Start storage, colours, placement/validation oracles | ✅ | `s2m_gen.py`, `s2m_patch.py` | user tests (`P1inWater`, P3/P4 colours) |
| [`deposits-resources-patterns.md`](deposits-resources-patterns.md) | Pattern ids, goods ids, tree types, deposit records, resource layer | ✅ ids from files; ❓ semantics of amounts | `s2m_gen.py` | Statistics match exactly (m1_seed1) |
| [`pattern-table.md`](pattern-table.md) | Properties of every pattern id seen in shipped maps | ✅ pure pattern properties | `s2m_gen.py` | survey of 24 maps |
| [`shipped-map-survey.md`](shipped-map-survey.md) | What real maps contain: resources, deposits, doodads, animals, templates | ✅ | `tools/s2m_survey.py` | files |
| [`lua-scripts.md`](lua-scripts.md) | Encrypted Lua scripts: per-file-name key, hooks, API, map-script naming | ✅ container; ❓ user-map loading | `s2m_container.py`, `s2m_lua.py` | 156 shipped scripts |
| [`harbours.md`](harbours.md) | Harbour pavement stamps, grid bit 12, Logical Editor oracle, what is derived by the game | ✅ files/editor, ❓ in-game | probe only | `s2m_harbor_survey.py`, `s2m_harbor_probe.py` |
| [`animals.md`](animals.md) | Animals block layout (244-byte records, deer/rabbit), shipped counts per start | ✅ editor round trip | (app) | `s2m_animal_survey.py` |
| [`ore-distribution.md`](ore-distribution.md) | How ore is arranged in shipped mountains: coherent patches, 1 ore per small mountain, 2–3 per large | ✅ | (app) | `s2m_ore_survey.py` |
| [`shipped-layout-survey.md`](shipped-layout-survey.md) | Layout of the 24 parseable shipped maps: shape metrics, symmetry (MP = mirror-x, sp = none), starts, ridges, forests | ✅ | (app) | `s2m_layout_survey.py` |
| [`hex-rotation.md`](hex-rotation.md) | 60° lattice rotation exact on nodes, not on the fine grid; C3/C6 N-player layouts, fine-grid interpolation | ✅ | (app) | `rot_test.go`, E-APP-5 |
| [`climate-families.md`](climate-families.md) | Terrain types: Standard/Mediterran/Desert/Lava — patterns, trees, stones, animals (from the game's own property scripts) | ✅ catalog; ❓ non-Standard untested | (app) | `properties_filterlist.ini`, `patterns.lua` |
| [`game-integration.md`](game-integration.md) | Where to put maps for the game, thumbnail, what the game writes | ✅ verified in play | `s2m_gen.py` | user play test E-M1-7 |
| [`editor-behaviour.md`](editor-behaviour.md) | What the editor recomputes/trusts, Statistics quirks, log file, free validation oracles | ✅ | — | experiments rb04–rb09, m1 |
| [`generator-constraints.md`](generator-constraints.md) | Rules *our generator* follows (symmetry, slope ≤ 900, plateaus, trees, ore, fairness) | ✅ implemented; playtest ❓ | `s2m_gen.py` `analyse()` | `_predicted.txt`, `run_checks.py --generated` |
| [`preview-bitmap.md`](preview-bitmap.md) | The 128×128 `.bmp` beside each map, orientation | ✅ | `s2m_gen.py` `render_bmp` | agreement with 3 shipped maps |
