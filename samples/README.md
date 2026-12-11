# samples/

This folder intentionally holds **no map files**.

The early research used one 192×192, 7-player `.swd` produced by the third-party settlers2.net generator (code MIT-licensed; the licence of its generated output is not stated). It is
**not** part of this repository. Everything we learned from it is in `docs/02-swd-wld-format.md` and `docs/10-sample-analysis.md` (md5 `c6ae14cbab36c0d2b44d52653507ab4d`); the SWD route
turned out to be a dead end for the 10th Anniversary game (the editor refuses the import, see `docs/decisions/0001`). `tools/swd_inspect.py` works on any `.swd` you supply.

**Rule:** no game assets here — no shipped `.s2m`/`.bmp`, no maps made in the game's editor, no decoded payloads, no screenshots of game content. Our own generated maps are not committed either
(`.s2m`, `.bmp`, `.swd` are git-ignored); the golden fixtures in `tests/golden/` hold configurations and hashes only.
