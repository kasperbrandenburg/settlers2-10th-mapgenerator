#!/usr/bin/env python3
"""Candidate building-site model for .s2m maps (docs/17 section 17.8). Prints large/medium/small counts.

Usage: s2m_sites.py MAP.s2m [slope_threshold=1150]

Model (fits editor Statistics to within ~20 nodes per map; not exact, slope term is a candidate):
  ok(n)    = for_building bit and no deposit and no large doodad
  flag spot of node (x,y), o=y&1, is NE = (x+o, y-1)  (memory rows; the editor screen shows y flipped)
  building possible if ok(n) and ok(flag spot)
  large footprint additionally needs W, SW, SE ok  -> else medium/small ("house" icon)
  slope: any |dh| to the six neighbours > threshold -> small
"""
import os
import struct
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import s2m_container as c
import s2m_layout as L


def predict(w, g, e, thr=1150):
    """g: w*w grid-state flags, e: (4w+1)^2 elevation list. Returns {(x, y): 'large'|'medium'|'small'|'flag'}."""
    ew = 4 * w + 1

    def ok(x, y):
        if not (0 <= x < w and 0 <= y < w):
            return False
        v = g[y * w + x]
        return bool(v >> 9 & 1) and not v >> 7 & 1 and not v >> 10 & 1

    def hgt(x, y):
        return e[4 * y * ew + 4 * x + 2 * (y & 1)]

    res = {}
    for y in range(w):
        o = y & 1
        for x in range(w):
            if not ok(x, y):
                continue
            nb = {"E": (x + 1, y), "W": (x - 1, y), "NE": (x + o, y - 1), "NW": (x - 1 + o, y - 1),
                  "SE": (x + o, y + 1), "SW": (x - 1 + o, y + 1)}
            if not ok(*nb["NE"]):
                res[(x, y)] = "flag"
                continue
            size = "large" if all(ok(*nb[k]) for k in ("W", "SW", "SE")) else "medium"
            h = hgt(x, y)
            if any(0 <= p[0] < w and 0 <= p[1] < w and abs(hgt(*p) - h) > thr for p in nb.values()):
                size = "small"
            res[(x, y)] = size
    return res


def classify(path, thr=1150):
    pl = c.decode(path)[1]
    lay = L.Layout(pl)
    w = lay.i["width"]
    g = struct.unpack_from(f"<{w * w}I", pl, lay.i["gridstates_off"])
    ew = 4 * w + 1
    e = struct.unpack_from(f"<{ew * ew}i", pl, lay.i["elev_off"])
    return predict(w, g, e, thr)


if __name__ == "__main__":
    if len(sys.argv) < 2:
        sys.exit(__doc__)
    r = classify(sys.argv[1], int(sys.argv[2]) if len(sys.argv) > 2 else 1150)
    print({k: sum(1 for v in r.values() if v == k) for k in ("large", "medium", "small")})
