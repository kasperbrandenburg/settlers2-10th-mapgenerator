# 0002 — Route B: write `.s2m` by template-and-patch
**Status:** accepted (user: "Let's try Route B", 2026-11-26 21:10).
**Context:** After 0001 the only way to get maps into the game is the native `.s2m`. The container is fully understood; the editor re-saves shipped maps almost byte-identically, so rewriting a shipped template's layers is low-risk compared to writing every struct from scratch.
**Decision:** Generate by decoding a shipped template, replacing elevation/patterns/flags/resources/deposits/continents/starts, re-encoding with our container writer. The editor open+save pass fixes derived data (M1); later derive everything exactly (M2) and write from scratch (M3).
**Consequences:** We depend on shipped templates locally (never committed). Sizes other than 125 need real resize work. Route C (height-map import in the editor) stays an untested fallback.
Evidence: `rules/s2m-container.md`, E-RB-1…4.
