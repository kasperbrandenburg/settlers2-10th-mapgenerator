# Rule: pattern ids, goods ids, tree types, deposit records, resource layer

**Status:** ✅ ids are read from shipped files and match the editor Statistics names; ❓ semantics of resource amounts 1–6, tree growth/age.

## Pattern ids (terrain textures; `PatternMap`, u32)
| Id | Name in editor Statistics | Class | Use in our generator |
|---|---|---|---|
| `0xBABEB00B` | seaground | water floor | all water nodes |
| `0xBADEB00D` | sand | non-buildable | coastal / low land nodes, signposts |
| `0xDEADBEEF` | rock big | mining | mountains (z > 4800) |
| `0xBFE4E8E3` | meadow | buildable | default land |
| `0x4545FAC5` | meadow leaf | buildable | variants chosen by noise |
| `0x4545FAC4` | leaf | buildable | " |
| `0x4545FAC2` | earth | buildable | " |
| `0x4545FAC6` | (variant, name unconfirmed) | buildable | " |
Other ids (Water `0xfe6bd1b3`, Rock `0xd00faffe`, Snow `0x0fade0ff`, Swamp `0x680004e4`) are 📖 from `03`; the editor Statistics (see `../15-first-editor-results.md` §15.3) lists many more pattern names on shipped maps.

## Goods (resource layer: u32 amount 0–7, u32 good id; none = `0xffffffff`)
Coal `0x7068DCD3` · IronOre `0xEC5020BE` · Gold `0x4F41C633` · Stone `0x55E952D3` · Fish `0x4012E5A3`. Amount 7 is what we write (shipped maps: 0 or 7). Ore lies only on mining nodes; fish on water nodes within 2 of land.

## Trees (deposit type ids as the editor names them)
FirA `0x732D0E73` · FirB `0xE6CF0E73` · BroadLeafA `0x119F47B3` (others exist: BroadLeafB/C, BirchA/B/C, stone resources).

## Deposit record (108 bytes)
type id u32 · deposit version hdr 12 B · uuid hdr 12 B + u64 uuid (unique) · position hdr 12 B + logic x,y u32 · building ref hdr 12 B + u64 `0xFFFF…` (none) · elevation-cursor pos hdr 12 B + fine x,y (fine x = 4x+2·(y&1) + jitter 0–2) · growth f32 1.0 · age u32 0 · lifetime u32 `0xFFFFFFFF`. Build with `s2m_gen.deposit_record`, copying the 12-byte headers from the template's first record. The array is preceded by its own version header and a u32 count; Logic's unique-id generator must exceed all uuids.

## Non-blocking doodads (record 56 bytes; ✅ verified in the editor on `m1v4_islands_s1`)
Type id u32 · version header 12 B (`5b765cef 0d000000 00000000` as in the template) · uuid header 12 B + u64 uuid at +28 (unique, above the Logic generator start) · position-cursor header + **fine** x,y u32 at +48 (4x + 2·(y&1) + jitter 0–3, 4y + jitter 0–3). Written into the first doodad array; second (lifetime) and third (blocking) arrays are empty. Type ids seen to work (editor names): `0x0FA1AFEA` flower yellow · `0x0FA1AFEB` flower yellow big · `0x0FA1AFF1` grass translucent big dark · `0x0FA1AFF0` grass translucent · `0xACADEFF1` mushroom red big · `0x89F5AE33` fern medium · `0x0FA1AFE7` flower white. Placed on meadow-set nodes without trees. Blocking doodads (rocks, signs; grid bit 10) are not written yet.
Extra tree ids verified valid by Statistics: BroadLeafB `0xE6CF21D3`, BroadLeafC `0xADEF44C3`, BirchA `0x7E99CE73`, BirchB `0x063287B3`, BirchC `0x489CCB83`.

## Evidence
`m1_seed1` Statistics: BroadLeafA 594 + FirA 590 + FirB 520 = 1704 = trees written; Coal 202 … match; pattern counts equal ours (E-M1-1).
