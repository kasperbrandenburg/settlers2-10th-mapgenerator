#!/usr/bin/env python3
"""Harbour survey (docs/rules/harbours.md): harbour pavement patch (decade01) and the grid-state bits 11..15 (sadk_harbor_dock, harbor, sadk_harbor,
sadk_harbor_exit, sadk_ship_route) in the shipped maps and ours.

  python3 tools/s2m_harbor_survey.py [FILES...]
"""
import collections
import glob
import os
import struct
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import s2m_container as C  # noqa: E402
import s2m_layout as L  # noqa: E402

PAVE = 0xDECADE01
BITS = {k: i for i, k in enumerate(L.GRID_BITS)} if hasattr(L, "GRID_BITS") else {}


def survey(path):
    payload = C.decode(path)[1]
    lay = L.Layout(payload)
    w, h = lay.i["width"], lay.i["height"]
    n = w * h
    pat = struct.unpack_from(f"<{n}I", payload, lay.i["patterns_off"])
    grid = struct.unpack_from(f"<{n}I", payload, lay.i["gridstates_off"])
    bits = collections.Counter()
    for v in grid:
        for b in range(32):
            if v >> b & 1:
                bits[b] += 1
    return dict(name=os.path.basename(path)[:-4], w=w, pave=sum(1 for p in pat if p == PAVE), bits=bits, grid=grid, pat=pat, n=n)


def main(argv):
    files = argv or sorted(glob.glob(os.path.expanduser("~/Games/*Editor.app/Contents/SharedSupport/prefix/drive_c/GOG*/*/data/maps/**/*.s2m"), recursive=True))
    for f in files:
        try:
            s = survey(f)
        except Exception as e:  # noqa: BLE001
            print("skip", os.path.basename(f), e)
            continue
        hb = {b: c for b, c in sorted(s["bits"].items()) if b >= 11}
        print(f"{s['name']:28s} {s['w']:3d}  pavement nodes {s['pave']:5d}  bits>=11 {hb}")


if __name__ == "__main__":
    main(sys.argv[1:])
