#!/usr/bin/env python3
"""Build a controlled PROBE map for the editor's start-position placement check (see docs/17 §17.7).

  python3 tools/s2m_probe.py TEMPLATE.s2m OUTDIR [--name NAME]

A flat meadow island (height 1500) with isolated test features at known nodes: one tree, one sand node, one rock node,
two height steps (600 and 3000 over one node), and a south coast. The user tries to place a start position (editor tool
"Starting positions") at the listed nodes and reports accepted/refused; the list is printed and written to NAME_probes.txt.
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import s2m_derive  # noqa: E402
import s2m_gen as G  # noqa: E402

W, H, EW = G.W, G.H, G.EW


def fine(x, y):
    return G.fine_of_node(x, y)


def build(template, outdir, name):
    # --- elevation (fine grid) ---
    def h_at(X, Y):
        # island rectangle X 80..420, Y 100..400; coast ramps down over 24 fine units
        d = min(X - 80, 420 - X, Y - 100, 400 - Y)
        base = 1500 if d >= 24 else int(1500 + (24 - d) * ((-3000 - 1500) / 24.0)) if d > 0 else -3000
        if d < 0:
            base = -3000
        if d >= 24:
            # steps at fine X 240..244 (between nodes x=60 and x=61 on even rows)
            for (y0, y1, delta) in ((128, 160, 600), (224, 256, 3000)):
                if y0 <= Y <= y1 and X > 240:
                    t = min(1.0, (X - 240) / 4.0)
                    base += int(delta * t)
        return base
    elev = [h_at(X, Y) for Y in range(EW) for X in range(EW)]
    water = s2m_derive.derive_water(elev, W, H)
    coastal = s2m_derive.derive_coastal(water, W, H)

    pat = []
    for i in range(W * H):
        pat.append(G.SEA if water[i] else G.MEADOW)
    sand_node, rock_node, tree_node = (30, 50), (30, 64), (30, 36)
    pat[sand_node[1] * W + sand_node[0]] = G.SAND
    pat[rock_node[1] * W + rock_node[0]] = G.ROCK
    trees = {tree_node[1] * W + tree_node[0]: G.TREE_TYPES[0]}

    # coast probes: column x=80, find the first coastal/ water rows from the south edge
    col = 80
    ys = [y for y in range(60, 110) if y % 2 == 0 and not water[y * W + col]]
    y_last = max(ys)                      # last land row (even) in the column
    probes = [
        ("tree node itself", tree_node), ("tree +1 east", (31, 36)), ("tree +1 west", (29, 36)), ("tree +2 east", (32, 36)),
        ("sand node itself", sand_node), ("sand +1 east", (31, 50)), ("rock (mining) node", rock_node),
        ("low side, step 600 (adjacent to step)", (60, 36)), ("high side, step 600 (adjacent)", (61, 36)),
        ("low side, step 3000 (adjacent)", (60, 60)), ("high side, step 3000 (adjacent)", (61, 60)),
        ("coast: last land row (coastal flag, meadow)", (col, y_last)), ("coast: 2 rows inland", (col, y_last - 2)),
        ("coast: 4 rows inland", (col, y_last - 4)),
        ("plain flat meadow (control, should be accepted)", (90, 70)),
    ]
    starts = [(90, 70), (95, 90)]
    out = G.write_map(template, outdir, name, 1, elev, pat, water, coastal, trees, {}, starts, __import__("random").Random(1))
    lines = [f"Probe map {name}.s2m - try to place P1 with the editor's 'Starting positions' tool at each node; report ACCEPTED or REFUSED",
             "(status bar default 'Fine' = 4*x + 2*(y&1), 4*y ; logic nodes in brackets)", ""]
    for k, (label, (x, y)) in enumerate(probes, 1):
        X, Y = fine(x, y)
        z = elev[4 * y * EW + 4 * x + 2 * (y & 1)]
        lines.append(f"{k:2d}. Fine ({X:3d},{Y:3d})  logic ({x},{y})  height {z:5d}  - {label}")
    open(os.path.join(outdir, name + "_probes.txt"), "w").write("\n".join(lines) + "\n")
    print("\n".join(lines))
    return out


PROBE2_PINS = [(41, 40), (67, 40), (62, 90), (52, 75)]     # P1 small step, P2 big step, P3 coast, P4 hill


def build2(template, outdir, name):
    """probe2: four easy-to-find test places, each with a player pin next to it (use the editor's Go to menu)."""
    import math
    import random
    RECTS = [(44, 56, 34, 46, 600), (70, 82, 34, 46, 3000)]      # (x0, x1, y0, y1, raise) in logic nodes
    HILL = (40, 75, 6.0, 4000)                                    # centre x, y, sigma (nodes), height

    def h_at(X, Y):
        d = min(X - 80, 420 - X, Y - 100, 400 - Y)
        if d < 0:
            return -3000
        if d < 24:
            return int(1500 + (24 - d) * ((-3000 - 1500) / 24.0))
        h = 1500
        for x0, x1, y0, y1, up in RECTS:
            if 4 * x0 <= X <= 4 * x1 and 4 * y0 <= Y <= 4 * y1:
                h += up
        cx, cy, sg, hh = HILL
        d2 = ((X - 4 * cx) ** 2 + (Y - 4 * cy) ** 2) / 16.0
        h += int(hh * math.exp(-d2 / (2 * sg * sg)))
        return h

    elev = [h_at(X, Y) for Y in range(EW) for X in range(EW)]
    water = s2m_derive.derive_water(elev, W, H)
    coastal = s2m_derive.derive_coastal(water, W, H)
    pat = [G.SEA if water[i] else G.MEADOW for i in range(W * H)]
    signs = {0: [(35, 40)], 1: [(61, 40), (62, 40)], 2: [(56, 90), (57, 90), (58, 90)], 3: [(58, 75), (59, 75), (60, 75), (61, 75)]}
    for k, nodes in signs.items():
        for (x, y) in nodes:
            pat[y * W + x] = G.SAND
    out = G.write_map(template, outdir, name, 2, elev, pat, water, coastal, {}, {}, PROBE2_PINS, random.Random(2))
    return out


if __name__ == "__main__":
    a = sys.argv[1:]
    if len(a) < 2:
        sys.exit(__doc__)
    nm = "probe1"
    if "--name" in a:
        nm = a[a.index("--name") + 1]
    if "--probe2" in a:
        build2(a[0], a[1], a[a.index("--name") + 1] if "--name" in a else "probe2")
    else:
        build(a[0], a[1], nm)
