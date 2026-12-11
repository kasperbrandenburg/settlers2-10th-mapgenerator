# 0007 — The manual editor open+save step is no longer required (for slope-limited maps)
**Status:** accepted 2026-11-27 (evidence: E-M1-7).
**Context:** M1 assumed one manual open+Save in the editor to fix derived data (0004). The re-save of `m1v3_seed1` showed identical flags and continents; after adopting the editor's animals block, exploration version and continent adjacency form, the generator's payload equals the re-save except the map id.
**Decision:** The generator writes final maps directly. Keep re-saving as an *optional verification* (`tools/s2m_diff.py`). Re-introduce it only for maps with height-blocked/blocked nodes until those rules are derived (M2).
**Consequences:** M1 is effectively complete; remaining M1 item: optional in-game play test. M2 shrinks to height-blocked/blocked/steep-map continents.
