# 02 — `.SWD` / `.WLD` map format (original Settlers II, Gold Edition, RttR)

Applies to the **1996 original / Gold Edition** and Return to the Roots. It is **not** the 10th Anniversary
(`.s2m`) format — see [`03`](03-s2dng-s2m-format.md). It matters to us because (a) it is the best documented
format, and (b) the 10th Anniversary editor can import it (📖, ❓ details unverified — see `03`).

Primary source: settlers2.net *WLD/SWD file format* (Vesa "Merri" Piittinen) and its older *World Map File
Format* page, plus Xaser's `WLD_reference.txt` (shipped in the MIT-licensed site repo). Each statement is tagged.
All integers are **little-endian**. `.SWD` = Map-Editor-saved (1–7 players), `.WLD` = shipped campaign/pre-made
maps; "essentially identical" (📖).

## 1. Overall layout

```
offset 0x0000  Header (2352 bytes = 0x930)
offset 0x0930  14 × [ 16-byte block header + width*height bytes ]
        ...    optional footer (animal list), then terminator 0xFF
```

✅ Verified on the sample (192×192): `2352 + 14 × (16 + 36864) + 1 = 518,673` bytes = actual file size.
Anything after the `0xFF` is ignored by the game (📖).

## 2. Header (2352 bytes)

| Offset | Size | Field | Notes |
|---|---|---|---|
| 0x00 | 10 | `"WORLD_V1.0"` | ✅ |
| 0x0A | 20 | Title, CP437, NUL-terminated, zero padded | Editor allows 18 chars, settlers2.net generator enforces ≤19. 📖 Long titles can stop *Unlimited Play* loading the map (UI width/height overlap). ✅ sample: `Generated map` |
| 0x1E | 2 | UI width | Used only by Unlimited Play (📖). ✅ sample = 192 (= real width) |
| 0x20 | 2 | UI height | ✅ sample = 192 |
| 0x22 | 1 | Terrain/palette: 0 Greenland, 1 Wasteland, 2 Winter | ✅ sample = 0 |
| 0x23 | 1 | Player count (1–7 in SWD; 0 makes it unplayable in Unlimited Play) | ✅ sample = 7 |
| 0x24 | 20 | Author, NUL-terminated | ✅ sample: `MapGen@Settlers2Net` |
| 0x38 | 14 | HQ X for 7 players (`u16 ×7`) | `0xFFFF` = unset. ✅ sample matches HQ objects in layers |
| 0x46 | 14 | HQ Y for 7 players (`u16 ×7`) | ✅ |
| 0x54 | 1 | "Invalid" flag: 0 = playable in Unlimited Play | ✅ sample = 0 |
| 0x55 | 7 | Player faces (leader per player) | Only used in World Campaign. ✅ sample = zeros |
| 0x5C | 2250 | Passable-area table: 250 × 9 bytes | see §3 |
| 0x926 | 2 | `0x2711` marker | ✅ |
| 0x928 | 4 | zero | ✅ |
| 0x92C | 2 | Width (**authoritative**) | ✅ |
| 0x92E | 2 | Height (**authoritative**) | ✅ → header ends at **0x930** |

> ⚠ **Documentation discrepancy found (✅):** the settlers2.net table lists an extra `0x0001` after the
> zero dword (which would make the header 2354 bytes, contradicting its own "2352"). The real sample has
> **no such field**; width/height follow the zero dword directly. Our parser (`tools/swd_inspect.py`) uses the real layout.

### 3. Passable-area table (header, 0x5C)

250 entries × 9 bytes: `u8 type (0 unused / 1 land / 2 water)`, `u16 x`, `u16 y`, `u32 size`. One entry per
connected land/water mass, giving a representative start node and the node count. Impassable terrain
(lava, swamp, snow …) is not listed. 📖 (originally in `CONTI###.DAT`.)
✅ In the sample the entries match block 14 (below) exactly: e.g. entry 0 = land, size 19,623 = count of
nodes with area id 0; entry 1 = water, 14,720. Return to the Roots ignores this table (📖), but the original
game needs it, so **a generator must compute it** (flood fill) to be compatible with the original.
Limit: **max 250 areas** (❓ behaviour if exceeded is undocumented — keep ≤250 by merging/removing tiny islands/lakes).

## 4. Map data blocks (14, fixed order, no IDs)

Block header (16 bytes), ✅ verified byte order on the sample:

| Off | Size | Value |
|---|---|---|
| 0 | 2 | `0x2710` |
| 2 | 4 | 0 |
| 6→ | 2 | width |
| 8 | 2 | height |
| 10 | 2 | `0x0001` |
| 12 | 4 | length = width × height |

(The settlers2.net table prints offsets 0x06 width / 0x08 height / 0x0A `0001` / 0x0C length, but the actual
order is `2710`, `00000000`, width, height, `0001`, length — consistent with that table once the 6-byte
`id+zero` prefix is accounted for. ✅)

Each block is a `width × height` byte grid, row-major (`index = y*width + x`) (✅ consistent with sample).
Names below follow the settlers2.net 0-based list; the older page uses 1-based numbers ("Block 1: Height map"
= our block 0). **Naming for blocks 7, 9, 10 differs between the two pages** — we record both.

| # | Name | Content | Status |
|---|---|---|---|
| 0 | Height map | 0–60 max. Editor SWD base level 10; new WLD base 40; original missions 0. Max step between neighbours **5** in the editor; larger steps can crash/unplayable. | 📖; ✅ sample range 0–56 (this generator's water level is 0) |
| 1 | Texture triangle ▲ ("A") | Terrain id per node (table §5). `0x40` bit = harbour site; `0x80` unknown | ✅ `0x40` set on 17 nodes; `0x80` never |
| 2 | Texture triangle ▼ ("B") | same ids, the other triangle of the node | 📖 |
| 3 | Roads | not used for fresh maps | ❓ (not examined) |
| 4 | Object index | tree/granite/decoration index; HQ player number at HQ nodes | ✅ HQ nodes hold 0..6 = player number |
| 5 | Object type | bit flags, see §6 | ✅ values seen: 0, 128, 196–198, 200, 204, 205 |
| 6 | Animals | 0 none, 1 rabbit, 2 fox, 3 stag, 4 deer, 5 duck, 6 sheep, 7 deer, 8 duck, 9 donkey | ✅ sample: all 0 |
| 7 | "Unknown/internal" | WLD/SWD contain `0x00` | ✅ all 0 |
| 8 | Build sites | derived buildability, see §7 | ✅ values seen: 1,2,4,9,10,12,13,104,120 |
| 9 | "Unknown/internal" (page 2: fog of war) | everything `7` | ✅ all 7 |
| 10 | Editor cursor (page 2: "icon") | 1 at the editor cursor position, else 0 | ✅ all 0 |
| 11 | Resources | see §8 | ✅ |
| 12 | Shading (gouraud) | 0–128; **game trusts the file**, editor recalculates. Wrong → map looks flat | ✅ range 0–128 in sample |
| 13 | Passable areas | per-node area id 0..249; **254 = impassable** | ✅ ids 0–6 + 254 in sample |

Footer (optional): list of 5-byte animal entries `u8 type, u16 x, u16 y` until `0xFF`. ✅ sample footer is just `FF`.

## 5. Terrain ids (blocks 1 and 2) — Greenland / Wasteland / Winter, 📖

| id | Greenland | Wasteland | Winter | Notes |
|---|---|---|---|---|
| 0x00 | Savannah | Dark steppe | Taiga | buildable |
| 0x01 | Mountain 1 | Mountain 1 | Mountain 1 | mining |
| 0x02 | Snow | Lava (few stones) | Few ice floes | impassable |
| 0x03 | Swamp | Lava (many stones) | Many ice floes | impassable |
| 0x04 | Desert 1 | Wasteland 1 | Ice 1 | buildable |
| 0x05 | **Water** | Moor | Water | water |
| 0x06 | "Buildable water" | buildable moor | buildable water | *bug/exploit texture; see "Island of Hills" bug* |
| 0x07 | Desert 2 | Wasteland 2 | Ice 2 | buildable |
| 0x08–0x0A | Meadow 1–3 | Pasture 1–3 | Taiga/Tundra, Tundra 1–2 | buildable |
| 0x0B–0x0D | Mountain 2–4 | Mountain 2–4 | Mountain 2–4 | mining |
| 0x0E | Steppe | Light steppe | Tundra 3 | buildable |
| 0x0F | Flower meadow | Flower pasture | Tundra 4 | buildable |
| 0x10 | Lava | Lava | Lava | impassable |
| 0x11 | Magenta | Dark red | Black | "void", sharp edge |
| 0x12 | Mountain meadow | Alpine pasture | Snow | |
| 0x13 | Water (ships don't use) | Moor | Water | |
| 0x14–0x16 | Lava 2–4 / magenta | | | unused/odd |
| 0x22 (34) | Buildable mountain 2 | same | same | usable |
| ≥ 0x17 except 0x22 | invalid | | | |

✅ Sample uses ids {0,1,2,4,5,8,9,10,11,12,13,14,15,18,19,34} (Greenland), confirming the generator
produces the "normal" set incl. 19 and 34. (Which ids are *buildable vs. mining vs. impassable* must be
tabulated precisely before building a generator; the "Buildable / Mining / Impassable" semantics are in
`WLD_reference.txt` and `textures.ts` of the settlers2.net repo — **TODO**, see open questions.)

## 6. Object type bit flags (block 5) — 📖 partially ✅

`type` byte for an object; `index` byte (block 4) gives sub-type/quantity.

| value | meaning |
|---|---|
| 0 | none |
| 128 (0x80) | headquarters marker (index = player number) ✅ 7 occurrences |
| 196 (0xC4) / 197 / 198 | tree (families 0/1/2 → see tree table; index 0x30–0x37 pine, 0x70 birch, 0xB0 oak, 0xF0 palm … + animation phase low 3 bits) |
| 200 (0xC8) | landscape decoration (mushrooms, stones, bones, bushes, cacti, stalagmites …) |
| 204 (0xCC) / 205 (0xCD) | granite (index 1–6 = quantity) |

✅ Sample has 196/197/198 (trees, 2,150), 200 (decoration 2,068), 204/205 (granite, ~1,000).
Landscape object index table and tree index table: see the settlers2.net page (`09-sources.md`).

## 7. Build sites (block 8) — 📖 + ✅ observed

Derived from terrain/height/objects. The **game trusts the file** (❓ strongly suspected; not tested). Values:
1 flag, 2 hut (small), 3 house (medium), 4 castle (large), 5 mine, 9 flag next to inaccessible terrain,
12 castle near water, 13 mine near water, 104 (0x68) occupied by tree, 120 (0x78) inaccessible terrain.
Bit 0x80 = "occupied / near occupied" (❓ meaning unclear). ✅ Sample: `4`=4,854 castle sites, 9=7,151, 13=1,447,
12=512, 104=2,205 (trees), 120=18,278 (water/impassable). HQ nodes hold 4 or 12.

**Implication:** a generator must reproduce the build-site calculation (slope + neighbour terrain + objects)
exactly as the editor does. Maps made by RttR editor/generator may need passing through settlers2.net *World
Editor* to "fix and sanitize" them for the original game (📖) — evidence that this derived data matters.

## 8. Resources (block 11) — 📖 ✅

| value | meaning |
|---|---|
| 0 | none |
| 33 (0x21) | water (well sites, on suitable land) |
| 135 (0x87) | fish |
| 0x40–0x47 (64–71) | coal, amount 0–7 |
| 0x48–0x4F (72–79) | iron ore |
| 0x50–0x57 (80–87) | gold |
| 0x58–0x5F (88–95) | granite |

✅ Sample: coal 71 ×891, iron 79 ×779, gold 87 ×299, granite 95 ×300 (every mining cell is at the maximum amount 7), water 33 ×9,683, fish 135 ×1,700.

## 9. Shading (block 12) — 📖 formula, ❓ not independently re-tested

```
shade = 64 + 9*(h[N1]-h[P]) - 3*(h[N2]-h[P]) - 6*(h[N3]-h[P]) - 9*(h[N4]-h[P])   clamp 0..128
```
where P is the node and N1..N4 are four neighbours (N1 = the node above-ish; exact hex neighbour
geometry **to be taken from `MapClass.ts` / `hex.ts` of the MIT repo or `libsiedler2`**). We have not yet
re-derived it against the sample. This is a **cheap verification task** for the next phase.

## 10. Hex grid geometry — ❓

The map is a wrapping ("toroidal") grid in the original/RttR, each node has 6 neighbours with row-parity
dependent offsets. We did **not** verify the neighbour table here. The authoritative references are
`getNodesByIndex` / `getNodesAtRadius` in `Merri/settlers2/src/lib/MapClass.ts` and `libsiedler2`/`s25client`
(`MapCoordinates`, `GetNeighbour`). Wrap-around: RttR/original maps wrap; the settlers2.net generator's *Border*
setting (10) fills the edge with a rim. ❓

## 11. Size limits

| | Value | Status |
|---|---|---|
| Original game max map | ❓ not found in sources | the settlers2.net *old* generator offered 320–1024 sizes (seen in its UI source), not proof of what the game accepts |
| UI width/height | `u16` | ✅ |
| settlers2.net generator "Balanced" target | 192×192 default in sample | ✅ |
| Players | 7 in header arrays (original/10th); RttR supports more via objects | 📖 |
| Areas | 250 | 📖 |
| Title | 19 usable chars (SWD, UP-compatible) | 📖 |

Exact map-size limits of the original game and the **10th Anniversary editor** are still to be determined
(open question Q6).

## 12. Differences original vs. 10th Anniversary

📖/❓: The 10th Anniversary editor *imports* these 2D maps and converts to 3D (✅ now confirmed by the shipped EditorManual: File ▸ Open offers "Settlers II Maps" of the original 1996 game — see `13` §13.4). It is not documented which
SWD features survive the import (harbours, wasteland/winter palettes, height scale, player > 7, object types).
See [`03`](03-s2dng-s2m-format.md).
