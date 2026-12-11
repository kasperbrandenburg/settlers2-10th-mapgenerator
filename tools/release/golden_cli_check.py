#!/usr/bin/env python3
"""Runs a built s2mapgen binary on golden configurations and compares the printed SHA-256 hashes with tests/golden/golden.json.

  python3 tools/release/golden_cli_check.py BINARY [COUNT] [--arch x86_64]

Proves that the shipped executable (any OS/arch you can run it on) writes the same bytes as the Python reference. `--arch` runs it through `arch -x86_64` (Rosetta on a Mac).
Standard library only.
"""
import json
import os
import subprocess
import sys
import tempfile

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..")


def flags(cfg):
    a = []
    for k in ("seed", "size", "players"):
        if k in cfg:
            a += [f"--{k}", str(cfg[k])]
    for k in ("preset", "terrain", "layout"):
        if k in cfg:
            a += [f"--{k}", cfg[k]]
    for k, v in sorted(cfg.get("sliders", {}).items()):
        a += ["--set", f"{k}={v}"]
    for k, v in sorted(cfg.get("rolls", {}).items()):
        a += ["--roll", f"{k}={v}"]
    return a


def main(argv):
    if not argv:
        sys.exit(__doc__)
    binary = argv[0]
    count = int(argv[1]) if len(argv) > 1 and argv[1].isdigit() else 12
    prefix = []
    if "--arch" in argv:
        prefix = ["arch", "-" + argv[argv.index("--arch") + 1]]
    golden = json.load(open(os.path.join(ROOT, "tests", "golden", "golden.json")))
    cases = golden["cases"]
    # a spread over the list: first ones (classic), middle (layouts, rotation) and the last ones (seafaring, harbours, rolls)
    step = max(1, len(cases) // count)
    picked = cases[::step][:count]
    bad = 0
    for c in picked:
        cfg = c["config"]
        out = tempfile.mkdtemp()
        r = subprocess.run(prefix + [binary, "generate", out] + flags(cfg) + ["--hash", "--allow-unfair"], capture_output=True, text=True)
        s2m = bmp = None
        for line in r.stdout.splitlines():
            if line.startswith("sha256 s2m"):
                s2m = line.split()[-1]
            if line.startswith("sha256 bmp"):
                bmp = line.split()[-1]
        ok = s2m == c["sha256_s2m"] and bmp == c["sha256_bmp"]
        bad += not ok
        print(("OK   " if ok else "FAIL ") + str(cfg.get("name") or f"{cfg.get('layout', 'classic')} seed {cfg.get('seed')} {cfg.get('players', 2)}p size {cfg.get('size', 125)}"))
        if not ok:
            print("      stdout:", r.stdout[-300:], "stderr:", r.stderr[-300:])
    print(f"{len(picked) - bad}/{len(picked)} golden configurations identical" + (f" via {' '.join(prefix)}" if prefix else ""))
    sys.exit(1 if bad else 0)


if __name__ == "__main__":
    main(sys.argv[1:])
