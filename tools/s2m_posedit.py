#!/usr/bin/env python3
"""Continent-record harbour positions (docs/rules/harbours.md): list, strip or rewrite the 20-byte `positions` entries of a map's continent records.

  python3 tools/s2m_posedit.py list MAP.s2m
  python3 tools/s2m_posedit.py strip IN.s2m OUT.s2m            (bisect control: the same map without harbour positions)
  python3 tools/s2m_posedit.py copy OURS.s2m EDITOR_RESAVE.s2m OUT.s2m   (our map + the positions the editor computed)
  python3 tools/s2m_posedit.py roundtrip IN.s2m OUT.s2m        (bisect control: decode + re-encode, nothing changed)
Research tool: output is for the author's own game only (never commit or share maps derived from shipped files).
"""
import os
import struct
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import s2m_container as C  # noqa: E402
import s2m_layout as L  # noqa: E402

u = lambda b, o: struct.unpack_from("<I", b, o)[0]


def continents(payload):
    """(section start, section end, [record dicts with tiles, water, id, positions: [(tag, size, x, y)], span])."""
    lay = L.Layout(payload)
    s0, s1 = [(a, b) for n, a, b in lay.sections if n == "MapSys.continents"][0]
    o = s0 + lay._ver(s0, "Map Continents", 4)
    a, b = u(payload, o), u(payload, o + 4)
    o += 8 + 4 * a * b
    nc = u(payload, o)
    o += 4
    recs = []
    for _ in range(nc):
        st = o
        o += lay._ver(o, "Map Continent")
        tiles, water, cid = u(payload, o), u(payload, o + 4), u(payload, o + 8)
        o += 28
        npos = u(payload, o)
        pos = [struct.unpack_from("<5I", payload, o + 4 + 20 * k) for k in range(npos)]
        pos_off = o
        o += 4 + 20 * npos
        o += 4 + 4 * u(payload, o)
        recs.append(dict(tiles=tiles, water=water, id=cid, positions=pos, start=st, pos_off=pos_off, end=o))
    return s0, s1, recs


def strip(payload):
    s0, s1, recs = continents(payload)
    out = bytearray(payload[:s0])
    last = s0
    chunks = []
    for r in recs:
        chunks.append(payload[last:r["pos_off"]] + struct.pack("<I", 0))
        last = r["pos_off"] + 4 + 20 * len(r["positions"])
    chunks.append(payload[last:])
    return bytes(b"".join([bytes(out)] + chunks))


def rename(payload, name):
    i = L.Layout(payload).i
    nb = name.encode("utf-8")
    o = i["name_len_off"]
    return payload[:o] + struct.pack("<I", len(nb)) + nb + payload[i["name_off"] + u(payload, o):]


POS_TAG = (0, 1414135458, 13)   # first three u32 of every position entry in shipped maps and editor output


def set_positions(payload, by_node):
    """Rewrite the positions of every land continent: by_node = [(x, y), ...] (harbour spots); each goes to the record of the continent that holds the node."""
    s0, s1, recs = continents(payload)
    lay = L.Layout(payload)
    w = lay.i["width"]
    o = s0 + lay._ver(s0, "Map Continents", 4)
    ids_off = o + 8
    cid = lambda x, y: u(payload, ids_off + 4 * (y * w + x))
    want = {}
    for x, y in sorted(by_node, key=lambda t: (t[1], t[0])):
        want.setdefault(cid(x, y), []).append((x, y))
    chunks, last = [payload[:s0]], s0
    for r in recs:
        chunks.append(payload[last:r["pos_off"]])
        pos = want.pop(r["id"], [])
        chunks.append(struct.pack("<I", len(pos)) + b"".join(struct.pack("<5I", *POS_TAG, x, y) for x, y in pos))
        last = r["pos_off"] + 4 + 20 * len(r["positions"])
    if want:
        raise ValueError(f"harbour spots on nodes without a continent: {want}")
    chunks.append(payload[last:])
    return b"".join(chunks)


def main(a):
    if len(a) >= 2 and a[0] == "list":
        _, _, recs = continents(C.decode(a[1])[1])
        for r in recs:
            if r["positions"]:
                print(f"continent {r['id']} water={r['water']} tiles={r['tiles']}: {[(p[3], p[4]) for p in r['positions']]}")
        print("total positions:", sum(len(r["positions"]) for r in recs))
    elif len(a) == 3 and a[0] in ("strip", "roundtrip"):
        h, payload = C.decode(a[1])
        new = strip(payload) if a[0] == "strip" else payload
        new = rename(new, os.path.splitext(os.path.basename(a[2]))[0])
        open(a[2], "wb").write(C.encode(new))
        h2, back = C.decode(a[2])
        assert back[:len(new)] == new and not any(back[len(new):]) and h2["payload_crc_ok"]
        print(f"wrote {a[2]}: {a[0]}, positions now {sum(len(r['positions']) for r in continents(back)[2])}")
    elif len(a) == 4 and a[0] == "copy":
        # copy the positions of an editor re-save (a[2]) into our own map (a[1]) -> a[3]
        _, p1 = C.decode(a[1])
        spots = [(p[3], p[4]) for r in continents(C.decode(a[2])[1])[2] for p in r["positions"]]
        new = set_positions(p1, spots)
        open(a[3], "wb").write(C.encode(new))
        print(f"wrote {a[3]}: {len(spots)} positions")
    else:
        sys.exit(__doc__)


if __name__ == "__main__":
    main(sys.argv[1:])
