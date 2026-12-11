# 15 — First editor results: re-save comparison, import crash, stats reference

Date 2026-11-26 ~21:00. Inputs: user's answers in `14`, `~/Documents/s2-experiments/baseline_tutorial01_resaved.{s2m,bmp}`, the editor *Statistics* window
(screenshot + the text written by its "Save to File"). Tags: ✅ verified by us · 📖 stated by someone else · ❓ hypothesis/unknown.

## 15.1 KEY RESULT: importing our SWD crashed the editor ✅ (user report)

> **FINAL (21:08): route A via File ▸ Open is DEAD in this editor build.** The user's Open-dialog screenshot shows *Files of type: "Settlers II maps"* selected (✅ correct filter) and the unmodified original Blue Byte map `ctrl_OMAP02_original_5players_160x144.SWD` selected; the log then shows `21:08:07 … ctrl_OMAP02_original_5players_160x144.SWD: FCC mismatch 31565f44 != 30306372` (✅ same failure). See §15.1 "Conclusion".
>
> **Earlier status (21:07):** sample ❌ · `v1_players6` ❌ · `v2_tex34` ❌ · `v3_players6_tex34` ❌ (all crash; game log: `FCC mismatch D_V1 != rc00`). Not yet tried: the original-map controls (`ctrl_*`). **Root cause is now believed to be at the file-type/loader level, not map content** — see the update below.

`settlers2net-generated-192x192.swd` opened via File ▸ Open ▸ "Settlers II Maps" **crashed the 10th Anniversary editor** (no further detail given: no error text, ❓ crash timing, ❓ whether a dialog appeared first).
This is the main finding of this round: **route A (SWD → editor import) is *not* proven; with this file it fails.** It is **not** evidence that the route is impossible — the file may simply be outside what the importer accepts.

### What differs between our sample and real original-game maps (✅ computed by us)
We compared the sample against five original-game maps (OMAP02, FANTASY, AKARTE12, MISS201, Canyon — fetched from the MIT-licensed settlers2.net repo into a scratch folder, **not committed**; they are Blue Byte/community maps):

| Property | Our sample (settlers2.net generator) | Original maps |
|---|---|---|
| Players in header | **7** (HQ markers for all 7) | 2–5 (OMAP02 5, FANTASY 4, AKARTE12 3, MISS201 3, Canyon 2) |
| Terrain id **34** (0x22, "buildable mountain 2") | **used (596 + 605 nodes)** | **never used** |
| Map size | 192×192 | 208×112, 256×96, 224×192, 160×144, 192×192 (MISS201 is also 192×192) — sizes are **not** limited to the editor's 80/125/170/200/255 list |
| Other layers (object types, resources, animals, blocks 7/9/10, areas table) | within the value ranges seen in originals | — |
| Editor-cursor layer (block 10) | all 0 | has a 1 somewhere (cursor position) |
| Title/author | `Generated map` / `MapGen@Settlers2Net` | normal |

Everything else we compared (texture flag bits, object types, build-site and resource values, area table consistency) is **inside the value ranges of the originals**, so these are the only differences we found.

### UPDATE 21:05 — user: `v1_players6.swd` also crashes ✅, and the game's own log explains why ✅

1. **v1 (6 players) crashes too** ⇒ the 7th player alone is **not** the cause (H1 weakened: it cannot be the *only* cause).
2. **The game writes a log**: `~/Documents/S2/dumps/Logfile_N.txt` (= `My Documents\S2\dumps` inside Wine; newest is `Logfile_0.txt`; `comm.log` is the network log). We read it (read-only) after both crashes. Both contain exactly one decisive line:

```
20:56:18 - file C:\users\...\My Documents\s2-experiments\in\settlers2net-generated-192x192.swd: FCC mismatch 31565f44 != 30306372
21:05:22 - file C:\users\...\My Documents\s2-experiments\in\v1_players6.swd: FCC mismatch 31565f44 != 30306372
21:06:17 - file C:\users\...\My Documents\s2-experiments\in\v2_tex34.swd: FCC mismatch 31565f44 != 30306372
21:06:53 - file C:\users\...\My Documents\s2-experiments\in\v3_players6_tex34.swd: FCC mismatch 31565f44 != 30306372
```
`0x30306372` is the little-endian value of the ASCII tag **`rc00`** (✅ bytes 4–7 of every `.s2m`, see `13` §13.3). `0x31565f44` is **`D_V1`** = bytes 4–7 of an SWD (`WORLD_V1.0` → `W O R L [D _ V 1] . 0`) ✅ computed.

✅ **User reports `v1_players6.swd`, `v2_tex34.swd` and `v3_players6_tex34.swd` all crash, and the log shows the identical line for each — our prediction held.** Four SWD files (original sample, 6 players, terrain 34 replaced, both changes) fail the same way at the same check: **content fixes (players, terrain id, or both) are conclusively not the cure** — H1 and H2 are ruled out as sufficient fixes (and, since the check precedes content parsing, almost certainly as causes).

**So the editor's file loader read our `.swd` as if it were an `rc00` container, compared the 4-byte tag at offset 4, and rejected it — and then crashed instead of reporting the error.** The failure happens **before any map content (players, textures, size, derived layers) is looked at.**

Consequences (✅ logical, ❓ not yet confirmed by the controls):
- **H1–H4 (content differences) are very probably irrelevant**; the original-map controls are *predicted to produce the same log line and crash* (prediction confirmed for v1, v2, v3; controls pending — we read the log after the user opens them).
- Either the "Settlers II Maps" file type is **not actually handled by an SWD parser in this build/path**, or the wrong filter/loader was used (❓ we do not know which file type the user selected), or the importer expects a different kind of input than raw `.swd` files (❓). The manual says original maps can be opened (📖); the shipped behaviour contradicts the plain reading of it.
- The crash is an **unhandled error path** after the failed tag check (✅ observed: log line, then crash).

### Conclusion (21:08) ✅
- G1 (wrong filter) is **excluded**: the user had "Settlers II maps" selected (Open dialog screenshot; also "Open as read-only" unticked).
- H1–H4, H6 (content / extension case) are **excluded** as explanations: a genuine, unmodified, original-game map (OMAP02, 5 players, 160×144, upper-case `.SWD`) fails with the **identical** log line.
- What remains is **G2/G3: in this GOG build (editor v1.0.0.1, game build 11757) the "Settlers II maps" open path hands the file to the `rc00` container loader and then crashes**; the SWD/WLD converter described in the manual is **not functional here** (❓ whether it is absent, broken under Wine 6.0.2, or expects another kind of file — undetermined; `ctrl_OMAP02_as_lowercase` and `ctrl_MISS201…WLD` are untested but expected to fail the same way).
- **Practical conclusion: do not rely on File ▸ Open of SWD/WLD.** Route A as designed ("generate SWD, import in editor") is **abandoned** unless a different editor build (e.g. the Vikings 2009 patch's editor, ModDB) turns out to have a working importer (needs the user's consent and a copied wrapper; ❓ unlikely to be worth it).
- **Remaining ways to get our content into a playable `.s2m`:** (B) write `.s2m` ourselves by template-and-patch / serializer (`15.2` shows editor re-saves are byte-identical apart from name, GUID-like field, counter); (C) use the editor's own **"Import height map"** / generator "Use Height Map" with images **we generate** (heights from a bitmap, 80–255 px; then the editor builds the map and the user saves it) — lower fidelity but needs no format work, good as an early end-to-end test.

### Hypotheses (superseded by the conclusion above; kept for the record), re-ranked (all ❓ unless stated)
| Rank | Hypothesis | Evidence / how to test |
|---|---|---|
| **1** | **G1: the editor's Open path used the `rc00` loader for our `.swd`** — wrong filter chosen, or filter irrelevant (loader picked another way). | Ask the user which file type was selected; screenshot the dropdown. Test: open `ctrl_OMAP02_*` with *each* available filter and read the log line after each attempt. |
| 2 | **G2: this GOG build (editor v1.0.0.1, game build 11757) does not include a working original-map importer** (the manual describes it, but the feature may need the Gold/Vikings 2009 editor or a different file type/extension). | If the original-map controls fail with the *same* log line under every filter ⇒ G2 (route A impossible with this editor). |
| 3 | G3: the importer wants a specific *kind* of original map (e.g. `WORLD###.DAT`/`.WLD` only, or the game's own folder layout/`CONTI` data) rather than `.swd`. | Controls with `.WLD` (`ctrl_MISS201_*.WLD`) and lower-case (`ctrl_OMAP02_as_lowercase.swd`). |
| 4 | H1 (7 players), H2 (terrain id 34), H4 (derived layers), H3 (size), H6 (extension case) — *content/header hypotheses* | **Only matter if a control original map opens.** Parked; variants `v2`, `v3` already exist; further variants (size, zeroed derived layers, header tags) are **deliberately not being sent** until a control opens, because the log shows the failure precedes content parsing. |
| 5 | H5: Wine-specific issue | Can't separate from G2 without a native Windows run; low priority. |

### Next tests (cheap; the log lets us read results ourselves)
The user only has to **try to open** each file (File ▸ Open); we read `~/Documents/S2/dumps/Logfile_0.txt` afterwards — no need to transcribe error text. Files in `~/Documents/s2-experiments/in/`:
`ctrl_OMAP02_original_5players_160x144.SWD` (try under **both** file-type filters), `ctrl_OMAP02_as_lowercase.swd`, `ctrl_MISS201_original_campaign_wld_192x192.WLD`, `ctrl_FANTASY_original_4players_224x192.SWD`, `v2_tex34.swd`, `v3_players6_tex34.swd`.
Also need: **screenshot of the Open dialog's file-type dropdown** (all entries and their patterns) and **which entry was selected** for the crashes.

### Decision tree
- **Any control opens** ⇒ route A works for *some* maps; then bisect content (H1–H4) with `v1..v3` and further variants.
- **All controls give the FCC line, under every filter** ⇒ **route A is dead for this editor build** (move it to the dead-ends file); proceed with **route B (template-and-patch `.s2m`)**, which `15.2` shows is feasible, using the editor's own generator/"Import height map" for creating content when needed.
- **Open dialog offers only `.s2m`-style patterns** ⇒ the manual's "Settlers II Maps" refers to something else (e.g. savegames of the old game, `.sav`); investigate with the manual text.

## 15.2 Re-save comparison (`tutorial01`): the editor round-trips almost byte-exactly ✅

Decoded both `.s2m` files with `tools/s2m_container.py` (CRC and size valid for both). Container: same magic, game tag, key CRC; decoded size identical (**940,544 bytes — both padded to a multiple of 512 with trailing zeros**; real content 940,435 vs 940,452 bytes).
Payload differences (after aligning for the longer name) are **exactly three**:

| Where (decoded offset) | Change | Interpretation |
|---|---|---|
| 0x24–0x2F | name string `tutorial01` (len 10) → `baseline_tutorial01_resaved` (len 27) | ✅ **the map name = the file name** is stored as a length-prefixed string once, so the payload shifts by 17 bytes |
| ~0xF6 (246), **16 bytes** after a `0x00000009 / 0x00000001` pair | different random-looking 16 bytes | ❓ most likely a **GUID/uuid** regenerated on save (`767f0937…` → `f54600af…`) |
| ~0x83FD2 (540,626), one `u32` after a block of `FF`×16 | `0` → `1` | ✅ (resolved in `16`) this is the **`VersionI` version field of the `Map Exploration` struct** (0 in shipped files, 1 in the editor's output) — a format version, not a counter; the 16-byte field is the MapInfo `Core UUID` (map id) |

Everything else — **all 940 KB of elevation, patterns, objects, resources, start positions — is identical**. Consequences:
1. ✅ The editor does **not** recompute or re-encode map data on a plain load/save: a faithful `.s2m` reader/writer is feasible (changing name length changes offsets but nothing else needs recomputation, at least for this map).
2. ✅ A `.s2m` **minimal valid file** can be produced by taking a real one and editing fields — a good route-B bootstrap: "template + patch" before a full serializer.
3. ✅ Saving also writes **`<name>.bmp`** (128×128, 32-bit, 65,592 bytes — same format/size as the shipped previews; the AdK tool README says the preview must exist, so any `.s2m` writer must also emit this bitmap). No `.bin`, `.lua` were created (✅ folder listing: only `.s2m` and `.bmp`).
4. Default save location was the folder the user chose (My Documents → our experiments folder, ✅ the files are there); the default start folder of the dialog was not reported (❓).

## 15.3 Editor "Statistics" window — reference metrics for our validator ✅

Statistics of `tutorial01` as shown by the editor (screenshot kept locally under `~/Documents/s2-experiments/shot-1-stats-tutorial01.png`; not committed — game UI/screenshot):

| Metric | Value | Check |
|---|---|---|
| Map | 80×80 = 6,400 cells | |
| Min / max height | **−22890 / 24015** | integer elevation units (sea level 0); the decoded payload stores `i32` elevations of the same magnitude (e.g. −8598…) ✅ same unit as the file |
| Sites for large buildings | **825 (12 %)** | 825/6400 = 12.9 % → the UI **truncates** the percentage ✅ |
| Sites for medium buildings | **311 (4 %)** | 311/6400 = 4.9 % ✅ |
| Sites for small buildings | **136 (2 %)** | 136/6400 = 2.1 % ✅ |
| Water | **2,925 (45 %)** | 2925/6400 = 45.7 % ✅ |
| Goods (resources) | Fish 550, Coal 87, IronOre 48, Stone 23, Gold 22 | coal ≈ 2×iron + gold? 87 vs 2×48+22 = 118 — the manual's *tip*, not a rule ✅ |
| Animals | 6 Deer | |
| Patterns (terrain textures) | seaground 3194, meadow 1190, meadow dark small 477, rock big 209, leaf 196, earth 191, sand 162, meadow leaf 154, meadow yellow flowers 123, (RES) rocky earth 97, seaground plants 90, rock 86, meadow bright 53, snow 48, rock small 34, swamp land 22, stone ground 22, (RES) rocky earth big 19, (RES) rocky plants 11, swamp water 11, meadow red flowers 9, rock stretched x 2 | ✅ shows the **pattern names** the editor/game use (cf. `PatternType` ids in `03`) |
| Deposits (trees/stones) | FirA 336, FirB 252, BroadLeafA 83, BroadLeafC 29, BroadLeafB 18, BirchA 14, BirchB 13, BirchC 6, StoneRessourceA05 8, StoneResourceA02 5, StoneRessourceA04 4, StoneResourceA01 3 | ✅ |
| Doodads | 31 kinds, ≈1,460 objects (flower yellow 367, grass translucent 253, …) | ✅ |
| Ambients | water waves 6, bright Forest with birds 2, Middle Desert Wind 1, swamp 1 | ✅ |

**"Save to File" format ✅:** plain ASCII text, CRLF line endings, written by the editor's *Save to File* button. It contains **only the object lists, not** height range or usable-area numbers. Structure: a header line `--------------------- X` where X is the **first letter** of the list
(D = Doodads, D = Deposits, A = Animals, G = Goods, P = Patterns, A = Ambients — **two lists share D and two share A; they appear in that order**), then lines `<count> - <name>` sorted by count descending, blank line between lists.
(The user's save went to `in/shot-1-stats-tutorial01.png` by mistake — the *file name* ended in `.png` but the content is this text. We copied it to `~/Documents/s2-experiments/stats_tutorial01_savetofile.txt`.)
So the **usable-area numbers, height min/max and water share must be copied by hand or from a screenshot**; object/pattern/resource counts can come from the text file.

How we will use it: our validator should compute the same quantities from a decoded `.s2m` (sites by size, water cells, object counts per type) and match the editor's numbers on the 36 shipped maps + the user's saved maps (**calibration**, like the SWD derived-layer calibration in `06` §6.6).
Open: the exact definition of "sites" (is it the `for_building` grid-state flag by building size? ❓) and of "water" (cell count where all corners are below 0? ❓).

## 15.4 Other things learned
- The user placed a screenshot in the repo (`data/`). It is a screenshot of the game's editor UI showing shipped-map data, so we **keep it out of git** (`data/` is in `.gitignore`) and store it at `~/Documents/s2-experiments/`.
- Stats on the shipped `tutorial01`: 45 % water, only 12 % large sites ⇒ useful baseline for "what a playable map looks like" metrics.
- Original-game map sizes are free-form multiples of 16/32 (e.g. 208×112); the 10th Anniversary's own maps are square 80–240 (`13`).
