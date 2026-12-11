#!/usr/bin/env python3
"""Ore distribution survey (docs/rules/ore-distribution.md): how are coal/iron/gold/stone arranged inside the mountains of the shipped maps (and ours)?

  python3 tools/s2m_ore_survey.py [--md] [--ours] [--png DIR] [FILES...]

Mountain = hex-connected component (>= 40 nodes) of nodes with the mining flag (grid bit 4); ore nodes = goods coal/iron/gold/stone on land.
Per mountain: size (mining nodes), ore nodes, number of ore types with >= 8 % of its ore nodes ("types"), purity = share of the dominant type,
neighbour agreement = share of ore-node pairs within hex distance 2 that carry the same ore (random mixing of k equal types gives 1/k),
patches = components of same-ore nodes when ore nodes within distance 3 are joined (>= 4 nodes), mean patch size, and core-vs-edge:
mean distance to the mountain boundary of each type.
"""
import collections
import glob
import math
import os
import statistics
import struct
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import s2m_container as C  # noqa: E402
import s2m_layout as L  # noqa: E402

GOODS = {0x7068DCD3: "coal", 0xEC5020BE: "iron", 0x4F41C633: "gold", 0x55E952D3: "stone"}
COL = {"coal": (20, 20, 20), "iron": (200, 84, 40), "gold": (255, 214, 0), "stone": (255, 255, 255)}


def neighbours(x, y, w, h):
    o = y & 1
    for a, b in ((x + 1, y), (x - 1, y), (x + o, y - 1), (x - 1 + o, y - 1), (x + o, y + 1), (x - 1 + o, y + 1)):
        if 0 <= a < w and 0 <= b < h:
            yield a, b


def hexd(a, b):
    (ax, ay), (bx, by) = (4 * a[0] + 2 * (a[1] & 1), 4 * a[1]), (4 * b[0] + 2 * (b[1] & 1), 4 * b[1])
    dy = abs(ay - by) // 4
    return dy + max(0, abs(ax - bx) - 2 * dy) // 4


def comps(nodes, w, h, adj):
    nodes = set(nodes)
    seen, out = set(), []
    for s in sorted(nodes):
        if s in seen:
            continue
        st, c = [s], []
        seen.add(s)
        while st:
            i = st.pop()
            c.append(i)
            for j in adj(i):
                if j in nodes and j not in seen:
                    seen.add(j)
                    st.append(j)
        out.append(c)
    return out


def analyse(w, h, grid, goods, amounts=None):
    n = w * h
    mining = {i for i in range(n) if grid[i] >> 4 & 1 and not grid[i] >> 2 & 1}
    adj1 = lambda i: [b * w + a for a, b in neighbours(i % w, i // w, w, h)]
    mts = [c for c in comps(mining, w, h, adj1) if len(c) >= 40]
    res = []
    for m in mts:
        ms = set(m)
        edge = {i: 0 for i in m}
        # distance to the mountain boundary (BFS from nodes with a non-mining neighbour)
        front = [i for i in m if any((b * w + a) not in ms for a, b in neighbours(i % w, i // w, w, h))]
        for i in front:
            edge[i] = 0
        seen = set(front)
        dq = collections.deque(front)
        while dq:
            i = dq.popleft()
            for j in adj1(i):
                if j in ms and j not in seen:
                    seen.add(j)
                    edge[j] = edge[i] + 1
                    dq.append(j)
        ore = {i: goods[i] for i in m if i in goods}
        if len(ore) < 10:
            res.append(dict(size=len(m), ore=len(ore), types=0, purity=1.0, agree=1.0, patches=0, mean_patch=0, per={}, cells=ms, oremap=ore))
            continue
        cnt = collections.Counter(ore.values())
        types = [t for t, c in cnt.items() if c >= 0.08 * len(ore)]
        agree = tot = 0
        pts = list(ore)
        for a in range(len(pts)):
            for b in range(a + 1, len(pts)):
                if hexd((pts[a] % w, pts[a] // w), (pts[b] % w, pts[b] // w)) <= 2:
                    tot += 1
                    agree += ore[pts[a]] == ore[pts[b]]
        patches = []
        for t in cnt:
            tn = [i for i, g in ore.items() if g == t]
            near = lambda i, tn=tn: [j for j in tn if j != i and hexd((i % w, i // w), (j % w, j // w)) <= 3]
            for c in comps(tn, w, h, near):
                if len(c) >= 4:
                    patches.append((t, len(c)))
        per = {t: (cnt[t], statistics.mean(edge[i] for i, g in ore.items() if g == t)) for t in cnt}
        res.append(dict(size=len(m), ore=len(ore), types=len(types), purity=max(cnt.values()) / len(ore), agree=agree / max(1, tot), patches=len(patches),
                        mean_patch=statistics.mean(p[1] for p in patches) if patches else 0, per=per, cells=ms, oremap=ore))
    return res


def load(path):
    payload = C.decode(path)[1]
    lay = L.Layout(payload)
    w, h = lay.i["width"], lay.i["height"]
    n = w * h
    grid = struct.unpack_from(f"<{n}I", payload, lay.i["gridstates_off"])
    r = struct.unpack_from(f"<{2 * n}I", payload, lay.i["resources_off"])
    goods = {i: GOODS[r[2 * i + 1]] for i in range(n) if r[2 * i + 1] in GOODS}
    amts = collections.Counter(r[2 * i] for i in range(n) if r[2 * i + 1] in GOODS)
    return w, h, grid, goods, amts


def png(w, h, grid, goods, mts, path):
    s = 4
    rows = []
    for y in range(h - 1, -1, -1):
        row = []
        for x in range(w):
            i = y * w + x
            if grid[i] >> 2 & 1:
                c = (30, 70, 150)
            elif i in goods:
                c = COL[goods[i]]
            elif grid[i] >> 4 & 1:
                c = (110, 110, 118)
            else:
                c = (70, 130, 60)
            row.extend([bytes(c)] * s)
        rows.extend([b"\0" + b"".join(row)] * s)
    import zlib

    def ch(t, d):
        return struct.pack(">I", len(d)) + t + d + struct.pack(">I", zlib.crc32(t + d))
    open(path, "wb").write(b"\x89PNG\r\n\x1a\n" + ch(b"IHDR", struct.pack(">IIBBBBB", w * s, h * s, 8, 2, 0, 0, 0)) + ch(b"IDAT", zlib.compress(b"".join(rows))) + ch(b"IEND", b""))


def main(argv):
    md = "--md" in argv
    pngdir = argv[argv.index("--png") + 1] if "--png" in argv else None
    files = [a for i, a in enumerate(argv) if not a.startswith("--") and (i == 0 or argv[i - 1] != "--png")]
    if not files:
        files = sorted(glob.glob(os.path.expanduser("~/Games/*Editor.app/Contents/SharedSupport/prefix/drive_c/GOG*/*/data/maps/**/*.s2m"), recursive=True))
    allm = []
    out = []
    for f in files:
        try:
            w, h, grid, goods, amts = load(f)
        except Exception:
            continue
        mts = analyse(w, h, grid, goods)
        name = os.path.basename(f)[:-4]
        for m in mts:
            m["map"] = name
        allm += [m for m in mts if m["ore"] >= 10]
        if pngdir:
            os.makedirs(pngdir, exist_ok=True)
            png(w, h, grid, goods, mts, os.path.join(pngdir, name + "_ore.png"))
        big = [m for m in mts if m["ore"] >= 10]
        if big:
            out.append((name, len(big), statistics.median(m["types"] for m in big), statistics.mean(m["purity"] for m in big),
                        statistics.mean(m["agree"] for m in big), statistics.mean(m["mean_patch"] for m in big),
                        sum(1 for m in big if m["types"] == 1), amts.most_common(3)))
    hdr = ("map", "mountains with ore", "median types", "mean purity", "neighbour agreement", "mean patch", "single-ore mountains", "amount codes (nodes)")
    rows = [(a, b, f"{c:.0f}", f"{d:.2f}", f"{e:.2f}", f"{p:.0f}", s, t) for a, b, c, d, e, p, s, t in out]
    if md:
        print("| " + " | ".join(hdr) + " |\n|" + "---|" * len(hdr))
        for r in rows:
            print("| " + " | ".join(str(v) for v in r) + " |")
    else:
        for r in rows:
            print(*r)
    print()
    # by mountain size
    for lo, hi, label in ((0, 150, "small (<150 nodes)"), (150, 350, "medium (150-350)"), (350, 700, "large (350-700)"), (700, 10 ** 9, "huge (>700)")):
        g = [m for m in allm if lo <= m["size"] < hi]
        if g:
            tc = collections.Counter(m["types"] for m in g)
            print(f"{label}: {len(g)} mountains; types {dict(sorted(tc.items()))}; mean purity {statistics.mean(m['purity'] for m in g):.2f}; "
                  f"agreement {statistics.mean(m['agree'] for m in g):.2f}; mean ore nodes {statistics.mean(m['ore'] for m in g):.0f}; "
                  f"mean patch {statistics.mean(m['mean_patch'] for m in g):.0f}")
    # core vs edge
    ce = collections.defaultdict(list)
    for m in allm:
        for t, (c, d) in m["per"].items():
            ce[t].append(d)
    print("mean distance to mountain boundary by ore:", {t: round(statistics.mean(v), 1) for t, v in ce.items()})
    tot = collections.Counter()
    for m in allm:
        for t, (c, d) in m["per"].items():
            tot[t] += c
    print("ore nodes by type (all mountains):", dict(tot))
    return allm


if __name__ == "__main__":
    main(sys.argv[1:])
