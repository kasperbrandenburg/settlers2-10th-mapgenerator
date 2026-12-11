#!/usr/bin/env python3
"""Encode/decode the game's encrypted Lua scripts (map scripts such as campaign01.lua, data/scripts/*.lua).

  python3 tools/s2m_lua.py decode GAME_FILE.lua OUT.txt     (plain text; never commit decoded game scripts)
  python3 tools/s2m_lua.py encode PLAIN.lua OUTDIR/NAME.lua (writes the container; the KEY DEPENDS ON THE FILE NAME, lower-cased)

Shipped scripts are unpadded, CRLF, same container as .s2m but with key = fixed key XOR stream seeded by crc32(lower-case file name)
(docs/rules/lua-scripts.md). The file name of the output decides the key, so write it under its final name.
Status: encode/decode round trip verified on shipped scripts; whether the game loads a script next to a user map is UNTESTED (spike S4).
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import s2m_container as C  # noqa: E402


def main(a):
    if len(a) != 3 or a[0] not in ("decode", "encode"):
        sys.exit(__doc__)
    if a[0] == "decode":
        open(a[2], "wb").write(C.decode(a[1])[1])
    else:
        text = open(a[1], "rb").read().replace(b"\r\n", b"\n").replace(b"\n", b"\r\n")
        open(a[2], "wb").write(C.encode(text, pad_to=0, key=C.key_for(a[2])))
        h, back = C.decode(a[2])
        assert back == text and h["payload_crc_ok"] and h["key_crc_ok"]
        print(f"wrote {a[2]} ({len(text)} bytes plain)")


if __name__ == "__main__":
    main(sys.argv[1:])
