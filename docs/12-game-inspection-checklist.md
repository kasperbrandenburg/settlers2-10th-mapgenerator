# 12 — Checklist: what to inspect once the GOG game is installed

> **Status 2026-11-26:** sections A–C (read-only) were executed — results in [`13-install-findings.md`](13-install-findings.md). Sections D–E (editor and generator experiments) were **unblocked** once the Wine input problem was fixed (Retina mode, `13` §13.5) and are now written as a user step-by-step in [`14-user-experiment-guide.md`](14-user-experiment-guide.md). Section F template still applies for the user's report.

Context: the user is installing **GOG "The Settlers 2: 10th Anniversary"** on an **M5 Mac via Porting Kit** (Wine-based wrapper) and will share
the install path. Porting Kit specifics (wrapper layout, Rosetta/Wine version) are ❓ — we have not seen them; the paths below are guesses to be
confirmed.

## Ground rules
- **Read-only.** Never edit files inside the install/wrapper. Do all experiments on **copies** in a scratch folder (outside the repo).
- Do **not** install the Vikings 2009 patch, translations or mods into the original install without asking — they overwrite game files. If we
  need them, clone the wrapper first (or install into a second wrapper).
- Record **names, sizes, hashes and short structural notes** in the repo; **never commit game assets** (maps, textures, executables, scripts).
- (Path received: `~/Games/The Settlers II 10th Anniversary.app`.) Tell us the exact path; if it is inside a `.app` bundle the interesting part is usually the Wine prefix `drive_c/` ❓ (e.g. a
  `Contents/SharedSupport/prefix/drive_c/GOG Games/<game>/` style path — unverified).

## A. Identify the install (5 min)
1. Path of the game folder, Porting Kit wrapper name/version, Wine engine version, whether Rosetta 2 is used.
2. Top-level listing with sizes + SHA-256 of executables (`.exe`), `goggame-*.info`/`.id` files (GOG product id/build), any `version`/`readme`/`patch` files.
3. Does the game start and reach the menu? Does it render in 3D, any crashes? (Screenshots.)
4. **Which content is present** (answers Q1/Q2): any `Vikings`/`add-on` folders; editor executable (names like `*editor*`, `*Karteneditor*`, `*MapEdit*`);
   a map generator executable/menu entry; GOG start-menu/launcher entries listing "Map Editor".

## B. Locate the data (what to read)
5. Directory tree (2–3 levels) with file counts per extension. Expect (❓): `data/…` archives, `language/`, `maps/`, `*.lua`, `*.bin`, `*.s2m`, `*.bmp`.
6. **Shipped maps:** list all `*.s2m`, companion `*.bin`, `*.bmp`, `*.lua`; sizes; naming scheme (campaign/skirmish/multiplayer); player counts if the file name shows it.
7. **User-map and save locations:** where does the game look for custom maps, where does the editor save (game folder vs `Documents`/`AppData` inside the prefix)? Where are saved games (`.sav`)?
8. **Editor presets and settings:** config/preset files (ModDB "Map editor presets" mentions 23 presets + 2 *map generator* presets) — locations, extension, whether text or binary.
9. **Generator output:** where a generated map lands; file names; whether a `.bin`/`.bmp`/`.lua` accompanies it.

## C. File-format spot checks (read-only, on copies)
10. For two or three shipped `.s2m`: first 32 bytes (hex). Expect magic `12 18 09 06` (= `0x06091812`) and the `rc00` game tag (📖 from the MIT decrypter source) — confirms the container assumption in `03`.
11. Run the MIT decrypter (needs Rust; not installed here — install only with consent, Q9) or the ModDB archiver on **copies**; check CRC assertions pass; record
    decompressed sizes. Compare a tiny map vs a large one (does size scale with dimensions? ties to `s2-map-format` `MapSys` layout).
12. Parse one decrypted map with the field list in `s2-map-format` (facts only, no code copying); note where our understanding breaks.

## D. Editor experiments (route A feasibility — highest value)
13. Start the editor. Screenshots of every menu/dialog, esp. **import from original map** and **map generator** (all parameters, ranges, defaults).
14. **Import `samples/settlers2net-generated-192x192.swd`**. Record: accepted/rejected, error text, time, map size shown, heights/terrain look, HQ/portal positions, resources, forests,
    harbours. Save as `.s2m`; note file name, size, companion files; load it in a skirmish; note crashes/buildability.
15. Import 2–3 **very different SWDs** (an official RttR map from `s25maps`, an older small map, a 7-player map) to learn size limits and unsupported features (T1, T6).
16. Controlled mutations of the sample (change only one thing: size, climate id, player count, a height step >5, a missing area table) and re-import — maps rules to behaviour (T3).

## E. Generator experiments (black-box)
17. List every generator parameter with its range, and any presets (names, files). Save screenshots.
18. Generate maps varying **one parameter at a time** (size, players, mountains, water, forests, resources, seed if any); copy outputs; run C-steps on them.
19. **Determinism:** same parameters twice → byte-identical? Is there a seed field/hidden seed?
20. Metrics per generated map (script later): land/water %, mountain %, connected land areas, HQ/start spacing, resources per start, forest density, height histogram.

## F. Report back (template)
```
Install path:
Product build / patch level (goggame files):
Wine engine / Porting Kit version, Rosetta:
Editor present? Generator present? How launched?
Map/user-map/save/preset folders:
.s2m header check (hex of first 32 bytes):
SWD import result (A/B/C… with screenshots):
Generator parameters (list) + presets:
Anything that crashed:
```

## G. What each result decides
| Result | Decision it feeds |
|---|---|
| Editor + generator present (A4) | Whether black-box analysis (`04`) is possible without Vikings |
| `.s2m` header matches (C10) | Container assumption → whether a direct writer is even conceivable |
| SWD import works (D14) | **Route A is viable** (`06` §6.2) |
| Import rejects/garbles | Need route B/C or SWD adjustments; informs validator rules |
| Port runs the editor | In-game testing on the same Mac (answers Q3) |
