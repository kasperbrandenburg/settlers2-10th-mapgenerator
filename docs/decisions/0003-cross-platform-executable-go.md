# 0003 — Cross-platform single executable; Go for the product
**Status:** accepted requirement R1 (user: "The map generator should be an executable that is cross-platform"); Go is the recommendation, not yet explicitly confirmed (open question Q4).
**Context:** Options compared in `docs/06` §6.3: Go, Rust, .NET self-contained, TypeScript-compiled, Python bundling — by cross-compilation, single-binary output, determinism and fit with the `.s2m` writer.
**Decision:** Ship a **Go** single static binary per platform (Windows x64, macOS arm64/x64, Linux x64), CLI first, deterministic seeded generation (R1d). **Python is research tooling only** (`tools/`), the oracle the Go port must match byte for byte on the same seeds.
**Consequences:** Go is not installed on the Mac yet (user consent needed, Q9). The Python generator logic must stay simple, integer/hash based and well documented so it ports exactly. Keep `tools/run_checks.py` as the cross-implementation test.
