#!/usr/bin/env python3
"""Mountain survey (issue #29): how the Mountains / Mountain size sliders change the mountains of generated maps.

  python3 tools/s2m_mountain_survey.py [--layout classic] [--players 2] [--seeds 4] [--md]

For every (mountains, mountain_size) pair it generates the maps of several seeds and measures the mountain regions (hex-connected nodes of the Rock pattern class,
at least 6 nodes): their number, the mean and median size in nodes, the shares of small (< 60), medium (60-250) and large (> 250) regions and the total area in
per cent of the land. Standard library only; uses all CPUs.
"""
import multiprocessing
import os
import statistics
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import s2m_gen5 as G  # noqa: E402

SMALL, LARGE = 60, 250


def measure(job):
    layout, players, seed, mt, ms, size = job
    r = G.generate(dict(seed=seed, preset="free", layout=layout, players=players, size=size, sliders=dict(mountains=mt, mountain_size=ms)))
    g = r.g
    rock = {i for i in range(g.N) if G.pclass(r.pat[i]) == "Rock" and not r.water[i]}
    regions = [len(c) for c in G.node_components(g, rock) if len(c) >= 6]
    land = g.N - sum(r.water)
    return dict(n=len(regions), sizes=regions, area=sum(regions) * 100 / max(1, land), fair=r.report["fair"])


def summarise(rows):
    sizes = [s for r in rows for s in r["sizes"]]
    n = statistics.mean(r["n"] for r in rows)
    return dict(n=n, mean=statistics.mean(sizes) if sizes else 0, median=statistics.median(sizes) if sizes else 0,
                small=100 * sum(1 for s in sizes if s < SMALL) / max(1, len(sizes)), large=100 * sum(1 for s in sizes if s > LARGE) / max(1, len(sizes)),
                area=statistics.mean(r["area"] for r in rows), fair=sum(r["fair"] for r in rows) / len(rows))


def main(a):
    layout, players, seeds, size, md = "classic", 2, 4, 125, "--md" in a
    for i, k in enumerate(a):
        if k == "--layout":
            layout = a[i + 1]
        elif k == "--players":
            players = int(a[i + 1])
        elif k == "--seeds":
            seeds = int(a[i + 1])
        elif k == "--size":
            size = int(a[i + 1])
    amounts, sizes = (0, 25, 50, 75, 100), (0, 50, 100)
    jobs = [(layout, players, s, mt, ms, size) for mt in amounts for ms in sizes for s in range(1, seeds + 1)]
    with multiprocessing.Pool() as pool:
        out = pool.map(measure, jobs)
    res = {}
    for j, o in zip(jobs, out):
        res.setdefault((j[3], j[4]), []).append(o)
    print(f"layout {layout}, {players} players, size {size}, {seeds} seeds per cell")
    print("| mountains | size | regions | mean size | median | small % | large % | area % of land |")
    print("|---|---|---|---|---|---|---|---|")
    for mt in amounts:
        for ms in sizes:
            s = summarise(res[(mt, ms)])
            print(f"| {mt} | {ms} | {s['n']:.1f} | {s['mean']:.0f} | {s['median']:.0f} | {s['small']:.0f} | {s['large']:.0f} | {s['area']:.1f} |")


if __name__ == "__main__":
    main(sys.argv[1:])
