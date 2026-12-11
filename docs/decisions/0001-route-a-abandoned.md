# 0001 — Route A (SWD → editor Open → `.s2m`) abandoned
**Status:** accepted 2026-11-26 21:08.
**Context:** The best-documented format is `.SWD`/`.WLD` (1996 original/RttR) and the 10th Anniversary editor reportedly imports original maps. A settlers2.net-generated SWD and 3 variants crashed the editor; the game log said `FCC mismatch 31565f44 != 30306372` (SWD read as `rc00`). An unmodified original map with the "Settlers II maps" filter failed identically (E-A-1, E-A-2).
**Decision:** Stop SWD content experiments; do not use SWD as the output path.
**Consequences:** We must write `.s2m` ourselves (0002). SWD research stays in `docs/02`, `10`, `tools/swd_inspect.py` (still useful as reference and for testing in RttR). **Untested residual:** Vikings-2009-patch editor, native Windows editor, `.WLD`.
