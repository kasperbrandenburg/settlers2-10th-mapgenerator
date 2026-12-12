# tools/ — Python research tools (standard library only)

All tools are read-only on their inputs and write only where told. Python 3. **Test status:** run `python3 tools/run_checks.py --generated ~/Documents/s2-experiments/m1` (needs the local game folder; see `docs/data-layout.md`). Last run 2026-11-27: container PASS (34 maps × 2 round trips), layout 24/34 tile (the 10 campaign/demo maps don't parse — expected), derive PASS (0 mismatches), generated `m1v3_seed1..3` PASS (water/coastal consistent, point-symmetric, slope ≤ 900).

| Tool | Does | Input → output | Status |
|---|---|---|---|
| `s2m_container.py` | Decode/encode the `rc00` container (`decode()`, `encode()`); CLI prints header, optional payload dump; `--selftest` round trip | `.s2m` → header/payload | ✅ exact, editor accepts encoder output |
| `s2m_layout.py` | Parse the decoded payload into sections/offsets (`Layout`) | payload → sections, `lay.i[...]` offsets | ✅ 24 of 34 shipped maps tile exactly |
| `s2m_derive.py` | Exact water/coastal rules, hex `neighbours()`, checker vs stored flags | `.s2m` → mismatch counts | ✅ 0 mismatches / 408,825 cells |
| `s2m_sites.py` | Building-site model: footprint + slope threshold (`predict()`, CLI prints large/medium/small) | `.s2m` → counts | ✅ footprint; ❓ slope (~1150) |
| `s2m_gen.py` | **M1/M4a generator**: seeded symmetric 125×125 2-player map from a shipped 125×125 template (presets islands/continent/highlands, ore/forest/doodads); writes `.s2m`, `.bmp`, `_predicted.txt` | template + seed → map | ✅ editor opens; output equals editor re-save except map id |
| `s2m_survey.py` | Survey of shipped maps: size, players, goods, deposits, doodads, animals bytes | maps dir → table | ✅ |
| `s2m_compare_stats.py` | Predicted-vs-observed: diff of an `.s2m` against the editor's Statistics text (doodads/deposits/goods/patterns) + our sites/water/height | map + stats txt → OK/BAD rows, exit code | ✅ matches the 3 v4 files |
| `s2m_logcheck.py` | Reads `~/Documents/S2/dumps/Logfile_N.txt`, lists sessions and error lines | logs → report, exit code | ✅ |
| `s2m_lua.py` | Encode/decode the game's encrypted Lua scripts (key depends on file name) | `.lua` ↔ plain | ✅ round trip on shipped scripts; loading for user maps untested |
| `s2m_validate_probes.py` | Builds one-defect broken test maps to probe what Tools ▸ Validate Map catches (E-AUTO-4) | template + outdir → `vp_*.s2m` (never commit) | ✅ |
| `s2m_editor_check.py` | **One-command unattended editor verdict** for a map (open, Statistics panel values, Save to File, Save as, compare with prediction and re-save; `--validate` adds Tools ▸ Validate Map with 'do not fix', `--validate-only` just that) | `.s2m` under ~/Documents → PASS/FAIL, artefacts in `auto/check-*` | ✅ PASS on 3 v4 maps; needs the driver exe + automation wrapper; opens a window for ~25 s |
| `winedriver/` | Go (windows/386, Go 1.20.x) Win32 helper run inside the Wine prefix: windows/children, WM_COMMAND, click, settext, read, steps | built to `auto/s2winedriver.exe` | ✅ |
| `s2m_wine.py` | `run` the game/editor exe, or `drive` the editor with the Win32 driver, inside the AUTOMATION copy of the wrapper. Run the game/editor exe inside the AUTOMATION copy of the wrapper (`~/Games-automation/…`), refuses if any other wine process exists, hard timeout, kills only its own prefix; copies the new game log | `run -- <exe args>` → `auto/<run>/` | ✅ launches the game (intrusive: fullscreen window); only when the user is away |
| `s2m_probe.py` | Builds probe maps (flat island with isolated features): `build` = probe1, `--probe2` = probe2 with player pins | template → probe `.s2m` | ✅ used in E-M1-4/5 |
| `s2m_patch.py` | Template-and-patch copies (rename, new id, elevation bump, pattern rect, move start) — made `rb00`–`rb09` | `.s2m` → patched `.s2m` | ✅ |
| `s2m_diff.py` | Section diff + per-bit grid-state mismatch counts between two maps (ours vs editor re-save) | two `.s2m` → report | ✅ |
| `icons/make_icons.py` | Generates the app icons (PNG, `.ico`, `.icns`, web favicon/logo) from `assets/icons/*.svg` with the standard library; `--check` verifies the committed files | SVG → icons | ✅ |
| `release/check_pe_resources.py` | Checks that a Windows exe carries the icon and the version information | exe → OK/FAILED | ✅ |
| `run_checks.py` | Regression checks of all verified rules against local maps | maps dir → PASS/FAIL | ✅ |
| `swd_inspect.py` | Read-only inspector of `.SWD/.WLD` (1996 format) | `.swd` → summary | ✅ (Route A dead; reference only) |
| `swd_variant.py` | Minimal SWD variants for the import-crash bisection | `.swd` → `.swd` | ✅ (historic) |

Conventions: keep algorithms integer/hash based (no OS RNG, no float order dependence beyond what is documented) so a Go port can reproduce them byte for byte; add a check to `run_checks.py` when a new rule becomes verified; never write into the game folder.

- `s2m_posedit.py` - harbour positions of the continent records: `list`, `strip` / `roundtrip` (controls), `copy OURS EDITOR_RESAVE OUT` (bake the positions the editor computed into our map), `set_positions`, `rename`. Research tool; maps derived from shipped files stay out of git.
- `s2m_harbor_probe.py` - harbour research probes (h2/h3 kits), superseded by the `seafaring` layout of `s2m_gen5.py`; keeps the position writer and the validators.
- `s2m_stability.py` - stable-generation measurement (ADR 0018): one slider changed by a step, similarity of land and object layers per slider.
