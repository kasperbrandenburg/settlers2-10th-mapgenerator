#!/usr/bin/env python3
"""Derived grid-state layers of 10th Anniversary `.s2m` maps that we have reverse-engineered EXACTLY.

Geometry (verified): the logical grid is a hex grid with the odd rows shifted right by half a cell. Node (x, y) sits at
elevation-grid point (4*x + 2*(y & 1), 4*y) of the (4w+1) x (4h+1) elevation array. Its six neighbours are
(x+1,y), (x-1,y), (x+o,y-1), (x-1+o,y-1), (x+o,y+1), (x-1+o,y+1) with o = y & 1.

  water   (GridStates bit 2)  = elevation at the node's grid point  < -100          (-100 = the file's `min_elevation`)
  coastal (GridStates bit 3)  = node is NOT water and at least one of its 6 neighbours is water

Both rules reproduce the stored flags on all 24 shipped maps we can parse (408,825 cells, 0 mismatches) and on editor
re-saves of patched maps (the editor recomputes these flags when it SAVES a map; it does not recompute them on load).
Still unknown: mining (bit 4), height-blocked (bit 6), for_building (bit 9), blocked (bit 0), continents.

Usage: python3 tools/s2m_derive.py map.s2m [more.s2m ...]    (checks the rules against the stored flags)
"""
import os
import struct
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import s2m_container  # noqa: E402
import s2m_layout  # noqa: E402

SEA_LEVEL = -100  # strictly below => water
WATER, COASTAL = 1 << 2, 1 << 3


def neighbours(x, y, w, h):
    o = y & 1
    for a, b in ((x + 1, y), (x - 1, y), (x + o, y - 1), (x - 1 + o, y - 1), (x + o, y + 1), (x - 1 + o, y + 1)):
        if 0 <= a < w and 0 <= b < h:
            yield a, b


def derive_water(elev, w, h):
    """elev: flat list of the (4w+1)*(4h+1) elevation grid. Returns a list of w*h booleans."""
    ew = 4 * w + 1
    return [elev[(4 * y) * ew + 4 * x + 2 * (y & 1)] < SEA_LEVEL for y in range(h) for x in range(w)]


def derive_coastal(water, w, h):
    return [(not water[y * w + x]) and any(water[b * w + a] for a, b in neighbours(x, y, w, h))
            for y in range(h) for x in range(w)]


def check(path):
    _, payload = s2m_container.decode(path)
    lay = s2m_layout.Layout(payload)
    w, h = lay.i["width"], lay.i["height"]
    ew, eh = lay.i["elev_dims"]
    elev = struct.unpack_from(f"<{ew * eh}i", payload, lay.i["elev_off"])
    grid = struct.unpack_from(f"<{w * h}I", payload, lay.i["gridstates_off"])
    water = derive_water(elev, w, h)
    coastal = derive_coastal(water, w, h)
    bad_w = sum(1 for i in range(w * h) if water[i] != bool(grid[i] & WATER))
    bad_c = sum(1 for i in range(w * h) if coastal[i] != bool(grid[i] & COASTAL))
    return w * h, bad_w, bad_c


if __name__ == "__main__":
    if len(sys.argv) < 2:
        sys.exit(__doc__)
    total = 0
    for p in sys.argv[1:]:
        n, bw, bc = check(p)
        total += bw + bc
        print(f"{os.path.basename(p):32} cells {n:6}  water mismatches {bw}  coastal mismatches {bc}")
    sys.exit(1 if total else 0)
