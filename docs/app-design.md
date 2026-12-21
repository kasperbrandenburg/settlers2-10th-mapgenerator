# The app — design (kick-off 2026-11-27)

User brief (verbatim intent): a **cross-platform executable with a GUI**: sliders for every parameter (*little ↔ a lot*, *min ↔ max*), a **live map preview**, adjustable mountains, animals, ore deposits, stones, trees, water, **terrain type**, **themed maps** ("Gold Rush": all gold in the middle; "In the Woods": forest so dense that clearing it is the obstacle), and **always fair for every player** ("if one player has gold and the others don't, the game is already decided"). It does **not** replace the built-in editor; it creates good, stable, playable maps that can be tweaked afterwards in the original editor. Decision record: [`decisions/0011-app-stack-go-local-web-ui.md`](decisions/0011-app-stack-go-local-web-ui.md).

## 1. Stack decision
Hard requirements: one self-contained executable per OS (Windows, macOS, Linux), sliders + canvas preview, cross-compilable from one machine, no runtime for the user to install, deterministic generation (R1/R1d), optional later CLI/headless use.

| Option | Single exe | Cross-compile from the Mac | UI quality for sliders + live preview | User setup | Verdict |
|---|---|---|---|---|---|
| **Go + embedded local web UI** (binary serves HTML/JS from `go:embed`, opens the default browser; preview on `<canvas>`) | ✅ ~5 MB | ✅ **verified: `CGO_ENABLED=0` builds for windows/linux/darwin × amd64/arm64 in seconds** | ✅ native `<input type=range>`, canvas, any size; trivial to add presets/tooltips | none (browser is always there); no WebView2/GTK dependency | **Recommended** |
| Go + Fyne | ✅ | ❌ needs cgo + OpenGL/C toolchains per OS (needs `fyne-cross` containers) | OK | none | rejected: cross-compile pain, large binaries |
| Go + Gio | ✅ | ⚠ pure Go on Windows, cgo on macOS/Linux | OK, immediate-mode, little tooling | none | rejected for now |
| Wails (Go + system WebView) | ✅ | ❌ cgo; WebView2 (Windows), WebKitGTK (Linux) must exist | ✅ best-looking | Windows may need the WebView2 runtime | **decided against (owner, 2026-12-21, ADR 0021)**; revisit only if a contributor offers it |
| Rust + egui (eframe) | ✅ | ⚠ cross targets need linkers/SDKs; Rust is not installed (Q9) | OK | none | rejected: second language, no oracle reuse, toolchain cost |
| .NET/Avalonia, Electron/Tauri | ❌/⚠ | ❌/⚠ | ✅ | runtime or large bundle | rejected |

**Choice: Go + embedded local web UI.** The `s2mapgen` binary has three modes: `gui` (default: starts `127.0.0.1:<free port>`, opens the browser), `generate` (CLI, headless, scriptable, golden tests) and `serve` (no browser). Preview rendering is done in Go (map → compact layer arrays → JS canvas), so what you see is exactly what will be written. **A native window shell is decided against (ADR 0021, issue #4, 2026-12-21): the browser UI is the product.**
**What I can verify on this Mac (M5, arm64):** cross-compilation of all six targets ✅ (done), running the darwin/arm64 binary, running darwin/amd64 under Rosetta (float-determinism cross-check), the web UI in a small headless-driven browser window or by HTTP tests; I can **not** run Windows/Linux binaries natively (Wine 6.0.2 here is too old for Go ≥ 1.22 runtimes, so Windows exes are build-verified only; CI on `windows-latest`/`ubuntu-latest` GitHub runners should run `go test` and a headless `generate` smoke test + golden hash).
**Go toolchain:** the app uses the current Homebrew Go (1.27.x, `go.mod` `go 1.22`, announced install done earlier); the Wine-side test driver is a separate module pinned to Go 1.20.x.

## 2. Standalone writer (no game files at run time)
Shipped maps are game assets (R4) and the Python tool rewrote a *template*. A distributable app cannot ship or require a template. Survey result (`rules/shipped-map-survey.md`, header dump 2026-11-27): **every struct header, the player settings and the empty animals/ambient blocks are constants; the only size/player dependent fields are the dimension fields, counts, start array, name and map id.** So the writer builds the payload **from constants** (a few hundred bytes of format facts) — **M3 writer**, in Python first (`tools/s2m_format.py`, verified byte-identical to the template path for 125) and then in Go. This also removes the "template per size" limitation: any size 80–255 and any player count ≤ 6 comes from the same code.

## 3. Parameter model (typed, serialisable)
One JSON document (`config.json`, `version: 1`) drives GUI, CLI and tests; the same config + seed + algorithm version ⇒ byte-identical files.
```
config {
  version, algo            // algorithm id ("v5"): bump when output may change; golden hashes are per algo
  seed: uint32, name: string
  size: 80..255            // square; shipped sizes 80,105..240; 255 allowed (no shipped example)
  players: 2|3|4|(6)       // see §5 for the symmetry used
  terrain: standard|mediterran|desert|lava     // rules/climate-families.md
  preset: free|islands|continent|highlands|gold_rush|in_the_woods|…   // sets slider defaults + hooks
  sliders { each 0..100, default 50, "little ↔ a lot" }:
    water        land/water ratio (0 = almost all land, 100 = archipelago)
    ruggedness   hill noise & coast roughness (slope is always capped, see §5)
    mountains    number of mountain ranges per player (0..5)      mountain_size  footprint & height
    ore          amount of ore nodes (all four goods, same proportions for everyone)
    ore_mix      sliders coal / iron / gold / stone-good share (normalised)
    ore_central  share of ore moved to the contested centre (themes)
    stone_deposits  free-standing stone deposits (the building-material ones)
    trees        forest cover      forest_clumping  clearings vs. carpet
    tree_barrier  forest that must be cleared between a start and the open land (In the Woods)
    animals      (when the animals block is understood; otherwise hidden)
    doodads      ground decoration density
    start_clear  free radius around each start (min 7 nodes, enforced)
  fairness { tolerance: 0 for symmetric layouts, 3% otherwise, radius: 20/40 nodes }   // not a slider: always enforced
}
```
Presets are plain data (`preset → slider defaults + stage options`), so a new theme = a new entry (and, if needed, one new pipeline hook). **Gold Rush:** `ore_mix` = gold-heavy, `ore_central` high — the central deposits are laid out on the symmetry axis/orbit so every player has the identical distance to the gold; starts keep a small fair ration of the other ores. **In the Woods:** `trees`/`tree_barrier` high, `forest_clumping` low (a carpet), start clearings kept, building sites only after clearing (fairness = equal tree count/clearing cost to the first N large sites for every player).

## 4. Generator architecture (staged, deterministic, each stage a pure function)
`config → terrain height field (fine grid) → mountains → water/coast → slope cap → patterns (family ladder) → starts & plateaus → resources (ore/stone/fish) → forests (trees) → decoration (doodads) → [fairness: measure, repair or reject] → flags + continents → payload → container → files (+ preview bmp)`
- **Per-stage seeds** `hash(seed, stage_name)` so changing one slider never reshuffles unrelated stages (stable, local edits; also what makes live preview feel predictable).
- **Integer/hash based RNG** (SplitMix64) instead of Python's Mersenne Twister; **no libm**: only `+ − × ÷ √ floor` on float64 (IEEE-exact) — `exp`, `sin/cos`, `hypot`, `pow` are replaced by polynomials/lookup tables. Go: write `float64(a*b)+c` explicitly (arm64 would otherwise fuse FMAs) — golden tests run on arm64 **and** amd64 (Rosetta).
- Output stage reuses the verified rules: water/coastal exact, pattern flags (`rules/pattern-table.md`, `climate-families.md`), blocked = snow/swamp/lava, continents flood fill, doodad/deposit records.

## 5. Fairness (hard constraint, not a slider)
1. **By construction:** all per-node content (terrain, patterns, trees, ore, doodads) is generated for a fundamental domain and replicated by a **symmetry group of the hex lattice**: 2 players = point reflection (or one mirror); 4 players = both mirrors (D2); the lattice reflection is exact for odd sizes (`rules/coordinates-and-hex-grid.md`), balanced to ≈ 1 % for even sizes. Central/contested content (Gold Rush) lies on the symmetry axes/centre so it is equally far from everyone. **3 players** have no square-lattice symmetry: they use mirror pairs for two players and an on-axis third with a **budgeted repair** (open question U11); **6 players** later (hex-like groups don't fit a square map).
2. **Measured:** a fairness report per player on the finished map — large/medium sites within R, trees (and *forest clearing cost*) to the first N sites, each good: nodes within R and path distance to the nearest deposit, stone deposits, fish, same-continent reachability of every start, contested-resource equidistance. Written next to the map (`_fairness.json/_predicted.txt`) and shown in the GUI.
3. **Enforced:** the pipeline fails the seed (and the GUI shows the red metric) when any per-player metric deviates beyond the tolerance, or a start is not a predicted large site with a clear ring, or the slope cap is violated. Sliders can never switch fairness off; "repair" stages may only *add/remove symmetric pairs* or *move content along the orbit*.

## 6. GUI (vertical slice)
Left: preset + terrain dropdowns, seed (with dice), size, players, grouped sliders with min/max labels and a reset-to-preset button; centre: live preview (canvas) with layer toggles (terrain colours by pattern/height, resources, trees, starts, fairness overlay); right: fairness report (green/red) and predicted Statistics; bottom: **Export** (`.s2m` + `.bmp` into a folder, default hint `~/Documents/S2/maps`) and "Open folder". Regeneration is debounced; at 125×125 the Go pipeline should take well below 0.5 s (Python: 3 s) so dragging a slider feels live; a low-resolution fast path (e.g. 64×64 preview grid) is the fallback.
Output must stay **editor-loadable with a working preview bitmap** (the user's quality gate, `rules/preview-bitmap.md`), validated by our checks (`s2m_editor_check.py --validate`, `run_checks.py`) before a release.

## 7. Port plan: Python oracle → Go, golden tests
1. **Oracle v5 in Python** (`tools/`): custom PRNG + libm-free math + from-scratch writer + parameter model with sliders → re-verify in the real editor (`s2m_editor_check`) and keep as the executable specification. Golden fixtures: `tests/golden/*.json` = {config → sha256 of the `.s2m`, `.bmp`, predicted-stats text} for ~10 configs (hashes only; no game assets since nothing is copied from the game).
2. **Go core** (`app/internal/...`): `container` (xor/LZSS encode/decode, CRC), `format` (payload from constants), `gen` (pipeline), `fair`, `preview`; unit tests on every stage with the oracle's intermediate arrays dumped as hex hashes (so a mismatch is localised to one stage).
3. **Byte-identical CLI** `s2mapgen generate --config c.json --out dir` = Python for every golden config on arm64 and amd64; CI matrix runs it on three OSes.
4. **GUI shell** over the same core; then themes, sizes, 3–4 players, climate families, animals (after the block is parsed).
Definition of done for a release: golden tests green on 3 OSes, editor check PASS (+validate), one user play test per preset/family.

## 8. Risks / open items
Float determinism (mitigated by the rules in §4, proven by arm64/amd64 goldens) · even-size symmetry (documented ≈ 1 %) · animals block opaque · Mediterran/Desert/Lava untested in the game · 3-player fairness · no Windows/Linux runtime on this Mac (CI covers) · browser-tab UX vs native window (Wails shell later).

## 9. UI/core boundary, normie-friendly delivery, packaging (user decisions 2026-11-27)
User: the app is for non-technical users; "it has to work cross-platform, so a binary solution sounds good" → **the single binary is the product (R1)**; a server+web-client is only the *delivery mechanism* of the first slice. U12 answered: browser tab OK for the first slice, **native-window shell next**, a static serverless WASM web version only as an optional extra (not prioritised).
**Boundary (so the delivery can change without touching the UI):**
- The generator core is a Go library with a small, typed API: `Defaults(preset) → Config`, `Generate(Config) → {preview layers, fairness report, predicted statistics}`, `Export(Config, dir) → files`, `Presets()`. No UI or HTTP types in the core.
- The web UI (plain HTML/JS, no framework, **no CDN or external requests**, everything `go:embed`ded) only calls an `api` object with those four operations. Two interchangeable backends are planned: `HttpBackend` (fetch to the local server, first slice) and `WasmBackend` (in-process, later); a Wails/WebView shell reuses the HttpBackend or Wails bindings. No server-only assumptions in UI code (no cookies, sessions, server push; file export goes through the API, which in the browser-only case becomes a download).
**Local-server slice, made normie-friendly:** listen on `127.0.0.1` only (no firewall prompt, no LAN exposure), free port picked automatically, default browser opened, **single instance** (a second start just re-opens the first one's page), a visible **Quit** button that shuts the process down plus automatic exit when no page has talked to the server for N seconds (heartbeat, default 60 s), friendly error pages (port/folder/export failures in plain words, never a stack trace); Windows build with `-ldflags "-H windowsgui"` so no console window appears; no telemetry, no network access except localhost.
**Packaging notes (unsigned binaries; signing is a later item):**
| OS | What a user sees | How to open |
|---|---|---|
| Windows | SmartScreen "Windows protected your PC" for unknown publishers | *More info → Run anyway*; a code-signing certificate (EV/standard, ≈ 100–400 €/yr or Azure Trusted Signing) removes it over time |
| macOS | Gatekeeper "cannot be opened because the developer cannot be verified" (arm64 binaries must at least be ad-hoc signed; Go does this automatically since 1.16 for arm64) | right-click → Open (once), or `xattr -d com.apple.quarantine <file>`; proper fix = Apple Developer ID (99 $/yr) + notarisation; ship as a `.app` bundle/zip |
| Linux | none; needs `chmod +x` | ship as `tar.gz` with the exec bit set |
Distribution: GitHub Releases, one zip per OS/arch with a short README; checksums published.
**Roadmap items (rough effort):** ~~native-window shell via Wails or the system WebView~~ (**decided against 2026-12-21, ADR 0021**) · optional WASM web version (≈ 1–2 days: `GOOS=js GOARCH=wasm` build of the core + WasmBackend; static hosting, no server) · signing/notarisation (≈ 1–2 days of CI work plus the certificates) · installer/auto-update (later).

## 10. Status of the vertical slice (2026-11-27)
Built and tested: Python oracle v5 (`tools/s2m_gen5.py`) → Go core (`app/`) byte-identical on 15 golden configs (arm64 + amd64) → local web UI with live preview. **What the sliders really are** (`app/internal/gen/config.go`, mirrored in Python): water, ruggedness, mountains, mountain size, ore, contested centre (`ore_central`), stone deposits, fish, trees, forest clumping, forest barrier, decoration, start clearing; presets are slider defaults only (`islands, continent, highlands, gold_rush, in_the_woods, free`). Terrain types: Standard (verified), Mediterranean/Desert/Lava marked *experimental* (tables from the game scripts, not yet played). Sizes: odd 81–255 (even sizes would break the exact lattice symmetry). Players: 2 (point reflection) and 4 (both mirrors); **3 and 6 players not done** (U11).
**Fairness as implemented:** symmetric generation per orbit (terrain, patterns, ore, fish, trees, stones, doodads), then measured per player within R = 20·size/125 nodes: large sites, large+medium ("buildable", because the game's flag-spot rule makes large↔medium asymmetric by a few nodes), trees, stone deposits, each good (coal, iron, gold, granite, fish within 2R) and the distance to the nearest of each good, same continent, start on a large site. Tolerance max(6, 6 %). The UI shows the table and disables **Export** (and the server refuses with a plain-language message) when a seed is unfair; "Find a fair seed" scans the next 40 seeds. Gold Rush: a central mountain at the lattice centre carries 60 % gold; the players' own mountains lose their gold share in proportion to `ore_central`. In the Woods: 95 % tree ring of width up to 25 nodes around every start, carpet forest elsewhere.
**Normie-friendliness implemented:** 127.0.0.1 only, Host/Origin checks, free port, single instance (port file in the user config dir), heartbeat + idle exit (default 60 s), Quit button, friendly errors, Windows `-H windowsgui` in `app/build.sh`. **Not yet:** tray icon, native window (Wails), signing/notarisation, release CI, installer.
**Known weaknesses / next:** in-game play test of a v5 map per preset (editor-verified only); animals not written; mountains of 4-player maps sometimes touch the axes; ore is concentrated in the mountain ring (looks artificial); the preview is a node map, not the game's 3-D view; the editor loop needs an awake display (E-APP-4).

## 11. N players 2–6 (2026-11-29)
Players 2, 4: reflection layouts (unchanged). **3, 5, 6: rotational layouts** (`RotGeo` / `rot.go`): round island inside the inscribed circle, starts on a circle of radius 0.62 × land radius at 0°, 60°, … (3 players: 0°, 120°, 240°), mountains per sector scaled by the start separation, central mountain (Gold Rush) at the centre node equidistant from everyone, forest ring/barrier around every start incl. the neutral sector. Fairness report: per-player columns for all players plus a Δ (max − min) column; unfair seeds still cannot be exported. UI: players 2–6 (sizes below the minimum 101/125/125 are raised automatically), start markers in the game's player colours (blue, red, green, orange, grey, black). Exact vs approximate: terrain, resources, trees, stones, doodads **exact per orbit**; large/medium split differs by a few nodes (site rule not rotation-invariant) → gate on large and buildable totals (6 %); 5 players: equal per player, but P1 and P5 border the unoccupied sector. Details: `decisions/0012`, `rules/hex-rotation.md`, log E-APP-5.

## 12. LAN mode (2026-12-05)
Opt-in `--lan` flag (default stays loopback-only): private-range peers only, Host/Origin checks (LAN IP and host name allowed), remote clients may generate/download but not export/open folder/quit, host paths hidden, `/api/download` returns a zip of the map files; tests `TestLANMode`. Trusted home networks only (no authentication); details `app/README.md`.
