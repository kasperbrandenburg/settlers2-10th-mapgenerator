#!/usr/bin/env python3
"""Survey of the shipped .s2m maps: size, players, goods, deposit/doodad types, pattern mix, animals block size.

Usage: python3 tools/s2m_survey.py [MAPS_DIR_OR_FILES...] [--md]
Default: auto-detect the GOG install (see run_checks.find_maps_dir). Read-only. Output feeds docs/rules/shipped-map-survey.md.
"""
import collections
import glob
import os
import struct
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import s2m_container as C  # noqa: E402
import s2m_layout as L  # noqa: E402

GOODS = {0x7068DCD3: "coal", 0xEC5020BE: "iron", 0x4F41C633: "gold", 0x55E952D3: "stone", 0x4012E5A3: "fish"}


def survey(path):
    payload = C.decode(path)[1]
    lay = L.Layout(payload)
    w, h = lay.i["width"], lay.i["height"]
    sec = {s[0]: s for s in lay.sections}
    res = struct.unpack_from(f"<{2 * w * h}I", payload, lay.i["resources_off"])
    goods = collections.Counter()
    amounts = collections.Counter()
    for i in range(w * h):
        if res[2 * i + 1] != 0xFFFFFFFF:
            goods[GOODS.get(res[2 * i + 1], hex(res[2 * i + 1]))] += 1
            amounts[res[2 * i]] += 1
    pat = collections.Counter(struct.unpack_from(f"<{w * h}I", payload, lay.i["patterns_off"]))
    dep = collections.Counter()
    off = lay.i["deposits_off"]
    for k in range(lay.i["deposits"]):
        dep[struct.unpack_from("<I", payload, off + 108 * k)[0]] += 1
    g = struct.unpack_from(f"<{w * h}I", payload, lay.i["gridstates_off"])
    land = sum(1 for v in g if not v >> 2 & 1)
    sp = lay.i["start_positions"]
    a0, a1 = sec["Resources.animals+respawn (opaque)"][1:3]
    # doodad type histogram (first array = non-blocking, second = lifetime, third = blocking)
    d0 = sec["Doodads"][1]
    o = d0 + 16 + 12 if False else None
    return dict(name=os.path.basename(path)[:-4], w=w, h=h, players=len(sp), starts=sp, land=land, goods=goods, amounts=amounts,
                deposits=dep, ndep=lay.i["deposits"], doodads=lay.i["doodads"], ambients=lay.i["ambients"], animals_bytes=a1 - a0,
                conts=lay.i["continents"], patterns=pat, file_type=lay.i["file_type"])


def main(argv):
    md = "--md" in argv
    argv = [a for a in argv if a != "--md"]
    if not argv:
        import run_checks
        d = run_checks.find_maps_dir(None)
        argv = [os.path.join(os.path.dirname(d.rstrip("/")), "**", "*.s2m")] if d else []
    files = []
    for a in argv:
        files += sorted(glob.glob(a, recursive=True)) if any(c in a for c in "*?") else ([a] if os.path.isfile(a) else sorted(glob.glob(os.path.join(a, "**", "*.s2m"), recursive=True)))
    rows = []
    for f in files:
        try:
            rows.append(survey(f))
        except Exception as e:  # campaign/demo maps do not parse
            print(f"skip {os.path.basename(f)}: {e}", file=sys.stderr)
    for r in sorted(rows, key=lambda r: (r["players"], r["w"], r["name"])):
        gl = " ".join(f"{k}{v}" for k, v in sorted(r["goods"].items()))
        print(f"{r['name']:34} {r['w']:3}x{r['h']:<3} P{r['players']} land {100 * r['land'] // (r['w'] * r['h']):2}% goods[{gl}] "
              f"trees/dep {r['ndep']:5} doodads {r['doodads']} animalsB {r['animals_bytes']:5} ambients {r['ambients']} conts {r['conts']} type {r['file_type']}")
    return rows


if __name__ == "__main__":
    main(sys.argv[1:])
