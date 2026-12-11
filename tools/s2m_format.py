#!/usr/bin/env python3
"""From-scratch writer for the 10th Anniversary `.s2m` payload and the preview `.bmp` (no template map, no game file; decision 0011).

All struct headers come from `s2m_format_consts.py` (format facts); everything else is computed from the layers passed in. The byte layout is the
one documented in docs/rules/payload-layout.md. `build_payload` is the specification the Go port (`app/internal/format`) must reproduce byte for byte.
"""
import os
import struct
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from s2m_format_consts import CONSTS as C  # noqa: E402

# the empty animals + respawn block exactly as the editor writes it
ANIMAL_TYPES = {"deer": 0x4A9BEF83, "rabbit": 0x41797B76, "elk": 0x706E7C94}
ANIMAL_TRAILER = bytes.fromhex("00000000" "85bfbf79" "17000000" "01000000" "00000000" "10000000" + "00000000" * 4)  # respawn data as in shipped maps with animals (the editor writes an empty block without the 01)


def animal_record(t, uid, x, y, rnd):
    """244-byte standard animal record (verified on 3157 shipped records, docs/rules/animals.md): type, versioned sub-structs, unique id, node (x, y) four times
    (position, home, targets), small random number."""
    w = [t, 2, 0x6A528AE4, 0x10, 0, 0xC5FD2DDD, 0xE, uid & 0xFFFFFFFF, uid >> 32, 0, 0, 0x5449FEA2, 0xD, x, y, 1, 0x0D5B6777, 0xD, 0, 0x1B70E493, 0xE, 1,
         0x9CBA071B, 0x12, 0, 0, 0x5449FEA2, 0xD, x, y, 0, 0x705402AE, 0xD, 0, 0x5449FEA2, 0xD, x, y, 0, 0x5449FEA2, 0xD, x, y, 0, 0x5449FEA2, 0xD,
         0xFFFFFFFF, 0xFFFFFFFF, 0, 0x08708CF6, 0x15, 0xBF800000, 0, 0, 0, rnd, 0, 0xC5FD2DDD, 0xE, 0xFFFFFFFF, 0xFFFFFFFF]
    assert len(w) == 61
    return struct.pack("<61I", *w)


EMPTY_ANIMALS = bytes.fromhex("00000000" "00000000" "85bfbf79" "17000000" "00000000" "10000000" + "00000000" * 5)
UID0 = 1000


def fine(x, y):
    return 4 * x + 2 * (y & 1), 4 * y


def build_payload(w, h, starts, name, guid, elev, pat, grid, res, ids, recs, deposits, doodads, animals=()):
    """elev: (4w+1)^2 ints; pat/grid: w*h ints; res: {node index: good id}; ids: w*h continent ids; recs: continent records (dicts: id, water, tiles,
    region, adj); deposits: [(type, x, y, jitter_x)] in file order; doodads: [(type, x, y, jitter_x, jitter_y)] (non-blocking array). Returns the decoded payload."""
    n, ew = w * h, 4 * w + 1
    o = bytearray(C["head"])
    o += struct.pack("<I", len(starts))
    for sx, sy in starts:
        o += C["rec_hdr"] + struct.pack("<II", sx, sy)
    nb = name.encode("utf-8")
    o += struct.pack("<I", len(nb)) + nb + struct.pack("<II", w, h) + C["mid"] + guid
    logic = bytearray(C["logic"])
    uid_next = UID0 + len(deposits) + 1 + len(doodads) + 1 + len(animals)
    struct.pack_into("<Q", logic, 12, uid_next)
    o += logic
    eh = bytearray(C["elev_head"])
    struct.pack_into("<II", eh, 16, w, h)
    o += eh + struct.pack("<II", ew, ew) + struct.pack(f"<{ew * ew}i", *elev)
    o += C["patterns_head"] + struct.pack("<I", n) + struct.pack(f"<{n}I", *pat)
    o += C["gridstates_head"] + struct.pack("<I", n) + struct.pack(f"<{n}I", *grid)
    o += C["resources_head"] + struct.pack("<II", w, h)
    rb = bytearray(8 * n)
    for i in range(n):
        struct.pack_into("<II", rb, 8 * i, 7 if i in res else 0, res.get(i, 0xFFFFFFFF))
    o += rb
    o += C["territory_head"] + struct.pack("<II", w, h) + b"\xff" * (4 * n)
    xh = bytearray(C["exploration_head"])
    xh[0] = 1                                                   # struct version 1 as written by the editor
    o += xh + struct.pack("<II", w, h) + b"\0" * (32 * n)
    o += C["cont_head"] + struct.pack("<II", w, h) + struct.pack(f"<{n}I", *ids) + struct.pack("<I", len(recs))
    total_land = 0
    for r in recs:
        o += C["cont_rec_hdr"] + struct.pack("<III", r["tiles"], 1 if r["water"] else 0, r["id"]) + struct.pack("<4I", *r["region"])
        pos = r.get("pos", [])
        o += struct.pack("<I", len(pos)) + b"".join(struct.pack("<5I", 0, 1414135458, 13, px, py) for px, py in pos)   # harbour positions: what enables expedition targets
        o += struct.pack("<I", len(r["adj"])) + struct.pack(f"<{len(r['adj'])}I", *r["adj"])
        total_land += 0 if r["water"] else r["tiles"]
    o += struct.pack("<I", total_land)
    o += C["dep_head"] + struct.pack("<I", len(deposits))
    for k, (t, x, y, jx) in enumerate(deposits):
        fx, fy = fine(x, y)
        o += (struct.pack("<I", t) + C["dep_deposit"] + C["dep_uid"] + struct.pack("<Q", UID0 + k) + C["dep_pcur"] + struct.pack("<II", x, y)
              + C["dep_uid"] + struct.pack("<Q", 0xFFFFFFFFFFFFFFFF) + C["dep_ecur"] + struct.pack("<II", fx + jx, fy)
              + struct.pack("<fII", 1.0, 0, 0xFFFFFFFF))
    abase = UID0 + len(deposits) + 1 + len(doodads) + 1
    if animals:
        o += struct.pack("<I", len(animals)) + b"".join(animal_record(t, abase + k, x, y, rnd) for k, (t, x, y, rnd) in enumerate(animals)) + ANIMAL_TRAILER
    else:
        o += EMPTY_ANIMALS
    o += C["doodad_head"] + struct.pack("<I", len(doodads))
    base = UID0 + len(deposits) + 1
    for k, (t, x, y, jx, jy) in enumerate(doodads):
        r = bytearray(C["doodad_rec"])
        struct.pack_into("<I", r, 0, t)
        struct.pack_into("<Q", r, 28, base + k)
        fx, fy = fine(x, y)
        struct.pack_into("<II", r, 48, fx + jx, fy + jy)
        o += r
    o += b"\0" * 8 + C["ambient_head"] + b"\0" * 4
    return bytes(o)


def build_bmp(pixels):
    """pixels: 128*128 (b, g, r) tuples, row 0 = map row 0 (bottom-up BMP, y up like the editor view); alpha 0xFF as in v4 (verified in the game)."""
    o = bytearray(C["bmp_header"])
    for b, g, r in pixels:
        o += bytes((b, g, r, 0xFF))
    return bytes(o) + C["bmp_tail"]
