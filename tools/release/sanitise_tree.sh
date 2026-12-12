#!/bin/sh
# Exports a committed ref of the private repository into OUTDIR in sanitised form and scans it. Used by export_public.sh and publish_pr.sh.
#
#   tools/release/sanitise_tree.sh REF OUTDIR
#
# git archive (so untracked and ignored files can never leak) -> remove what must not be public (app/dist, data/, third-party samples)
# -> rewrite personal home paths to "~" (not in the scanner itself) -> scan with the exported copy of tools/release/scan_public.py.
set -eu
REF="$1"; OUT="$2"
SRC="$(cd "$(dirname "$0")/../.." && pwd)"
mkdir -p "$OUT"
git -C "$SRC" archive "$REF" | tar -x -C "$OUT"

rm -rf "$OUT/app/dist" "$OUT/data"
find "$OUT" \( -name '*.swd' -o -name '.DS_Store' -o -name '__pycache__' \) -prune -exec rm -rf {} +

python3 - "$OUT" <<'PY'
import os, re, sys
root = sys.argv[1]
rx = [(re.compile(r"/Users/[^/\s`'\"]+/"), "~/"), (re.compile(r"/Users/[^/\s`'\"]+"), "~")]
n = 0
for d, _, files in os.walk(root):
    for f in files:
        p = os.path.join(d, f)
        if os.path.relpath(p, root) in ("tools/release/scan_public.py", "tools/release/export_public.sh", "tools/release/sanitise_tree.sh", "tools/release/publish_pr.sh"):
            continue  # they define the patterns; rewriting them would break the scanner
        try:
            b = open(p, "rb").read()
        except OSError:
            continue
        if b"\0" in b[:4096]:
            continue
        t = b.decode("utf-8", "replace")
        u = t
        for r, s in rx:
            u = r.sub(s, u)
        if u != t:
            open(p, "w", encoding="utf-8").write(u)
            n += 1
print(f"sanitised {n} file(s)")
PY
python3 "$OUT/tools/release/scan_public.py" "$OUT"
