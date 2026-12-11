# Rule: how the editor (S2DNGEditor 1.0.0.1, GOG build 11757, Wine 6.0.2) behaves — and free validation oracles

**Status:** ✅ unless tagged.

## Load / save
- **Open** accepts only `rc00` `.s2m` (file type "Maps Settlers II DNG"). The filter "Settlers II maps" does **not** import `.swd/.wld` in this build: it crashes with `FCC mismatch 31565f44 != 30306372` (Route A dead).
- On **load** the editor reads the stored **water flag, patterns, deposits** as written; **site counts are recomputed** from stored flags + elevation; stored grid-state flags are **not** rewritten on load.
- On **save** it **recomputes grid-state flags and continents** and writes exploration struct version 1, a fresh map id, and its own preview. Other sections are byte-identical to what it loaded. ⇒ open + *Save as* is our free exactifier. **Since E-M1-7 our generator output is already byte-identical to the editor's re-save (except the map id) for slope-limited maps, so this step is optional** (`tools/s2m_diff.py A B`).
- It tolerates steep spikes and partly submerged areas without error (no hard slope validation on load).
- Statistics percentages are **truncated**, not rounded. Statistics height range = the **fine-grid** min..max. Statistics "Save to File" writes plain text (headers `---------------------`; objects and patterns only; the user's file was named `.png` but is text).

## Oracles we can use without the game running
| Oracle | How | Gives |
|---|---|---|
| Tools ▸ Statistics | sites large/medium/small, Water, deposits, goods, patterns, height range | ground truth for site rule, flags, counts |
| View ▸ Construction Site View (+ Logical Grid) | castle/house/flag per node (zoom until icons show) | per-node site truth |
| View ▸ Blocked height, Resources, Start positions, Minimap | visual flags | height-blocked ground truth |
| Edit Mode start placement | refuses invalid nodes | start validity |
| Tools ▸ Map Validation | "errors only" report | structural errors (did not flag red P2) |
| Go to ▸ Player N (top-level menu, next to Tools) | jumps to the start pin | navigation without coordinates |
| Game log `~/Documents/S2/dumps/Logfile_0.txt` | load failures | **read it first** when something crashes |

Menu bar: File, Edit, View, Edit Mode, Tools, Go to, Help. View menu: Toolbar, Status Bar, Object list | Start positions, Ambient sounds, Blocked height, Resources, Construction Site View, Minimap | Logical Grid (Ctrl+G), Fine grid | Deposits, Doodads, Animals | Ghost object | Fog. New-map sizes: 80, 125, 170, 200, 255. Max 6 players. Status bar coordinates: Logic or Fine (default).

## Tools ▸ Validate Map — what it really checks ✅ (E-AUTO-4, 2026-11-27)
Dialog *Map Validation*: a list view, a **Validate** button and the check box **"Only indicate errors, do not fix"** (we always tick it; fixing would change the map). Result = the list rows `x | y | object name` (fine coordinates, one row per fine cell of the deposit footprint, ≈ 16 rows per bad deposit; **empty list = no errors**). Strings in the editor: `invalid land movement position`, `invalid deposit position (GridState: %s)`, `under water`; the manual says only "errors made during map creation are displayed and can be fixed".
**Measured on 13 deliberately broken probes + 6 baselines** (probe maps = our islands map with one defect, `tools/s2m_validate_probes.py`; each run with `s2m_editor_check.py --validate-only`):
| Defect | Validator |
|---|---|
| **tree on water** (20) | ✅ caught (320 rows = 20 × 16) |
| **tree on rock / mining** (20) | ✅ caught (all) |
| **tree on snow (blocked)** (2) | ✅ caught |
| **tree on coastal sand** | ✅ caught (≈ 11 of 15 flagged; sand away from water: **not** flagged) |
| tree on coastal *meadow* (valid buildable) | not flagged (our 170 map has two, 0 items) |
| start position on water · on a tree · on rock | ❌ **not caught** |
| start on an isolated island (unreachable from the other start) | ❌ not caught |
| land touching the map border | ❌ not caught |
| non-blocking doodads on water / rock | ❌ not caught |
| zero ore on the whole map | ❌ not caught |
Baselines: our `m1v3_seed1`, `m1v4_continent_s2`, `vp_00_control`, `MP_4P_Fight` (shipped) → 0 items; **shipped `sp01_big_fish` → 2 bad deposits (CypressA/OliveA) and `sp08_goldfever` → ≈ 2 (BroadLeaf, stone resources) — Blue Byte's own maps are not error-free**, so "no errors" is not required for a map to be playable.
**Deposit footprint (E-APP-2) ✅:** the `under water` check is per **fine-grid cell of the deposit's footprint** (≈ the fine position, +0…3 units in x and y), not per node: a tree on a dry node whose footprint cell had elevation −103 (< −100) was listed. Keep deposits ≥ 6 fine units away from any cell below −100 (`dry()` in `s2m_gen5.py`).

**Value:** it is an *independent, free, in-editor consistency check for deposit positions vs the grid-state/pattern layer*; it is blind to start positions, doodads, ore, reachability and balance (our own validator, `s2m_gen.analyse`, covers those). It paid off once: on the first 170×170 map it listed 27 trees on rock — a real generator bug (mirror not an involution for even sizes) that our own model had missed; the offline check `deposits on water/mining/blocked/coastal-sand` now mirrors the rule. Use `--validate` in the editor loop for every new size/preset (≈ 15 s); not part of `run_checks.py` (needs a free desktop).

## Unattended use (E-AUTO-3)
The editor can be started with a map path (`S2DNGEditor.exe "C:\…\map.s2m"`) and driven by a Win32 helper in the same prefix: `tools/s2m_editor_check.py MAP` (Statistics panel values, Save to File, Save as, comparison). Ids of all menu commands: `../test-automation.md` §4c. The Statistics panel edits are listed in reverse order to their labels (small, medium, large).

## Environment issues
Keyboard/mouse input under Wine: caused by **Retina mode** — turn it off in the Wineskin wrapper. The map generator dialog exists in the editor but has not been run yet.

**Unattended runs need an awake display (E-APP-4):** with the display asleep the editor's `GraphicDevice` fails (`Adaptercount : 0`) and the driver times out waiting for the window; check `system_profiler SPDisplaysDataType | grep Asleep` before blaming the map.
