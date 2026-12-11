#!/usr/bin/env python3
"""Section-by-section diff of two decoded .s2m payloads, plus per-bit grid-state mismatch counts.

Usage: python3 tools/s2m_diff.py A.s2m B.s2m
Typical use: A = our generated map, B = the editor's re-save of it (ground truth for derived layers, docs/rules/grid-state-flags.md).
Exit code 0 if every section except MapInfo (name, map id) is identical.
"""
import os
import struct
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import s2m_container as C  # noqa: E402
import s2m_layout as L  # noqa: E402


def main(pa, pb):
    a, b = C.decode(pa)[1], C.decode(pb)[1]
    la, lb = L.Layout(a), L.Layout(b)
    sb = {s[0]: s for s in lb.sections}
    bad = 0
    for name, s0, s1 in la.sections:
        t = sb.get(name)
        same = t is not None and a[s0:s1] == b[t[1]:t[2]]
        bad += (not same) and name != "MapInfo"
        print(f"{name:34} {s1 - s0:9} {(t[2] - t[1]) if t else -1:9}  {'same' if same else 'DIFF'}")
    w, h = la.i["width"], la.i["height"]
    if (w, h) == (lb.i["width"], lb.i["height"]):
        ga = struct.unpack_from(f"<{w * h}I", a, la.i["gridstates_off"])
        gb = struct.unpack_from(f"<{w * h}I", b, lb.i["gridstates_off"])
        for bit in range(32):
            na, nb = sum(v >> bit & 1 for v in ga), sum(v >> bit & 1 for v in gb)
            mm = sum(1 for i in range(w * h) if (ga[i] >> bit & 1) != (gb[i] >> bit & 1))
            if na or nb or mm:
                print(f"grid-state bit {bit:2}: A {na:6}  B {nb:6}  mismatching nodes {mm}")
    return 1 if bad else 0


if __name__ == "__main__":
    if len(sys.argv) != 3:
        sys.exit(__doc__)
    sys.exit(main(sys.argv[1], sys.argv[2]))
