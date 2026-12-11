# 10 — Analysis of the local sample map

File: `samples/settlers2net-generated-192x192.swd` (copied from `~/Downloads/UNTITLED.SWD`, md5 `c6ae14cbab36c0d2b44d52653507ab4d`,
518,673 bytes, file dated 2026-11-26 07:58). Produced with `tools/swd_inspect.py`. All ✅ verified by us.

**Provenance:** header author `MapGen@Settlers2Net`, title `Generated map` ⇒ made by the settlers2.net generator
(default parameters: 192×192, 7 players). It is **not** from the 10th Anniversary game, and we do not know whether it has ever been
loaded in a game.

## Header
| Field | Value |
|---|---|
| Size / UI size | 192 × 192 / 192 × 192 |
| Terrain | 0 (Greenland) |
| Players | 7 |
| HQ (x,y) per player | P0 (96,96) · P1 (68,40) · P2 (124,40) · P3 (153,96) · P4 (123,152) · P5 (68,152) · P6 (40,103) |
| Invalid flag | 0 |
| Area table | 7 entries: 2 land (19,623; 36) + 5 water (14,720; 669; 429; 158; 35) |

HQ layout: one player at the centre and six around it on a hexagon-ish ring (radius ≈ 56–57 px, matches generator's "distance from map centre 60"
"adjusted to the closest castle spot"). Header HQ coordinates equal the object-layer HQ markers (`object_type=128`, `object_index` = player number 0–6) ✅.
HQ nodes: build-site value 4 (castle) for six, 12 (castle near water) for P4; heights 22–26.

## Structural checks (all pass)
- `2352 + 14×(16+36864) + 1 == 518673`; every block header = `2710 / 0 / 192 / 192 / 1 / 36864`; trailer = `FF` only.
- Header area table counts == per-node counts of block 13 for all 7 areas ✅
  (ids 0–6 present, plus 254 = impassable ×1,194).
- Block 7 all `0`, block 9 all `7`, block 10 all `0`, animals all `0` — i.e. the generator emits "editor default" for those.
- Heights range 0–56 (land base 20 at the *border rim*: row 0 and column 0 are height 20 with texture id 19 — the "Border: 10" rim);
  **maximum height step between horizontally/vertically adjacent nodes (with wrap-around) is exactly 5** ⇒ the generator enforces the editor's rule
  of ≤ 5 ✅ (this is a good invariant for our validator).
- Texture layers A and B differ at 3,650 of 36,864 nodes (≈10 %) — the two triangles per node are not simply copies; both must be generated.
  Texture ids used: 0,1,2,4,5,8–15,18,19,34 (Greenland); 5 (water) ≈ 47 %.
- Harbour bit `0x40` is set on 17 texture-A nodes (❓ meaning in the original game vs. RttR vs. 10th Anniversary not tested; the
  generator's "Balanced" target is meant to work in both S2 and RttR).
- Objects: trees 2,150 (types 196/197/198), landscape decor 2,068 (200), granite 999 (204/205), HQ 7 (128).
- Resources: coal 891, iron 779, gold 299, granite 300 mining cells (all amount 7); water 9,683; fish 1,700. Mining resources are random per
  map (not player-balanced) — as stated by settlers2.net.
- Build-site histogram: castle(4) 4,854 · mine(13) 1,447 · tree-occupied(104) 2,205 · inaccessible(120) 18,278 · flag(9) 7,151 · hut(2) 1,179 ·
  flag(1) 607 · value 10 ×631 · castle-near-water(12) 512. (Value `10` appears 631× — **not in the documented table**; likely "house near
  inaccessible"; ❓.)

## What the sample can be used for
1. Parser/serialiser **round-trip test** (parse → rewrite → byte-identical) — good first test for our writer.
2. **Calibration** of derived layers (re-derive shading, build sites, areas from heights/textures/objects and diff against file).
3. **Route-A experiment** for the user: import it into the 10th Anniversary editor (Q8).
4. Baseline for a "valid generator output" in tests (we cannot redistribute game assets; this file is the user's own download of generated data).
