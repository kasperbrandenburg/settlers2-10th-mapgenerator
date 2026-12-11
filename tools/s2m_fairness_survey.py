#!/usr/bin/env python3
"""Fairness of the SHIPPED maps measured with the same ruler as ours (tools/s2m_fairness.py): how unbalanced are the originals?

  python3 tools/s2m_fairness_survey.py [--md] [--ours]

Starts, patterns, deposits, goods are read from each map; sites come from our site model. Cells (home land) use the actual starts. For maps with
exactly one start (tutorials 01/02) nothing is compared. `--ours` appends the same numbers for a sample of our own maps (all layouts, 2-6 players).
"""
import glob
import os
import struct
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import s2m_catalog as CAT  # noqa: E402
import s2m_container as C  # noqa: E402
import s2m_fairness as FM  # noqa: E402
import s2m_layout as L  # noqa: E402
import s2m_sites as S  # noqa: E402

GOODS = {0x7068DCD3: "coal", 0xEC5020BE: "iron", 0x4F41C633: "gold", 0x55E952D3: "stone", 0x4012E5A3: "fish"}


def shipped(path):
    payload = C.decode(path)[1]
    lay = L.Layout(payload)
    w, h = lay.i["width"], lay.i["height"]
    n = w * h
    starts = lay.i["start_positions"]
    if len(starts) < 2:
        return None
    grid = struct.unpack_from(f"<{n}I", payload, lay.i["gridstates_off"])
    ew = 4 * w + 1
    elev = struct.unpack_from(f"<{ew * ew}i", payload, lay.i["elev_off"])
    res = struct.unpack_from(f"<{2 * n}I", payload, lay.i["resources_off"])
    goods = {i: GOODS[res[2 * i + 1]] for i in range(n) if res[2 * i + 1] in GOODS}
    trees, stones = set(), set()
    for k in range(lay.i["deposits"]):
        o = lay.i["deposits_off"] + 108 * k
        t, = struct.unpack_from("<I", payload, o)
        nm = CAT.DEPOSITS.get(t, ("", ""))[0]
        px, py = struct.unpack_from("<II", payload, o + 48)            # node position inside the 108-byte deposit record (writer in s2m_format.py)
        if 0 <= px < w and 0 <= py < h:
            (stones if "tone" in nm else trees).add(py * w + px)
    sites = S.predict(w, grid, elev)
    water = [bool(v >> 2 & 1) for v in grid]
    blocked = [bool(v & 1) for v in grid]
    buildable = [bool(v >> 9 & 1) and not v >> 7 & 1 and not v >> 10 & 1 for v in grid]
    cx = (w - 1) // 2
    return FM.metrics(w, h, starts, starts, water, blocked, sites, trees, stones, goods, FM.radius_for(w, starts), [(cx, (h - 1) // 2)], buildable)


def main(argv):
    md = "--md" in argv
    files = sorted(glob.glob(os.path.expanduser("~/Games/*Editor.app/Contents/SharedSupport/prefix/drive_c/GOG*/*/data/maps/**/*.s2m"), recursive=True))
    rows = []
    for f in files:
        try:
            m = shipped(f)
        except Exception:
            continue
        if m:
            rows.append((os.path.basename(f)[:-4], len(m["players"]), m))
    if "--ours" in argv:
        import s2m_gen5 as G
        for lay in G.LAYOUTS:
            for pl in (2, 3, 4, 5, 6):
                r = G.generate(dict(seed=3, players=pl, layout=lay, preset="continent"))
                rows.append((f"ours {lay} {pl}p", pl, r.report))
    keys = ("large", "buildable", "trees", "coal", "iron", "gold", "stone", "fish", "home", "path")
    hdr = ["map", "pl", "R"] + list(keys) + ["coast Δ", "centre Δ", "bottleneck min", "imbalance %", "score"]
    out = []
    for name, pl, m in rows:
        out.append([name, pl, m["radius"]] + [f"{m['dev'][k]:.0f}" for k in keys] + [f"{m['dev']['coast']:.0f}", f"{m['dev']['centre']:.0f}",
                                                                                     min(p["bottleneck"] for p in m["players"]), f"{m['imbalance']:.0f}", m["score"]])
    if md:
        print("| " + " | ".join(hdr) + " |\n|" + "---|" * len(hdr))
        for o in out:
            print("| " + " | ".join(str(v) for v in o) + " |")
    else:
        print("  ".join(hdr))
        for o in out:
            print("  ".join(str(v) for v in o))
    sh = [m["imbalance"] for name, _, m in rows if not name.startswith("ours")]
    if sh:
        print(f"\nshipped maps with >= 2 starts: {len(sh)}, imbalance min {min(sh):.0f} / median {sorted(sh)[len(sh) // 2]:.0f} / max {max(sh):.0f} %")


if __name__ == "__main__":
    main(sys.argv[1:])
