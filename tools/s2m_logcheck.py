#!/usr/bin/env python3
"""Read the game/editor log (L1 oracle): list sessions and any line that is not the normal start-up banner.

Usage: python3 tools/s2m_logcheck.py [--since HH:MM] [--dir ~/Documents/S2/dumps] [--show-lua]
Prints, for every Logfile_N.txt (N=0 newest), its start date/time and the 'interesting' lines: FCC mismatch, errors, crashes, and any
line written by a map script (`S2GEN` marker, see docs/test-automation.md spike S4). Exit code 1 if an error-like line exists in the newest log.
The log only records load failures and script output so far (observed 2026-11-26/27); a clean log = no error.
"""
import glob
import os
import re
import sys

BANNER = re.compile(r"^(- \d\d:\d\d:\d\d - )?(Date|User|Adaptercount|Adapter #|Name |Driver|VendorID|DeviceID|SubSys|Displaymode|Supports|Version)")
ERR = re.compile(r"mismatch|error|fail|exception|crash|cannot|can't|unable|invalid|assert", re.I)


def main(argv):
    d = os.path.expanduser(argv[argv.index("--dir") + 1]) if "--dir" in argv else os.path.expanduser("~/Documents/S2/dumps")
    since = argv[argv.index("--since") + 1] if "--since" in argv else None
    bad_newest = False
    for f in sorted(glob.glob(os.path.join(d, "Logfile_*.txt")), key=lambda p: int(re.findall(r"\d+", os.path.basename(p))[0])):
        lines = [l.rstrip("\r\n") for l in open(f, errors="replace") if l.strip()]
        date = next((l.split("Date :")[1].strip() for l in lines if "Date :" in l), "?")
        if since and date[11:16] < since and "--all" not in argv:
            continue
        odd = [l for l in lines if not BANNER.match(l.strip()) and not re.match(r"^- [\d:]+ - (Adapter|Name|Driver|VendorID|DeviceID|SubSys)", l)]
        print(f"{os.path.basename(f)}  session {date}  lines {len(lines)}  interesting {len(odd)}")
        for l in odd:
            print("    " + l[:200])
            if os.path.basename(f) == "Logfile_0.txt" and ERR.search(l):
                bad_newest = True
    return 1 if bad_newest else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
