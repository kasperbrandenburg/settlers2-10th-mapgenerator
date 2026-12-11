#!/usr/bin/env python3
"""Predicted-vs-observed diff: compare an .s2m with the text the editor writes via Tools > Statistics > Save to File.

Usage: python3 tools/s2m_compare_stats.py MAP.s2m STATISTICS.txt [--json]
Exit code 0 = every named count matches; 1 = mismatch or unnamed ids that could not be matched.

The prediction is computed from the map file itself (doodads, deposits, goods, patterns), so it also works for maps made elsewhere.
Sections of the editor text: first `D` block = doodads, second `D` block = deposits, `G` = goods, `P` = patterns (docs/experiments/log.md E-M1-1).
Also prints what the text cannot contain and the Statistics panel shows: sites large/medium/small (our model), Water, height range.
"""
import collections
import json
import os
import re
import struct
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import s2m_container as C  # noqa: E402
import s2m_layout as L  # noqa: E402
import s2m_sites as S  # noqa: E402

# ids verified against editor Statistics (docs/rules/pattern-table.md, deposits-resources-patterns.md)
PATTERNS = {0xBABEB00B: "seaground", 0xBADEB00D: "sand", 0xDEADBEEF: "rock big", 0xBFE4E8E3: "meadow", 0x4545FAC5: "meadow leaf",
            0x4545FAC4: "leaf", 0x4545FAC2: "earth", 0x4545FAC6: "meadow dark small", 0x4545FAC1: "meadow yellow flowers",
            0x4545FAC3: "meadow bright", 0x4545FAC7: "meadow red flowers", 0xCAFECAFF: "(RES) rocky earth", 0xCAFECB02: "(RES) rocky earth big",
            0xD00FAFFE: "rock", 0xCAFECAFE: "rock small", 0xCAFECB00: "rock stretched x", 0x0FADE0FF: "snow", 0x013374E4: "seaground plants"}
TREES = {0x732D0E73: "FirA", 0xE6CF0E73: "FirB", 0x119F47B3: "BroadLeafA", 0xE6CF21D3: "BroadLeafB", 0xADEF44C3: "BroadLeafC",
         0x7E99CE73: "BirchA", 0x063287B3: "BirchB", 0x489CCB83: "BirchC"}
import s2m_catalog as CAT  # noqa: E402

TREES.update({k: v[0] for k, v in CAT.DEPOSITS.items() if k not in TREES})
GOODS = {0x7068DCD3: "Coal", 0xEC5020BE: "IronOre", 0x4F41C633: "Gold", 0x55E952D3: "Stone", 0x4012E5A3: "Fish"}
DOODADS = {0x0FA1AFEA: "flower yellow", 0x0FA1AFEB: "flower yellow big", 0x0FA1AFF1: "grass translucent big dark", 0x0FA1AFF0: "grass translucent",
           0xACADEFF1: "mushroom red big", 0x89F5AE33: "fern medium", 0x0FA1AFE7: "flower white"}


def parse_stat_text(path):
    blocks, cur = [], None
    for line in open(path, errors="replace").read().replace("\r", "").split("\n"):
        m = re.match(r"-+ (\w)", line)
        if m:
            cur = (m.group(1), {})
            blocks.append(cur)
            continue
        m = re.match(r"\s*(\d+) - (.+)", line)
        if m and cur:
            cur[1][m.group(2).strip()] = int(m.group(1))
    return blocks


def map_counts(path):
    payload = C.decode(path)[1]
    lay = L.Layout(payload)
    w, h = lay.i["width"], lay.i["height"]
    sec = {s[0]: s for s in lay.sections}
    pat = collections.Counter(struct.unpack_from(f"<{w * h}I", payload, lay.i["patterns_off"]))
    res = struct.unpack_from(f"<{2 * w * h}I", payload, lay.i["resources_off"])
    goods = collections.Counter(res[2 * i + 1] for i in range(w * h) if res[2 * i + 1] != 0xFFFFFFFF)
    dep = collections.Counter(struct.unpack_from("<I", payload, lay.i["deposits_off"] + 108 * k)[0] for k in range(lay.i["deposits"]))
    dood = collections.Counter()
    q = sec["Doodads"][1] + 16
    for arr in range(3):
        n = struct.unpack_from("<I", payload, q)[0]
        q += 4
        for _ in range(n):
            t = struct.unpack_from("<I", payload, q)[0]
            dood[(arr, t)] += 1
            q += 56 + (4 if t in L.SIGN_TYPES else 0)
    ew = 4 * w + 1
    elev = struct.unpack_from(f"<{ew * ew}i", payload, lay.i["elev_off"])
    g = struct.unpack_from(f"<{w * h}I", payload, lay.i["gridstates_off"])
    sites = collections.Counter(S.predict(w, g, elev).values())
    return dict(w=w, h=h, patterns=pat, goods=goods, deposits=dep, doodads=dood, sites=sites, water=sum(1 for v in g if v >> 2 & 1),
                height=(min(elev), max(elev)))


def compare(group, ours, names, observed):
    """ours: Counter id->count; observed: {name: count}. Returns (rows, unmatched)."""
    rows, used = [], set()
    unnamed = []
    for i, c in sorted(ours.items(), key=lambda kv: -kv[1]):
        nm = names.get(i)
        if nm is None:
            unnamed.append((i, c))
            continue
        o = observed.get(nm)
        used.add(nm)
        rows.append((group, nm, c, o, o == c))
    rest = {k: v for k, v in observed.items() if k not in used}
    # unnamed ids are matched to leftover editor names by equal count (a hint only; flagged as such)
    for i, c in unnamed:
        cand = [k for k, v in rest.items() if v == c]
        rows.append((group, f"id 0x{i:08x} (unnamed)", c, rest.get(cand[0]) if cand else None, bool(cand)))
        if cand:
            rest.pop(cand[0])
    for k, v in rest.items():
        rows.append((group, k + " (editor only)", None, v, False))
    return rows


def main(argv):
    as_json = "--json" in argv
    argv = [a for a in argv if a != "--json"]
    if len(argv) != 2:
        sys.exit(__doc__)
    mc = map_counts(argv[0])
    blocks = parse_stat_text(argv[1])
    dblocks = [b for b in blocks if b[0] == "D"]
    obs = {"doodads": dblocks[0][1] if dblocks else {}, "deposits": dblocks[1][1] if len(dblocks) > 1 else {},
           "goods": next((b[1] for b in blocks if b[0] == "G"), {}), "patterns": next((b[1] for b in blocks if b[0] == "P"), {})}
    # an editor text with a single D block is a map without doodads (or without deposits): decide by names
    if len(dblocks) == 1:
        names = set(dblocks[0][1])
        if names & set(TREES.values()):
            obs["deposits"], obs["doodads"] = dblocks[0][1], {}
    rows = []
    rows += compare("doodads", collections.Counter({t: c for (a, t), c in mc["doodads"].items() if a == 0}), DOODADS, obs["doodads"])
    rows += compare("deposits", mc["deposits"], TREES, obs["deposits"])
    rows += compare("goods", mc["goods"], GOODS, obs["goods"])
    rows += compare("patterns", mc["patterns"], PATTERNS, obs["patterns"])
    bad = [r for r in rows if not r[4]]
    if as_json:
        print(json.dumps({"rows": rows, "mismatches": len(bad), "sites": mc["sites"], "water": mc["water"], "height": mc["height"]}, default=str))
    else:
        for grp, nm, ours, theirs, ok in rows:
            print(f"{'OK ' if ok else 'BAD'} {grp:9} {nm:36} ours {ours!s:>6}  editor {theirs!s:>6}")
        s = mc["sites"]
        print(f"\nNot in the text file, compare with the Statistics panel: sites large {s['large']} / medium {s['medium']} / small {s['small']}, "
              f"Water {mc['water']}, height {mc['height'][0]}..{mc['height'][1]}")
        print(f"{len(rows) - len(bad)} of {len(rows)} entries match; {len(bad)} mismatches")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
