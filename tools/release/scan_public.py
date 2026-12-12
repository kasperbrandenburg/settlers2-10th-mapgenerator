#!/usr/bin/env python3
"""Pre-publication scan: refuses a tree (and optionally its git history) that contains anything that must not be public.

  python3 tools/release/scan_public.py DIR [--git] [--identity "Kasper Brandenburg <>"]

Checks (docs/publication-audit.md): personal paths and the employer-domain user name, e-mail addresses (only GitHub's noreply addresses are allowed),
game and map files by extension (.s2m .bmp .swd .wld .lua .dds .dll .exe ...; screenshots only under docs/images/), files above 1 MB, token/key patterns,
and with --git: the author/committer identity of every local commit (branches and tags; the remote-tracking copy of GitHub's initial commit disappears with the force push) and the names/sizes of every object in that history. Exit status 1 on any finding.
Standard library only.
"""
import os
import re
import subprocess
import sys

FORBIDDEN_TEXT = [
    (re.compile(r"/Users/[A-Za-z0-9._@-]+"), "absolute macOS home path"),
    (re.compile(r"[A-Za-z]:\\Users\\[A-Za-z0-9_@-][A-Za-z0-9._@-]*", re.I), "absolute Windows home path"),
    (re.compile(r"/home/[a-z][a-z0-9_-]+/"), "absolute Linux home path"),
    (re.compile(r"m10s", re.I), "employer-domain user name"),
    (re.compile(r"(ghp_[A-Za-z0-9]{20,}|github_pat_[A-Za-z0-9_]{20,}|-----BEGIN [A-Z ]*PRIVATE KEY|AKIA[0-9A-Z]{16}|xox[baprs]-[A-Za-z0-9-]{10,})"), "token or key"),
]
EMAIL = re.compile(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}")
EMAIL_OK = ("noreply@github.com", "users.noreply.github.com", "noreply.github.com")
EXT_FORBIDDEN = {".s2m", ".bmp", ".swd", ".wld", ".lua", ".dds", ".dll", ".exe", ".so", ".dylib", ".zip", ".7z", ".rar", ".pdf", ".doc", ".docx", ".rtf", ".log",
                 ".sav", ".gr2", ".bin", ".ds_store"}
EXT_IMAGES = {".png", ".jpg", ".jpeg", ".gif", ".webp"}
IMAGE_DIR = "docs/images/"
MAX_BYTES = 1_000_000
SKIP_DIRS = {".git"}
# files that legitimately contain the patterns above (this scanner and the export script define them)
SELF = {"tools/release/scan_public.py", "tools/release/export_public.sh", "tools/release/sanitise_tree.sh", "tools/release/publish_pr.sh"}


def is_text(b):
    return b"\0" not in b[:4096]


def scan_tree(root):
    bad = []
    for d, dirs, files in os.walk(root):
        dirs[:] = [x for x in dirs if x not in SKIP_DIRS]
        for f in files:
            p = os.path.join(d, f)
            rel = os.path.relpath(p, root).replace(os.sep, "/")
            ext = os.path.splitext(f)[1].lower()
            size = os.path.getsize(p)
            if f.lower() == ".ds_store" or ext in EXT_FORBIDDEN:
                bad.append(f"{rel}: forbidden file type ({ext or f})")
                continue
            if ext in EXT_IMAGES and not rel.startswith(IMAGE_DIR):
                bad.append(f"{rel}: image outside {IMAGE_DIR} (screenshots must be our own and live there)")
            if size > MAX_BYTES:
                bad.append(f"{rel}: {size} bytes (limit {MAX_BYTES})")
            if rel in SELF:
                continue
            try:
                b = open(p, "rb").read()
            except OSError:
                continue
            if not is_text(b):
                continue
            t = b.decode("utf-8", "replace")
            for rx, what in FORBIDDEN_TEXT:
                m = rx.search(t)
                if m:
                    line = t.count("\n", 0, m.start()) + 1
                    bad.append(f"{rel}:{line}: {what}: {m.group(0)[:40]!r}")
            for m in EMAIL.finditer(t):
                if not m.group(0).lower().endswith(EMAIL_OK):
                    line = t.count("\n", 0, m.start()) + 1
                    bad.append(f"{rel}:{line}: e-mail address {m.group(0)!r}")
    return bad


def scan_git(root, identity):
    bad = []
    out = subprocess.run(["git", "-C", root, "log", "--branches", "--tags", "--format=%H|%an <%ae>|%cn <%ce>"], capture_output=True, text=True)
    if out.returncode:
        return [f"git log failed: {out.stderr.strip()}"]
    n = 0
    for line in out.stdout.splitlines():
        h, a, c = line.split("|", 2)
        n += 1
        if a != identity or c != identity:
            bad.append(f"commit {h[:10]}: author [{a}] committer [{c}], expected [{identity}]")
    objs = subprocess.run(["git", "-C", root, "rev-list", "--objects", "--branches", "--tags"], capture_output=True, text=True).stdout.splitlines()
    names = {}
    for o in objs:
        parts = o.split(" ", 1)
        if len(parts) == 2:
            names[parts[0]] = parts[1]
    chk = subprocess.run(["git", "-C", root, "cat-file", "--batch-check=%(objecttype) %(objectname) %(objectsize)"], input="\n".join(names) + "\n",
                         capture_output=True, text=True).stdout.splitlines()
    for line in chk:
        t, h, sz = line.split()
        if t != "blob":
            continue
        name = names.get(h, "")
        ext = os.path.splitext(name)[1].lower()
        if ext in EXT_FORBIDDEN or (ext in EXT_IMAGES and not name.startswith(IMAGE_DIR)) or int(sz) > MAX_BYTES:
            bad.append(f"history object {h[:10]} {name} ({sz} bytes)")
    print(f"scanned {n} commit(s) and {len(names)} object(s) of the git history")
    return bad


def main(a):
    if not a or a[0].startswith("-"):
        sys.exit(__doc__)
    root = a[0]
    identity = "Kasper Brandenburg <>"
    if "--identity" in a:
        identity = a[a.index("--identity") + 1]
    bad = scan_tree(root)
    if "--git" in a:
        bad += scan_git(root, identity)
    if bad:
        print(f"SCAN FAILED: {len(bad)} finding(s)")
        for b in bad[:200]:
            print("  " + b)
        sys.exit(1)
    nfiles = sum(len(f) for d, _, f in os.walk(root) if ".git" not in d.split(os.sep))
    print(f"SCAN OK: {nfiles} files in {root}" + (" + git history" if "--git" in a else ""))


if __name__ == "__main__":
    main(sys.argv[1:])
