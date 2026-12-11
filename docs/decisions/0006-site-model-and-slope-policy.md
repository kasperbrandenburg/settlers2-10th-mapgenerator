# 0006 — Keep slopes ≤ 900/node instead of waiting for the exact slope rule
**Status:** accepted (coordinator, 2026-11-27: "defer probe3 … the approximate rule is good enough for the generator").
**Context:** The editor's site model is exact for the footprint but approximate for slope (~1150 demotes to small; residual ≤ ~20 nodes per map).
**Decision:** `s2m_gen.limit_slope()` enforces |Δh| ≤ 900 between hex neighbours; sites are then predicted from the footprint alone. Probe3 (uniform ramps) is deferred until a design needs steeper buildable terrain.
**Consequences:** Terrain is gentle (mountain peaks are cut); no small sites in v3 maps; the prediction in `_predicted.txt` is expected to be exact (check with the user's Statistics, E-M1-7).
