#!/usr/bin/env python3
"""Run a Windows exe of the game inside the AUTOMATION copy of the Wineskin wrapper (never the user's wrapper).

  python3 tools/s2m_wine.py run [--exe S2DNG.exe|S2DNGEditor.exe] [--timeout 90] [--out DIR] [--kill-after] [--desktop 800x600] -- [exe args...]
  python3 tools/s2m_wine.py drive [--warmup 15] [--desktop 1280x800] [--editor-arg WINPATH] [--driver EXE] [--out DIR] -- list|cmd HWND ID|...   (editor + Win32 driver)
  python3 tools/s2m_wine.py stop        # wineserver -k of the automation prefix only (alias: kill)
  python3 tools/s2m_wine.py status      # running wine processes (all prefixes) and the automation prefix

Safety (user consent C2/C6, docs/test-automation.md): refuses to run if ANY wine/wineserver process of another prefix is alive (the user
may be playing), never touches ~/Games/*.app, only ever kills the automation prefix with its own `wineserver -k`, hard timeout.
--desktop WxH runs the exe inside a Wine virtual desktop window of that size (explorer /desktop=s2auto,WxH) instead of taking over the screen.
Game logs are rotated by every launch (Logfile_0..9): the launcher backs the existing dumps up to ~/Documents/s2-experiments/auto/dumps_backup/ first.
Output: OUT/stdout.txt, OUT/stderr.txt, OUT/meta.json, plus the new game Logfile(s) copied to OUT/ and a `s2m_logcheck` summary.
Wrapper copy: ~/Games-automation/S2Editor-auto.app (made with `cp -R` of the editor wrapper; same 'My Documents' = ~/Documents).
"""
import glob
import json
import os
import shutil
import subprocess
import sys
import time

HOME = os.path.expanduser("~")
W = os.environ.get("S2_AUTO_WRAPPER", os.path.join(HOME, "Games-automation", "S2Editor-auto.app", "Contents"))
PREFIX = os.path.join(W, "SharedSupport", "prefix")
WINE = os.path.join(W, "SharedSupport", "wine")
GAME_BIN = os.path.join(PREFIX, "drive_c", "GOG Games", "The Settlers II - 10th Anniversary", "bin")
DUMPS = os.path.join(HOME, "Documents", "S2", "dumps")


def env():
    e = {"HOME": HOME, "USER": os.environ.get("USER", ""), "LANG": "en_US.UTF-8",
         "PATH": f"{WINE}/bin:/usr/bin:/bin:/usr/sbin:/sbin",
         "DYLD_FALLBACK_LIBRARY_PATH": f"{W}/Frameworks:{WINE}/lib:{WINE}/lib32on64:/usr/lib",
         "WINEPREFIX": PREFIX, "WINEDEBUG": os.environ.get("WINEDEBUG", "-all"), "WINEESYNC": "1", "WINEMSYNC": "1"}
    return e


def wine_procs():
    out = subprocess.run(["ps", "-axo", "pid,etime,command"], capture_output=True, text=True).stdout.splitlines()
    return [l for l in out if ("wine32on64" in l or "wineserver" in l or "wineskinlauncher" in l) and "s2m_wine" not in l and "grep" not in l]


def foreign(procs):
    return [l for l in procs if W not in l or "Games-automation" not in l]


def kill():
    subprocess.run([f"{WINE}/bin/wineserver", "-k"], env=env(), capture_output=True)


def run(a):
    exe, timeout, out, kill_after = "S2DNG.exe", 90, None, "--kill-after" in a
    desktop = a[a.index("--desktop") + 1] if "--desktop" in a else None
    if "--" in a:
        i = a.index("--")
        args, a = a[i + 1:], a[:i]
    else:
        args = []
    if "--exe" in a:
        exe = a[a.index("--exe") + 1]
    if "--timeout" in a:
        timeout = int(a[a.index("--timeout") + 1])
    out = a[a.index("--out") + 1] if "--out" in a else os.path.join(HOME, "Documents", "s2-experiments", "auto", time.strftime("%Y%m%d-%H%M%S"))
    f = foreign(wine_procs())
    if f:
        sys.exit("REFUSING: other wine processes are running (the user may be using the game/editor):\n" + "\n".join(f[:5]))
    os.makedirs(out, exist_ok=True)
    bk = os.path.join(HOME, "Documents", "s2-experiments", "auto", "dumps_backup")
    os.makedirs(bk, exist_ok=True)
    for lf in glob.glob(os.path.join(DUMPS, "*")):
        if os.path.isfile(lf) and not os.path.exists(os.path.join(bk, time.strftime("%m%d-%H%M-") + os.path.basename(lf))):
            shutil.copy2(lf, os.path.join(bk, time.strftime("%m%d-%H%M-") + os.path.basename(lf)))
    t0 = time.time()
    with open(os.path.join(out, "stdout.txt"), "w") as so, open(os.path.join(out, "stderr.txt"), "w") as se:
        cmd = [f"{WINE}/bin/wine32on64"] + (["explorer", f"/desktop=s2auto,{desktop}"] if desktop else []) + [exe] + args
        p = subprocess.Popen(cmd, cwd=GAME_BIN, env=env(), stdout=so, stderr=se, start_new_session=True)
        try:
            rc = p.wait(timeout=timeout)
            state = f"exited rc={rc}"
        except subprocess.TimeoutExpired:
            state = f"still running after {timeout}s"
    alive = [l for l in wine_procs() if exe.lower() in l.lower()]
    if True:                                   # always stop the automation prefix's services (wineserver, services.exe, ...) after a run
        kill()
        time.sleep(2)
    meta = dict(exe=exe, args=args, state=state, seconds=round(time.time() - t0, 1), exe_alive_before_kill=bool(alive), wrapper=W)
    json.dump(meta, open(os.path.join(out, "meta.json"), "w"), indent=1)
    newest = sorted(glob.glob(os.path.join(DUMPS, "Logfile_*.txt")), key=os.path.getmtime)
    for lf in newest[-1:]:
        shutil.copy(lf, os.path.join(out, os.path.basename(lf)))
    print(json.dumps(meta))
    print("out:", out)


def drive(a):
    """Start the editor (optionally with a map argument), wait, then run the Win32 driver (tools/winedriver) in the same prefix."""
    g = lambda k, d=None: a[a.index(k) + 1] if k in a else d
    driver = g("--driver", os.path.join(HOME, "Documents", "s2-experiments", "auto", "s2winedriver.exe"))
    warm, desktop, arg = int(g("--warmup", 15)), g("--desktop", "1280x800"), g("--editor-arg")
    dargs = a[a.index("--") + 1:] if "--" in a else ["list"]
    if dargs and dargs[0] == "steps" and len(" ".join(dargs)) > 300:      # long command lines break Wine's explorer: pass the steps in a file
        sf = os.path.join(PREFIX, "drive_c", "s2steps.txt")
        open(sf, "w").write("\n".join(dargs[1:]) + "\n")
        dargs = ["steps", "@C:\\s2steps.txt"]
    out = g("--out", os.path.join(HOME, "Documents", "s2-experiments", "auto", time.strftime("%Y%m%d-%H%M%S")))
    f = foreign(wine_procs())
    if f:
        sys.exit("REFUSING: other wine processes are running:\n" + "\n".join(f[:5]))
    os.makedirs(out, exist_ok=True)
    bk = os.path.join(HOME, "Documents", "s2-experiments", "auto", "dumps_backup")
    os.makedirs(bk, exist_ok=True)
    for lf in glob.glob(os.path.join(DUMPS, "*")):
        if os.path.isfile(lf):
            shutil.copy2(lf, os.path.join(bk, time.strftime("%m%d-%H%M-") + os.path.basename(lf)))
    wine = [f"{WINE}/bin/wine32on64", "explorer", f"/desktop=s2auto,{desktop}"]
    ed = subprocess.Popen(wine + ["S2DNGEditor.exe"] + ([arg] if arg else []), cwd=GAME_BIN, env=env(), stdout=subprocess.DEVNULL,
                          stderr=subprocess.DEVNULL, start_new_session=True)
    try:
        time.sleep(warm)
        so = se = ""
        for attempt in range(1, 5):                # the first driver start sometimes returns at once with no output: retry while the editor runs
            try:
                res = subprocess.run([f"{WINE}/bin/wine32on64", "explorer", f"/desktop=s2auto,{desktop}", driver] + dargs, cwd=GAME_BIN, env=env(),
                                     capture_output=True, text=True, timeout=int(g("--dtimeout", 120)))
                so, se = res.stdout, res.stderr
            except subprocess.TimeoutExpired as e:
                dec = lambda x: x.decode(errors="replace") if isinstance(x, bytes) else (x or "")
                so, se = dec(e.stdout), dec(e.stderr) + "\nDRIVER TIMEOUT\n"
                break
            if so.strip():
                break
            se += f"\n[attempt {attempt}: empty output, retrying]\n"
            time.sleep(6)
        open(os.path.join(out, "driver_stdout.txt"), "w").write(so)
        open(os.path.join(out, "driver_stderr.txt"), "w").write(se[-4000:])
        print(so[:8000])
    finally:
        kill()
        time.sleep(2)
    newest = sorted(glob.glob(os.path.join(DUMPS, "Logfile_*.txt")), key=os.path.getmtime)
    if newest:
        shutil.copy(newest[-1], os.path.join(out, os.path.basename(newest[-1])))
    print("out:", out)


if __name__ == "__main__":
    c = sys.argv[1] if len(sys.argv) > 1 else ""
    if c == "drive":
        drive(sys.argv[2:])
    elif c == "run":
        run(sys.argv[2:])
    elif c in ("kill", "stop"):
        kill()
    elif c == "status":
        print("\n".join(wine_procs()) or "no wine processes")
    else:
        sys.exit(__doc__)
