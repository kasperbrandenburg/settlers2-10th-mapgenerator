#!/usr/bin/env python3
"""Free-standing stone deposits ("rocks you can carve into stone") in the shipped maps and ours (docs/rules/ore-distribution.md, section stones).

  python3 tools/s2m_stone_survey.py [--md] [FILES...]

Stone deposit = deposit record whose type id is one of the stone objects of any terrain family (s2m_gen5.FAMILIES). Clump = single-linkage group of
stones with hex distance <= 2 between neighbours. Per start (R = the fairness radius): stones within R and within 2R, distance to the nearest stone.
Also: share of stones within 3 nodes of a mountain (mining flag), of the coast, of a tree deposit; clump size histogram; stone type ids used.
"""
import collections
import glob
import os
import statistics
import struct
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import s2m_container as C  # noqa: E402
import s2m_fairness as FM  # noqa: E402
import s2m_gen5 as G  # noqa: E402
import s2m_layout as L  # noqa: E402

STONE_IDS = {t for fam in G.FAMILIES.values() for t in fam["stones"]}
DEP_POS = 48  # offset of the node position inside the 108-byte deposit record


def deposits(path):
    payload = C.decode(path)[1]
    lay = L.Layout(payload)
    w, h = lay.i["width"], lay.i["height"]
    grid = struct.unpack_from(f"<{w * h}I", payload, lay.i["gridstates_off"])
    off = lay.i["deposits_off"]
    dep = []
    for k in range(lay.i["deposits"]):
        t = struct.unpack_from("<I", payload, off + 108 * k)[0]
        x, y = struct.unpack_from("<II", payload, off + 108 * k + DEP_POS)
        dep.append((t, x, y))
    return w, h, grid, dep, [tuple(s) if not isinstance(s, dict) else (s["x"], s["y"]) for s in lay.i["start_positions"]]


def clumps(pts):
    pts = list(pts)
    seen, out = set(), []
    for i in range(len(pts)):
        if i in seen:
            continue
        seen.add(i)
        stack, n = [i], 0
        while stack:
            a = stack.pop()
            n += 1
            for j in range(len(pts)):
                if j not in seen and G.hex_dist(pts[a], pts[j]) <= 2:
                    seen.add(j)
                    stack.append(j)
        out.append(n)
    return out


def analyse(path):
    w, h, grid, dep, starts = deposits(path)
    stones = [(x, y) for t, x, y in dep if t in STONE_IDS]
    trees = [(x, y) for t, x, y in dep if t not in STONE_IDS]
    tset = {(x, y) for x, y in trees}
    land = sum(1 for v in grid if not v >> 2 & 1)
    R = FM.radius_for(w, starts) if len(starts) > 1 else 20
    per = []
    for s in starts:
        d = sorted(G.hex_dist(s, p) for p in stones)
        per.append(dict(r=sum(1 for v in d if v <= R), r2=sum(1 for v in d if v <= 2 * R), nearest=d[0] if d else -1))

    def near(flag, p, rad):
        for dy in range(-rad, rad + 1):
            for dx in range(-rad, rad + 1):
                x, y = p[0] + dx, p[1] + dy
                if 0 <= x < w and 0 <= y < h and grid[y * w + x] >> flag & 1 and G.hex_dist(p, (x, y)) <= rad:
                    return True
        return False
    st = dict(map=os.path.basename(path)[:-4], w=w, players=len(starts), land=land, stones=len(stones), trees=len(trees), R=R, per=per,
              clumps=clumps(stones),
              mountain=sum(near(4, p, 3) for p in stones), coast=sum(near(3, p, 2) for p in stones),
              forest=sum(1 for p in stones if any((p[0] + dx, p[1] + dy) in tset for dx in range(-3, 4) for dy in range(-3, 4))),
              ids=collections.Counter(t for t, x, y in dep if t in STONE_IDS))
    return st


def main(argv):
    md = "--md" in argv
    files = [a for a in argv if not a.startswith("--")]
    if not files:
        files = sorted(glob.glob(os.path.expanduser("~/Games/*Editor.app/Contents/SharedSupport/prefix/drive_c/GOG*/*/data/maps/**/*.s2m"), recursive=True))
    rows, allc, ids = [], [], collections.Counter()
    for f in files:
        try:
            s = analyse(f)
        except Exception as e:  # noqa: BLE001
            print("skip", f, e, file=sys.stderr)
            continue
        if s["stones"] == 0 and not s["players"]:
            continue
        rows.append(s)
        allc += s["clumps"]
        ids.update(s["ids"])
    hdr = ("map", "size", "pl", "land", "stones", "clumps", "single", "mean clump", "max", "R", "within R (min/med/max)", "within 2R (med)", "nearest (med)",
           "near mountain %", "near coast %", "near trees %")
    out = []
    for s in rows:
        c = s["clumps"]
        n = max(1, s["stones"])
        pr = [p["r"] for p in s["per"]] or [0]
        p2 = [p["r2"] for p in s["per"]] or [0]
        nr = [p["nearest"] for p in s["per"]] or [-1]
        out.append((s["map"], s["w"], s["players"], s["land"], s["stones"], len(c), sum(1 for k in c if k == 1), f"{statistics.mean(c):.1f}" if c else "-", max(c) if c else 0,
                    s["R"], f"{min(pr)}/{statistics.median(pr):.0f}/{max(pr)}", f"{statistics.median(p2):.0f}", f"{statistics.median(nr):.0f}",
                    f"{100 * s['mountain'] // n}", f"{100 * s['coast'] // n}", f"{100 * s['forest'] // n}"))
    if md:
        print("| " + " | ".join(hdr) + " |\n|" + "---|" * len(hdr))
        for r in out:
            print("| " + " | ".join(str(v) for v in r) + " |")
    else:
        for r in out:
            print(*r)
    print()
    hist = collections.Counter(min(k, 12) for k in allc)
    print("clump sizes (size: number of clumps, 12 = 12 or more):", dict(sorted(hist.items())))
    perland = [1000 * s["stones"] / s["land"] for s in rows if s["land"]]
    print(f"stones per 1000 land nodes: median {statistics.median(perland):.1f}, min {min(perland):.1f}, max {max(perland):.1f}")
    pp = [p["r"] for s in rows for p in s["per"]]
    p2 = [p["r2"] for s in rows for p in s["per"]]
    nr = [p["nearest"] for s in rows for p in s["per"] if p["nearest"] >= 0]
    print(f"per start: stones within R median {statistics.median(pp):.0f} (quartiles {statistics.quantiles(pp, n=4)}), within 2R median {statistics.median(p2):.0f}, nearest stone median {statistics.median(nr):.0f}")
    print("stone object ids:", {hex(k): v for k, v in ids.most_common(12)})
    return rows


if __name__ == "__main__":
    main(sys.argv[1:])
