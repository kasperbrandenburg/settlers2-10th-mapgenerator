#!/usr/bin/env python3
"""Fairness metrics shared by the generator (tools/s2m_gen5.py), the Go port (app/internal/gen/fairness.go must match) and the survey of the shipped
maps (tools/s2m_fairness_survey.py). Fairness is the primary acceptance gate (decision 0013); the shipped maps are NOT the benchmark, they are
measured with the same ruler to show how much stricter ours is.

Per player (start s, radius R = max(10, min(20*size//125, 55% of the smallest start distance))):
  large / buildable   large and large+medium building sites within R (our site model, docs/rules/building-sites.md)
  trees / stones      tree and free-standing stone deposits within R
  coal iron gold stone fish   goods within 2R
  home                nodes that can carry a building (for_building, no deposit/doodad: invariant, unlike the site classes) whose nearest start (lattice distance, strict) is this one: the player's own territory
  coast               lattice distance from the start to the nearest water
  centre              lattice distance from the start to the map centre
  path / bottleneck   land path length to the nearest opponent start and the width of the narrowest passage on the widest such path
                      (2 * clearance - 1 nodes, capped at 11), clearance = steps to the nearest water/blocked node
Imbalance of a metric = (max - min) * 100 / max(max, 20) over the players (the floor keeps tiny counts from inflating the percentage);
`imbalance` of a map = the largest of them. `score` = max(0, 100 - 5 * imbalance).
"""
import collections
import heapq


def neighbours(x, y, w, h):
    o = y & 1
    for a, b in ((x + 1, y), (x - 1, y), (x + o, y - 1), (x - 1 + o, y - 1), (x + o, y + 1), (x - 1 + o, y + 1)):
        if 0 <= a < w and 0 <= b < h:
            yield a, b


def hex_dist(a, b):
    (ax, ay), (bx, by) = (4 * a[0] + 2 * (a[1] & 1), 4 * a[1]), (4 * b[0] + 2 * (b[1] & 1), 4 * b[1])
    dy = abs(ay - by) // 4
    return dy + max(0, abs(ax - bx) - 2 * dy) // 4


def radius_for(size, starts):
    sep = min(hex_dist(a, b) for i, a in enumerate(starts) for b in starts[i + 1:])
    return max(10, min(20 * size // 125, sep * 55 // 100))


def bfs(sources, w, h, ok):
    dist = {s: 0 for s in sources}
    q = collections.deque(sources)
    while q:
        i = q.popleft()
        for a, b in neighbours(i % w, i // w, w, h):
            j = b * w + a
            if j not in dist and ok(j):
                dist[j] = dist[i] + 1
                q.append(j)
    return dist


def widest(a, b, w, h, passable, clearance, cap):
    """Largest t <= cap such that a and b are connected through nodes with clearance >= t (0 = not connected)."""
    for t in range(min(cap, clearance.get(a, 0), clearance.get(b, 0)), 0, -1):
        seen = {a}
        st = [a]
        while st:
            i = st.pop()
            if i == b:
                return t
            for x, y in neighbours(i % w, i // w, w, h):
                j = y * w + x
                if j not in seen and passable[j] and clearance.get(j, 0) >= t:
                    seen.add(j)
                    st.append(j)
    return 0


GOOD_KEYS = ("coal", "iron", "gold", "stone", "fish")
MAIN_KEYS = ("large", "buildable", "trees", "stones", "coal", "iron", "gold", "stone", "fish", "home")


def metrics(w, h, starts, cell_starts, water, blocked, sites, trees, stones, res, R, centre, buildable, animals=()):
    """sites: {(x, y): 'large'|'medium'|'small'|'flag'}; trees/stones: iterables of node indices; res: {node index: 'coal'|...|'fish'}; centre: list of nodes
    (the images of the centre node)."""
    n = w * h
    passable = [not water[i] and not blocked[i] for i in range(n)]
    clearance = bfs([i for i in range(n) if not passable[i]], w, h, lambda j: True)
    players = []
    cell = collections.Counter()
    for i in range(n):
        if buildable[i]:
            ds = sorted((hex_dist((i % w, i // w), s), s) for s in cell_starts)
            if len(ds) == 1 or ds[0][0] < ds[1][0]:
                cell[ds[0][1]] += 1
    coast = bfs([i for i in range(n) if water[i]], w, h, lambda j: True)
    for k, s in enumerate(starts):
        si = s[1] * w + s[0]
        m = {"player": k + 1, "start": s}
        near = [(p, v) for p, v in sites.items() if hex_dist(s, p) <= R]
        m["large"] = sum(1 for _, v in near if v == "large")
        m["buildable"] = m["large"] + sum(1 for _, v in near if v == "medium")
        m["trees"] = sum(1 for i in trees if hex_dist(s, (i % w, i // w)) <= R)
        m["stones"] = sum(1 for i in stones if hex_dist(s, (i % w, i // w)) <= R)
        m["animals"] = sum(1 for a in animals if hex_dist(s, a) <= R)
        m["animal_nearest"] = min([hex_dist(s, a) for a in animals] or [-1])
        m["stone_nearest"] = min([hex_dist(s, (i % w, i // w)) for i in stones] or [-1])
        gc = collections.Counter(g for i, g in res.items() if hex_dist(s, (i % w, i // w)) <= 2 * R)
        for g in GOOD_KEYS:
            m[g] = gc[g]
        m["goods_nearest"] = {g: min([hex_dist(s, (i % w, i // w)) for i, t in res.items() if t == g] or [-1]) for g in GOOD_KEYS}
        m["home"] = cell[s]
        m["coast"] = coast.get(si, 0)
        m["centre"] = min(hex_dist(s, c) for c in centre)
        sep = min(hex_dist(a, b) for q, a in enumerate(starts) for b in starts[q + 1:])
        dist = bfs([si], w, h, lambda j: passable[j])
        paths, widths = [], []
        for o in sorted((o for o in starts if o != s), key=lambda o: (hex_dist(s, o), o)):
            if hex_dist(s, o) * 2 > sep * 3 and paths:
                continue
            oi = o[1] * w + o[0]
            pl = dist.get(oi, -1)
            paths.append(pl)
            widths.append(2 * widest(si, oi, w, h, passable, clearance, 6) - 1 if pl >= 0 else 0)
        m["paths"] = sorted(paths)
        m["path"] = min(paths) if paths else 0
        m["bottleneck"] = min(widths) if widths else 11
        players.append(m)
    dev = {}
    for key in MAIN_KEYS:
        vals = [p[key] for p in players]
        hi, lo = max(vals), min(vals)
        dev[key] = (hi - lo) * 100.0 / max(hi, 20)
    vals = [p["animals"] for p in players]
    dev["animals"] = (max(vals) - min(vals)) * 100.0 / max(max(vals), 20)
    dev["path"] = 0.0                                  # rank-wise over the neighbour paths (players with fewer neighbours, e.g. beside the empty sector of 5 players, skip the missing ranks)
    for rank in range(max(len(p["paths"]) for p in players)):
        vals = [p["paths"][rank] for p in players if len(p["paths"]) > rank]
        if min(vals) < 0:
            dev["path"] = 100.0
        elif len(vals) > 1:
            dev["path"] = max(dev["path"], (max(vals) - min(vals)) * 100.0 / max(max(vals), 20))
    for key in ("coast", "centre", "bottleneck", "stone_nearest", "animal_nearest"):
        vals = [p[key] for p in players]
        dev[key] = float(max(vals) - min(vals))           # absolute nodes
    resource_keys = ("trees", "stones", "coal", "iron", "gold", "stone", "fish", "home")
    imbalance = max(dev[k] for k in MAIN_KEYS + ("path", "animals"))
    return {"radius": R, "players": players, "dev": dev, "imbalance": imbalance, "score": max(0, round(100 - 5 * imbalance)),
            "resource_imbalance": max(dev[k] for k in resource_keys), "site_imbalance": max(dev["large"], dev["buildable"])}
