# 0009 — Licence: Apache-2.0 with a NOTICE credit
**Status:** **proposed (recommendation)**; applied provisionally in the repo (`LICENSE`, `NOTICE`) until the author confirms. Author name/credit wording is an open question (U8).

## Context
User (2026-11-27): "I would like people to reference me and my work, but otherwise they are free to do whatever with the code." ⇒ permissive licence with attribution; no copyleft.

## Options
| | MIT | Apache-2.0 |
|---|---|---|
| Free use, modification, commercial use, closed-source derivatives | yes | yes |
| Attribution | must keep copyright + licence text in copies | must keep licence, **NOTICE file** and change notices; NOTICE is the established place for "please credit X" |
| Patent grant | no | yes (explicit) |
| Length/complexity | 1 paragraph | long, but standard; well understood in Go/Rust ecosystems |
| Compatibility with prior art we reuse | MIT-licensed Merri/settlers2 and the MIT decrypter: fully compatible | MIT code can be included in an Apache-2.0 project; Bartsz's Go generator is Apache-2.0 (same licence) |
| GPL code (Return to the Roots/s25client, libsiedler2) | **must not be copied** under either; read-only reference | same |
| `s2-map-format` (no licence) | facts only, either way | same |

## Decision (recommended)
**Apache-2.0**, with the requested credit expressed in `NOTICE` (kept in every redistribution by §4(d)). Reasons: the "reference me and my work" wish maps exactly onto the NOTICE mechanism; patent grant is free insurance for a tool others will build upon; no downside versus MIT for the intended use. MIT would also satisfy the wish and is simpler; switching is cheap while the repo has no outside contributors.

## Consequences
- `LICENSE` (unmodified Apache-2.0 text) and `NOTICE` at the repo root; mention in `README.md` and `AGENTS.md`.
- New source files may carry no header (repo-level licence applies); third-party reuse must keep its own notices (record in `NOTICE` and `docs/05`).
- Game assets, shipped maps and user-made maps are **not** covered by this licence and are never in the repo.
- Open: confirm licence choice, author name and credit wording (U8).
