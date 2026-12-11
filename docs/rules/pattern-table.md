# Rule: pattern ids and their properties (from 24 shipped maps)

**Status:** ✅ for_building and mining are **pure pattern properties** (fractions are exactly 0.00 or 1.00 over all nodes of 24 maps); names are matched by editor Statistics counts on `tutorial01`. Produced with the survey script logic in `tools/s2m_survey.py` (pattern table = nodes where the flag is set / nodes with that pattern).

| Id | Editor name | for_building | mining | water | Notes |
|---|---|---|---|---|---|
| `0xBABEB00B` | seaground | no | no | yes (93 %: floor under water) | |
| `0x013374E4/5/7/8`, `0xFA1CA590/591` | seaground plants / sea decorations | no | no | mostly | not used by us |
| `0xBFE4E8E3` | meadow | **yes** | no | | |
| `0x4545FAC1` | meadow yellow flowers | yes | no | | |
| `0x4545FAC2` | earth | yes | no | | |
| `0x4545FAC3` | meadow bright | yes | no | | |
| `0x4545FAC4` | leaf | yes | no | | |
| `0x4545FAC5` | meadow leaf | yes | no | | |
| `0x4545FAC6` | meadow dark small | yes | no | | most common land pattern |
| `0x4545FAC7` | meadow red flowers | yes | no | | |
| `0xBADEB00D` | sand | **no** | no | | |
| `0xCAFECAFF` | (RES) rocky earth | no | **yes** | | foothills; height-blocked 8 % |
| `0xCAFECB02` | (RES) rocky earth big | no | yes | | |
| `0xCAFECAFE` | rock small | no | yes | | height-blocked 43 % |
| `0xCAFECB00` | rock stretched x | no | yes | | |
| `0xDEADBEEF` | rock big | no | yes | | height-blocked 41 % |
| `0xD00FAFFE` | rock | no | yes | | height-blocked 55 % |
| `0x0FADE0FF` | snow | no | no | | height-blocked 45 %; not mining |
| `0x680004E4/5` | swamp land / swamp water, stone ground | no | no | | |
| `0xCAFECB04/05/03` | variants (mining or buildable: **0xCAFECB05 is buildable**, `0xCAFECB04`/`03` mining) | mixed | mixed | | names unconfirmed |
| `0xFA1CA56x/57x/58x`, `0xDECADE0x`, `0x777FA8C0`, `0xF67ADB70`, … | graphics sets of other climates (desert/mediterranean/lava, "fa1ca…", "decade…") | per row in the survey (still pure) | | | 1.00/0.00 split is the same rule; ids seen on sp04/06/08/11 and MP maps |

**Implications for the generator:** `for_building` = pattern in the meadow set; `mining` = pattern in the rock set (rocky earth, rock*, big rock; **not snow**). Rock and snow nodes are heavily height-blocked on shipped maps, so with our slope ≤ 900 policy they stay mining without height-blocking; whether the editor/game still blocks building on them is irrelevant (not buildable anyway).
**Other climates:** the same template may be played with other pattern sets (desert `0xFA1CA5..`, lava `0xDECADE..`): *meadow set only* has been tested in the game so far.


## Source of truth (2026-11-27)
The class of every pattern id (Meadow/Earth/Stoneground/Harbor = buildable, Rock = mining, Snow/Swamp/Lava = blocked, Sand/Seaground = none) comes from the game's own `patterns.lua` (`tools/s2m_extract_catalog.py` → `tools/s2m_catalog.py`, Go copy `app/internal/format/consts_gen.go`). Note `badeb00e` ("sand stones") is class **Earth = buildable**, `4545fac2` ("earth") is class Meadow. The generator derives for_building/mining/blocked from this table for every terrain family.
