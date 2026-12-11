#!/usr/bin/env python3
"""Unattended editor verdict for a map: open it in the real editor (automation wrapper copy, Wine virtual desktop), read the Statistics
panel, save the Statistics text, re-save the map, then compare with our own prediction. No user needed (docs/test-automation.md, S5).

Usage: python3 tools/s2m_editor_check.py MAP.s2m [--out DIR] [--desktop 1280x800] [--validate | --validate-only]
  --validate       additionally run Tools > Validate Map ('Only indicate errors, do not fix' ticked, never applies fixes) AFTER the re-save and
                   report the dialog's list (empty list = 'no errors').
  --validate-only  skip Statistics/re-save; open, validate, print the list (≈ 20 s per map).
Needs: ~/Games-automation/S2Editor-auto.app (copy of the editor wrapper), the driver exe built from tools/winedriver with Go 1.20.x
  (GOTOOLCHAIN=go1.20.14 GOOS=windows GOARCH=386 go build -o ~/Documents/s2-experiments/auto/s2winedriver.exe ./tools/winedriver).
The map must live under ~/Documents (the editor sees it as My Documents). Opens a window for ~25 s: run only when the user is not busy.
PASS = editor opened it, panel values equal our prediction (large/medium/small/water/height), every named count in the saved Statistics text
matches, and the editor's re-save equals our file in every section except MapInfo (name + map id).
"""
import os
import re
import subprocess
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import s2m_compare_stats as CS  # noqa: E402
import s2m_diff as DF  # noqa: E402

HOME = os.path.expanduser("~")
HERE = os.path.dirname(os.path.abspath(__file__))


def winpath(p):
    rel = os.path.relpath(os.path.abspath(p), os.path.join(HOME, "Documents"))
    if rel.startswith(".."):
        sys.exit("the map must be under ~/Documents")
    return "C:\\users\\" + os.environ.get("USER", "") + "\\My Documents\\" + rel.replace("/", "\\")


def main(a):
    if not a or a[0].startswith("-"):
        sys.exit(__doc__)
    mp = os.path.abspath(a[0])
    out = a[a.index("--out") + 1] if "--out" in a else os.path.join(HOME, "Documents", "s2-experiments", "auto", time.strftime("check-%Y%m%d-%H%M%S"))
    desktop = a[a.index("--desktop") + 1] if "--desktop" in a else "1280x800"
    os.makedirs(out, exist_ok=True)
    wout = winpath(out)
    vsteps = ["cmd:32816", "wait:Map+Validation:20", "check:Only+indicate+errors,+do+not+fix:1", "click:Validate", "sleep:8", "lv:Map+Validation:3"]
    if "--validate-only" in a:
        steps = ["waitmain:90"] + vsteps
    else:
        steps = ["waitmain:90", "cmd:32860", "wait:Statistics:20", "click:Refresh", "sleep:4", "read:Statistics", "click:Save+to+File", "wait:Save+As:10",
             f"settext:Save As:{wout}\\stats.txt", "click:Save", "sleep:2", "closewin:Statistics", "sleep:1", "cmd:57604", "wait:Save+As:10",
             f"settext:Save As:{wout}\\resaved.s2m", "click:Save", "sleep:4"] + (vsteps if "--validate" in a else [])
    r = subprocess.run([sys.executable, os.path.join(HERE, "s2m_wine.py"), "drive", "--warmup", "10", "--dtimeout", "100", "--desktop", desktop,
                        "--out", os.path.join(out, "run"), "--editor-arg", winpath(mp), "--", "steps"] + steps, capture_output=True, text=True)
    log = r.stdout + r.stderr
    open(os.path.join(out, "driver_log.txt"), "w").write(log)
    rows = re.findall(r"^  ROW (.*)$", log, re.M)
    lvcount = re.search(r"^  ROW (\d+) items", log, re.M)
    if "--validate-only" in a:
        if not re.search(r"LISTVIEW", log):
            print("FAIL: validation dialog not read:\n" + log[-800:])
            return 2
        errs = rows[1:] if rows else []
        print("VALIDATION", os.path.basename(mp), "items:", lvcount.group(1) if lvcount else "?", "|", " || ".join(errs)[:600])
        return 0 if not errs else 3
    vals = re.findall(r"VALUE (.*?) = (.*)", log)
    if len(vals) < 6 or not os.path.exists(os.path.join(out, "stats.txt")) or not os.path.exists(os.path.join(out, "resaved.s2m")):
        print("FAIL: editor run incomplete (see driver_log.txt):\n" + log[-1500:])
        return 1
    v = [x[1] for x in vals]
    num = lambda s: int(re.match(r"-?\d+", s).group())
    # the dialog lists the three site edits in reverse order relative to their labels: (small, medium, large) (verified against predictions)
    panel = dict(minh=num(v[0]), maxh=num(v[1]), water=num(v[2]), small=num(v[3]), medium=num(v[4]), large=num(v[5]))
    mc = CS.map_counts(mp)
    pred = dict(minh=mc["height"][0], maxh=mc["height"][1], water=mc["water"], large=mc["sites"]["large"], medium=mc["sites"]["medium"],
                small=mc["sites"]["small"])
    bad = [k for k in pred if pred[k] != panel[k]]
    print("panel    ", panel)
    print("predicted", pred, "->", "OK" if not bad else "MISMATCH " + str(bad))
    rc_stats = CS.main([mp, os.path.join(out, "stats.txt")])
    rc_diff = DF.main(mp, os.path.join(out, "resaved.s2m"))
    if "--validate" in a:
        errs = rows[1:] if rows else []
        print("validation:", (lvcount.group(1) + " items " if lvcount else "not read ") + " || ".join(errs)[:600])
    if "--validate" in a and (not lvcount or rows[1:]):
        bad.append("validation")
    ok = not bad and rc_stats == 0 and rc_diff == 0
    print("RESULT:", "PASS" if ok else "FAIL", "| artefacts:", out)
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
