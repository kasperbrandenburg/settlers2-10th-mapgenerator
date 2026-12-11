#!/usr/bin/env python3
"""M1 prototype: seeded 125x125, 2-player map generator that writes a 10th Anniversary `.s2m` by rewriting a real template.

  python3 tools/s2m_gen.py TEMPLATE.s2m OUTDIR [--seed N] [--name NAME] [--preset islands|continent|highlands] [--size N] [--no-doodads]

TEMPLATE must be a shipped 125x125 map with 2 start positions (e.g. sp01_big_fish.s2m from the game's data/maps/freeGameMaps).
We keep the template's MapInfo/Logic headers and rewrite: elevation, patterns, grid states (flags), resources, deposits
(trees), continents, start positions; animals/doodads/ambients are emptied. Territory/fog arrays are reset.

Status: PROTOTYPE. Water and coastal flags use the exact rules from s2m_derive.py; mining/for_building are pattern-based
(verified as pattern properties on shipped maps), height-blocked is a guess (slope > 3000), `blocked` is 0, continents are
computed from our own flags. The editor recomputes all of these when the map is saved (see docs/16), which is the M1 pipeline:
open once in the editor, Save as `<name>_resaved.s2m`.

Never writes into the game folder; the output goes to OUTDIR (keep it out of git).
"""
import heapq
import math
import os
import random
import shutil
import struct
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import s2m_container  # noqa: E402
import s2m_derive  # noqa: E402
import s2m_layout  # noqa: E402
import s2m_sites  # noqa: E402

W = H = 125
EW = 4 * W + 1                     # 501 elevation samples per row
CENTER = 248                       # fine-grid point-reflection centre: (X,Y) -> (496-X, 496-Y)
SCALE = 1.0                        # map size relative to 125 (terrain feature sizes in nodes are scaled by it)


def configure(size):
    """Set the module-level map size (square maps, size in nodes; shipped sizes 80..240). Geometry constants follow; terrain feature sizes scale
    with size/125. Must be called before any generator function. The start is at x = 28/125 of the width, mid height."""
    global W, H, EW, CENTER, SCALE, P1_START
    W = H = int(size)
    EW = 4 * W + 1
    CENTER = 2 * (W - 1)
    SCALE = W / 125.0
    P1_START = (round(28 * SCALE), (H // 2) & ~1)      # even row: the mirror then keeps the same row parity, start nodes stay symmetric

SEA, SAND, MEADOW = 0xBABEB00B, 0xBADEB00D, 0xBFE4E8E3
MEADOW_VARIANTS = (0xBFE4E8E3, 0x4545FAC5, 0x4545FAC4, 0x4545FAC2, 0x4545FAC6, 0x4545FAC1, 0x4545FAC3, 0x4545FAC7)
ROCK = 0xDEADBEEF
SNOW = 0x0FADE0FF
# Pattern properties are exact on 24 shipped maps (docs/rules/pattern-table.md): for_building and mining are pure pattern properties.
ROCK_LOW = (0xCAFECAFF, 0xCAFECB02)                                    # "rocky earth", "rocky earth big" (foothills, mining)
ROCK_HIGH = (0xDEADBEEF, 0xD00FAFFE, 0xCAFECAFE, 0xDEADBEEF)    # "rock big", "rock", "rock small", ... (mining)
BUILDABLE_PATTERNS = set(MEADOW_VARIANTS)
MINING_PATTERNS = {0xCAFECAFF, 0xCAFECAFE, 0xCAFECB00, 0xCAFECB01, 0xCAFECB02, 0xCAFECB03, 0xCAFECB04, 0xDEADBEEF, 0xD00FAFFE}
GOODS = {"coal": 0x7068DCD3, "iron": 0xEC5020BE, "gold": 0x4F41C633, "stone": 0x55E952D3, "fish": 0x4012E5A3}
TREE_TYPES = (0x732D0E73, 0xE6CF0E73, 0x119F47B3)    # FirA, FirB, BroadLeafA (as listed by the editor Statistics)
TREE_FIR = (0x732D0E73, 0x732D0E73, 0xE6CF0E73)                       # FirA, FirA, FirB
TREE_BROAD = (0x119F47B3, 0x119F47B3, 0xE6CF21D3, 0xADEF44C3)         # BroadLeafA, A, B, C (ids matched by tutorial01 counts)
TREE_BIRCH = (0x7E99CE73, 0x063287B3, 0x489CCB83)                     # BirchA, B, C
TREE_NAMES_ALL = {0x732D0E73: "FirA", 0xE6CF0E73: "FirB", 0x119F47B3: "BroadLeafA", 0xE6CF21D3: "BroadLeafB", 0xADEF44C3: "BroadLeafC",
                  0x7E99CE73: "BirchA", 0x063287B3: "BirchB", 0x489CCB83: "BirchC"}
# non-blocking ground doodads (grass tufts, flowers) used on meadow patterns in shipped meadow-set maps, weights = counts in tutorial01
DOODAD_TYPES = ((0x0FA1AFEA, 367), (0x0FA1AFF0, 253), (0x0FA1AFEB, 228), (0x0FA1AFF1, 167), (0xACADEFF1, 115), (0x0FA1AFE7, 61), (0x89F5AE33, 60))
SEA_LEVEL = s2m_derive.SEA_LEVEL
SLOPE_LIMIT = 900                  # max |dh| between hex neighbours (editor demotes sites above ~1150, docs/rules/building-sites.md)

P1_START = (28, 62)

# Presets: terrain shape and density parameters (the seed makes the details). All maps stay point-symmetric.
PRESETS = {
    "islands": dict(rx=205.0, ry=175.0, base=4300, coast=3400, blobs=(2, 3), blob_r=(7.0, 10.0), blob_h=8200, tree_thr=0.52, tree_p=0.55,
                    doodad=0.30, fish=0.28, ore=0.92),
    "continent": dict(rx=250.0, ry=215.0, base=4800, coast=3000, blobs=(3, 4), blob_r=(7.0, 10.0), blob_h=8200, tree_thr=0.50, tree_p=0.55,
                      doodad=0.30, fish=0.22, ore=0.92),
    "highlands": dict(rx=225.0, ry=190.0, base=4600, coast=2800, blobs=(4, 5), blob_r=(8.0, 12.0), blob_h=9500, tree_thr=0.56, tree_p=0.5,
                      doodad=0.25, fish=0.22, ore=0.95),
}


def make_blobs(seed, preset):
    """Mountain centres (node coords, player-1 half) at 17-30 nodes from the P1 start, >= 14 apart; the mirror half is added by build_elevation."""
    pr = PRESETS[preset]
    rng = random.Random(seed * 104729 + 7)
    n = rng.randint(*pr["blobs"])
    blobs = []
    for _ in range(400):
        if len(blobs) >= n:
            break
        ang, dist = rng.uniform(0, 2 * math.pi), rng.uniform(17, 30) * SCALE
        bx, by = P1_START[0] + dist * math.cos(ang), P1_START[1] + dist * math.sin(ang)
        rad = rng.uniform(*pr["blob_r"]) * (1.0 + 0.5 * (SCALE - 1.0))
        if not (14 * SCALE <= bx <= 54 * SCALE and 14 * SCALE <= by <= 110 * SCALE):
            continue
        if any(math.hypot(bx - a, by - b) < 14 * SCALE for a, b, _ in blobs):
            continue
        blobs.append((round(bx), round(by), rad))
    return blobs


def mirror_node(x, y):
    # Exact lattice point reflection exists only when H-1 is even (row parity kept): then x' = W-1-x-(y&1). For even H the reflection of an even row
    # lands half a node off an odd row, and the odd-row formula is not an involution (mirrored trees ended up on rock nodes, found by the editor's
    # Validate Map, E-AUTO-4): use the involution x' = W-1-x (terrain is still reflected exactly in the fine grid).
    if (H - 1) % 2 == 0:
        return W - 1 - x - (y & 1), H - 1 - y
    return W - 1 - x, H - 1 - y


def fine_of_node(x, y):
    return 4 * x + 2 * (y & 1), 4 * y


def _h32(a, b, seed):
    v = (a * 374761393 + b * 668265263 + seed * 2147483647) & 0xFFFFFFFF
    v = ((v ^ (v >> 13)) * 1274126177) & 0xFFFFFFFF
    return (v ^ (v >> 16)) / 4294967295.0


def vnoise(x, y, seed):
    xi, yi = math.floor(x), math.floor(y)
    fx, fy = x - xi, y - yi
    fx, fy = fx * fx * (3 - 2 * fx), fy * fy * (3 - 2 * fy)
    a, b = _h32(xi, yi, seed), _h32(xi + 1, yi, seed)
    c, d = _h32(xi, yi + 1, seed), _h32(xi + 1, yi + 1, seed)
    return (a + (b - a) * fx) + ((c + (d - c) * fx) - (a + (b - a) * fx)) * fy


def fbm(x, y, seed, octaves=3):
    total, amp, norm = 0.0, 1.0, 0.0
    for o in range(octaves):
        total += amp * vnoise(x * (2 ** o), y * (2 ** o), seed + o * 101)
        norm += amp
        amp *= 0.5
    return total / norm


def build_elevation(seed, preset="islands", blobs_nodes=None):
    """Point-symmetric fine elevation grid (list of EW*EW ints)."""
    blobs = []
    pr = PRESETS[preset]
    for bx, by, rad in (blobs_nodes if blobs_nodes is not None else make_blobs(seed, preset)):
        fx, fy = fine_of_node(bx, by)
        blobs.append((fx, fy, rad * 4 * 0.5))
        blobs.append((2 * CENTER - fx, 2 * CENTER - fy, rad * 4 * 0.5))
    starts = [fine_of_node(*P1_START)]
    starts.append((2 * CENTER - starts[0][0], 2 * CENTER - starts[0][1]))

    def raw(X, Y):
        u, v = (X - CENTER) / (pr["rx"] * SCALE), (Y - CENTER) / (pr["ry"] * SCALE)
        r = math.hypot(u, v)
        coast = fbm(X / 85.0, Y / 85.0, seed) - 0.5
        h = pr["base"] * (1.02 - r) + pr["coast"] * coast
        if h > 0:
            h += 1800 * (fbm(X / 55.0, Y / 55.0, seed + 7) - 0.5)
        for bx, by, sg in blobs:
            d2 = (X - bx) ** 2 + (Y - by) ** 2
            if d2 < (4 * sg) ** 2:
                h += pr["blob_h"] * math.exp(-d2 / (2 * sg * sg)) * (0.75 + 0.5 * fbm(X / 20.0, Y / 20.0, seed + 13))
        h = min(h, 150.0 * (min(X, 4 * (W - 1) - X, Y, 4 * (H - 1) - Y) - 16))      # always a sea border (land never touches the map edge); symmetric
        return max(h, -9000.0)

    elev = [0] * (EW * EW)
    for Y in range(EW):
        for X in range(EW):
            if (Y, X) > (CENTER, CENTER):
                mx, my = 2 * CENTER - X, 2 * CENTER - Y
                h = raw(mx, my)
            else:
                h = raw(X, Y)
            elev[Y * EW + X] = h
    # symmetric plateaus under the two start positions
    for sx, sy in starts:
        for Y in range(max(0, sy - 60), min(EW, sy + 61)):
            for X in range(max(0, sx - 60), min(EW, sx + 61)):
                d = math.hypot(X - sx, Y - sy)
                if d < 56:
                    t = 1.0 if d < 30 else 1 - (d - 30) / 26.0
                    t = t * t * (3 - 2 * t)
                    elev[Y * EW + X] = elev[Y * EW + X] * (1 - t) + 1500 * t
    return limit_slope([int(round(v)) for v in elev])


def limit_slope(elev, limit=SLOPE_LIMIT, floor=-400):
    """Make the fine grid `limit`-Lipschitz over the six hex-neighbour offsets (the logic-node neighbour offsets are (+-4,0), (+-2,+-4)
    at every fine point) by lowering peaks: h'(p) = min_q(max(h(q), floor) + limit * dist(p, q)). Points below `floor` (sea) are kept.
    The result is canonical, so a point-symmetric input stays point-symmetric."""
    c = [max(v, floor) for v in elev]
    heap = [(v, i) for i, v in enumerate(c)]
    heapq.heapify(heap)
    offs = ((4, 0), (-4, 0), (2, 4), (-2, 4), (2, -4), (-2, -4))
    while heap:
        v, i = heapq.heappop(heap)
        if v > c[i]:
            continue
        X, Y = i % EW, i // EW
        nv = v + limit
        for dx, dy in offs:
            a, b = X + dx, Y + dy
            if 0 <= a < EW and 0 <= b < EW:
                j = b * EW + a
                if c[j] > nv:
                    c[j] = nv
                    heapq.heappush(heap, (nv, j))
    return [min(h, cv) if h >= floor else h for h, cv in zip(elev, c)]


def node_z(elev, x, y):
    return elev[4 * y * EW + 4 * x + 2 * (y & 1)]


def build_maps(elev, seed):
    n = W * H
    z = [node_z(elev, x, y) for y in range(H) for x in range(W)]
    water = s2m_derive.derive_water(elev, W, H)
    coastal = s2m_derive.derive_coastal(water, W, H)
    rng = random.Random(seed * 7919 + 1)
    pat = [0] * n
    for y in range(H):
        for x in range(W):
            i = y * W + x
            if water[i]:
                pat[i] = SEA
            elif z[i] > 8400:
                pat[i] = SNOW
            elif z[i] > 4800:
                k = fbm(x / 5.0, y / 5.0, seed + 31)
                pat[i] = ROCK_HIGH[min(len(ROCK_HIGH) - 1, int(k * len(ROCK_HIGH)))]
            elif z[i] > 3600:
                pat[i] = ROCK_LOW[1 if fbm(x / 6.0, y / 6.0, seed + 37) > 0.5 else 0]
            elif z[i] < 260 or coastal[i]:
                pat[i] = SAND
            else:
                k = fbm(x / 9.0, y / 9.0, seed + 29)
                pat[i] = MEADOW_VARIANTS[min(len(MEADOW_VARIANTS) - 1, int(k * len(MEADOW_VARIANTS)))] if k > 0.2 else MEADOW
    # symmetric patterns (copy the canonical half onto the mirrored node)
    for y in range(H):
        for x in range(W):
            mx, my = mirror_node(x, y)
            if 0 <= mx < W and 0 <= my < H and (y, x) > (my, mx):
                pat[y * W + x] = pat[my * W + mx]
    return z, water, coastal, pat, rng


def pick_resources(pat, water, coastal, rng, blobs, seed, preset):
    """Goods per node: ore on the mining nodes around each player-1 mountain (a different dominant good per mountain, cluster noise),
    mirrored to player 2; fish near coasts (canonical half, mirrored)."""
    pr = PRESETS[preset]
    res = {}
    mixes = (("coal", "iron", "stone", "gold"), ("iron", "coal", "gold", "stone"), ("stone", "coal", "iron", "gold"), ("gold", "iron", "coal", "stone"),
             ("coal", "stone", "iron", "gold"))
    weights = (0.40, 0.26, 0.20, 0.14)
    taken = set()
    for k, (bx, by, rad) in enumerate(blobs):
        mix = mixes[k % len(mixes)]
        cells = []
        for y in range(H):
            for x in range(W):
                i = y * W + x
                if pat[i] not in MINING_PATTERNS or i in taken or math.hypot(x - bx, y - by) > rad + 4:
                    continue
                if rng.random() > pr["ore"]:
                    continue
                cells.append((fbm(x / 3.5, y / 3.5, seed + 53 + k), i))
        cells.sort()                      # quantile split of the cluster noise => exact good proportions per mountain, spatially clustered
        acc = 0.0
        pos = 0
        for name, wgt in zip(mix, weights):
            acc += wgt
            end = round(acc * len(cells))
            for _, i in cells[pos:end]:
                res[i] = GOODS[name]
                taken.add(i)
            pos = end
    for i in [j for j in range(W * H) if water[j]]:
        x, y = i % W, i // W
        near_land = any(not water[b * W + a] for a, b in s2m_derive.neighbours(x, y, W, H))
        near2 = near_land or any(not water[d * W + c] for a, b in s2m_derive.neighbours(x, y, W, H)
                                 for c, d in s2m_derive.neighbours(a, b, W, H))
        mx, my = mirror_node(x, y)
        canonical = (y, x) <= (my, mx)
        if near2 and canonical and rng.random() < pr["fish"]:
            res[i] = GOODS["fish"]
    out = dict(res)
    for i, g in res.items():
        x, y = i % W, i // W
        mx, my = mirror_node(x, y)
        if 0 <= mx < W and 0 <= my < H:
            out[my * W + mx] = g
    return out


def pick_trees(pat, water, coastal, rng, seed, preset):
    """Clustered forests with clearings; the species mix follows large-scale noise zones (fir / broadleaf / birch); mirrored."""
    pr = PRESETS[preset]
    starts = [P1_START, mirror_node(*P1_START)]
    trees = {}
    for y in range(H):
        for x in range(W):
            i = y * W + x
            mx, my = mirror_node(x, y)
            if not (0 <= mx < W and 0 <= my < H) or (y, x) > (my, mx):
                continue
            if pat[i] not in BUILDABLE_PATTERNS or coastal[i]:
                continue
            if min(math.hypot(x - sx, y - sy) for sx, sy in starts) < 11:
                continue
            f = fbm(x / 7.0, y / 7.0, seed + 41)
            if f > pr["tree_thr"] and rng.random() < pr["tree_p"]:
                z = fbm(x / 26.0, y / 26.0, seed + 43)
                pool = TREE_FIR if z < 0.42 else (TREE_BROAD if z < 0.68 else TREE_BIRCH + TREE_BROAD[:1])
                t = rng.choice(pool)
                trees[i] = t
                trees[my * W + mx] = t
    return trees


def pick_doodads(pat, water, trees, rng, seed, preset):
    """Non-blocking ground doodads (grass/flowers) on meadow nodes in patches; mirrored. Returns [(x, y, type)]."""
    pr = PRESETS[preset]
    types = [t for t, _ in DOODAD_TYPES]
    weights = [wt for _, wt in DOODAD_TYPES]
    out = []
    for y in range(H):
        for x in range(W):
            i = y * W + x
            mx, my = mirror_node(x, y)
            if not (0 <= mx < W and 0 <= my < H) or (y, x) > (my, mx):
                continue
            if pat[i] not in BUILDABLE_PATTERNS or water[i] or i in trees:
                continue
            if fbm(x / 6.0, y / 6.0, seed + 61) > 0.45 and rng.random() < pr["doodad"]:
                t = rng.choices(types, weights)[0]
                out.append((x, y, t))
                if (mx, my) != (x, y) and (my * W + mx) not in trees:
                    out.append((mx, my, t))
    return out


def flags_for(pat, water, coastal, elev, trees, res):
    g = []
    for y in range(H):
        for x in range(W):
            i = y * W + x
            v = 0
            if pat[i] == SNOW and not water[i]:
                v |= 1              # blocked: snow is a blocked pattern (1632/1632 nodes on shipped maps; E-AUTO-3)
            if water[i]:
                v |= 1 << 2
            if coastal[i]:
                v |= 1 << 3
            if pat[i] in MINING_PATTERNS and not water[i]:
                v |= 1 << 4
            z0 = node_z(elev, x, y)
            slope = max(abs(node_z(elev, a, b) - z0) for a, b in s2m_derive.neighbours(x, y, W, H))
            if slope > 3000:
                v |= 1 << 6
            if i in trees:
                v |= 1 << 7
            if pat[i] in BUILDABLE_PATTERNS and not water[i]:
                v |= 1 << 9
            g.append(v)
    return g


def build_continents(water, g):
    """Same-kind connected components over hex neighbours; nodes with height-blocked/blocked flags get id 0xffffffff."""
    n = W * H
    ids = [0xFFFFFFFF] * n
    passable = [not (g[i] & ((1 << 6) | 1)) for i in range(n)]
    recs, nid = [], 0
    for start in range(n):
        if not passable[start] or ids[start] != 0xFFFFFFFF:
            continue
        kind = water[start]
        stack, cells = [start], []
        ids[start] = nid
        while stack:
            i = stack.pop()
            cells.append(i)
            x, y = i % W, i // W
            for a, b in s2m_derive.neighbours(x, y, W, H):
                j = b * W + a
                if passable[j] and ids[j] == 0xFFFFFFFF and water[j] == kind:
                    ids[j] = nid
                    stack.append(j)
        xs, ys = [c % W for c in cells], [c // W for c in cells]
        recs.append({"id": nid, "water": kind, "tiles": len(cells), "region": (min(xs), min(ys), max(xs), max(ys)), "cells": cells})
        nid += 1
    for r in recs:
        adj = set()
        for i in r["cells"]:
            x, y = i % W, i // W
            for a, b in s2m_derive.neighbours(x, y, W, H):
                j = b * W + a
                if ids[j] != 0xFFFFFFFF and ids[j] != r["id"]:
                    adj.add(ids[j])
        r["adj"] = sorted(j for j in adj if j < r["id"])      # editor re-save lists only adjacent continents with a SMALLER id (docs/rules/grid-state-flags.md)
    return ids, recs


def deposit_record(tmpl_hdr, dtype, uid, x, y, rng):
    """108-byte deposit record; tmpl_hdr = dict of the template's fixed 12-byte version headers."""
    jx = rng.randint(0, 2)
    fx, fy = fine_of_node(x, y)
    return b"".join([
        struct.pack("<I", dtype), tmpl_hdr["deposit"],
        tmpl_hdr["uid"], struct.pack("<Q", uid),
        tmpl_hdr["pcur"], struct.pack("<II", x, y),
        tmpl_hdr["uid"], struct.pack("<Q", 0xFFFFFFFFFFFFFFFF),
        tmpl_hdr["ecur"], struct.pack("<II", fx + jx, fy),
        struct.pack("<fII", 1.0, 0, 0xFFFFFFFF)])


def render_bmp(template_bmp, out_bmp, pat, water, starts):
    data = bytearray(open(template_bmp, "rb").read())
    off = struct.unpack_from("<I", data, 10)[0]
    for py in range(128):
        for px in range(128):
            x, y = min(W - 1, px * W // 128), min(H - 1, py * H // 128)
            i = y * W + x
            if water[i]:
                col = (160, 90, 30)          # BGR blue
            elif pat[i] in MINING_PATTERNS or pat[i] == SNOW:
                col = (120, 120, 125)
            elif pat[i] == SAND:
                col = (130, 190, 215)
            else:
                col = (60, 150, 70)
            for sx, sy in starts:
                if abs(x - sx) <= 2 * max(1, W // 125) and abs(y - sy) <= 2 * max(1, W // 125):
                    col = (40, 40, 220)
            o = off + 4 * (py * 128 + px)        # BMP row 0 = map row 0 (shipped bitmaps: bottom-up = editor view, y up)
            data[o:o + 4] = bytes(col) + b"\xff"
    open(out_bmp, "wb").write(data)


PATTERN_NAMES = {SEA: "seaground", SAND: "sand", ROCK: "rock big", 0xBFE4E8E3: "meadow", 0x4545FAC5: "meadow leaf",
                 0x4545FAC4: "leaf", 0x4545FAC2: "earth", 0x4545FAC6: "meadow dark small", 0x4545FAC1: "meadow yellow flowers",
                 0x4545FAC3: "meadow bright", 0x4545FAC7: "meadow red flowers", 0xCAFECAFF: "(RES) rocky earth", 0xCAFECB02: "(RES) rocky earth big",
                 0xD00FAFFE: "rock", 0xCAFECAFE: "rock small", 0xCAFECB04: "(0xcafecb04)", SNOW: "snow"}
TREE_NAMES = TREE_NAMES_ALL


def hex_dist_nodes(a, b):
    """Approximate hex distance in logic nodes via the fine grid (4 fine units = 1 node along a row)."""
    (ax, ay), (bx, by) = fine_of_node(*a), fine_of_node(*b)
    dy = abs(ay - by) // 4
    dx = max(0, abs(ax - bx) - 2 * dy) // 4
    return dy + dx


def analyse(name, g, elev, pat, water, trees, res, starts, thr=1150, radius=20, ndood=0, preset=None, blobs=()):
    """Predicted editor Statistics + start validation. Returns (text, problems)."""
    sites = s2m_sites.predict(W, g, elev, thr)
    cnt = {k: sum(1 for v in sites.values() if v == k) for k in ("large", "medium", "small", "flag")}
    L = []
    problems = []
    L.append(f"Predicted editor Statistics for {name}.s2m (our model; compare with the Statistics dialog; docs/rules/building-sites.md)")
    zs = [node_z(elev, x, y) for y in range(H) for x in range(W)]
    L.append(f"height: {min(elev)}..{max(elev)} (fine grid, as the editor shows it; logic nodes only: {min(zs)}..{max(zs)})")
    tot = cnt["large"] + cnt["medium"] + cnt["small"]
    L.append(f"sites: large {cnt['large']} ({100 * cnt['large'] // (W * H)}%), medium {cnt['medium']} ({100 * cnt['medium'] // (W * H)}%), "
             f"small {cnt['small']} ({100 * cnt['small'] // (W * H)}%)   [buildable total {tot}; flag-only nodes {cnt['flag']}]")
    nw = sum(water)
    L.append(f"Water {nw} ({100 * nw // (W * H)}%)")
    tc = {}
    for t in trees.values():
        tc[TREE_NAMES[t]] = tc.get(TREE_NAMES[t], 0) + 1
    L.append(f"preset {preset}; mountains (P1 half, node x,y,radius): {[(a, b, round(r, 1)) for a, b, r in blobs]}; non-blocking doodads written: {ndood}")
    L.append("deposits (trees): " + ", ".join(f"{k} {v}" for k, v in sorted(tc.items(), key=lambda kv: -kv[1])) + f"  (total {len(trees)})")
    gn = {v: {"iron": "IronOre"}.get(k, k) for k, v in GOODS.items()}
    gc = {}
    for t in res.values():
        gc[gn[t][0].upper() + gn[t][1:]] = gc.get(gn[t][0].upper() + gn[t][1:], 0) + 1
    L.append("goods: " + ", ".join(f"{k} {v}" for k, v in sorted(gc.items(), key=lambda kv: -kv[1])))
    pc = {}
    for v in pat:
        pc[PATTERN_NAMES.get(v, hex(v))] = pc.get(PATTERN_NAMES.get(v, hex(v)), 0) + 1
    L.append("patterns: " + ", ".join(f"{k} {v}" for k, v in sorted(pc.items(), key=lambda kv: -kv[1])))
    # slope on buildable land
    ew = EW
    worst = 0
    over = 0
    for y in range(H):
        for x in range(W):
            if g[y * W + x] >> 9 & 1:
                z0 = node_z(elev, x, y)
                m = max(abs(node_z(elev, a, b) - z0) for a, b in s2m_derive.neighbours(x, y, W, H))
                worst = max(worst, m)
                over += m > 1000
    L.append(f"max |dh| to a hex neighbour on buildable nodes: {worst} (nodes above 1000: {over})")
    # what the editor's Tools > Validate Map flags (E-AUTO-4): deposits standing on water, mining (rock), blocked (snow) or coastal sand nodes
    bad_dep = [i for i in trees if g[i] & ((1 << 2) | (1 << 4) | 1 | (1 << 6)) or (g[i] & (1 << 3) and not g[i] & (1 << 9))]
    L.append(f"deposits on water/mining/blocked or coastal non-buildable nodes (editor Validate Map would list them): {len(bad_dep)}")
    if bad_dep:
        problems.append(f"{len(bad_dep)} deposits on invalid nodes")
    if over:
        problems.append(f"{over} buildable nodes steeper than 1000")
    # starts
    L.append("")
    L.append("Start validation (predicted):")
    per = []
    for k, (sx, sy) in enumerate(starts):
        o = sy & 1
        ring = [(sx, sy)] + [(sx + dx, sy + dy) for dx, dy in ((1, 0), (-1, 0), (o, -1), (-1 + o, -1), (o, 1), (-1 + o, 1))]
        r2 = [(x, y) for y in range(sy - 3, sy + 4) for x in range(sx - 4, sx + 5) if hex_dist_nodes((sx, sy), (x, y)) <= 2]
        bad = [n for n in r2 if sites.get(n) != "large"]
        near = [(n, v) for n, v in sites.items() if hex_dist_nodes((sx, sy), n) <= radius]
        nl = sum(1 for _, v in near if v == "large")
        nm = sum(1 for _, v in near if v == "medium")
        nt = sum(1 for n, _ in near if (n[1] * W + n[0]) in trees)
        ore = sum(1 for i in res if res[i] != GOODS["fish"] and hex_dist_nodes((sx, sy), (i % W, i // W)) <= 2 * radius)
        per.append((nl, nm, ore))
        og = {}
        for i, gd in res.items():
            if gd != GOODS["fish"] and hex_dist_nodes((sx, sy), (i % W, i // W)) <= 2 * radius:
                og[gd] = og.get(gd, 0) + 1
        gnames = {v: k for k, v in GOODS.items()}
        L.append(f"  P{k + 1} ore by good within {2 * radius}: " + ", ".join(f"{gnames[a]} {b}" for a, b in sorted(og.items(), key=lambda kv: -kv[1])))
        L.append(f"  P{k + 1} at logic ({sx},{sy}) = Fine ({4 * sx + 2 * (sy & 1)},{4 * sy}): start node {sites.get((sx, sy))}; radius-2 area "
                 f"{len(r2) - len(bad)}/{len(r2)} large; within {radius} nodes: large {nl}, medium {nm}, trees {nt}; ore within {2 * radius}: {ore}")
        if bad:
            problems.append(f"P{k + 1}: {len(bad)} non-large nodes within radius 2 of the start")
        if ore < 250:
            problems.append(f"P{k + 1}: only {ore} ore nodes within {2 * radius}")
        if sites.get((sx, sy)) != "large" or nl < 150:
            problems.append(f"P{k + 1}: start not large or too few large sites nearby")
    if len(per) == 2:
        (l1, m1, o1), (l2, m2, o2) = per
        L.append(f"  fairness: large {l1} vs {l2} (diff {abs(l1 - l2)}), medium {m1} vs {m2}, ore {o1} vs {o2}")
        if abs(l1 - l2) > 0.03 * max(l1, l2):
            problems.append("large-site counts of the two start regions differ by > 3%")
    L.append("")
    L.append("PROBLEMS: " + ("; ".join(problems) if problems else "none"))
    return "\n".join(L), problems


def generate(template, outdir, seed, name, preset="islands", doodads=True):
    blobs = make_blobs(seed, preset)
    elev = build_elevation(seed, preset, blobs)
    z, water, coastal, pat, rng = build_maps(elev, seed)
    res = pick_resources(pat, water, coastal, rng, blobs, seed, preset)
    trees = pick_trees(pat, water, coastal, rng, seed, preset)
    dood = pick_doodads(pat, water, trees, rng, seed, preset) if doodads else []
    return write_map(template, outdir, name, seed, elev, pat, water, coastal, trees, res, [P1_START, mirror_node(*P1_START)], rng, report=True,
                     doodads=dood, preset=preset, blobs=blobs)


def write_map(template, outdir, name, seed, elev, pat, water, coastal, trees, res, starts, rng, report=False, doodads=(), preset=None, blobs=()):
    """Assemble a .s2m from finished layers (elev: (4W+1)^2 list; pat/water/coastal: W*H lists; trees/res: {node index: id})."""
    _, payload = s2m_container.decode(template)
    lay = s2m_layout.Layout(payload)
    assert (lay.i["width"], lay.i["height"]) == (W, H), f"need a {W}x{H} template (shipped sizes: see docs/rules/shipped-map-survey.md)"
    d = bytearray(payload)
    sec = {s[0]: s for s in lay.sections}
    g = flags_for(pat, water, coastal, elev, trees, res)
    ids, recs = build_continents(water, g)

    struct.pack_into(f"<{EW * EW}i", d, lay.i["elev_off"], *elev)
    struct.pack_into(f"<{W * H}I", d, lay.i["patterns_off"], *pat)
    struct.pack_into(f"<{W * H}I", d, lay.i["gridstates_off"], *g)
    ro = lay.i["resources_off"]
    for i in range(W * H):
        struct.pack_into("<II", d, ro + 8 * i, 7 if i in res else 0, res.get(i, 0xFFFFFFFF))
    d[lay.i["territory_off"]:lay.i["territory_off"] + 4 * W * H] = b"\xff" * (4 * W * H)
    d[lay.i["exploration_off"]:lay.i["exploration_off"] + 32 * W * H] = b"\x00" * (32 * W * H)
    d[sec["MapSys.exploration"][1]] = 1                        # struct version 1 as written by the editor (shipped files: 0)
    p1, p2 = starts[0], starts[1]

    # variable-length tail, rebuilt from the template's own headers
    cs = sec["MapSys.continents"]
    head = bytes(d[cs[1]:cs[1] + 24])                       # struct header + dims
    rec_hdr = bytes(d[cs[1] + 24 + 4 * W * H + 4:cs[1] + 24 + 4 * W * H + 4 + 12])
    cont = bytearray(head) + struct.pack(f"<{W * H}I", *ids) + struct.pack("<I", len(recs))
    total_land = 0
    for r in recs:
        cont += rec_hdr + struct.pack("<III", r["tiles"], 1 if r["water"] else 0, r["id"]) + struct.pack("<4I", *r["region"])
        cont += struct.pack("<I", 0) + struct.pack("<I", len(r["adj"])) + struct.pack(f"<{len(r['adj'])}I", *r["adj"])
        total_land += 0 if r["water"] else r["tiles"]
    cont += struct.pack("<I", total_land)

    ds = sec["Resources.deposits"]
    dep_hdr = bytes(d[ds[1]:ds[1] + 16])
    first = ds[1] + 20
    tmpl_hdr = {"deposit": bytes(d[first + 4:first + 16]), "uid": bytes(d[first + 16:first + 28]),
                "pcur": bytes(d[first + 36:first + 48]), "ecur": bytes(d[first + 76:first + 88])}
    uid0 = 1000
    deps = bytearray(dep_hdr) + struct.pack("<I", len(trees))
    for k, (i, t) in enumerate(sorted(trees.items())):
        deps += deposit_record(tmpl_hdr, t, uid0 + k, i % W, i // W, rng)
    uid_next = uid0 + len(trees) + 1
    dood_hdr = bytes(d[sec["Doodads"][1]:sec["Doodads"][1] + 16])
    dstart = sec["Doodads"][1] + 16 + 4                     # first record of the template's non-blocking array (constant bytes are reused)
    dtmpl = bytearray(d[dstart:dstart + 56])
    dood = bytearray()
    for k, (x, y, t) in enumerate(doodads):
        r = bytearray(dtmpl)
        struct.pack_into("<I", r, 0, t)
        struct.pack_into("<Q", r, 28, uid_next + k)
        struct.pack_into("<II", r, 48, 4 * x + 2 * (y & 1) + rng.randint(0, 3), 4 * y + rng.randint(0, 3))
        dood += r
    uid_next += len(doodads) + 1

    # empty animals+respawn block exactly as the editor writes it on save (shipped template variant: 00000000 85bfbf79 17000000 01000000 ...)
    empty_animals = bytes.fromhex("00000000" "00000000" "85bfbf79" "17000000" "00000000" "10000000" + "00000000" * 5)
    amb_hdr = bytes(d[sec["Ambients"][1]:sec["Ambients"][1] + 16])
    tail = (deps + empty_animals + dood_hdr + struct.pack("<I", len(doodads)) + bytes(dood) + b"\0" * 8 + amb_hdr + b"\0" * 4)
    new = bytes(d[:cs[1]]) + bytes(cont) + tail
    # unique-id generator state of the Logic block
    ls = sec["Logic"]
    new = bytearray(new)
    struct.pack_into("<Q", new, ls[1] + 12, uid_next)

    # name + fresh map id
    nb = name.encode("utf-8")
    nstart, nend = lay.i["name_len_off"], lay.i["name_off"] + len(lay.i["name"].encode("utf-8"))
    new[nstart:nend] = struct.pack("<I", len(nb)) + nb
    import uuid
    lay2 = s2m_layout.Layout(bytes(new))        # self-check: everything tiles
    new[lay2.i["guid_off"]:lay2.i["guid_off"] + 16] = uuid.UUID(int=random.Random(seed).getrandbits(128)).bytes
    # start positions: rewrite the whole array (count + 20-byte records) so any number of players works
    lay3 = s2m_layout.Layout(bytes(new))
    so = lay3.i["start_positions_off"]
    rec_hdr = bytes(new[so:so + 12])
    block = struct.pack("<I", len(starts)) + b"".join(rec_hdr + struct.pack("<II", *st) for st in starts)
    new[so - 4:so + 20 * len(lay3.i["start_positions"])] = block
    s2m_layout.Layout(bytes(new))

    os.makedirs(outdir, exist_ok=True)
    out = os.path.join(outdir, name + ".s2m")
    open(out, "wb").write(s2m_container.encode(bytes(new)))
    tb = os.path.splitext(template)[0] + ".bmp"
    if os.path.exists(tb):
        render_bmp(tb, os.path.join(outdir, name + ".bmp"), pat, water, list(starts))
    n_water = sum(water)
    if report:
        text, problems = analyse(name, g, elev, pat, water, trees, res, list(starts), ndood=len(doodads), preset=preset, blobs=blobs)
        open(os.path.join(outdir, name + "_predicted.txt"), "w").write(text + "\n")
        print(text)
    print(f"{out}: {W}x{H}, water {n_water} ({100 * n_water // (W * H)}%), trees {len(trees)}, resources {len(res)}, "
          f"continents {len(recs)}, starts {list(starts)}")
    return out


if __name__ == "__main__":
    a = sys.argv[1:]
    if len(a) < 2:
        sys.exit(__doc__)
    seed, name, preset, doodads = 1, None, "islands", True
    i = 2
    while i < len(a):
        if a[i] == "--seed":
            seed = int(a[i + 1]); i += 2
        elif a[i] == "--preset":
            preset = a[i + 1]; i += 2
            if preset not in PRESETS:
                sys.exit("preset must be one of " + ", ".join(PRESETS))
        elif a[i] == "--size":
            configure(int(a[i + 1])); i += 2
        elif a[i] == "--no-doodads":
            doodads = False; i += 1
        elif a[i] == "--name":
            name = a[i + 1]; i += 2
        else:
            sys.exit(f"unknown option {a[i]}")
    generate(a[0], a[1], seed, name or f"m1_seed{seed}", preset, doodads)
