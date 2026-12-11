#!/usr/bin/env python3
"""Preview thumbnail renderer (docs/rules/preview-bitmap.md, "Rendering"): 128x128 BGR pixels from the map layers, integer arithmetic only so the Go port
(app/internal/gen/preview.go) is byte-identical.

Model (fitted against 56 map re-saves of the game's own editor, which draws the thumbnail from the map data; tools/s2m_preview.py --eval):
  node colour = palette colour of the pattern (water: depth gradient of the node height) + relief shading (light from the north-west, land only)
                + object tint (trees by species, flowers) ;
  pixel = average of the bilinear sample and the nearest node colour at the pixel centre, dark dots on a quarter of the tree nodes (2x2 supersampling for maps wider than 160 nodes) + 3-level pixel texture.
Pixel row py is map row py (the BMP is bottom-up, y increases upward like the editor view).
"""

PAL = {  # pattern id -> RGB, least-squares fit against editor thumbnails (standard family; other families fall back to the class colour)
    0x4545FAC1: (139, 139, 44), 0x4545FAC2: (177, 145, 80), 0x4545FAC3: (139, 141, 55), 0x4545FAC4: (115, 99, 45), 0x4545FAC5: (116, 113, 37),
    0x4545FAC6: (100, 106, 13), 0x4545FAC7: (130, 128, 45), 0xBFE4E8E3: (137, 143, 40), 0xBADEB00D: (222, 192, 158),
    0xD00FAFFE: (134, 119, 93), 0xCAFECAFE: (137, 120, 92), 0xCAFECB02: (143, 124, 96), 0xCAFECAFF: (151, 129, 96), 0xDEADBEEF: (141, 124, 94),
    0x0FADE0FF: (205, 213, 229),
}
CLASS_RGB = {"Meadow": (128, 126, 42), "Earth": (150, 123, 66), "Stoneground": (130, 115, 80), "Harbor": (172, 160, 150), "Rock": (150, 131, 100), "Snow": (219, 229, 239),
             "Sand": (222, 192, 158), "Swamp": (92, 100, 58), "Lava": (112, 52, 32), "Seaground": (110, 150, 170)}
# water colour by depth below height 0: (depth, rgb) = means of the shipped thumbnails (20 maps, 130k sea pixels), not the editor's paler water
WATER = ((0, (95, 118, 114)), (1000, (78, 110, 120)), (2000, (70, 107, 127)), (3000, (60, 102, 126)), (4500, (51, 96, 124)), (6000, (46, 92, 122)), (9000, (44, 88, 118)))
# object tint added to the node colour: group -> delta (fitted: fir, broadleaf, birch, stone deposit, doodad)
TINT = {5: (6, 9, -3)}                              # flower; NO tint for ore or deposits of resources: the thumbnail must not reveal hidden gameplay information
TREE = {1: (100, 122, 34), 2: (112, 120, 38), 3: (146, 138, 100)}   # tree species colour (fir, broadleaf, birch): blended 2/3 into the node; shipped light means (128,122,37) (116,93,40) (144,133,98), greened
TREE_DOT = {1: (30, 44, 12), 2: (44, 50, 16), 3: None}              # dark dots on 25 % of the fir / broadleaf nodes (shipped: dark pixels 23 % / 16 % of tree pixels, (29,30,8) (54,36,19))


def water_rgb(d):
    if d <= 0:
        return WATER[0][1]
    for (d0, c0), (d1, c1) in zip(WATER, WATER[1:]):
        if d < d1:
            return tuple(c0[k] + (c1[k] - c0[k]) * (d - d0) // (d1 - d0) for k in range(3))
    return WATER[-1][1]


def node_colours(W, pat, cls, z, water, tint):
    """Per node (R, G, B) ints (may leave 0..255 before the final clamp). z: node heights (list W*W), cls: class name per node, tint: group per node
    (0 none, 1 fir, 2 broadleaf, 3 birch, 5 doodad). Resources (ore, fish), rocks, animals and starts are never drawn."""
    out = []
    for y in range(W):
        for x in range(W):
            i = y * W + x
            if water[i]:
                c = list(water_rgb(-z[i]))
            else:
                c = list(PAL.get(pat[i]) or CLASS_RGB.get(cls[i], (128, 126, 42)))
                nw = z[min(W - 1, y + 1) * W + max(0, x - 1)]
                se = z[max(0, y - 1) * W + min(W - 1, x + 1)]
                sh = max(-12, min(12, (nw - se) // 40))
                c = [v + sh for v in c]
                t = tint[i]
                if t in TREE:
                    c = [(2 * TREE[t][k] + c[k] + 1) // 3 for k in range(3)]
                elif t:
                    c = [c[k] + TINT[t][k] for k in range(3)]
            out.append(c)
    return out


def noise(px, py):
    h = (px * 0x9E3779B1 + py * 0x85EBCA6B + 0xC2B2AE35) & 0xFFFFFFFF
    h ^= h >> 15
    h = (h * 0x2C1B3C6D) & 0xFFFFFFFF
    h ^= h >> 12
    return (h & 7) - 3


def render(W, cols, trees=None):
    """128x128 list of (b, g, r) tuples, index py * 128 + px (py = map row)."""
    s = 2 if W > 160 else 1
    U = 256 * s
    px_out = []
    for py in range(128):
        for px in range(128):
            acc = [0, 0, 0]
            near = None
            for sj in range(s):
                FY = (2 * s * py + 2 * sj + 1) * W - 128 * s
                y0, ay = FY // U, FY % U
                for si in range(s):
                    FX = (2 * s * px + 2 * si + 1) * W - 128 * s
                    x0, ax = FX // U, FX % U
                    if near is None:
                        near = (min(W - 1, max(0, y0 + (2 * ay >= U))) * W + min(W - 1, max(0, x0 + (2 * ax >= U))))
                    for dy in (0, 1):
                        wy = ay if dy else U - ay
                        yy = min(W - 1, max(0, y0 + dy))
                        for dx in (0, 1):
                            wx = ax if dx else U - ax
                            xx = min(W - 1, max(0, x0 + dx))
                            c = cols[yy * W + xx]
                            wt = wx * wy
                            acc[0] += c[0] * wt
                            acc[1] += c[1] * wt
                            acc[2] += c[2] * wt
            den = s * s * U * U
            n = noise(px, py)
            nc = cols[near]
            rgb = [(acc[k] + den // 2) // den for k in range(3)]
            rgb = [(rgb[k] + nc[k] + 1) // 2 for k in range(3)]            # half bilinear, half nearest node: smooth but crisp
            if trees is not None and trees[near] in TREE_DOT and TREE_DOT[trees[near]] and noise(px + 7, py + 3) >= 3:
                rgb = list(TREE_DOT[trees[near]])                          # dark tree dots
            rgb = [max(0, min(255, rgb[k] + n)) for k in range(3)]
            px_out.append((rgb[2], rgb[1], rgb[0]))
    return px_out


if __name__ == "__main__":
    import os
    import pickle
    import sys
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    import s2m_gen5 as G
    M = pickle.load(open(sys.argv[1] if len(sys.argv) > 1 else "/tmp/th/all.pkl", "rb"))
    tot, n = 0, 0
    for m in M:
        W = m["w"]
        pat = [int(v) for v in m["pat"].ravel()]
        cls = [G.pclass(p) for p in pat]
        z = [int(v) for v in m["z"].ravel()]
        water = [bool(v >> 2 & 1) for v in m["grid"].ravel()]
        tint = [0] * (W * W)
        for i, t in enumerate(m["dep"].ravel()):
            t = int(t)
            if t:
                nm = G.TREE_NAMES.get(t)
                tint[i] = 0 if nm is None and t in {s for f in G.FAMILIES.values() for s in f["stones"]} else (1 if nm and nm.startswith("Fir") else (3 if nm and nm.startswith("Birch") else 2))
        for i, t in enumerate(m["dood"].ravel()):
            if t and not tint[i]:
                tint[i] = 5
        px = render(W, node_colours(W, pat, cls, z, water, tint))
        err = sum(abs(px[i][2 - k] - int(m["bmp"][i // 128][i % 128][k])) for i in range(128 * 128) for k in range(3)) / (3 * 128 * 128)
        tot += err
        n += 1
    print(f"mean abs error vs editor thumbnails over {n} maps: {tot / n:.2f}")
