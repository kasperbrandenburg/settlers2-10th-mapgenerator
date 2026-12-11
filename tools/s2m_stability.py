#!/usr/bin/env python3
"""Stability of the generator (ADR 0018): change ONE slider by a step and report how much of the map stays the same.

  python3 tools/s2m_stability.py [--layout L] [--players N] [--size S] [--seeds 1,2] [--step 20] [--md]
Per slider: land = share of the base map's land nodes whose height and pattern are unchanged; for objects (trees, rocks, ore, fish, animals, doodads) the
similarity |A and B| / |A or B| of the node sets. 100 = identical. Sliders that govern a layer are EXPECTED to change it; every other column should stay ~100.
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import s2m_gen5 as G  # noqa: E402

LAYERS = ("land", "home", "trees", "stones", "ore", "fish", "animals", "doodads")


def layers(r):
    g = r.g
    z = [G.node_z(r.elev, g.EW, i % g.W, i // g.W) for i in range(g.N)]
    land = {i: (z[i], r.pat[i]) for i in range(g.N) if not r.water[i]}
    ore = {i for i, t in r.res.items() if t != G.GOODS["fish"]}
    fish = {i for i, t in r.res.items() if t == G.GOODS["fish"]}
    sx, sy = g.starts[0]
    seen, st = {sy * g.W + sx}, [sy * g.W + sx]
    while st:                                    # the land mass of player 1: "the main island"
        i = st.pop()
        for nx, ny in G.hex_nbrs(g, i % g.W, i // g.W):
            j = ny * g.W + nx
            if j not in seen and not r.water[j]:
                seen.add(j)
                st.append(j)
    home = {i: land[i] for i in seen}
    return dict(land=land, home=home, trees=set(r.trees), stones=set(r.stones), ore=ore, fish=fish,
                animals={y * g.W + x for _, x, y, _ in r.animals}, doodads={i for i, _ in r.doodads})


def compare(a, b):
    out = {}
    la, lb = a["land"], b["land"]
    out["land"] = 100.0 * sum(1 for i, v in la.items() if lb.get(i) == v) / max(1, len(la))
    lh, lbh = a["home"], b["home"]
    out["home"] = 100.0 * sum(1 for i, v in lh.items() if lbh.get(i) == v) / max(1, len(lh))
    for k in LAYERS[2:]:
        u = a[k] | b[k]
        out[k] = 100.0 if not u else 100.0 * len(a[k] & b[k]) / len(u)
    return out


def run(cfg0, seeds, step, md):
    keys = list(G.SLIDER_DEFAULTS)
    rows = []
    for key in keys:
        acc = {k: 0.0 for k in LAYERS}
        n = 0
        for seed in seeds:
            cfg = dict(cfg0, seed=seed, name="t")
            base = G.resolve(cfg)
            v0 = base["sliders"][key]
            v1 = v0 + step if v0 + step <= 100 else v0 - step
            try:
                a = layers(G.generate(cfg))
                b = layers(G.generate(dict(cfg, sliders={**cfg0.get("sliders", {}), key: v1})))
            except ValueError:
                continue
            for k, v in compare(a, b).items():
                acc[k] += v
            n += 1
        if n:
            rows.append((key, {k: acc[k] / n for k in LAYERS}))
    if md:
        print("| slider | " + " | ".join(LAYERS) + " |\n|---|" + "---|" * len(LAYERS))
        for key, d in rows:
            print(f"| {key} | " + " | ".join(f"{d[k]:.0f}" for k in LAYERS) + " |")
    else:
        print(f"{'slider':16}" + "".join(f"{k:>9}" for k in LAYERS))
        for key, d in rows:
            print(f"{key:16}" + "".join(f"{d[k]:9.1f}" for k in LAYERS))
    return rows


def main(a):
    o = {a[i]: a[i + 1] for i in range(0, len(a) - 1, 2) if a[i].startswith("--")}
    cfg = dict(preset="free", players=int(o.get("--players", 2)), size=int(o.get("--size", 125)), layout=o.get("--layout", "classic"), sliders={})
    run(cfg, [int(s) for s in o.get("--seeds", "1,2").split(",")], int(o.get("--step", 20)), "--md" in a)


if __name__ == "__main__":
    main([x for x in sys.argv[1:]])
