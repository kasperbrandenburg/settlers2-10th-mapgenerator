# 06 — Design options and recommended direction

Everything here is a **proposal** to discuss with the user (❓ = depends on open questions in `08`).

## 6.1 Goal restated

A program that generates maps playable in **The Settlers II (10th Anniversary)** (the 2006 3D remake),
ideally better than/different from the built-in generator: balanced, seed-reproducible, validated. **Delivered as a cross-platform executable (requirement R1, see `11`).**

## 6.2 Output strategy (the key decision)

| Option | Output | Pros | Cons |
|---|---|---|---|
| **A (recommended first)** | `.SWD` → import with the game's editor → `.s2m` | Format is documented, verifiable, tools/code exist (MIT/Apache); can be validated offline; also playable in RttR/original ⇒ a second test path that runs on macOS | Needs the editor (Windows) for the final step; import fidelity unverified; manual step |
| B | Write `.s2m` directly (container + serialiser) | Full control, one-click | Hard, unlicensed spec, high crash risk, needs real samples to verify |
| C | Drive in-game generator with presets | Zero format work | Little control; unknown capabilities |

> **Update 21:15: user chose route B** — plan, verified payload layout and first experiments in [`16-route-b-plan.md`](16-route-b-plan.md).
>
> **Update 21:08 (`15`): route A is DEAD in this editor build** (unmodified original map fails with the correct filter). The text below was written before that; read "A" as abandoned and treat **B (`.s2m` template-and-patch/serializer)** as the primary route and **C (height-map import into the editor)** as an early end-to-end test.
>
> **Earlier update (`15`):** route A was **unproven**: the editor *crashed* on our first test SWD (7 players, terrain 34). Controls and single-factor variants are prepared; the recommendation below stands only *provisionally*. New evidence for route B: the editor re-saves `.s2m` with only three tiny payload differences (name, a 16-byte GUID-like field, a counter), so **template-and-patch writing of `.s2m` looks far more feasible than assumed** (`15` §15.2), and a map needs a 128×128 `.bmp` preview next to it.

**Recommendation:** build the generator core format-neutral (an in-memory logical map model), ship an SWD writer first (A), and add an
`.s2m` writer only after we have real 10th Anniversary samples and a byte-exact round trip (B). Re-evaluate after Q1–Q3 are answered.

## 6.3 Language / stack / distribution (updated for requirement R1 — cross-platform executable)

Requirement **R1 [User]**: the generator must be a **cross-platform executable** (see [`11-requirements.md`](11-requirements.md): one file per platform,
no runtime to install, ideally cross-compiled from one machine, deterministic output on all OSes).

The build-tool facts in the table are 📖 *general knowledge, not tested in this session* — verify with a hello-world cross-build before committing.
Fit statements about our SWD/validation work are ✅ based on what we inspected.

| Criterion | **Go** | **Rust** | **.NET (C#) self-contained** | **TypeScript** (Node SEA / Bun / Deno compile) | **Python** (PyInstaller / Nuitka) |
|---|---|---|---|---|---|
| Single-file executable | Yes, static binary by default | Yes | Yes (`PublishSingleFile`; ~60–80 MB untrimmed, smaller trimmed) | Yes, but embeds the whole runtime (~50–100 MB) | Yes (one-file mode extracts to a temp dir at start); larger with numpy |
| Cross-compile from one machine | **Excellent**: `GOOS=windows GOARCH=amd64 go build`, no extra toolchain (cgo off) | Possible, more setup (targets + linkers; `cross`/`cargo-zigbuild`); macOS targets from non-macOS are the awkward part | Good for JIT self-contained (`dotnet publish -r <RID>`); NativeAOT is **not** cross-OS | Bun/Deno `compile --target` can cross-compile; Node SEA is per-platform | **No** — build on each OS (needs 3 CI runners) |
| Runtime needed on user's machine | None | None | None (self-contained) | None (embedded) | None (embedded) |
| Start-up / size | Fast, 5–15 MB | Fast, 2–10 MB | Slower start, large | Slower, large | Slower start, large |
| Deterministic cross-OS maths/RNG | Good (own PRNG; avoid float-fused-multiply differences on arm64 — Go may fuse FMA; keep integer/explicit-rounding algorithms) | Good (no implicit FMA) | Good | JS numbers are IEEE doubles, deterministic | Good, but numpy/BLAS variations if used |
| Code signing / Gatekeeper | macOS: unsigned downloaded binaries are quarantined; Go links an ad-hoc signature for darwin/arm64; notarisation needs an Apple developer account (❓ not needed for personal use via `xattr -d com.apple.quarantine`) | same | same | same | same, plus more false-positive AV reports on Windows with PyInstaller |
| **Reuse for SWD writer/validator** | ✅ Apache-2.0 Go codec, validator and tests exist (Bartsz) — closest match | MIT decrypter + `binrw` structure for **`.s2m`** (only relevant for route B) | None directly | ✅ MIT codec/generator/validation/hex utilities from settlers2.net (`MapClass.ts`, `PlayerBasedGenerator.ts`, `MapValidation.ts`) | Our inspector already (parse only) |
| Toolchain installed here | No | No | No (LINQPad app exists) | No | **Yes (3.15)** |
| Embedded web preview (optional UI) | `go:embed` + `net/http`: trivial, used by Bartsz | Possible (axum/rust-embed) | Possible (Kestrel) | Native fit | Possible |
| Testing on 3 OSes in CI | First-class | First-class | First-class | First-class | First-class |
| Contributor accessibility | Easy to learn, small language | Steeper | Easy if C# is familiar | Easiest for web devs | Easiest |

### Evaluation
1. **Go — recommended for the product.** Best cross-compile story (R1c), tiny single binaries, the closest open-source reference (Apache-2.0 Go SWD codec + validator + symmetry
   code) to read, extend or interoperate with, simple embedded web preview. Caveats: float determinism (design the generator around integers/fixed-point or explicit rounding, and
   build with a golden-file test on all 3 OSes), the community `.s2m` tooling is Rust (route B would need a port; manageable since the container is ~150 lines).
2. **Rust — runner-up.** Equal binary quality; best if route B (`.s2m`) becomes real because the decrypter (MIT) and `binrw` structure are in Rust; cross-compiling to macOS/Windows needs more setup;
   slower iteration on procedural-generation experiments.
3. **TypeScript compiled with Bun/Deno — viable if code reuse trumps size.** Lets us lift MIT code from settlers2.net almost verbatim, easy UI; binaries are large and the "compile to exe" tooling is
   younger (❓ check maturity/targets when choosing).
4. **.NET self-contained — viable if the user prefers C#.** Good tooling, but large outputs and NativeAOT can't cross-compile between OSes.
5. **Python — not suitable for the shipped executable** (needs a build per OS, large, slow start, AV false positives). **Keep it for research scripts, analysis, plotting, and as an independent
   oracle** (our `tools/swd_inspect.py` doubles as a cross-check of the Go writer: two independent implementations must agree on every generated file).

### Recommended plan
- **Product:** Go single binary (CLI first, optional embedded local web preview later); release artefacts for `windows/amd64`, `darwin/arm64` (+ `darwin/amd64`), `linux/amd64` from one CI matrix.
- **Research/validation tooling:** Python stays (inspector, statistics, plots).
- **Before locking in:** spike (1 hour): hello-world + SWD round-trip (parse the sample → rewrite → byte-identical) in Go, cross-build the three targets, run the Windows `.exe` under Wine/Porting Kit. Also read Bartsz's code to decide
  *extend/fork under Apache-2.0* vs *clean implementation using its design as reference*.
- **Decision input needed:** user's language preference (Q4) and whether they want to contribute code (hence C#/TS/Go/Python familiarity matters).

## 6.4 Generation pipeline (proposed)

Work on the **logical model** (per node: height, terrain kind, object, resource, animal, HQ), serialise last.

1. **Parameters + seed** → deterministic PRNG (e.g. xorshift/PCG); "multiverse"-like secondary seed optional.
2. **Land mask / height field.** Options (choose or combine):
   - *Noise* (simplex/fbm on a **toroidal** domain so edges wrap) + radial/falloff mask → continents/islands; sea level by *quantile* (like RttR: 50 % sea).
   - *Seed expansion / cellular growth* (settlers2.net).
   - *Sector replication* for balanced maps (Bartsz): generate one sector, mirror/rotate for N players.
   - Post: hill smoothing/limited erosion; **enforce max height step** between neighbours (editor limit 5; see `02` §4) — verified requirement for original maps.
3. **Terrain by height/moisture bands:** water → beach → meadow/savannah → steppe → mountain → snow; mountains = mining terrain, snow/lava = impassable; river carving optional.
4. **Player starts:** place HQs on large flat buildable regions with *equal* surroundings (castle site 4 at HQ, flatten, minimum distance between HQs, distance to map border/water).
5. **Resources:** coal/iron/gold/granite clusters inside mountain terrain assigned *per player zone* with equal totals (parity checks), plus shared contested deposits; water (wells) and fish by coast.
6. **Objects:** forests (clustered, none on HQ/castle ring), granite decorations, shrubs; animals.
7. **Derived layers:** build-sites, shading, passable areas (flood fill), the SWD header area table (≤250 areas) — must be recomputed exactly (✅ these are trusted by the game, see `02`).
8. **Serialise** (SWD first), **validate**.

## 6.5 Playability constraints (the "does it work as a Settlers map" list)

✅ derived from the SWD docs + RttR generator + Bartsz design:
- Every player's HQ on a **castle-size** site with a flat buffer; max slope per neighbour ≤ 5 (editor rule).
- All HQs in **one connected land area** (unless islands/harbours are intentionally used — harbours need the `0x40` harbour texture bit in the original; 10th Anniversary behaviour ❓).
- Each player has **minimum buildable land** within radius R of the HQ (count of site-4/3/2 nodes), granite & wood within reach, **mountain with all 4 ores** reachable, and **water/fish** nearby.
- **Resource parity** between players (±tolerance) — compare per-player totals within a "catchment" (Voronoi/BFS region).
- No isolated pockets of buildable land that are unreachable (flood-fill area ids).
- Edge handling: original/RttR grid wraps (❓ verify) — either border rim of water/mountain (settlers2.net "Border") or make noise periodic.
- Limits: ≤ 250 passable areas, title ≤ 19 chars, players ≤ 7 (SWD), map size within the target editor's limit (❓ Q6).

## 6.6 Validation (offline, automated)

1. **Structural:** parse with `tools/swd_inspect.py`-style parser; sizes, block headers, `0xFF` terminator, header HQ == HQ objects, area table == block 13.
2. **Recompute-and-compare derived layers** (shading, build sites, areas) with our own implementation; for a trusted editor-made SWD, our recomputation must reproduce the editor's bytes ⇒ **calibration test**. (This is how we find out the exact rules — step 1 of implementation.)
3. **Gameplay metrics:** per-player buildable counts, resource totals, distance matrix, path existence between all HQs (BFS on passable nodes), slope histogram.
4. **Round-trip:** SWD → RttR/settlers2.net World Editor load (`s25client` can load it headless? ❓) .
5. Property-based tests across thousands of seeds & sizes.

## 6.7 Testing in-game

| Level | How | Needs |
|---|---|---|
| 1 | Load SWD in **RttR** (`s25client`, has macOS builds ❓) — shows terrain, buildability, HQ | RttR + original game data (RttR needs the original S2 data files; ❓ user owns Gold? 10th Anniv. GOG does *not* contain them) |
| 2 | Original Settlers II Gold/ "Unlimited play" | DOS/Windows game (Gold edition) |
| 3 | 10th Anniversary editor import → save `.s2m` → play skirmish | Windows (VM/CrossOver), the game, editor (+ Vikings patch?) |
| 4 | Automated smoke test: Lua/AI-only match? | ❓ unknown if scripting allows headless |

## 6.8 Proposed phases

0. (done) Research.
1. **Environment & ground truth:** get game running on Windows; export editor-made SWD/`.s2m` samples; settle Q1–Q6.
2. **Calibration:** implement derived-layer recomputation; match editor/sample bytes; test with settlers2.net sample ✅ (1 map available).
3. **Core generator** (Go product binary; Python used for analysis/oracle checks): noise land mask, textures, HQ placement, resources, objects; SWD writer; validator.
4. **Balance:** sector-symmetric or catchment-parity modes; CLI + preview PNG; seeds.
5. **10th Anniversary integration:** import test via editor; adjust; maybe `.s2m` writer.
6. **UI** (web/desktop), presets, docs.

## 6.9 Risks

| Risk | Impact | Mitigation |
|---|---|---|
| Import into 10th Anniv. editor drops/garbles features | route A weakened | early test with the existing sample (cheap!) |
| `.s2m` writer infeasible | no one-click | A stays viable |
| Derived layers wrong → crashes/flat map | broken maps | calibration + validator |
| Licence mixing (GPL code) | legal | only read GPL code; reuse MIT/Apache; keep notices |
| No Windows environment | no real testing | RttR on macOS as interim |
