# Dead ends (curated; the full narrative is in [`07-dead-ends-and-rejected.md`](07-dead-ends-and-rejected.md))

Do **not** retry these without new information. Add new ones at the top.

| Dead end | Why | Evidence | Do instead |
|---|---|---|---|
| "Blue start marker = valid start" | Marker colours are **player colours** (P1 blue, P2 red, P3 green, P4 yellow) | E-M1-2 | Use placement refusal / Statistics / site model |
| Reading start validity from the Map Validation tool | It did not flag red P2 and is errors-only | E-M1-1 | Construction Site View, placement attempt |
| Navigating by typed Fine coordinates | Status bar shows the 3D-surface position under the mouse (few units off); users can't find corners | E-M1-4 | **Go to ▸ Player N** pins placed beside each feature |
| Deriving the site rule without the y-flip | Unflipped footprint gives wrong totals (4158 vs 4142) | E-M1-5 | Flipped model in `s2m_sites.py` |
| Preview bitmap drawn top-down | Shipped bitmaps are bottom-up = map row 0 first | E-M1-6 | `render_bmp` fixed |
| Route A: SWD → editor Open | Editor reads every file as `rc00`; original maps fail too | E-A-1/2, decision 0001 | Route B |
| Chasing SWD content (7 players, terrain 34) | Failure was at container level | E-A-1 | Read `Logfile_0.txt` first |
| Assuming the editor recomputes flags on load | It recomputes on SAVE; water flag is read from file | E-RB-4 | Write consistent flags (done) |
| A single max-slope threshold for height-blocked | 8 % error on shipped maps | `rules/grid-state-flags.md` | Keep slopes ≤ 900 (decision 0006); derive later (M2) |
| Pure noise terrain without constraints | Unplayable (no buildable land, disconnected starts) | `07` | Constraint passes (`rules/generator-constraints.md`) |
| Copying GPL (s25client) or unlicensed (`s2-map-format`) code | Licences | `05`, `07` | Read-only reference; reuse MIT/Apache only |
| Searching "s2m" format | Returns Stronghold 2 (`OpenSH2`), unrelated | `07` #2 | — |
| Trusting secondary summaries on GOG contents | PCGamingWiki said no Vikings = no generator; the base editor has a generator dialog | `07` #10 | Inspect the install |
| Textbook LZSS write position 1006 | Fails CRC | `07` #11 | 1008; keep a checksum oracle |
| Typed text paths / extension names in the Wine file dialog | "Save to File" wrote text with `.png` name | `07` #13 | Check with `file` |
