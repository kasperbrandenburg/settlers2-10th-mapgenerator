#!/usr/bin/env python3
"""Regression checks of everything we consider VERIFIED, against local game maps (never committed).

Usage: python3 tools/run_checks.py [MAPS_DIR] [--generated DIR]

MAPS_DIR  the game's freeGameMaps/ folder (default: auto-detect in ~/Games/*.app wrappers, or env S2_MAPS_DIR).
--generated DIR  also run site-model/consistency checks on .s2m files we generated (e.g. ~/Documents/s2-experiments/m1).

Checks (each prints PASS/FAIL; exit code 1 if any fails):
  container   decode -> encode -> decode is payload-identical (literal and compressed), CRCs valid
  layout      payload tiles exactly (known: 24 of 34 shipped maps; the 10 campaign/demo maps are expected to fail)
  derive      water and coastal rules reproduce the stored flags (expected: 0 mismatches)
  generated   our own maps: layout tiles, water/coastal consistent, point-symmetric elevation, slope <= 1000 on buildable nodes
Doc: docs/rules/ (each rule file names the check that guards it).
"""
import glob
import os
import shutil
import struct
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import s2m_container as C  # noqa: E402
import s2m_derive as D  # noqa: E402
import s2m_layout as L  # noqa: E402


def find_maps_dir(arg):
    if arg:
        return arg
    if os.environ.get("S2_MAPS_DIR"):
        return os.environ["S2_MAPS_DIR"]
    pats = os.path.expanduser("~/Games/*.app/Contents/SharedSupport/prefix/drive_c/GOG Games/*/data/maps/freeGameMaps")
    hits = glob.glob(pats)
    return hits[0] if hits else None


def main(argv):
    gen = None
    if "--generated" in argv:
        i = argv.index("--generated")
        gen = argv[i + 1]
        argv = argv[:i] + argv[i + 2:]
    maps_dir = find_maps_dir(argv[0] if argv else None)
    fails = 0
    if maps_dir and os.path.isdir(maps_dir):
        data_maps = os.path.dirname(maps_dir.rstrip("/"))
        files = sorted(glob.glob(os.path.join(data_maps, "**", "*.s2m"), recursive=True)) or sorted(glob.glob(os.path.join(maps_dir, "*.s2m")))
        print(f"shipped maps: {len(files)} in {maps_dir}")
        bad = 0
        tiled = 0
        dbad = 0
        for f in files:
            hdr, payload = C.decode(f)
            if not (hdr["key_crc_ok"] and hdr["payload_crc_ok"]):
                bad += 1
            for compress in (False, True):
                blob = C.encode(payload, pad_to=0, compress=compress)
                import tempfile
                fd, tmp = tempfile.mkstemp(suffix=".s2m")
                os.close(fd)
                try:
                    open(tmp, "wb").write(blob)
                    h2, back = C.decode(tmp)
                finally:
                    os.remove(tmp)
                if back != payload or not h2["payload_crc_ok"]:
                    bad += 1
            try:
                L.Layout(payload)
                tiled += 1
                n, bw, bc = D.check(f)
                dbad += bw + bc
            except Exception:
                pass
        print(f"container: {'PASS' if not bad else 'FAIL'} ({len(files)} maps x2 round trips, {bad} failures)")
        print(f"layout:    {'PASS' if tiled >= 24 else 'FAIL'} ({tiled} of {len(files)} tile exactly; expected 24 of 34 under data/maps of the GOG base game; the 10 campaign maps/demos do not parse)")
        print(f"derive:    {'PASS' if not dbad else 'FAIL'} (water+coastal mismatches over {tiled} maps: {dbad})")
        fails += (bad > 0) + (tiled < 24) + (dbad > 0)
    else:
        print("shipped maps: not found (pass MAPS_DIR or set S2_MAPS_DIR); skipping container/layout/derive checks")
    if gen:
        import s2m_sites
        for f in sorted(glob.glob(os.path.join(gen, "m1v[34]_*.s2m"))):
            _, payload = C.decode(f)
            lay = L.Layout(payload)
            w = lay.i["width"]
            ew = 4 * w + 1
            e = struct.unpack_from(f"<{ew * ew}i", payload, lay.i["elev_off"])
            n, bw, bc = D.check(f)
            m = 4 * (w - 1)          # point symmetry about the centre of the node lattice: (X, Y) -> (m - X, m - Y), X, Y in 0..m
            sym = all(e[Y * ew + X] == e[(m - Y) * ew + (m - X)] for Y in range(0, m + 1, 3) for X in range(0, m + 1, 3))
            g = struct.unpack_from(f"<{w * w}I", payload, lay.i["gridstates_off"])
            sites = s2m_sites.predict(w, g, e)
            worst = 0
            for (x, y), v in sites.items():
                z = e[4 * y * ew + 4 * x + 2 * (y & 1)]
                worst = max(worst, max(abs(e[4 * b * ew + 4 * a + 2 * (b & 1)] - z) for a, b in D.neighbours(x, y, w, w)))
            ok = bw == 0 and bc == 0 and sym and worst <= 1000
            if os.path.exists(f[:-4] + "_predicted.txt"):
                pred = open(f[:-4] + "_predicted.txt").read()
                ok = ok and "PROBLEMS: none" in pred
            fails += not ok
            print(f"generated {os.path.basename(f)}: {'PASS' if ok else 'FAIL'} (water/coastal mismatches {bw}/{bc}, point-symmetric {sym}, "
                  f"max slope on sites {worst}, large/medium/small = {sum(v == 'large' for v in sites.values())}/"
                  f"{sum(v == 'medium' for v in sites.values())}/{sum(v == 'small' for v in sites.values())})")
    # offline tools self-tests: Statistics compare against any saved editor text next to a generated map, Lua round trip, log reader
    if gen:
        import s2m_compare_stats
        for st in sorted(glob.glob(os.path.join(gen, "m1v[34]_*_USER_STATISTICS.txt"))):
            mp = st.replace("_USER_STATISTICS.txt", ".s2m")
            if os.path.exists(mp):
                rc = s2m_compare_stats.main([mp, st])
                print(f"stats    {os.path.basename(st)}: {'PASS' if rc == 0 else 'FAIL'}")
                fails += rc != 0
    import tempfile
    import s2m_container
    d = tempfile.mkdtemp()
    f = os.path.join(d, "Probe.lua")
    txt = b"function onStarted()\r\nend\r\n"
    open(f, "wb").write(s2m_container.encode(txt, pad_to=0, key=s2m_container.key_for(f)))
    h, back = s2m_container.decode(f)
    ok = back == txt and h["key_crc_ok"] and h["payload_crc_ok"]
    shutil.rmtree(d)
    print(f"lua      encode/decode with a name-derived key: {'PASS' if ok else 'FAIL'}")
    fails += not ok
    # app: Python oracle v5 vs golden hashes, template-free writer, and (when Go is installed) the Go port against the same fixtures
    import subprocess
    here = os.path.dirname(os.path.abspath(__file__))
    r = subprocess.run([sys.executable, os.path.join(here, "s2m_golden.py")], capture_output=True, text=True)
    print(f"golden   python oracle v5 vs tests/golden: {'PASS' if r.returncode == 0 else 'FAIL'} ({r.stdout.count('OK')} configs)")
    fails += r.returncode != 0
    import shutil as _sh
    if _sh.which("go"):
        r = subprocess.run(["go", "test", "-count=1", "./..."], cwd=os.path.join(here, "..", "app"), capture_output=True, text=True)
        print(f"golden   go port (go test ./...): {'PASS' if r.returncode == 0 else 'FAIL'}")
        if r.returncode:
            print(r.stdout[-600:], r.stderr[-300:])
        fails += r.returncode != 0
    else:
        print("golden   go not installed: Go tests skipped")
    return 1 if fails else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
