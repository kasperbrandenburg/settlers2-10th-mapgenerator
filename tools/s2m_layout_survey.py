#!/usr/bin/env python3
"""Layout survey of the shipped maps (docs/rules/shipped-layout-survey.md): land/sea mask shape, symmetry, starts, mountains, forests.

  python3 tools/s2m_layout_survey.py [MAPS...] [--md] [--png DIR]

Read-only; maps that do not parse (campaign maps/demos) are skipped. Metrics (all derived from the stored grid flags/patterns/deposits):
  land%        share of land nodes            comps   land components of >= 40 nodes (largest share in brackets)   lakes  inland water bodies >= 20 nodes
  IQ           isoperimetric quotient 4*pi*A/P^2 of the land mask in physical units (node = hexagon of area sqrt(3)/2, boundary edge 1/sqrt(3));
               1 = disc, 0.9 = regular hexagon, small = ragged   rough  coastline length / circumference of the equal-area disc
  fill         land area / area of the bounding box of the land   margin  smallest distance (nodes) from land to the array edge
  sym          water-mask agreement with point reflection / mirror-x / mirror-y / 120-degree rotation (1.0 = exact)
  starts       distance of the starts from the centre as a fraction of the half size; nearest start-to-start land path / straight distance;
               start distance to the nearest coast
  mount        share of rock+snow nodes, number of mountain components >= 30 nodes and their median / maximum elongation (sqrt of eigenvalue ratio)
  trees        share of tree nodes on buildable meadow
"""
import collections
import glob
import math
import os
import struct
import sys
import zlib

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import s2m_catalog as CAT  # noqa: E402
import s2m_container as C  # noqa: E402
import s2m_layout as L  # noqa: E402

SQ3 = math.sqrt(3)


def neighbours(x, y, w, h):
    o = y & 1
    for a, b in ((x + 1, y), (x - 1, y), (x + o, y - 1), (x - 1 + o, y - 1), (x + o, y + 1), (x - 1 + o, y + 1)):
        if 0 <= a < w and 0 <= b < h:
            yield a, b


def components(mask, w, h, pred):
    seen = [False] * (w * h)
    out = []
    for s in range(w * h):
        if seen[s] or not pred(s):
            continue
        st, cells = [s], []
        seen[s] = True
        while st:
            i = st.pop()
            cells.append(i)
            for a, b in neighbours(i % w, i // w, w, h):
                j = b * w + a
                if not seen[j] and pred(j):
                    seen[j] = True
                    st.append(j)
        out.append(cells)
    return out


def cart(i, w):
    x, y = i % w, i // w
    return x + 0.5 * (y & 1), y * SQ3 / 2


def bfs(sources, w, h, ok):
    dist = {s: 0 for s in sources}
    q = collections.deque(sources)
    while q:
        i = q.popleft()
        for a, b in neighbours(i % w, i // w, w, h):
            j = b * w + a
            if j not in dist and ok(j):
                dist[j] = dist[i] + 1
                q.append(j)
    return dist


def hexd(a, b):
    (ax, ay), (bx, by) = (4 * a[0] + 2 * (a[1] & 1), 4 * a[1]), (4 * b[0] + 2 * (b[1] & 1), 4 * b[1])
    dy = abs(ay - by) // 4
    return dy + max(0, abs(ax - bx) - 2 * dy) // 4


def survey(path):
    payload = C.decode(path)[1]
    lay = L.Layout(payload)
    w, h = lay.i["width"], lay.i["height"]
    n = w * h
    g = struct.unpack_from(f"<{n}I", payload, lay.i["gridstates_off"])
    pat = struct.unpack_from(f"<{n}I", payload, lay.i["patterns_off"])
    water = [bool(v >> 2 & 1) for v in g]
    land = [not v for v in water]
    starts = lay.i["start_positions"]
    A = sum(land)
    r = {"name": os.path.basename(path)[:-4], "w": w, "players": len(starts), "land%": 100 * A / n}
    comps = [c for c in components(land, w, h, lambda i: land[i]) if len(c) >= 40]
    comps.sort(key=len, reverse=True)
    r["comps"] = len(comps)
    r["largest%"] = 100 * len(comps[0]) / A if comps else 0
    lakes = [c for c in components(water, w, h, lambda i: water[i]) if len(c) >= 20
             and not any(i % w in (0, w - 1) or i // w in (0, h - 1) for i in c)]
    r["lakes"] = len(lakes)
    E = sum(1 for i in range(n) if land[i] for a, b in neighbours(i % w, i // w, w, h) if water[b * w + a])
    Aph, Pph = A * SQ3 / 2, E / SQ3
    r["IQ"] = 4 * math.pi * Aph / Pph ** 2 if Pph else 0
    r["rough"] = Pph / (2 * math.sqrt(math.pi * Aph)) if Aph else 0
    xs = [cart(i, w) for i in range(n) if land[i]]
    bw = max(p[0] for p in xs) - min(p[0] for p in xs) + 1
    bh = max(p[1] for p in xs) - min(p[1] for p in xs) + SQ3 / 2
    r["fill"] = Aph / (bw * bh)
    r["margin"] = min(min(i % w, w - 1 - i % w, i // w, h - 1 - i // w) for i in range(n) if land[i])
    # symmetry of the water mask
    def agree(f):
        ok = tot = 0
        for y in range(h):
            for x in range(w):
                a, b = f(x, y)
                if 0 <= a < w and 0 <= b < h:
                    tot += 1
                    ok += water[y * w + x] == water[b * w + a]
        return ok / max(1, tot)
    cx, cy = (w - 1) // 2, (h - 1) // 2
    qc, rc = cx - (cy - (cy & 1)) // 2, cy

    def rot120(x, y):
        q, rr = x - (y - (y & 1)) // 2 - qc, y - rc
        for _ in range(2):
            q, rr = -rr, q + rr
        q, rr = q + qc, rr + rc
        return q + (rr - (rr & 1)) // 2, rr
    r["sym"] = (agree(lambda x, y: (w - 1 - x - (y & 1), h - 1 - y)), agree(lambda x, y: (w - 1 - x - (y & 1), y)), agree(lambda x, y: (x, h - 1 - y)),
                agree(rot120))
    # starts
    coast = bfs([i for i in range(n) if water[i]], w, h, lambda j: True)
    sinfo = []
    for sx, sy in starts:
        cxn, cyn = cart(sy * w + sx, w)
        d = math.hypot(cxn - w / 2, cyn - h * SQ3 / 4) / (w / 2)
        sinfo.append((d, coast.get(sy * w + sx, 0)))
    r["start_r"] = sum(p[0] for p in sinfo) / max(1, len(sinfo))
    r["start_coast"] = sum(p[1] for p in sinfo) / max(1, len(sinfo))
    ratios, connected = [], True
    for i, a in enumerate(starts):
        dist = bfs([a[1] * w + a[0]], w, h, lambda j: land[j])
        for b in starts[i + 1:]:
            dd = dist.get(b[1] * w + b[0])
            if dd is None:
                connected = False
            else:
                ratios.append(dd / max(1, hexd(a, b)))
    r["path_ratio"] = min(ratios) if ratios else 0
    r["path_ratio_max"] = max(ratios) if ratios else 0
    r["starts_connected"] = connected
    # mountains, forests
    cls = [CAT.PATTERN_CLASS.get(p, "") for p in pat]
    mount = [c in ("Rock", "Snow") and land[i] for i, c in enumerate(cls)]
    r["mount%"] = 100 * sum(mount) / max(1, A)
    mc = [c for c in components(mount, w, h, lambda i: mount[i]) if len(c) >= 30]
    el = []
    for c in mc:
        pts = [cart(i, w) for i in c]
        mx, my = sum(p[0] for p in pts) / len(pts), sum(p[1] for p in pts) / len(pts)
        sxx = sum((p[0] - mx) ** 2 for p in pts) / len(pts)
        syy = sum((p[1] - my) ** 2 for p in pts) / len(pts)
        sxy = sum((p[0] - mx) * (p[1] - my) for p in pts) / len(pts)
        tr, det = sxx + syy, sxx * syy - sxy * sxy
        d = math.sqrt(max(0.0, tr * tr / 4 - det))
        l1, l2 = tr / 2 + d, max(1e-9, tr / 2 - d)
        el.append(math.sqrt(l1 / l2))
    el.sort()
    r["mount_n"], r["mount_el_med"], r["mount_el_max"] = len(mc), (el[len(el) // 2] if el else 0), (el[-1] if el else 0)
    buildable = sum(1 for c in cls if c in ("Meadow", "Earth", "Stoneground", "Harbor"))
    ntree = 0
    for k in range(lay.i["deposits"]):
        t, = struct.unpack_from("<I", payload, lay.i["deposits_off"] + 108 * k)
        nm = CAT.DEPOSITS.get(t, ("", ""))[0]
        ntree += "Stone" not in nm and "Field" not in nm
    r["trees%"] = 100 * ntree / max(1, buildable)
    r["_land"], r["_pat"], r["_starts"], r["_w"], r["_h"], r["_water"] = land, cls, starts, w, h, water
    return r


def png(r, path):
    w, h = r["_w"], r["_h"]
    s = 3
    cols = {"Rock": (130, 130, 135), "Snow": (245, 245, 250), "Sand": (225, 210, 150)}
    rows = []
    for y in range(h - 1, -1, -1):
        row = []
        for x in range(w):
            i = y * w + x
            c = (30, 70, 150) if r["_water"][i] else cols.get(r["_pat"][i], (80, 160, 70))
            if any(abs(x - a) <= 2 and abs(y - b) <= 2 for a, b in r["_starts"]):
                c = (255, 0, 0)
            row.extend([bytes(c)] * s)
        rows.extend([b"\0" + b"".join(row)] * s)
    raw = b"".join(rows)

    def ch(t, d):
        return struct.pack(">I", len(d)) + t + d + struct.pack(">I", zlib.crc32(t + d))
    open(path, "wb").write(b"\x89PNG\r\n\x1a\n" + ch(b"IHDR", struct.pack(">IIBBBBB", w * s, h * s, 8, 2, 0, 0, 0)) + ch(b"IDAT", zlib.compress(raw)) + ch(b"IEND", b""))


def main(argv):
    md = "--md" in argv
    pngdir = argv[argv.index("--png") + 1] if "--png" in argv else None
    args = [a for i, a in enumerate(argv) if not a.startswith("--") and (i == 0 or argv[i - 1] != "--png")]
    files = []
    for a in args:
        files += sorted(glob.glob(os.path.join(a, "**", "*.s2m"), recursive=True)) if os.path.isdir(a) else [a]
    if not files:
        home = os.path.expanduser("~/Games")
        files = sorted(glob.glob(home + "/*Editor.app/Contents/SharedSupport/prefix/drive_c/GOG*/*/data/maps/**/*.s2m", recursive=True))
    rows = []
    for f in files:
        try:
            r = survey(f)
        except Exception as e:  # campaign maps / demos do not parse
            print("skip", os.path.basename(f), type(e).__name__, file=sys.stderr)
            continue
        rows.append(r)
        if pngdir:
            os.makedirs(pngdir, exist_ok=True)
            png(r, os.path.join(pngdir, r["name"] + ".png"))
    hdr = ("map", "size", "pl", "land%", "comps(largest%)", "lakes", "IQ", "rough", "fill", "margin", "sym P/MX/MY/R120", "start r", "coast", "path", "mount% n el", "trees%")
    out = [hdr]
    for r in rows:
        out.append((r["name"], r["w"], r["players"], f"{r['land%']:.0f}", f"{r['comps']}({r['largest%']:.0f})", r["lakes"], f"{r['IQ']:.2f}", f"{r['rough']:.2f}",
                    f"{r['fill']:.2f}", r["margin"], "/".join(f"{v:.2f}" for v in r["sym"]), f"{r['start_r']:.2f}", f"{r['start_coast']:.0f}",
                    f"{r['path_ratio']:.2f}-{r['path_ratio_max']:.2f}" + ("" if r["starts_connected"] else " (not connected)"),
                    f"{r['mount%']:.0f} {r['mount_n']} {r['mount_el_med']:.1f}/{r['mount_el_max']:.1f}", f"{r['trees%']:.0f}"))
    if md:
        print("| " + " | ".join(out[0]) + " |\n|" + "---|" * len(hdr))
        for o in out[1:]:
            print("| " + " | ".join(str(v) for v in o) + " |")
    else:
        for o in out:
            print("  ".join(str(v) for v in o))
    return rows


if __name__ == "__main__":
    main(sys.argv[1:])
