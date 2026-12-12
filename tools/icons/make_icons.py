#!/usr/bin/env python3
"""Generates every icon of the project from the two SVG sources in assets/icons/ with the Python standard library only.

  python3 tools/icons/make_icons.py           # (re)write the generated files
  python3 tools/icons/make_icons.py --check   # verify that the committed files match the SVG sources (pixel for pixel; used in CI)

Sources (original artwork, no game material): assets/icons/icon.svg (detailed, used from 48 px up) and icon-small.svg (16-32 px).
They may only contain <polygon>, <rect>, <clipPath> with one <polygon>, and <g clip-path="url(#id)"> groups, which is all this small
scanline rasteriser (4-8x supersampling, box filter) understands.

Generated: assets/icons/icon-<16..512>.png, s2mapgen.ico (16-256 px, PNG entries), s2mapgen.icns (macOS), and for the web UI
app/internal/server/web/favicon.svg, favicon-32.png, logo-64.png.
"""
import os
import re
import struct
import sys
import xml.etree.ElementTree as ET
import zlib

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..")
ICONS = os.path.join(ROOT, "assets", "icons")
WEB = os.path.join(ROOT, "app", "internal", "server", "web")
PNG_SIZES = [16, 24, 32, 48, 64, 128, 256, 512]
ICO_SIZES = [16, 24, 32, 48, 64, 128, 256]
SMALL_MAX = 32          # sizes up to this use icon-small.svg
NS = "{http://www.w3.org/2000/svg}"


def parse_svg(path):
    root = ET.parse(path).getroot()
    clips = {}
    for cp in root.iter(NS + "clipPath"):
        clips[cp.get("id")] = pts(cp.find(NS + "polygon").get("points"))
    shapes = []

    def walk(el, clip):
        for ch in el:
            tag = ch.tag.replace(NS, "")
            if tag == "g":
                m = re.fullmatch(r"url\(#(.+)\)", ch.get("clip-path", ""))
                walk(ch, clips[m.group(1)] if m else clip)
            elif tag == "polygon":
                shapes.append((pts(ch.get("points")), color(ch.get("fill")), clip))
            elif tag == "rect":
                x, y, w, h = (float(ch.get(k)) for k in ("x", "y", "width", "height"))
                shapes.append(([(x, y), (x + w, y), (x + w, y + h), (x, y + h)], color(ch.get("fill")), clip))
    walk(root, None)
    return shapes


def pts(s):
    v = [float(x) for x in re.split(r"[ ,]+", s.strip())]
    return list(zip(v[0::2], v[1::2]))


def color(c):
    return int(c[1:3], 16), int(c[3:5], 16), int(c[5:7], 16)


def spans(poly, n, k):
    """Per sample row, the [x0, x1) pixel spans covered by poly (scaled by k), sampled at pixel centres, even-odd rule."""
    out = {}
    ys = [p[1] * k for p in poly]
    for y in range(max(0, int(min(ys) - 1)), min(n, int(max(ys) + 2))):
        yc = y + 0.5
        xs = []
        for i in range(len(poly)):
            (xa, ya), (xb, yb) = poly[i], poly[(i + 1) % len(poly)]
            ya, yb = ya * k, yb * k
            if (ya <= yc < yb) or (yb <= yc < ya):
                xs.append((xa + (xb - xa) * (yc - ya) / (yb - ya)) * k)
        xs.sort()
        row = []
        for i in range(0, len(xs) - 1, 2):
            x0, x1 = max(0, -int(-(xs[i] - 0.5) // 1)), min(n, -int(-(xs[i + 1] - 0.5) // 1))
            if x1 > x0:
                row.append((x0, x1))
        if row:
            out[y] = row
    return out


def render(shapes, size, ss):
    """RGBA bytes of a size x size image: shapes painted in order onto an ss-times supersampled grid, then box-filtered."""
    n = size * ss
    k = n / 256.0
    R = [[0] * n for _ in range(n)]
    G = [[0] * n for _ in range(n)]
    B = [[0] * n for _ in range(n)]
    A = [[0] * n for _ in range(n)]
    for poly, (r, g, b), clip in shapes:
        sp = spans(poly, n, k)
        cl = spans(clip, n, k) if clip else None
        for y, row in sp.items():
            if cl is not None:
                crow = cl.get(y)
                if not crow:
                    continue
                row = [(max(a0, c0), min(a1, c1)) for a0, a1 in row for c0, c1 in crow if min(a1, c1) > max(a0, c0)]
            for x0, x1 in row:
                m = x1 - x0
                R[y][x0:x1] = [r] * m
                G[y][x0:x1] = [g] * m
                B[y][x0:x1] = [b] * m
                A[y][x0:x1] = [1] * m
    out = bytearray()
    total = ss * ss
    for oy in range(size):
        rows = range(oy * ss, oy * ss + ss)
        sums = []
        for plane in (A, R, G, B):
            cols = [plane[y][dx::ss] for y in rows for dx in range(ss)]
            sums.append([sum(t) for t in zip(*cols)])
        for a, r, g, b in zip(*sums):
            if a == 0:
                out += b"\0\0\0\0"
            else:
                out += bytes((r // a, g // a, b // a, (255 * a + total // 2) // total))
    return bytes(out)


def supersample(size):
    return 8 if size <= 64 else (4 if size <= 256 else 2)


def png(size, rgba):
    def chunk(t, d):
        c = struct.pack(">I", len(d)) + t + d
        return c + struct.pack(">I", zlib.crc32(t + d) & 0xFFFFFFFF)
    raw = b"".join(b"\0" + rgba[y * size * 4:(y + 1) * size * 4] for y in range(size))
    return b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", size, size, 8, 6, 0, 0, 0)) + chunk(b"IDAT", zlib.compress(raw, 9)) + chunk(b"IEND", b"")


def unpng(data):
    """Decode a PNG written by png() (RGBA, 8 bit, filter 0): (size, rgba bytes)."""
    assert data[:8] == b"\x89PNG\r\n\x1a\n"
    i, idat, size = 8, b"", 0
    while i < len(data):
        ln, t = struct.unpack(">I4s", data[i:i + 8])
        body = data[i + 8:i + 8 + ln]
        if t == b"IHDR":
            size = struct.unpack(">II", body[:8])[0]
        elif t == b"IDAT":
            idat += body
        i += 12 + ln
    raw = zlib.decompress(idat)
    stride = size * 4 + 1
    return size, b"".join(raw[y * stride + 1:(y + 1) * stride] for y in range(size))


def ico(pngs):
    """ICO file with PNG-compressed entries (Vista and later; 256 px is stored as width/height 0)."""
    head = struct.pack("<HHH", 0, 1, len(pngs))
    off = 6 + 16 * len(pngs)
    entries, blobs = b"", b""
    for size, data in pngs:
        entries += struct.pack("<BBBBHHII", size % 256, size % 256, 0, 0, 1, 32, len(data), off + len(blobs))
        blobs += data
    return head + entries + blobs


ICNS_TYPES = [(b"icp4", 16), (b"icp5", 32), (b"ic11", 32), (b"ic12", 64), (b"ic07", 128), (b"ic13", 256), (b"ic08", 256), (b"ic14", 512), (b"ic09", 512)]


def icns(by_size):
    body = b"".join(t + struct.pack(">I", 8 + len(by_size[s])) + by_size[s] for t, s in ICNS_TYPES)
    return b"icns" + struct.pack(">I", 8 + len(body)) + body


def build():
    """All generated files: {absolute path: bytes}."""
    big, small = parse_svg(os.path.join(ICONS, "icon.svg")), parse_svg(os.path.join(ICONS, "icon-small.svg"))
    rgba, pngs = {}, {}
    for s in PNG_SIZES:
        rgba[s] = render(small if s <= SMALL_MAX else big, s, supersample(s))
        pngs[s] = png(s, rgba[s])
    files = {os.path.join(ICONS, f"icon-{s}.png"): pngs[s] for s in PNG_SIZES}
    files[os.path.join(ICONS, "s2mapgen.ico")] = ico([(s, pngs[s]) for s in ICO_SIZES])
    files[os.path.join(ICONS, "s2mapgen.icns")] = icns(pngs)
    files[os.path.join(WEB, "favicon-32.png")] = pngs[32]
    files[os.path.join(WEB, "logo-64.png")] = pngs[64]
    files[os.path.join(WEB, "favicon.svg")] = open(os.path.join(ICONS, "icon-small.svg"), "rb").read()
    return files


def pixels(path, data):
    """Comparable content of a generated file: decoded pixels for PNG/ICO/ICNS (zlib output differs between zlib builds), bytes otherwise."""
    if path.endswith(".png"):
        return unpng(data)
    if path.endswith(".ico"):
        n = struct.unpack("<H", data[4:6])[0]
        return [unpng(data[o:o + ln]) for _, _, _, _, _, _, ln, o in (struct.unpack("<BBBBHHII", data[6 + 16 * i:22 + 16 * i]) for i in range(n))]
    if path.endswith(".icns"):
        out, i = [], 8
        while i < len(data):
            t, ln = struct.unpack(">4sI", data[i:i + 8])
            out.append((t, unpng(data[i + 8:i + ln])))
            i += ln
        return out
    return data


def main(argv):
    files = build()
    if "--check" in argv:
        bad = [p for p, d in files.items() if not os.path.exists(p) or pixels(p, open(p, "rb").read()) != pixels(p, d)]
        for p in bad:
            print("out of date:", os.path.relpath(p, ROOT))
        print("icons up to date" if not bad else "run: python3 tools/icons/make_icons.py")
        return 1 if bad else 0
    for p, d in files.items():
        open(p, "wb").write(d)
        print("wrote", os.path.relpath(p, ROOT), len(d), "bytes")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
