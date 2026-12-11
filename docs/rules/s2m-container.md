# Rule: the `.s2m` container

**Status:** ✅ exact on all 34 shipped maps under `data/maps` (+ user re-saves); our *encoder* output is accepted by the real editor.
Old docs: `03`, `13` §13.3, `16` §16.1.

## Rule
```
offset 0   u32  magic 0x06091812
offset 4   4s   game tag "rc00"
offset 8   u32  CRC32 of the decoded payload
offset 12  u32  CRC32 of the fixed key (0xD7E4A7F3 = crc32 of UUID c95946ca-d9f0-4f0a-a100-aab8cbe8db6b as bytes)
offset 16  u32  decoded payload size
offset 20  ...  body = XOR keystream over an LZSS stream
```
- Keystream: minstd-style generator seeded from the key CRC (see `s2m_container.py`), XORed over the body.
- LZSS: 1024-byte ring buffer, **initial write position 1008** (textbook 1006 fails the CRC; found by brute force against the file CRC).
- Payload is **zero-padded to a multiple of 128 bytes** by the editor; our encoder does the same (`pad_to=128` default).
- The compressor in `encode()` is ours (valid, not byte-identical to the game's); literal-only streams (`compress=False`) are also accepted by the editor.
- Method credit: MIT-licensed Rust crate `S2-modders/S2-10th-Anniversary-decrypter` (independent Python re-implementation here).

## Evidence
- `decode`: key CRC and payload CRC valid on every shipped map.
- `decode → encode → decode` is payload-identical, literal and compressed (74/74 at the time of the check; `run_checks.py` repeats it).
- Editor opens `rb00_reencode.s2m` (compressed) and `rb03_literal.s2m` (literal): experiment E-RB-1 (`../experiments/log.md`).
- The editor log message `FCC mismatch 31565f44 != 30306372` appears when an `.swd` is opened (the editor reads any file as `rc00`; Route A dead, `../decisions/0001-route-a-abandoned.md`).

## Implemented in / guarded by
`tools/s2m_container.py` (`decode`, `encode`, `--selftest`) · `python3 tools/run_checks.py` (container).

## Open
- The game's *exact* compressor is unknown; not needed so far.
- Whether the **game** (not only the editor) accepts our encoder: the m1 in-game test is pending.
