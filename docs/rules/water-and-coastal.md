# Rule: water and coastal flags

**Status:** ✅ **exact** — 0 mismatches on 408,825 cells of 24 shipped maps and on editor re-saves (including the sunken area of `rb08`).

## Rule
- **water (grid-state bit 2)** = elevation at the node's grid point (4x+2·(y&1), 4y) **< −100** (−100 = the file's `min_elevation`, sea level 0 but the flag threshold is −100).
- **coastal (bit 3)** = node is **not water** and **≥ 1 of its 6 hex neighbours is water**.
- The editor *draws* water from elevation, but its Statistics "Water" and the stored flag come from the **file's flag** on load (it recomputes flags only on SAVE) — so a generator must write consistent flags (`editor-behaviour.md`).

## Evidence
`tools/s2m_derive.py` check; `rb08_sink` experiment: lowering 100 cells below sea level changed visuals immediately but not the Statistics until re-save (2925 → 2991 water, +38 coastal exactly as the rule predicts). Statistics of generated `m1_seed1`: Water 7114 = our seaground count.

## Implemented / guarded
`s2m_derive.derive_water/derive_coastal` → used by `s2m_gen.py`; `python3 tools/s2m_derive.py map.s2m`; `run_checks.py`.

## Generator consequences
Coastal nodes get SAND pattern (not buildable); water nodes get SEA pattern. Fish only on water nodes within 2 of land.
