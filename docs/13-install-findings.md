# 13 — Findings from the installed GOG game (read-only inspection)

Inspected 2026-11-26 ~20:30. Install: Porting Kit / **Wineskin** wrapper
`~/Games/The Settlers II 10th Anniversary.app` (1.3 GB).
**Nothing in the install was modified**; files were read in place or copied to a scratch folder (`/tmp`, outside the repo).
No game assets are committed — only names, sizes, hashes, counts and our own derived statistics.
Tags: ✅ verified by us here · 📖 stated by shipped documentation/other source · ❓ unknown/assumption.

## 13.1 Wrapper layout ✅

| Item | Value |
|---|---|
| Wrapper type | Wineskin ("Ported by Paul The Tall", wrapper version string `3.0.6_2`, Porting Kit) |
| Wine engine | `WS11WineCX21.2.0` — Wine 6.0.2 from CrossOver 21.2 (a 2021 engine), **32-bit prefix** (`WINEARCH=win32` in the winetricks log) |
| Game root (inside prefix) | `Contents/SharedSupport/prefix/drive_c/GOG Games/The Settlers II - 10th Anniversary/` (also reachable as `Contents/drive_c/…`) |
| Wrapper start program | `/GOG Games/The Settlers II - 10th Anniversary/bin/S2DNG.exe` (Program Flags empty; GOG's own launch task passes `-fullscreen`) |
| User data (inside prefix) | `drive_c/users/Wineskin/Local Settings/Application Data/S2/` (shader cache + per-map `.info`); `drive_c/users/<mac user>` is a symlink to `Wineskin`. GOG's `goglog.ini` also lists `My Documents\S2` as a data dir (not present yet ⇒ saves/user maps will likely appear there ❓) |
| GOG product | id `1207659163`, buildId `52350507780955890` (`goggame-1207659163.info`), English |

SHA-256 of key binaries (for identifying the build later):

| File | Size | SHA-256 |
|---|---|---|
| `bin/S2DNG.exe` | 1,165,312 | `484a8afc396df4ae0e9429b604993dcb5e238f2c0f0fe6d5085ab4620af548b7` |
| `bin/S2DNGEditor.exe` | 1,655,296 | `0d16b072a1ca35e78131e2d37daedc232fdc1c969a873e889ffbbf3d6ed54f82` |
| `bin/Editor_English.dll` | 94,208 | `64febb8b8aa72625ea917dc8f16d6995fb5485cee708e874f1a01dbd14fc3ae9` |

## 13.2 Which content is present ✅ (answers Q1/Q2)

- **The map editor IS installed**: `bin/S2DNGEditor.exe` (version resource 1.0.0.1, "The Settlers II - 10th Anniversary - Map Editor", Funatics Studio alpha)
  with `Editor_English.dll`; GOG lists it as a play task "Editor" (`bin/S2DNGEditor.exe`, workingDir `bin`). Also `EditorManual.pdf` / `EditorManual_Print.pdf`.
- **The editor contains a "Map generator" dialog** — ✅ its dialog resources/strings are in `Editor_English.dll` (see §13.4). We have **not run it**.
  This contradicts our earlier reading of PCGamingWiki ("GOG does not include the Vikings expansion", which we had taken to mean there is no generator): the generator UI is
  in the base GOG editor. Whether it is fully functional is ❓ (needs a working editor session).
- **No Vikings add-on**: building folders are only `PB_C_*` (Chinese), `PB_N_*` (Nubians), `PB_R_*` (Romans); no Viking assets. (A "Vikings" string exists in the editor DLL's string table — likely a leftover race name; ❓.)
- 36 map files: 4 tutorial, 10 campaign, 20 "free game" (`sp01…sp11` single-player, `MP_2P/4P/6P_*` multiplayer) and 2 in `data/map/` (`Presentation.s2m`, `X_MediterranDemo.s2m`).
- 12 per-map `.bin` files in `data/settings/` (688 bytes each, **plain** little-endian data — looks like day-time/lighting parameters; the editor manual/strings say weather/time-of-day is stored in `<mapname>.bin`).
  Each shipped free-game/campaign map also has a `.bmp` (128×128, 32-bit, 65,592 bytes) preview, and campaign/tutorial maps have a `.lua` script (**encrypted** — see §13.3).
- Editor presets (Logical Editor): `data/Editor/LogicalEditor/Presets/*.lep` — CreateFish, CreateSeaground, FillWithGras, RemoveFish, RemoveInvalidResources, SetBorderToWaterHeight, SetHeightToZero (binary, not yet parsed).
  Editor helper scripts `data/scripts/editor/{copypaste,scatter}.lua` are `rc00`-encrypted. **No generator-preset files are installed by default** (the ModDB "map generator preset examples" would be user-added ❓).

## 13.3 `.s2m` container — VERIFIED on all 36 shipped maps ✅

First 20 bytes of every map: `12 18 09 06` (`0x06091812`) · `72 63 30 30` (`"rc00"`) · u32 CRC32 of decoded payload · u32 `0xD7E4A7F3` (= CRC32 of the fixed per-game key — identical in all files) · u32 decoded size.
Our independent Python re-implementation (`tools/s2m_container.py`, following the MIT decrypter's algorithm) **decodes all 36 maps and the payload CRC32 and size match for every one**.
So `docs/03`'s container description is now ✅ verified (key, XOR keystream, LZSS). One implementation detail differed from the textbook: LZSS ring buffer initial write position is **1008**
(found by brute force against the CRC).
`.lua` and editor-script files use the same `rc00` container (the `.lua` files begin `rc00`); we did not decode them.

Decoded payload (✅ observation, ❓ interpretation) — begins with small little-endian `u32` fields and a length-prefixed map name (e.g. `tutorial01`), then width and height (`u32`, `u32`).
About 316 bytes later there is a second (w,h) pair equal to **(4·w+1, 4·h+1)** — the elevation grid is sampled at 4× resolution plus one. Payload size ≈ 100–150 bytes per map cell.
`.info` files in the user-data dir use the same serialisation style but are not encrypted.

Map dimensions (✅ where the 4w+1 pattern holds at the usual offset; square in every case):

| Map | Size | | Map | Size |
|---|---|---|---|---|
| tutorial01/02/03 | 80 | | MP_4P_Fight / Fight2 | 80 |
| tutorial04 | 150 | | MP_4P_DeathValley / crossroads | 110 |
| sp01 big_fish / sp03 / sp06 / sp07 / sp08 | 125 | | MP_4P_black_hole / MP_6P_the_others | 120 |
| sp02 the_river | 110 | | MP_4P_Close_Frontier | 135 |
| sp04 lavaland | 105 | | MP_2P_Storm_Coast / sp11 | 170 |
| sp05 the_forest / sp10 rat_race | 115 | | MP_2P_Summer_Breeze | 200 |
| campaign01 | 100 | | MP_6P_Paradise_Island | **240** |

Campaign 02–10, `Presentation`, `X_MediterranDemo` have a different header layout — sizes not extracted (❓; likely 100–170). The editor's "New map" and "Import height map" dialogs offer **80, 125, 170, 200, 255** (✅ dialog strings),
so shipped maps use many sizes between 80 and 240 and the editor UI maximum is **255** ✅ (UI list; actual hard limit ❓).

## 13.4 Editor and generator capabilities (from `Editor_English.dll` UI strings and `EditorManual.pdf`)

**Manual (📖, we read it):**
- File ▸ Open can load either "Maps Settlers II DNG" (`.s2m`) **or "Settlers II Maps" — maps of the original 1996 game** ⇒ **route A (SWD import) is documented as supported by the editor** (which exact file types/versions and what survives: ❓ untested).
- "Save texture of current map" exports an overview bitmap up to 2048².
- Mirror Map tool (presets for 2 and 4 player symmetry), Change Map Size (keep objects, choose anchor corner), Logical Editor (conditions/operations/presets), Statistics, **Map Validation**, Brush Editor, Fill, Height/Add/Rotate/Streets tools, Start positions.
- Editor is **6 players max** (Player 1–6 in menus and settings) ✅ strings.
- Manual advice: coal ≈ 2×iron + gold; mirror for fairness; start positions must be on suitable build sites.

**Map generator dialog (✅ strings/dialog resources; not run):**
Title "Map generator"; buttons Generate / Close / Preview / New (random seed) / Save… / Remove (presets). Controls:
*Height generation* — Mountain height, Land (%), Island Size, Mountain Size, Beach Size; *Create Seas & Mountains* / **Use Height Map** (with "Height 0 (water) at (0–1)" and "Height scaling (Default = 1.0)");
*Generate forest / grass / flowers* (sliders "a little … a lot"), *Fertility*, *Orebody*, two *Distribution* sliders (❓ which resources);
*Set start positions*; *Doodads*: stones and rocks on mountains, waterlilies/aquatic plants, small pebbles and shells in water, rock outcrops in water;
*Reflection*: mirror X-axis (2 players) / Y-axis (2 players) / X+Y (4 players) / deactivate; *Graphics Set*: Standard / Mediterran; **Random-Seed** field; **Presets** list (named parameter sets).
Progress messages (string-table order, **not guaranteed to be execution order** ❓): Creating Seaground → Patterns → Forest → Stone Resources → Grass → Flowers → Resources → Mirroring map → Starting Points → Generating Land → Generating Underwater-Heights → Generating Mountains.
Separate **Import height map** dialog: source file(s), target map size (80/125/170/200/255), height↔colour, "Height 0 (water) at", height scaling, random height.

**Implications:** the built-in generator is parameter- and seed-driven, supports presets and 2/4-player mirroring, can start from a height-map image, and places starting positions and resources — the black-box experiments in `docs/04` §4.1 can start as soon as the editor runs.
It is limited to ≤ 4 mirrored players, square maps (all shipped maps are square), and has no documented balance guarantee beyond mirroring.

**Grid/logic views in the editor (✅ strings)** — Free, Blocked, Road, Coast, Water, Mining possible, Border, Height-blocked, Deposit-blocked, Movement-blocked, Construction possible, Doodad-blocked, Landing position, Harbour construction site.
These match the `GridStates` bit-flags in the third-party `s2-map-format` description (blocked, road, water, coastal, for_mining, border, height_blocked, deposit, building, harbour…) — a useful cross-confirmation.
The editor's Statistics window reports: sites for small/medium/large buildings, usable area, water, height distribution, object counts ⇒ ready-made **validation metrics** to compare against our own.

## 13.5 Environment issue: keyboard/menu-mouse input under Wine — ✅ RESOLVED (user report, 2026-11-26 ~20:40)

- **Symptom:** the game launched but menu mouse clicks and keyboard input did not work.
- **Actual cause (✅ reported by the user):** **Retina (high-DPI) mode** — Wine 6.0.2 (CrossOver 21.2 engine) mis-scaled mouse position and keyboard focus on the Mac's high-DPI display.
- **Fix:** turn Retina mode **off** for the wrapper. We had seen the setting in the registry (`[Software\Wine\Mac Driver] "RetinaMode"="Y"`) but did not rank it first — our hypothesis list below was wrong in order; the cause was in the registry dump we had already read.
  (Exact UI path used by the user — Wineskin ▸ Advanced ▸ Tools/Registry or Set Screen Options — was not stated; ❓ note it if the wrapper is ever recreated. Our read-only look at the registry predates the fix and is not re-verified.)
- **Not needed:** permissions, engine swap, `hardwareCursor=0`, quartz-wm/RandR toggling (none were tried by us; the user fixed it directly).
- Lesson for the repo's testing notes: on Apple-silicon Macs with this wrapper, **keep `RetinaMode=N`**; expect the 3D view to render at lower effective resolution.

Original hypothesis list (kept for the record; all superseded by the above): macOS Accessibility/Input Monitoring; windowed vs fullscreen/RandR/quartz-wm/`Resolution` string;
newer Wineskin engine; `hardwareCursor=0` in `data/settings/engine.ini`; run `S2DNGEditor.exe` as a separate Wineskin program; enable Debug Mode and read logs.
Facts that remain true for reference: engine `WS11WineCX21.2.0`, `MOLTENVKCX=1`, `D3DMETAL=0`, `Use RandR=true`, `force wrapper quartz-wm=true`, `Resolution="novdx24sleep0"`, winetricks `renderer=gl`, `directplay`, `csmt=off`, Windows version `winxp`, `Fullscreen=false`.
GOG's play task starts the game with `-fullscreen`; the wrapper passes no flags.

## 13.6 What changed in our conclusions

1. **Q1/Q2 answered (partly):** editor ✅ present with a generator dialog; no Vikings add-on; GOG build id recorded.
2. **Route A strengthened:** the manual says the editor opens original-game maps. Import fidelity still untested (needs the editor running).
3. **Route B / `.s2m` reading is now practical for research:** container verified byte-exact on 36 maps; 36 real samples available locally to study structure (not committed).
4. **Max players in the editor: 6; sizes 80–255.** Our generator's player/size targets should respect this for the 10th Anniversary.
5. **Black-box study of the generator is possible** once the editor starts (presets, seeds, parameters are all exposed in the UI).
