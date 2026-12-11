# 07 — Dead ends, misleading results, rejected approaches

Recorded honestly so nobody repeats them.

## Dead ends / misleading

1. **Assuming "Settlers 2 10th Anniversary" uses `.SWD`/`.WLD`.** Most online format documentation (settlers2.net) is for the
   1996/Gold Edition. The 10th Anniversary (2006, 3D) is a different engine with `.s2m`. Our first research pass treated the
   documented SWD format as the target; the correction is the main finding of `01`.
2. **`.s2m` search results about Stronghold 2.** Searching "s2m map format" returns `nox7/OpenSH2` notes (Firefly's *Stronghold 2*).
   Same extension, **unrelated game**. Do not use its layer descriptions (256×256 height planes etc.) for Settlers II.
3. **Existing 10th-Anniversary-specific format docs.** Only `S2-modders/s2-map-format` (no licence) and the decrypter exist; there is no
   prose spec. Treat it as incomplete.
4. **GOG installer in Downloads is not the game.** `GOG_Galaxy_The_Settlers_2_10th_Anniversary.exe` is 520 KB — a downloader stub,
   not game data; macOS has no way to run it. Not executed, no content to mine.
5. **Local sample map is not from the target game.** `UNTITLED.SWD` is from the settlers2.net generator (author tag), so it
   proves the *SWD* format, not the 10th Anniversary generator's behaviour.
6. **No way to read the in-game generator's algorithm from public sources.** No documentation, no decompilation notes found. Option left:
   black-box analysis with the game installed (see `04`).
7. **Blocked pages.** `doczz.net` manual of the German map editor (HTTP 403) and GOG store text (truncated) — editor/generator parameter list
   therefore **not** obtained. GOG's own page does not say whether Vikings/generator/editor is bundled (PCGamingWiki says Vikings is not).
8. **settlers2.net format page inconsistencies** (header table has an extra `0x0001`; block naming differs between two pages;
   "map editor cursor" vs "icon"). Resolved by checking a real file where possible (`02`).
9. **GitHub repo search noise:** the first `gh search` queries returned unrelated/spam repos; only a handful of repos are relevant (`05`).
10. **Wrong inference about the GOG build (corrected 2026-11-26).** We read PCGamingWiki's "GOG does not include the Vikings expansion" as "no generator". The install shows the base editor already has a generator dialog. Lesson: check the product, not secondary summaries.
11. **First LZSS decoder attempt failed CRC** (ring write position 1006, textbook value). Brute force against the file CRC found 1008 — always keep a checksum oracle when re-implementing a format.

## Rejected (for now) approaches

| Approach | Why rejected / deferred |
|---|---|
| Writing `.s2m` directly as the first milestone | Save-game-style dump, partially reverse-engineered by third parties, no sample on hand; very high crash risk. Deferred (`03` §3.3). |
| Copying code from s25client/libsiedler2 | GPL-2/3 licence incompatible with a permissive project (read-only reference). |
| Copying code from `s2-map-format` | No licence ⇒ all rights reserved. |
| Redistributing game files/textures/maps (incl. Merri's bundled `.LBM` textures, official maps) | Copyright; only our own code and tiny derived stats go in this repo. |
| Reverse-engineering the game executable | Out of scope; unnecessary legal/ethical risk; ask first. |
| Pure white-noise or pure Perlin land without constraints | Produces unplayable maps (no buildable area, disconnected starts); every serious generator uses constraint/placement passes. |
| Tuning only against RttR | RttR ignores many header fields (e.g. area table) and is more tolerant than the original/10th Anniv. ⇒ false confidence. |
| Executing the GOG installer or installing Wine on the user's machine now | Not asked for, side effects, and we do not yet need it; moved to open questions. |

## Added 2026-11-26 (night) — first editor results

12. **Feeding SWDs to the editor's Open crashed it, four times (original sample, 6-player, terrain-34, and both-changes variants).** ✅ Log: `FCC mismatch 31565f44 != 30306372` — the SWD was read as an `rc00` container. Our content-level hypotheses (7 players, terrain id 34) were **chased first and were the wrong layer**: *read the application's own log before theorising about file content.* (Original text:) **Feeding the settlers2.net-generated SWD (7 players, terrain id 34, 192×192) directly to the editor's import crashed it.** Not a proof that route A is dead (see `15` §15.1: hypotheses H1–H6, controls prepared), but it removes the assumption "any valid-looking SWD imports". We previously rated route A "low format risk"; that rating is **downgraded to unproven** until a control original map opens.
12b. ✅ **Route A (SWD → editor File ▸ Open → `.s2m`) is a dead end in this build** (editor v1.0.0.1, game build 11757, under Wine 6.0.2): the unmodified original map `OMAP02.SWD`, with the "Settlers II maps" filter selected, hits `FCC mismatch` and crashes the editor. Don't spend more time on SWD content variants. Untested residual: the Vikings-2009-patch editor, a native-Windows run, `.WLD` input.
13. **The user's "Save to File" statistics wrote a text file named `.png`** — file extensions chosen in the Wine file dialog do not guarantee content type; check with `file`.
