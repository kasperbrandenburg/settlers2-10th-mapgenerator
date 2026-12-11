# 11 — Requirements

Requirements stated by the user are marked **[User]**; everything else is a **[Proposed]** derivation that still needs confirmation.
Keep this file as the single list of requirements; update it whenever the user adds or changes one.

| ID | Requirement | Source | Status |
|---|---|---|---|
| R1 | The generator is an **executable that is cross-platform** (user's words: "The map generator should be an executable that is cross-platform"). | [User], 2026-11-26 | Accepted |
| R1a | Platforms: **Windows x64** (where the game natively runs), **macOS arm64** (user is on an Apple-silicon Mac; also x64 if cheap), **Linux x64**. | [Proposed] | Confirm (Q4) |
| R1b | Distribution as **one file per platform**, no installer, no separate runtime to install (no "install Python/Node/.NET first"). | [Proposed] | Confirm (Q4) |
| R1c | The same source builds all targets, preferably from **one machine via cross-compilation** (so a Mac can produce the Windows `.exe`), with CI producing release artefacts. | [Proposed] | — |
| R1d | Identical output for identical (version, seed, parameters) on every platform — **deterministic**, no platform-dependent maths (e.g. avoid float-order differences, OS RNG). | [Proposed] | — |
| R2 | Output maps load in The Settlers II (10th Anniversary) — initially via SWD → editor import → `.s2m` (see `06` §6.2). | Original brief | Route to be confirmed (Q5) |
| R3 | Maps are validated automatically before being written (structure, derived layers, playability metrics). | [Proposed] | — |
| R4 | Do not modify or redistribute game files; only our own code and small derived data are stored in the repo. | Brief + [Proposed] | — |
| R5 | User interface: CLI is mandatory; an optional preview/UI is a later phase (embedded local web UI is compatible with R1b). | [Proposed] | Confirm (Q4) |

| R6 | **First target: map size 125×125, 2 players** (other sizes/player counts later). | [User], 2026-11-26 | Accepted |
| R7 | **Milestone order: M1 first** — generator writes a map with approximate derived layers; the user opens + saves it once in the editor (manual step acceptable for now); exact derived layers (M2) later. See `16` §16.11. | [User], 2026-11-26 | Accepted |

## Consequences of R1 for design
- No dependency on OS-specific libraries, GUI toolkits with native widgets, or shell-outs to platform tools.
- File I/O in the CLI must handle Windows/macOS/Linux path conventions; default output directory should be explicit (no assumption about `Downloads`).
- Game integration (finding the install, launching the game, copying into the game's map folder) must be an **optional, per-OS convenience**, not required to generate a map.
- Testing runs on all three OSes in CI (Go/Rust have first-class runners for this).
- Line endings, text encoding of titles (CP437 in SWD) and byte order (little-endian) must be explicit in code, never platform defaults.
- Binary size and start-up time matter little; reproducibility and "download and run" matter a lot.

See the stack comparison in [`06`](06-design-options-and-recommendation.md) §6.3.
