# 01 — Which "Settlers 2" are we talking about?

"Settlers 2" is a family of at least four different products with **different engines and different map
formats**. Mixing them up is the biggest risk in this project.

| Product | Year | Engine / look | Map format | Notes |
|---|---|---|---|---|
| The Settlers II: Veni Vidi Vici (+ Mission CD = **Gold Edition**) | 1996/97 | DOS, 2D pixel art | `.SWD` (editor), `.WLD` (shipped), legacy `WORLD###.DAT` | Documented at settlers2.net. Has a map editor (`S2EDIT.EXE`). 📖 |
| **The Settlers II (10th Anniversary)** — DE: *Die Siedler II: Die nächste Generation* ("S2DnG") | 2006 | Windows, 3D remake | `.s2m` (+ `.bin`, `.lua` scripts) | **The user's target** (✅ per request). Map editor can import original maps. 📖 |
| *Die Siedler II: DnG – Wikinger* (Vikings add-on) | 2007, "Gold Edition" 2009 patch | same as above | same | Adds Vikings faction, **random map generator**, map editor updates. German only; fan English translation exists. 📖 |
| Return to the Roots (RttR, `s25client`) | 2005– | Open-source clone/remake, 2D | reads `.SWD/.WLD` (+ extensions) | GPL. Has its own random map generator. 📖 |
| *Die Siedler: Aufbruch der Kulturen* / Rise of Cultures (AdK) | 2008 | Same engine family as S2DnG | encrypted map files | Community tool converts S2DnG-editor maps to AdK. 📖 |
| The Settlers II Amiga (new release) | 2025 | Amiga | n/a | Irrelevant here. 📖 |

## GOG's "The Settlers 2: 10th Anniversary"

- 📖 GOG sells the 2006 remake as *"The Settlers® 2: 10th Anniversary"* (DRM-free, Windows only).
- 📖 PCGamingWiki: the **GOG version does not include the Vikings expansion** (which contains the random
  map generator). A fan "S2DnG Vikings 2009 Patch" on ModDB updates Vikings installs with the Gold Edition
  (2009) files, "among others the map editor with the map generator".
- ✅ **Resolved 2026-11-26 (see `13`):** the GOG build ships the map editor and the editor contains a "Map generator" dialog; the Vikings add-on is not installed.

## What is on this machine (checked 2026-11-26)

✅ Verified with `mdfind`, `ls`:

- The repo directory was **empty** (not even a git repo).
- **The game is not installed.** macOS machine; the game is Windows-only. No Wine/CrossOver/Whisky/Steam
  found; no `.app`/GOG game folder.
- `~/Downloads/GOG_Galaxy_The_Settlers_2_10th_Anniversary.exe` — a 520 KB UPX-packed PE32 **online-installer
  stub** (file type checked, **not executed**). It is *not* the game data; it downloads from GOG.
- `~/Downloads/UNTITLED.SWD` — a 518,673-byte map whose header says author `MapGen@Settlers2Net`, i.e. it was
  produced by the **settlers2.net web map generator** (see [`10-sample-analysis.md`](10-sample-analysis.md)).
  Copied (not moved) into `samples/`. This suggests the user may already have tried the SWD route.
- No other `.SWD/.WLD/.s2m` files anywhere indexed by Spotlight.
- Python 3.15.2 (Homebrew) is available; `node`, `npm`, `go`, `rustc`/`cargo`, `dotnet`, `deno`, `bun` were
  **not** found on the PATH of the shell used (installable via Homebrew if we choose them). `git`, `gh` are available.

## Update 2026-11-26 (from the user, via coordinator)
- The user is installing the GOG game on an **M5 Mac using Porting Kit** and will share the install path. Until then everything above about the
  installed game stays unverified. What to inspect afterwards: [`12-game-inspection-checklist.md`](12-game-inspection-checklist.md).
- New requirement: **the generator must be a cross-platform executable** — see [`11-requirements.md`](11-requirements.md).

## Update 2026-11-26 20:30 — game installed and inspected
The game is now installed as a Wineskin wrapper at `~/Games/The Settlers II 10th Anniversary.app`. Verified facts (editor **and** a generator dialog are present; no Vikings add-on; 36 shipped `.s2m` maps;
engine WS11WineCX21.2.0) are in [`13-install-findings.md`](13-install-findings.md). The statements above about the GOG build lacking the generator were **based on a secondary source and are superseded** by that file.

## Consequences

1. We have **no ground-truth output from the actual target game yet**. Everything about the 10th Anniversary
   editor/generator below is secondhand until the user provides game access or sample maps.
2. The target game is Windows-only; the user's plan is Wine via Porting Kit on the Mac (✅ stated by user; ❓ whether the
   editor/generator run there). See [`06`](06-design-options-and-recommendation.md) §6.7.
