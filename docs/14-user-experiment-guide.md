# 14 — Experiment guide for the user (editor, SWD import, generator)

Goal: get **ground truth from the real editor** with a minimum of effort. Everything is read-only for the game folder;
you only *create* files in one scratch folder. Total time ≈ 30–45 min. Do the parts in order; if a step fails, write down what happened and **skip to the report** (§Report) — a failure is also a result.

**Where to leave files (important):** `~/Documents/s2-experiments/`
(In the Wine editor's file dialogs this is **"My Documents" → `s2-experiments`** — the wrapper maps *My Documents* to your Mac `~/Documents`.)
Create it once in Terminal: `mkdir -p ~/Documents/s2-experiments/in` — then copy the sample in:
`cp ~/git/personal/settler2-10y-mapgenerator/samples/settlers2net-generated-192x192.swd ~/Documents/s2-experiments/in/`

Naming rule: use **exactly** the file names given below, so we can find and decode them with `tools/s2m_container.py`.
Keep a text file `~/Documents/s2-experiments/NOTES.txt` and paste answers there (template at the end). Screenshots: macOS `Cmd+Shift+4` → save into the same folder as `shot-<step>.png`.

---

## Part 1 — Start the editor and do a round-trip (≈ 5 min)

1. Run the **editor**, not the game: the file is `bin/S2DNGEditor.exe` in the game folder. In Wineskin, set the wrapper's program to it (Wineskin ▸ Advanced ▸ *Browse…* ▸ choose `S2DNGEditor.exe`) or use the shortcut Porting Kit created for "Editor" if one exists. (Switch back to `S2DNG.exe` afterwards if you want to play.)
   - Report: does it start? Do menus, mouse and keyboard work (Retina off)? Any error messages? Screenshot `shot-1-editor.png`.
2. **File ▸ Open** → leave the file type at *Maps Settlers II DNG* → open the shipped map **`tutorial01`** (game folder `data/maps/tutorialMaps/`).
3. **File ▸ Save as…** → save into `My Documents\s2-experiments` as **`baseline_tutorial01_resaved.s2m`** (don't overwrite the original).
   - Report: where did the dialog start (default folder)? Did it also create other files next to it (`.bmp`, `.bin`, `.lua`)? Leave any such files in place.  
4. **Tools ▸ Statistics** (or the Statistics window): screenshot `shot-1-stats-tutorial01.png`. 
**Answer: I saved it here:** ~/git/personal/settler2-10y-mapgenerator/data/shot-1-stats-tutorial01.png

## Part 2 — Import our SWD (the key route-A test) (≈ 10 min)

5. **File ▸ Open**. In the file-type drop-down choose **"Settlers II Maps"** (= original 1996 maps). Navigate to `My Documents\s2-experiments\in\` and open
   `settlers2net-generated-192x192.swd` (if the file doesn't show, try the "all files" filter or tell us the exact list of file types offered).
    - Report **exactly**: accepted or rejected? Error text (copy/screenshot `shot-2-error.png`)? Did the editor crash? How long did it take?
    - > **User answer:** *This crashed the editor.* ❗ **Key result** — analysis and follow-up tests in [`15`](15-first-editor-results.md) §15.1. **Steps 6–10 are therefore on hold; do Part 2b first.**
6. If it opened: screenshot the whole map (`shot-2-import.png`) and answer: map size shown? Does terrain look right (water/land/mountains)? How many start positions (the SWD has **7** players, the editor supports **6**)? Are trees/mountains/resources present? Is it flat/odd-looking anywhere?
7. Run **Tools ▸ Map Validation** with "Only indicate errors, do not fix" ticked. Copy the result text into `NOTES.txt` (or screenshot `shot-2-validate.png`). **Do not apply fixes.**
8. Open the **Statistics** window: screenshot `shot-2-stats.png` (sites for small/medium/large buildings, usable area, water…).
9. **File ▸ Save as…** → **`import_sample192.s2m`** in `s2-experiments`. Leave created side files.
10. *(Optional, only if easy)* start the **game**, find this map in free-play/skirmish (the game may need the file in its own maps folder — tell us where you had to copy it; **copy, don't move**) and note: does it load, is the HQ placed, can you build, any crash?

## Part 2b — Find out why the import crashed (≈ 10 min, **do this next**)

> **Coordinates (verified 21:55):** the editor's status bar default **"Fine"** shows **4× the logic cell numbers** (odd rows +2 in X): Fine = (4x + 2·(y&1), 4y). Our tools/docs use **logic** numbers. When you report a position, say *which* display was active, or switch View ▸ Coordinate Display ▸ **Logic** to read logic numbers directly. Example: Fine (86,108) = logic (21,27); tutorial01's original start logic (45,38) = Fine (182,152).
>
> **When you compare two maps, always send the exact numbers** — Statistics ▸ *Save to File* text plus the Usable-Area block (large/medium/small sites, **Water N (P %)**) and the height min/max (a screenshot is fine if the digits are readable). Impressions like "about the same" can't tell +0 from +91 cells.
>
> **21:15 — route B chosen; the new, shorter test list is [`16-route-b-plan.md`](16-route-b-plan.md) §16.5 (files in `~/Documents/s2-experiments/routeB/`). Do that first; Parts 3–7 below (generator controls, determinism, samples) remain valid afterwards.**
>
> **RESULT 21:08 — Part 2b is essentially answered: the unmodified original map `ctrl_OMAP02…` with the correct filter ("Settlers II maps", per your screenshot) fails with the same log line ⇒ the editor's SWD/WLD open is not usable in this build. You can skip the rest of Part 2b** (optionally open `ctrl_OMAP02_as_lowercase.swd` and `ctrl_MISS201…WLD` once each for completeness — we read the log). **Next: Parts 3–6 (generator controls, determinism, one-parameter samples, hand-made maps) and the new Part 7.** Details: [`15`](15-first-editor-results.md) §15.1.
>
> **Earlier status 21:07:** `v1_players6.swd` ❌, `v2_tex34.swd` ❌, `v3_players6_tex34.swd` ❌ — all crash (user reports; log confirms). The game log shows *why* (`FCC mismatch … D_V1 != rc00`, see [`15`](15-first-editor-results.md) §15.1): the editor read the `.swd` as an `rc00` container. **You don't need to copy error text any more — we read the log `~/Documents/S2/dumps/Logfile_0.txt` ourselves after each attempt.** Just tell us *which files you opened, in which order, and which file-type entry was selected.*

Do these (restart the editor after a crash; **one attempt per file, note the order**):

1. **Screenshot the Open dialog's file-type drop-down** with the list expanded (every entry visible) → `shot-2b-filetypes.png`. Write down which entry was selected when the crashes happened (default "Maps Settlers II DNG" or "Settlers II Maps").
2. Open `ctrl_OMAP02_original_5players_160x144.SWD` with the file type set to **"Settlers II Maps"**.
3. If that crashed: restart, open the **same file** with the **other** file type (e.g. "Maps Settlers II DNG" or "All files" if offered).
4. Open `ctrl_OMAP02_as_lowercase.swd` (same map, lower-case extension) with "Settlers II Maps".
5. Open `ctrl_MISS201_original_campaign_wld_192x192.WLD` (original campaign map, `.WLD`) with "Settlers II Maps".
6. *(optional, only if one of these opened)* `ctrl_FANTASY_original_4players_224x192.SWD`, `v3_players6_tex34.swd`; for anything that opens do steps 6–9 of Part 2 (screenshot, validation, stats **Save to File** as `stats_<name>.txt`, Save as `import_<name>.s2m`).

Report: "opened in order …; selected file type …; anything that did **not** crash". Also: **does the *game* (not the editor) have any way to open original maps?** (just a yes/no, optional).

What each outcome means: [`15`](15-first-editor-results.md) decision tree. *(The earlier variants `v1..v3` stay in `in/`; content variants are on hold until some original map opens.)*

---

## Part 3 — Record the generator's controls (≈ 5 min)

11. **File ▸ New** → size **125×125** (then also look at the other size choices). Open the **Map generator** dialog (menu *Tools*, or the toolbar; tell us where it was).
12. Screenshot the whole dialog at defaults: `shot-3-generator.png` (if it has tabs/scrolling, one screenshot each).
13. In `NOTES.txt` write for every control: **name · type (slider/checkbox/list) · default · min/max (move slider to both ends)**. Also: is the **Random-Seed** field editable (typeable number) or only filled by the *New* button? Which presets exist in the *Presets* list?

## Part 4 — Determinism check (≈ 5 min)

14. In the generator at **125×125** with default settings, type seed **12345** (if the field is read-only, press *New* once and note the number it shows — use that number everywhere below instead of 12345). Click **Generate**. **Save as** `gen_seed12345_a.s2m`.
15. **File ▸ New** again (125×125), open the generator, set the **same seed and the same settings**, Generate, **Save as** `gen_seed12345_b.s2m`.
16. Same again but **only the seed changed** to **54321** → `gen_seed54321.s2m`.
   - Report: do `a` and `b` *look* identical? (We will compare bytes ourselves.) Did Generate take noticeable time? Any message boxes?

## Part 5 — One-parameter-at-a-time samples (≈ 10 min; do as many as you have patience for, in this order)

For each file: **New 125×125 → generator → seed 12345 → change only the named setting → Generate → Save as**.

| # | Change (everything else default) | File name |
|---|---|---|
| 17 | **Land (%)** to minimum | `gen_land_min.s2m` |
| 18 | **Land (%)** to maximum | `gen_land_max.s2m` |
| 19 | **Mountain height** to maximum | `gen_mountain_max.s2m` |
| 20 | **Reflection: mirror X (2 players)** | `gen_mirror_x.s2m` |
| 21 | **Reflection: mirror X+Y (4 players)** + *Set start positions* ticked | `gen_mirror_xy_starts.s2m` |
| 22 | **Graphics set: Mediterran** | `gen_mediterran.s2m` |
| 23 | **Map size 255×255** (default settings) | `gen_size255.s2m` |

24. Also **Save… a preset** in the generator named `baseline` (Presets ▸ *Save…*). Tell us you did it; we can find the preset file ourselves by modification time (read-only search).

## Part 6 — Minimal hand-made maps (≈ 5 min)

25. **File ▸ New ▸ 80×80** → do nothing else → **Save as** `hand_80_blank.s2m`. (Smallest possible "empty" map-only sample.)
26. On the same map: add some land (use *Fill* / patterns), set **2 start positions** (Start positions mode), **Save as** `hand_80_2starts.s2m`.
27. **File ▸ Save texture of current map** (overview bitmap) → `hand_80_2starts_overview.bmp`.

## Part 7 — Height-map import (route C feasibility, ≈ 10 min) — *new*

We will generate grey-scale height images ourselves; first check what the editor accepts. In the editor use the **Import height map** dialog (reached from the Map generator via *Use Height Map*, or from a File/Tools entry — tell us where it is).
28. Screenshot the whole dialog (`shot-7-heightmap.png`) and list its fields (source file type/extension filters, target size list, "Height 0 (water) at", "Height scaling", "Random height").
29. Which **image formats** does the file picker accept (BMP/PNG/TGA/JPG…)? Try any small image you have (e.g. the `baseline_tutorial01_resaved.bmp` preview) → import to **80×80** → look at the result → **Save as** `heightmap_test.s2m`. Note what you see (is it plausible terrain? sea level?) and any message/crash.

## Report (≈ 3 min)

Paste this into `NOTES.txt` and send us the text (or just say "done" — we can read the folder):

```
Editor started: yes/no   Input works: yes/no   Errors:
Default save folder of the editor:        Side files created (.bmp/.bin/.lua):
SWD import: accepted/rejected  Error text:
  Map size shown:   Start positions count:   Looks right? y/n  Notes:
  Validation result:
  Game load of import_sample192.s2m (optional): loads? HQ? crash?
Generator location in menu:
Controls (name | type | default | min–max):
Seed field editable: yes/no   Presets present:
a vs b look identical: yes/no/unknown     Generate time:
Which Part-5 samples were saved:
Anything surprising / crashes:
```

## What we do with it (so you know why each file matters)

| File(s) | We learn |
|---|---|
| `baseline_tutorial01_resaved.s2m` vs original | what the editor rewrites on save ⇒ minimal valid `.s2m` content |
| `import_sample192.s2m` + your notes | **route A viability**, import fidelity, 7-vs-6 player handling, limits |
| `gen_seed12345_a/b`, `gen_seed54321` | whether the in-game generator is deterministic and what a seed changes |
| `gen_land_*`, `gen_mountain_max`, `gen_mirror_*`, `gen_mediterran`, `gen_size255` | how each parameter alters heights/patterns/resources/start positions ⇒ algorithm hints, size limits |
| `hand_80_blank`, `hand_80_2starts` | smallest map-only payload structure; start-position encoding |
| Generator-control list | the feature baseline our own generator should match or beat |

We decode the files **read-only** with `python3 tools/s2m_container.py <file> [decoded.bin]` and keep decoded data out of git.
Please don't edit or delete the originals in the game folder; all new files stay in `~/Documents/s2-experiments/`.
