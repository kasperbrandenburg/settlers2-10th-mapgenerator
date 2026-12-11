#!/usr/bin/env python3
"""Make a minimally modified COPY of an SWD/WLD map for single-factor import tests.

Usage:
  python3 tools/swd_variant.py in.swd out.swd [--players N] [--replace-texture OLD:NEW ...] [--title TEXT] [--author TEXT]

--players N          keep only the first N players: header count, HQ x/y (0xFFFF) and the HQ object markers
                     (object_type 0x80) of players >= N are cleared.
--replace-texture    replace a terrain id in both texture layers, preserving the 0x40/0x80 flag bits.
Derived layers (build sites, shading, area table) are NOT recomputed - this is for crash bisection only.
The input file is never modified.
"""
import struct
import sys

sys.path.insert(0, __file__.rsplit("/", 1)[0])
from swd_inspect import HEADER_SIZE, parse  # noqa: E402


def main(argv):
    if len(argv) < 3:
        sys.exit(__doc__)
    src, dst = argv[1], argv[2]
    players, repl, title, author = None, [], None, None
    i = 3
    while i < len(argv):
        a = argv[i]
        if a == "--players":
            players = int(argv[i + 1]); i += 2
        elif a == "--replace-texture":
            o, n = argv[i + 1].split(":"); repl.append((int(o), int(n))); i += 2
        elif a == "--title":
            title = argv[i + 1]; i += 2
        elif a == "--author":
            author = argv[i + 1]; i += 2
        else:
            sys.exit(f"unknown option {a}")
    data = bytearray(open(src, "rb").read())
    m = parse(bytes(data))
    w, h = m["width"], m["height"]
    # absolute offset of block k data
    def block_off(k):
        return HEADER_SIZE + k * 16 + sum(0 for _ in ()) + k * w * h + 16

    if title is not None:
        data[0x0A:0x1E] = title.encode("cp437")[:19].ljust(20, b"\0")
    if author is not None:
        data[0x24:0x38] = author.encode("cp437")[:19].ljust(20, b"\0")
    if players is not None:
        data[0x23] = players
        for p in range(players, 7):
            struct.pack_into("<H", data, 0x38 + 2 * p, 0xFFFF)
            struct.pack_into("<H", data, 0x46 + 2 * p, 0xFFFF)
        ot, oi = block_off(5), block_off(4)
        for idx in range(w * h):
            if data[ot + idx] == 0x80 and data[oi + idx] >= players:
                data[ot + idx] = 0
                data[oi + idx] = 0
    for old, new in repl:
        for blk in (1, 2):
            o = block_off(blk)
            for idx in range(w * h):
                v = data[o + idx]
                if v & 0x3F == old:
                    data[o + idx] = (v & 0xC0) | new
    parse(bytes(data))  # structural sanity check
    open(dst, "wb").write(data)
    print(f"wrote {dst} ({len(data)} bytes)")


if __name__ == "__main__":
    main(sys.argv)
