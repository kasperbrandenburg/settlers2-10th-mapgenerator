#!/usr/bin/env python3
"""Animals in the shipped maps and ours (docs/rules/animals.md).

  python3 tools/s2m_animal_survey.py [--md] [FILES...]

Block layout (verified on 24 shipped maps): u32 count, count x 244-byte records (a few single-player records are longer: scripted animals), then the
respawn trailer (40 bytes; longer in single-player maps). Record = 61 words: [0] type id (deer 4a9bef83, rabbit 41797b76, elk 706e7c94), [7] unique object
id (u64), [13,14] node x, y (repeated at 28/29, 36/37, 41/42: home / target positions), [55] small random number; everything else constant.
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
import s2m_stone_survey as SS  # noqa: E402

NAMES = {0x4A9BEF83: "deer", 0x41797B76: "rabbit", 0x706E7C94: "elk"}
SIG = bytes.fromhex("02000000e48a526a10000000")


def animals(path):
    payload = C.decode(path)[1]
    lay = L.Layout(payload)
    sec = {s[0]: s for s in lay.sections}["Resources.animals+respawn (opaque)"]
    b = payload[sec[1]:sec[2]]
    starts, i = [], 0
    while True:
        j = b.find(SIG, i)
        if j < 0:
            break
        starts.append(j - 4)
        i = j + 1
    out = []
    for s in starts:
        t = struct.unpack_from("<I", b, s)[0]
        x, y = struct.unpack_from("<II", b, s + 52)
        out.append((t, x, y))
    return lay.i["width"], lay.i["height"], out, len(b)


def analyse(path):
    w, h, an, nbytes = animals(path)
    w2, h2, grid, dep, starts = SS.deposits(path)
    trees = [(x, y) for t, x, y in dep if t not in SS.STONE_IDS]
    land = sum(1 for v in grid if not v >> 2 & 1)
    R = FM.radius_for(w, starts) if len(starts) > 1 else 20
    pts = [(x, y) for _, x, y in an]
    per = []
    for s in starts:
        d = sorted(G.hex_dist(s, p) for p in pts)
        per.append(dict(r=sum(1 for v in d if v <= R), r2=sum(1 for v in d if v <= 2 * R), nearest=d[0] if d else -1))
    tset = set(trees)

    def near(pred, p, rad):
        return any(0 <= p[0] + dx < w and 0 <= p[1] + dy < h and pred(p[0] + dx, p[1] + dy)
                   for dx in range(-rad, rad + 1) for dy in range(-rad, rad + 1))
    return dict(map=os.path.basename(path)[:-4], w=w, players=len(starts), land=land, n=len(an), R=R, per=per,
                types=collections.Counter(NAMES.get(t, hex(t)) for t, _, _ in an), clumps=SS.clumps(pts),
                water=sum(near(lambda x, y: grid[y * w + x] >> 2 & 1, p, 2) for p in pts),
                coast=sum(near(lambda x, y: grid[y * w + x] >> 3 & 1, p, 2) for p in pts),
                forest=sum(near(lambda x, y: (x, y) in tset, p, 3) for p in pts),
                mountain=sum(near(lambda x, y: grid[y * w + x] >> 4 & 1, p, 3) for p in pts))


def main(argv):
    md = "--md" in argv
    files = [a for a in argv if not a.startswith("--")]
    if not files:
        files = sorted(glob.glob(os.path.expanduser("~/Games/*Editor.app/Contents/SharedSupport/prefix/drive_c/GOG*/*/data/maps/**/*.s2m"), recursive=True))
    rows = []
    for f in files:
        try:
            rows.append(analyse(f))
        except Exception as e:  # noqa: BLE001
            print("skip", os.path.basename(f), e, file=sys.stderr)
    hdr = ("map", "size", "pl", "land", "animals", "per 1000 land", "deer/rabbit/elk", "clumps (<=3 apart)", "mean clump", "R", "within R (min/med/max)",
           "within 2R (med)", "nearest (med)", "near water %", "near trees %", "near mountain %")
    out = []
    for s in rows:
        if s["n"] == 0:
            continue
        c = SS.clumps  # noqa: F841
        pr = [p["r"] for p in s["per"]] or [0]
        p2 = [p["r2"] for p in s["per"]] or [0]
        nr = [p["nearest"] for p in s["per"]] or [-1]
        n = s["n"]
        out.append((s["map"], s["w"], s["players"], s["land"], n, f"{1000 * n / s['land']:.1f}",
                    "/".join(str(s["types"].get(k, 0)) for k in ("deer", "rabbit", "elk")), len(s["clumps"]), f"{statistics.mean(s['clumps']):.1f}", s["R"],
                    f"{min(pr)}/{statistics.median(pr):.0f}/{max(pr)}", f"{statistics.median(p2):.0f}", f"{statistics.median(nr):.0f}",
                    f"{100 * s['water'] // n}", f"{100 * s['forest'] // n}", f"{100 * s['mountain'] // n}"))
    if md:
        print("| " + " | ".join(hdr) + " |\n|" + "---|" * len(hdr))
        for r in out:
            print("| " + " | ".join(str(v) for v in r) + " |")
    else:
        for r in out:
            print(*r)
    print()
    live = [s for s in rows if s["n"] > 0]
    dens = [1000 * s["n"] / s["land"] for s in live]
    pp = [p["r"] for s in live for p in s["per"]]
    p2 = [p["r2"] for s in live for p in s["per"]]
    nr = [p["nearest"] for s in live for p in s["per"] if p["nearest"] >= 0]
    tot = collections.Counter()
    for s in live:
        tot.update(s["types"])
    print(f"maps with animals: {len(live)} of {len(rows)}; animals per 1000 land nodes: median {statistics.median(dens):.1f} (min {min(dens):.1f}, max {max(dens):.1f})")
    print(f"per start: within R median {statistics.median(pp):.0f} (quartiles {statistics.quantiles(pp, n=4)}), within 2R median {statistics.median(p2):.0f}, nearest median {statistics.median(nr):.0f}")
    print("types:", dict(tot))
    hist = collections.Counter(min(k, 8) for s in live for k in s["clumps"])
    print("clump sizes (8 = 8 or more):", dict(sorted(hist.items())))
    return rows


if __name__ == "__main__":
    main(sys.argv[1:])
