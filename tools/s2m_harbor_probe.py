#!/usr/bin/env python3
"""Research probe (docs/rules/harbours.md): take a generated map and add harbour pavement stamps (7 nodes, pattern decade01, grid bit 12) at coast
positions, mirrored/rotated for every player like every other feature. Not part of the generator.

  python3 tools/s2m_harbor_probe.py OUTDIR NAME [--seed 1] [--preset islands] [--players 2] [--per-player 3] [--dist 2] [--sep 12] [--layout classic] [--sliders islands=100,water=90] [--deep 1|2|3] [--neutral N] [--near-start 1]

Stamp = centre node + its 6 hex neighbours (shape and size of all 3157 shipped stamps). Candidate centre: meadow, no deposit/resource/animal, the six
neighbours land + no deposit, hex distance to the nearest water node exactly --dist (shipped: 2 for 87 %), at least --sep from every other stamp.
--deep D deepens the sea from land distance D (shipped-like depth profile); --neutral N adds one stamp on each of N islands not connected to any start.
Writes NAME.s2m, NAME.bmp and NAME_stamps.json (centres with their coast shape: water nodes within distance 4).
"""
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import s2m_container  # noqa: E402
import s2m_format  # noqa: E402
import s2m_gen5 as G
import s2m_posedit as posedit  # noqa: E402

PAVE = 0xDECADE01
OK = ("Meadow", "Sand", "Earth")


def water_dist(g, water, limit=5):
    dist = [limit + 1] * g.N
    cur = [i for i in range(g.N) if water[i]]
    for i in cur:
        dist[i] = 0
    for d in range(1, limit + 1):
        nxt = []
        for i in cur:
            for nx, ny in G.hex_nbrs(g, i % g.W, i // g.W):
                j = ny * g.W + nx
                if dist[j] > d:
                    dist[j] = d
                    nxt.append(j)
        cur = nxt
    return dist


DEEP = ((2, -3800), (3, -5000), (4, -5800), (6, -6800))   # target depth by land distance, from the shipped maps (docs/rules/harbours.md, sea-depth profile)


def target_depth(d):
    if d >= DEEP[-1][0]:
        return DEEP[-1][1]
    for (d0, z0), (d1, z1) in zip(DEEP, DEEP[1:]):
        if d0 <= d <= d1:
            return z0 + (z1 - z0) * (d - d0) // (d1 - d0)
    return DEEP[0][1]


def land_dist(g, water, limit=12):
    """Hex distance (<= limit) of every water node to the nearest land node (0 on land)."""
    dist = [limit + 1] * g.N
    cur = [i for i in range(g.N) if not water[i]]
    for i in cur:
        dist[i] = 0
    for d in range(1, limit + 1):
        nxt = []
        for i in cur:
            for nx, ny in G.hex_nbrs(g, i % g.W, i // g.W):
                j = ny * g.W + nx
                if dist[j] > d:
                    dist[j] = d
                    nxt.append(j)
        cur = nxt
    return dist


def water_components(g, water):
    """(component id per water node (-1 on land), sizes) by 6-neighbour flood fill."""
    cid, sizes = [-1] * g.N, []
    for i0 in range(g.N):
        if water[i0] and cid[i0] < 0:
            k = len(sizes)
            cid[i0], st, n = k, [i0], 0
            while st:
                i = st.pop()
                n += 1
                for nx, ny in G.hex_nbrs(g, i % g.W, i // g.W):
                    j = ny * g.W + nx
                    if water[j] and cid[j] < 0:
                        cid[j] = k
                        st.append(j)
            sizes.append(n)
    return cid, sizes


def dist_from(g, sources, limit):
    """Hex distance (<= limit) of every node to the nearest source node; limit + 1 where farther."""
    dist = [limit + 1] * g.N
    cur = list(sources)
    for i in cur:
        dist[i] = 0
    for d in range(1, limit + 1):
        nxt = []
        for i in cur:
            for nx, ny in G.hex_nbrs(g, i % g.W, i // g.W):
                j = ny * g.W + nx
                if dist[j] > d:
                    dist[j] = d
                    nxt.append(j)
        cur = nxt
    return dist


CLEAR_R = 10     # trees are cleared this far around an HQ / its harbour spot (near-start kit)
GAP = 6          # water nodes between any two land masses (user: islands must not connect accidentally)
MIN_SEA = 1500   # a harbour needs a real sea: connected water of at least this many nodes (shipped sea bodies: 2900-24000)


ISLES = ((10, 30), (7, 40))   # research islands added to the open sea: (radius in nodes, wanted distance from start 1)


def sea_hook(dmin, islet=12, isles=ISLES):
    """Elevation hook for G.generate: (1) land specks smaller than `islet` nodes (no start on them) are flooded - the ragged coast produced mosaics of
    one-node islets and flats at sea level, unlike the crisp shipped coasts; (2) the sea (largest water body) is deepened from land distance `dmin` on to the
    shipped-like profile (`target_depth`). Water at land distance >= 3 cannot touch the radius-2 height window of any land site."""
    def hook(g, elev):
        ew = g.EW
        node_of = [(min(g.H - 1, max(0, (Y + 2) // 4)), Y) for Y in range(ew)]
        elev = list(elev)

        def fine_of_node(i):
            x, y = i % g.W, i // g.W
            return (4 * y) * ew + 4 * x + 2 * (y & 1)
        water = G.derive_water(elev, g)
        starts = {y * g.W + x for x, y in (g.sym_starts if getattr(g, "rot", False) else g.starts)}
        for comp in land_components(g, water):
            if len(comp) < islet and not (starts & set(comp)):
                for i in comp:
                    for dy in range(-2, 3):
                        for dx in range(-2, 3):
                            X, Y = 4 * (i % g.W) + 2 * ((i // g.W) & 1) + dx, 4 * (i // g.W) + dy
                            if 0 <= X < ew and 0 <= Y < ew:
                                elev[Y * ew + X] = min(elev[Y * ew + X], -1500)
        if isles:                                # add neutral islands in the open sea, far enough from every land mass (guaranteed gap)
            import math
            water = G.derive_water(elev, g)
            comps = land_components(g, water)
            land_nodes = [i for c in comps if len(c) >= 60 or (starts & set(c)) for i in c]   # decorative specks do not block, they are flooded afterwards
            dl = dist_from(g, land_nodes, 40)
            sx, sy = g.starts[0]
            chosen = []
            for rad, want_d in isles:
                best = None
                for y in range(rad + 6, g.H - rad - 6):
                    for x in range(rad + 6, g.W - rad - 6):
                        i = y * g.W + x
                        if not water[i] or dl[i] < rad + GAP + 2 or any(G.hex_dist((x, y), (cx, cy)) < rad + cr + GAP + 2 for cx, cy, cr in chosen):
                            continue
                        key = abs(G.hex_dist((x, y), (sx, sy)) - want_d)
                        if best is None or key < best[0]:
                            best = (key, x, y)
                if best:
                    for q in g.images(best[1], best[2]):        # islands come in mirrored/rotated sets so that every player has comparable sea access
                        if rad + 6 <= q[0] < g.W - rad - 6 and rad + 6 <= q[1] < g.H - rad - 6 and not any(G.hex_dist(q, (cx, cy)) < rad + cr + GAP + 2 for cx, cy, cr in chosen):
                            chosen.append((q[0], q[1], rad))
            for cx, cy, rad in chosen:
                for Y in range(ew):
                    for X in range(ew):
                        dx, dy = (X - (4 * cx + 2 * (cy & 1))) / 4.0, (Y - 4 * cy) / 4.0
                        rho = math.hypot(dx, dy)
                        th = math.atan2(dy, dx)
                        reff = 1.25 * rad + 1.6 * math.sin(2 * th + 0.7) + 1.1 * math.sin(4 * th + 1.9)   # even harmonics: invariant under the point reflection
                        if rho < reff:
                            h = int(-260 + 3000 * (1 - rho / reff) ** 0.7)
                            elev[Y * ew + X] = max(elev[Y * ew + X], h)
        for _ in range(4):                       # keep every island GAP water nodes away from the mainland and from every bigger island
            water = G.derive_water(elev, g)
            comps = land_components(g, water)
            main = [c for c in comps if starts & set(c)]
            main_nodes = [i for c in main for i in c]
            dm = dist_from(g, main_nodes, GAP + 1)
            flood = set()
            islands = sorted((c for c in comps if not (starts & set(c))), key=len, reverse=True)
            for k, c in enumerate(islands):
                for i in c:
                    if dm[i] <= GAP:
                        flood.add(i)
                if all(i in flood for i in c):
                    continue
                dk = dist_from(g, [i for b in islands[:k] for i in b if i not in flood], GAP + 1)
                if any(dk[i] <= GAP for i in c):
                    flood.update(c)               # too close to a bigger island: the smaller one disappears
            for c in comps:
                if len(c) < islet and not (starts & set(c)):
                    flood.update(c)
            if not flood:
                break
            for i in flood:
                for dy in range(-2, 3):
                    for dx in range(-2, 3):
                        X, Y = 4 * (i % g.W) + 2 * ((i // g.W) & 1) + dx, 4 * (i // g.W) + dy
                        if 0 <= X < ew and 0 <= Y < ew:
                            elev[Y * ew + X] = min(elev[Y * ew + X], -1500)
        if not dmin:
            return elev
        water = G.derive_water(elev, g)
        cid, sizes = water_components(g, water)
        big = max(range(len(sizes)), key=lambda k: sizes[k])
        wd = land_dist(g, water, 12)
        delta = [0] * g.N                        # per node: how much deeper the sea becomes; interpolated over the fine grid so the slope is continuous (no terraces)
        for i in range(g.N):
            if water[i] and cid[i] == big and wd[i] >= dmin:
                z0 = elev[(4 * (i // g.W)) * ew + 4 * (i % g.W) + 2 * ((i // g.W) & 1)]
                delta[i] = min(0, target_depth(wd[i]) - z0)

        def row_delta(r, X):
            x4 = X - 2 * (r & 1)
            i0 = max(0, min(g.W - 1, x4 // 4))
            i1 = min(g.W - 1, i0 + 1)
            f = max(0, min(4, x4 - 4 * i0))
            return (delta[r * g.W + i0] * (4 - f) + delta[r * g.W + i1] * f) / 4.0
        for Y in range(ew):
            r0 = min(g.H - 1, Y // 4)
            r1 = min(g.H - 1, r0 + 1)
            t = (Y - 4 * r0) / 4.0
            for X in range(ew):
                d = row_delta(r0, X) * (1 - t) + row_delta(r1, X) * t
                if d < -1:
                    elev[Y * ew + X] += int(d)
        return elev
    return hook


def land_components(g, water):
    seen, comps = set(), []
    for i0 in range(g.N):
        if water[i0] or i0 in seen:
            continue
        seen.add(i0)
        st, comp = [i0], []
        while st:
            i = st.pop()
            comp.append(i)
            for nx, ny in G.hex_nbrs(g, i % g.W, i // g.W):
                j = ny * g.W + nx
                if not water[j] and j not in seen:
                    seen.add(j)
                    st.append(j)
        comps.append(comp)
    return comps


RES_ISLAND = 60   # buildable nodes from which an island counts as a "resource island": it must carry resources and a harbour (smaller ones may stay bare)


def stock_island(r, cfg, comp, wd, taken, ring_nodes):
    """Gives a resource island that has none a small set of resources: one rock clump, trees, animals (probe-level; the generator will stock islands itself)."""
    g = r.g
    fam = G.FAMILIES[r.cfg["terrain"]]
    ss = G.stage_seed(r.cfg["seed"], "animals") + 999
    cand = sorted((G.hsh(ss, i), i) for i in comp if G.pclass(r.pat[i]) == "Meadow" and wd[i] >= 4 and i not in taken and i not in ring_nodes)
    added = dict(trees=0, stones=0, animals=0)
    used = set()
    def free(i):
        return i not in used and not any((ny * g.W + nx) in used for nx, ny in G.hex_nbrs(g, i % g.W, i // g.W))
    # trees: scattered clumps of up to 30
    for _, i in cand:
        if added["trees"] >= 30:
            break
        if G.hsh(ss + 1, i) % 100 < 35 and free(i):
            t = fam["trees"][0][G.hsh(ss + 2, i) % len(fam["trees"][0])]
            r.trees[i] = t
            r.deposits[i] = t
            r.grid[i] |= 1 << 7
            used.add(i)
            added["trees"] += 1
    # one rock clump of 8 and one group of 3 animals
    pool = [i for _, i in cand if i not in used]
    if pool:
        c = pool[len(pool) // 2]
        for j in [c] + [ny * g.W + nx for nx, ny in G.hex_nbrs(g, c % g.W, c // g.W)] + [i for i in pool if G.hex_dist((i % g.W, i // g.W), (c % g.W, c // g.W)) == 2][:2]:
            if j not in used and j in set(pool):
                t = fam["stones"][G.hsh(ss + 3, j) % len(fam["stones"])]
                r.stones[j] = t
                r.deposits[j] = t
                r.grid[j] |= 1 << 7
                used.add(j)
                added["stones"] += 1
        spots = [i for i in pool if i not in used and G.hex_dist((i % g.W, i // g.W), (c % g.W, c // g.W)) >= 4][:3]
        for i in spots:
            r.animals.append((G.ANIMAL_IDS["rabbit"], i % g.W, i // g.W, G.hsh(ss + 4, i) % 100))
            added["animals"] += 1
        r.animals.sort(key=lambda t: (t[2], t[1], t[0]))
    return added


def main(a):
    if len(a) < 2:
        sys.exit(__doc__)
    out, name = a[0], a[1]
    opt = {a[i]: a[i + 1] for i in range(2, len(a) - 1, 2)}
    cfg = dict(seed=int(opt.get("--seed", 1)), preset=opt.get("--preset", "islands"), players=int(opt.get("--players", 2)), layout=opt.get("--layout", "classic"), name=name,
               sliders={k: int(v) for k, v in (kv.split("=") for kv in opt.get("--sliders", "").split(",") if kv)})
    per, want, sep = int(opt.get("--per-player", 3)), int(opt.get("--dist", 2)), int(opt.get("--sep", 12))
    dmin, neutral = int(opt.get("--deep", 0)), int(opt.get("--neutral", 1))
    r = G.generate(cfg, elev_hook=sea_hook(dmin))
    g = r.g
    cid, sizes = water_components(g, r.water)
    big = max(range(len(sizes)), key=lambda k: sizes[k])
    if sizes[big] < MIN_SEA:
        sys.exit(f"no sea: the largest water body has only {sizes[big]} nodes (< {MIN_SEA})")
    sea = {i for i in range(g.N) if cid[i] == big}
    wd = dist_from(g, sea, 12)                                                   # distance to the SEA (not to ponds)
    pond = dist_from(g, [i for i in range(g.N) if r.water[i] and cid[i] != big], 6)  # ponds, lakes and inlets cut off from the sea
    comps = land_components(g, r.water)
    mass = {i: k for k, c in enumerate(comps) for i in c}
    start_mass = {mass[y * g.W + x] for x, y in g.starts}
    taken = set(r.deposits) | set(r.res) | {y * g.W + x for _, x, y, _ in r.animals}

    def ring_ok(x, y):
        ring = [(x, y)] + list(G.hex_nbrs(g, x, y))
        if pond[y * g.W + x] <= 5:
            return False
        open_sea = sum(1 for dy in range(-6, 7) for dx in range(-6, 7) if 0 <= x + dx < g.W and 0 <= y + dy < g.H and (y + dy) * g.W + x + dx in sea
                       and G.hex_dist((x, y), (x + dx, y + dy)) <= 6)
        if open_sea < 30:                                                        # a coast of the open sea, not a narrow inlet
            return False
        return len(ring) == 7 and not any(r.water[b * g.W + a] or (b * g.W + a) in taken or G.pclass(r.pat[b * g.W + a]) not in OK for a, b in ring)

    def coast_cands(comp, dists=(want,)):
        return [(G.hsh(G.stage_seed(cfg["seed"], "animals") + 31, i), (i % g.W, i // g.W)) for i in comp
                if wd[i] in dists and G.pclass(r.pat[i]) in OK and ring_ok(i % g.W, i // g.W)]
    centres, blocked, stamps = [], [], []
    near_start = None
    if opt.get("--near-start", "1") == "1":
        # test kit: move start 1 next to a harbour stamp (HQ on a predicted large site 5-8 nodes from the stamp centre)
        sites0 = G.predict_sites(g, r.grid, r.elev)
        sx, sy = g.starts[0]
        allc = [c for _, c in coast_cands([i for k in start_mass for i in comps[k]])]
        for cx, cy in sorted(allc, key=lambda c: G.hex_dist(c, (sx, sy))):
            hq = [(G.hex_dist((x, y), (cx, cy)), (x, y)) for y in range(max(0, cy - 9), min(g.H, cy + 10)) for x in range(max(0, cx - 9), min(g.W, cx + 10))
                  if sites0.get((x, y)) == "large" and 5 <= G.hex_dist((x, y), (cx, cy)) <= 8 and wd[y * g.W + x] >= 4 and r.pat[y * g.W + x] != PAVE]
            if hq:
                near_start = ((cx, cy), min(hq, key=lambda t: (abs(t[0] - 6), t[1][1], t[1][0]))[1])
                break
        if near_start:
            imgs = [q for q in g.images(*near_start[1]) if 0 <= q[0] < g.W and 0 <= q[1] < g.H]
            for k in range(min(len(g.starts), len(imgs))):       # every player gets the mirrored/rotated copy: equal opportunity at home
                g.starts[k] = imgs[k]
            centres.append(near_start[0])
            blocked.extend(g.images(*near_start[0]))
            start_mass = {mass[y * g.W + x] for x, y in g.starts}
            # the start was moved after the trees were placed: clear trees around every HQ and harbour spot and along the corridor between them (every player alike)
            cimgs = g.images(*near_start[0])
            zone = []
            for k in range(min(len(g.starts), len(cimgs))):
                hx, hy = g.starts[k]
                cx_, cy_ = cimgs[k]
                zone += [(hx, hy, CLEAR_R), (cx_, cy_, CLEAR_R)]
                zone += [(hx + (cx_ - hx) * t // 8, hy + (cy_ - hy) * t // 8, 3) for t in range(9)]
            gone = [i for i in r.trees if any(G.hex_dist((i % g.W, i // g.W), (zx, zy)) <= zr for zx, zy, zr in zone)]
            for i in gone:
                del r.trees[i]
                del r.deposits[i]
            r.grid = G.flags_for(g, r.pat, r.water, r.coastal, r.elev, r.deposits)
            print(f"  cleared {len(gone)} trees around the HQs, harbour spots and the corridor between them")
    # more stamps on the mainland coast(s) (symmetric copies), then on every resource island
    for _, (x, y) in sorted(coast_cands([i for k in start_mass for i in comps[k]])):
        if len(centres) >= per:
            break
        if g.canon(x, y) != (x, y) or any(G.hex_dist((x, y), q) < sep for q in blocked):
            continue
        centres.append((x, y))
        blocked.extend(g.images(x, y))
    for k, (x, y) in enumerate(centres):
        for ax, ay in g.orbit(x, y):
            stamps.append(dict(x=ax, y=ay, kind="mainland", land_mass=mass.get(ay * g.W + ax)))
    # islands: no equality between them is required (user 2026-12-09: islands are a strategic opportunity); bare decorative islets are allowed
    islands = []
    ring_nodes = {j for s_ in stamps for j in [s_["y"] * g.W + s_["x"]] + [ny * g.W + nx for nx, ny in G.hex_nbrs(g, s_["x"], s_["y"])]}
    for k, comp in enumerate(comps):
        if k in start_mass:
            continue
        bld = sum(1 for i in comp if r.grid[i] >> 9 & 1)
        info = dict(mass=k, nodes=len(comp), buildable=bld, resource_island=bld >= RES_ISLAND, stocked=None)
        if info["resource_island"] and neutral:
            have = sum(1 for i in comp if i in r.deposits or i in r.res)
            have += sum(1 for _, x, y, _ in r.animals if mass.get(y * g.W + x) == k)
            if not have:
                info["stocked"] = stock_island(r, cfg, comp, wd, taken, ring_nodes)
                taken = set(r.deposits) | set(r.res) | {y * g.W + x for _, x, y, _ in r.animals}
            need = 1 + bld // 400
            got = 0
            facing = lambda c: min([G.hex_dist(c[1], (st['x'], st['y'])) for st in stamps if st['kind'] == 'mainland'] or [0])   # the shore facing home: short sea route
            cs = sorted(coast_cands(comp), key=facing) or sorted(coast_cands(comp, (1, 2, 3)), key=facing)
            placed = []
            for _, (x, y) in cs:
                if got >= need:
                    break
                if any(G.hex_dist((x, y), q) < sep for q in placed + blocked):
                    continue
                placed.append((x, y))
                stamps.append(dict(x=x, y=y, kind="island", land_mass=k, island_nodes=len(comp)))
                got += 1
            info["stamps"], info["need"] = got, need
        islands.append(info)
    for st in stamps:
        j0 = st["y"] * g.W + st["x"]
        st.update(sea_distance=wd[j0], pond_distance=pond[j0], land_mass=mass.get(j0))
    # ---- validators (the future generator gates, docs/rules/harbours.md "Design rules") ----
    problems = []
    if any(st["pond_distance"] <= 5 for st in stamps):
        problems.append("a harbour spot lies near a pond/lake/inlet")
    if any(wd[st["y"] * g.W + st["x"]] > 3 for st in stamps):
        problems.append("a harbour spot is not on the coast of the sea")
    far = [(a, b) for k, a in enumerate(stamps) for b in stamps[k + 1:] if a["land_mass"] != b["land_mass"]]
    if neutral and not far:
        problems.append("no harbour pair on different land masses: a ship route A to B does not exist")
    # islands: separated by water (no accidental land bridge), resource islands stocked and with harbours; NO equality between islands
    gaps = []
    for x_, ca in enumerate(comps):
        da = dist_from(g, ca, GAP + 1)
        for y_, cb in enumerate(comps):
            if y_ > x_:
                gaps.append(min(da[i] for i in cb))
    if gaps and min(gaps) <= GAP:
        problems.append(f"two land masses are only {min(gaps) - 1} water nodes apart (< {GAP})")
    land_conts = sum(1 for rec in r.recs if not rec["water"])
    if land_conts < len(comps):
        problems.append(f"the continent records merge land masses ({land_conts} land continents for {len(comps)} land masses)")
    for info in islands:
        if info["resource_island"] and neutral and info.get("stamps", 0) < info.get("need", 1):
            problems.append(f"resource island {info['mass']} ({info['buildable']} buildable nodes) has {info.get('stamps', 0)} of {info.get('need')} harbour spots")
    # EQUAL OPPORTUNITY, NOT EQUAL OUTCOME (user 2026-12-09): every player gets comparable harbour options near home (gated); neutral islands may differ (reported)
    zn = lambda i: r.elev[(4 * (i // g.W)) * g.EW + 4 * (i % g.W) + 2 * ((i // g.W) & 1)]

    def deep_steps(cx, cy):
        seen, fr, k = {(cx, cy)}, [(cx, cy)], 0
        while fr and k < 30:
            k += 1
            nf = []
            for x, y in fr:
                for nx, ny in G.hex_nbrs(g, x, y):
                    if (nx, ny) not in seen:
                        seen.add((nx, ny))
                        nf.append((nx, ny))
                        if r.water[ny * g.W + nx] and zn(ny * g.W + nx) < -3000:
                            return k
            fr = nf
        return 99
    home = [st for st in stamps if st["kind"] == "mainland"]
    isl = [st for st in stamps if st["kind"] == "island"]
    # ship navigability: deep (< -3000) water nodes; clearance = distance to the nearest non-deep node; the route A to B is the widest path through deep water
    nondeep = [i for i in range(g.N) if not (r.water[i] and zn(i) < -3000)]
    clear = dist_from(g, nondeep, 12)

    def deep_near(st):
        best = None
        for dy in range(-8, 9):
            for dx in range(-8, 9):
                x, y = st["x"] + dx, st["y"] + dy
                if 0 <= x < g.W and 0 <= y < g.H and clear[y * g.W + x] >= 1 and r.water[y * g.W + x] and zn(y * g.W + x) < -3000:
                    d = G.hex_dist((st["x"], st["y"]), (x, y))
                    if best is None or d < best[0]:
                        best = (d, y * g.W + x)
        return best[1] if best else None

    def route_width(a_, b_):
        import heapq
        s0, t0 = deep_near(a_), deep_near(b_)
        if s0 is None or t0 is None:
            return 0
        ax_, ay_, bx_, by_ = a_["x"], a_["y"], b_["x"], b_["y"]
        cl = lambda j: 99 if (G.hex_dist((j % g.W, j // g.W), (ax_, ay_)) <= 7 or G.hex_dist((j % g.W, j // g.W), (bx_, by_)) <= 7) else clear[j]   # the cove at a harbour does not count
        best = {s0: cl(s0)}
        pq = [(-cl(s0), s0)]
        while pq:
            w_, i = heapq.heappop(pq)
            w_ = -w_
            if i == t0:
                return min(12, 2 * w_ - 1)
            if w_ < best.get(i, 0):
                continue
            for nx, ny in G.hex_nbrs(g, i % g.W, i // g.W):
                j = ny * g.W + nx
                if r.water[j] and zn(j) < -3000:
                    nw = min(w_, cl(j))
                    if nw > best.get(j, 0):
                        best[j] = nw
                        heapq.heappush(pq, (-nw, j))
        return 0
    routes, best_per_home = [], []
    for h_ in home[:len(g.starts)]:                       # the start-side spots (one per player)
        rs = [(G.hex_dist((h_["x"], h_["y"]), (i_["x"], i_["y"])), route_width(h_, i_)) for i_ in sorted(isl, key=lambda st: G.hex_dist((h_["x"], h_["y"]), (st["x"], st["y"])))[:4]]
        routes.append(rs)
        best_per_home.append(max([w_ for _, w_ in rs] or [0]))
    if neutral and (not routes or min(best_per_home) < 3):
        problems.append(f"no deep-water route of width >= 3 from a home spot to an island spot: {routes}")
    opp = []
    for s_ in g.starts:
        near = sorted(home, key=lambda st: G.hex_dist(s_, (st["x"], st["y"])))
        n1 = near[0] if near else None
        opp.append(dict(spots_within_25=sum(1 for st in home if G.hex_dist(s_, (st["x"], st["y"])) <= 25), nearest=G.hex_dist(s_, (n1["x"], n1["y"])) if n1 else -1,
                        deep_steps=deep_steps(n1["x"], n1["y"]) if n1 else -1,
                        to_island_spot=min([G.hex_dist((n1["x"], n1["y"]), (st["x"], st["y"])) for st in isl] or [-1]) if n1 else -1))
    for key, tol in (("spots_within_25", 0), ("nearest", 1), ("deep_steps", 1)):
        v = [o[key] for o in opp]
        if max(v) - min(v) > tol:
            problems.append(f"home harbour opportunity differs between players: {key} {v}")
    v = [o["to_island_spot"] for o in opp]
    if neutral and (min(v) < 0 or max(v) > 1.25 * min(v) + 2):
        problems.append(f"sea distance to the nearest island harbour spot differs too much between players: {v} (gate: 25 %)")
    access = opp
    if near_start:
        sites_now = G.predict_sites(g, r.grid, r.elev)
        for k_, s_ in enumerate(g.starts):
            hq_sites = sum(1 for (x, y), v in sites_now.items() if v in ("large", "medium") and G.hex_dist((x, y), s_) <= CLEAR_R)
            print(f"  player {k_ + 1}: {hq_sites} large/medium sites within {CLEAR_R} nodes of the HQ")
            if hq_sites < 6:
                problems.append(f"player {k_ + 1}: only {hq_sites} large/medium building sites within {CLEAR_R} nodes of the HQ (need >= 6 for the first buildings)")
    for st in stamps:
        for px, py in [(st["x"], st["y"])] + list(G.hex_nbrs(g, st["x"], st["y"])):
            j = py * g.W + px
            r.pat[j] = PAVE
            r.grid[j] |= (1 << 12) | (1 << 9)
    r.sites = G.predict_sites(g, r.grid, r.elev)
    r.ids, r.recs = G.build_continents(g, r.water, r.grid)
    payload = G.payload_of(r)
    payload = posedit.set_positions(payload, [(st['x'], st['y']) for st in stamps])   # harbour positions in the continent records; the editor picks the centre in ~64 % of the stamps, else a neighbour (rule unknown, `s2m_posedit.py copy` takes the editor's)
    os.makedirs(out, exist_ok=True)
    open(os.path.join(out, name + ".s2m"), "wb").write(s2m_container.encode(payload))
    open(os.path.join(out, name + ".bmp"), "wb").write(s2m_format.build_bmp(G.preview_pixels(r)))
    json.dump(dict(cfg=cfg, deep_from=dmin, stamps=stamps, islands=islands, problems=problems), open(os.path.join(out, name + "_stamps.json"), "w"), indent=1)
    zs = sorted(r.elev[(4 * (i // g.W)) * g.EW + 4 * (i % g.W) + 2 * ((i // g.W) & 1)] for i in range(g.N) if r.water[i])
    print(f"  deep-water routes home spot -> nearest island spots per home spot, (distance, narrowest width in nodes): {routes}")
    print(f"  sea body {sizes[big]} nodes; {len(comps)} land masses, smallest gap {min(gaps) - 1 if gaps else '-'} water nodes; A-to-B pairs: {len(far)}")
    for info in islands:
        print(f"  island {info['mass']}: {info['nodes']} nodes, {info['buildable']} buildable, resource island {info['resource_island']}, stocked {info['stocked']}, harbour spots {info.get('stamps', '-')}/{info.get('need', '-')}")
    if near_start:
        print(f"  start 1 moved to {g.starts[0]}, stamp centre {near_start[0]} ({G.hex_dist(g.starts[0], near_start[0])} nodes); island stamps at "
              f"{sorted(G.hex_dist((s['x'], s['y']), near_start[0]) for s in stamps if s['kind'] == 'island')} nodes from it")
    print(f"{name}: {len(stamps)} stamps ({sum(1 for s in stamps if s['kind'] == 'mainland')} mainland, {sum(1 for s in stamps if s['kind'] == 'island')} island); sea median z {zs[len(zs) // 2]}, "
          f"share below -3000: {sum(1 for z in zs if z < -3000) / len(zs):.2f}; home harbour opportunity per start {access}")
    if problems:
        print("  PROBLEMS: " + "; ".join(problems))
        sys.exit(1)


if __name__ == "__main__":
    main(sys.argv[1:])
