#!/usr/bin/env python3
"""Build deliberately broken test maps (one defect each) from the generator's own layers, to learn what the editor's Tools > Validate Map
catches (docs/rules/editor-behaviour.md, experiment E-AUTO-4). Output: OUTDIR/vp_<defect>.s2m (+ .bmp). Never commit the outputs.

Usage: python3 tools/s2m_validate_probes.py TEMPLATE_125_2START.s2m OUTDIR
Base map = islands preset seed 1 (the m1v4_islands_s1 layers); each probe changes exactly one thing; flags/continents are written
consistently by s2m_gen.write_map, so the editor's re-save would not 'fix' them silently.
"""
import math
import os
import random
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import s2m_gen as G  # noqa: E402

W = G.W


def base(seed=1, preset="islands", pre_elev=None):
    blobs = G.make_blobs(seed, preset)
    elev = G.build_elevation(seed, preset, blobs)
    if pre_elev:
        pre_elev(elev)
    z, water, coastal, pat, rng = G.build_maps(elev, seed)
    res = G.pick_resources(pat, water, coastal, rng, blobs, seed, preset)
    trees = G.pick_trees(pat, water, coastal, rng, seed, preset)
    dood = G.pick_doodads(pat, water, trees, rng, seed, preset)
    starts = [G.P1_START, G.mirror_node(*G.P1_START)]
    return dict(elev=elev, pat=pat, water=water, coastal=coastal, trees=trees, res=res, dood=dood, starts=starts, rng=rng, blobs=blobs)


def pick(m, cond, n, seed=5):
    cells = [i for i in range(W * W) if cond(i)]
    random.Random(seed).shuffle(cells)
    return cells[:n]


def disc_raise(elev, cx, cy, rad, h):
    """Raise a disc (radius in nodes) around node (cx,cy) to height h in the fine grid (flat top, 4-node blend)."""
    X0, Y0 = G.fine_of_node(cx, cy)
    for Y in range(max(0, Y0 - 4 * (rad + 5)), min(G.EW, Y0 + 4 * (rad + 5) + 1)):
        for X in range(max(0, X0 - 4 * (rad + 5)), min(G.EW, X0 + 4 * (rad + 5) + 1)):
            d = math.hypot(X - X0, Y - Y0) / 4.0
            if d <= rad:
                elev[Y * G.EW + X] = h
            elif d <= rad + 4:
                t = (d - rad) / 4.0
                elev[Y * G.EW + X] = int(h * (1 - t) + elev[Y * G.EW + X] * t) if elev[Y * G.EW + X] < h else elev[Y * G.EW + X]


def build(template, outdir):
    os.makedirs(outdir, exist_ok=True)
    out = {}

    def emit(name, m, starts=None, res=None, trees=None, dood=None):
        G.write_map(template, outdir, "vp_" + name, 1, m["elev"], m["pat"], m["water"], m["coastal"], m["trees"] if trees is None else trees,
                    m["res"] if res is None else res, starts or m["starts"], m["rng"], report=False, doodads=m["dood"] if dood is None else dood,
                    preset="islands", blobs=m["blobs"])
        out[name] = os.path.join(outdir, "vp_" + name + ".s2m")

    land = lambda m: (lambda i: not m["water"][i])
    m = base()
    emit("00_control", m)
    TREE = G.TREE_TYPES[0]
    # 1 start on water
    m = base()
    wnode = pick(m, lambda i: m["water"][i] and not m["coastal"][i], 1)[0]
    emit("01_start_water", m, starts=[(wnode % W, wnode // W), m["starts"][1]])
    # 2 tree on the start node
    m = base()
    s = m["starts"][0]
    tr = dict(m["trees"]); tr[s[1] * W + s[0]] = TREE
    emit("02_start_tree", m, trees=tr)
    # 3 start on a rock node
    m = base()
    rk = pick(m, lambda i: m["pat"][i] in G.MINING_PATTERNS and not m["water"][i], 1)[0]
    emit("03_start_rock", m, starts=[(rk % W, rk // W), m["starts"][1]])
    # 4 trees on water / 5 on sand / 6 on rock / 12 on snow
    for nm, cond in (("04_tree_water", lambda i: m["water"][i] and not m["coastal"][i]), ("05_tree_sand", lambda i: m["pat"][i] == G.SAND and not m["water"][i]),
                     ("06_tree_rock", lambda i: m["pat"][i] in G.MINING_PATTERNS and i not in m["trees"]), ("12_tree_snow", lambda i: m["pat"][i] == G.SNOW)):
        m = base()
        cells = pick(m, cond, 20)
        tr = dict(m["trees"])
        for i in cells:
            tr[i] = TREE
        emit(nm, m, trees=tr)
        out[nm + "_n"] = len(cells)
    # 7 doodads on water / 8 on rock
    for nm, cond in (("07_doodad_water", lambda i: m["water"][i] and not m["coastal"][i]), ("08_doodad_rock", lambda i: m["pat"][i] in G.MINING_PATTERNS)):
        m = base()
        cells = pick(m, cond, 20)
        dd = list(m["dood"]) + [(i % W, i // W, G.DOODAD_TYPES[0][0]) for i in cells]
        emit(nm, m, dood=dd)
    # 9 no ore at all
    m = base()
    emit("09_zero_ore", m, res={})
    # 10 start on an isolated island in the sea
    def isl(elev):
        far = None
        for y in range(10, W - 10, 3):
            for x in range(10, W - 10, 3):
                X, Y = G.fine_of_node(x, y)
                if all(elev[(Y + dy) * G.EW + X + dx] < -300 for dx in range(-32, 33, 8) for dy in range(-32, 33, 8)):
                    far = (x, y); break
            if far:
                break
        isl.pos = far
        if far:
            disc_raise(elev, far[0], far[1], 5, 1500)
    m = base(pre_elev=isl)
    if isl.pos:
        emit("10_island_start", m, starts=[m["starts"][0], (isl.pos[0], isl.pos[1] & ~1)])
    else:
        out["10_island_start"] = None
    # 11 land touching the map border
    def border(elev):
        disc_raise(elev, 3, W // 2 + 20, 4, 1500)
    m = base(pre_elev=border)
    emit("11_land_border", m)
    return out


if __name__ == "__main__":
    if len(sys.argv) != 3:
        sys.exit(__doc__)
    res = build(sys.argv[1], sys.argv[2])
    print({k: v for k, v in res.items()})
