# Rule: the game's Lua scripts and their container

**Status:** ✅ container/key verified on all 156 shipped `.lua` files (key CRC + payload CRC valid) · ✅ hooks and API names read from the shipped scripts · ❓ whether a script next to a *user* map is loaded; ❓ whether `Default.WriteToLog` exists in map scripts (spike S4, `../test-automation.md`).

## Container
Same `rc00` container as `.s2m`, but the key is **not** the fixed key: `key = KEY ⊕ stream`, the stream being a minstd generator seeded with `crc32(lower-case file name)` (the MIT decrypter's `make_key`; only `.s2m`/`.sav` use the fixed key). `tools/s2m_container.py: key_for(path)`; `encode(..., key=key_for(name))`; CLI `tools/s2m_lua.py decode|encode`. Shipped scripts are **unpadded and CRLF**. The output file name decides the key, so a script must be encoded under its final name.

## Where scripts live
- `data/scripts/*.lua` (engine setup: `graphic_main.lua` → `Default.WriteToLog("graphic mainscript started !!!")`, `menu.cfg` → `menu.setPlayerColor(i,r,g,b)`, editor copy/paste/scatter helpers `editor.*`), `data/scripts/properties/*.lua` (buildings, goods, jobs, AI, patterns; `properties.*`), `data/scripts/info/*.lua` (UI texts `ui.info*`).
- **Map scripts** sit **next to the map with the same base name**: `maps/campaignMaps/campaign01..10.lua`, `maps/tutorialMaps/tutorial03.lua`, `tutorial04.lua`, `map/Presentation.lua`. Skirmish maps (`freeGameMaps/`) have none.

## Hooks and API seen in map scripts
```lua
player0 = 0 -- user ; player1..4 = 1 (AI)
function onLoaded() ... end            -- before start (menu.addDebriefing, menu.lockBuilding(player, building))
function onStarted() ... end           -- game start: menu.clearResources(p), menu.addResource(p, good, n),
                                       --   menu.createBuilding(p, type, x, y), menu.createBuildingWithSettler(p, type, x, y, job),
                                       --   menu.createStreet(p, x1, y1, x2, y2), menu.createShip(p, x, y)
function onLogicTick(seconds) ... end  -- called with the game's second counter (campaign01 tests `seconds == 5 * 5`)
function onTriggerIsActive(name) ... end   -- region triggers placed in the map (triggers.removeTrigger(name))
menu.openBookDialog / addPage / addPicture / createLetter(text)     -- UI
Default.WriteToLog(text); Default.CallScript(file)                  -- logging / include
```
Coordinates are **logic nodes** (x, y). Building/good identifiers (`headquarter?`, `woodCutter`, `harbor`, `wood`, `good_soldier0`, …) are globals defined by `properties/*.lua`.
`Presentation.lua` documents debug keys of the prototype: **Shift+Ctrl+R** cheat resources, **Shift+Ctrl+F** fog of war on/off, **Shift+Ctrl+D** debug dialog (❓ present in the GOG build).

## Why it matters
A map script is the only *in-game* hook we know: it could place an HQ, build roads/buildings at the start positions, log ticks and results via `Default.WriteToLog` into `~/Documents/S2/dumps/Logfile_0.txt`, which we can read without the user (see `../test-automation.md`). Nothing here is tested in the game yet; the first spike (S4) is staged in `~/Documents/s2-experiments/m1/lua_spike/`.
