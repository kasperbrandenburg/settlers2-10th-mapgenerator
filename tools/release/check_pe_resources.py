#!/usr/bin/env python3
"""Checks that a Windows executable carries the application icon and the version information (PE resources), standard library only.

  python3 tools/release/check_pe_resources.py s2mapgen.exe [--version 0.1.0-rc.2]

Reads the resource directory of the PE file: RT_GROUP_ICON (which icon sizes) and RT_VERSION (company, description, copyright, product
version as UTF-16 strings). Exit status 1 when the icon or the expected strings are missing. Prints what it found.
"""
import struct
import sys

RT_ICON, RT_GROUP_ICON, RT_VERSION = 3, 14, 16


def u16(d, o): return struct.unpack_from("<H", d, o)[0]
def u32(d, o): return struct.unpack_from("<I", d, o)[0]


def read_resources(d):
    pe = u32(d, 0x3C)
    if d[pe:pe + 4] != b"PE\0\0":
        raise SystemExit("not a PE file")
    nsec, optsize = u16(d, pe + 6), u16(d, pe + 20)
    opt = pe + 24
    magic = u16(d, opt)
    dd = opt + (112 if magic == 0x20B else 96)
    rva, size = u32(d, dd + 16), u32(d, dd + 20)   # data directory 2 = resources
    secs = []
    for i in range(nsec):
        s = opt + optsize + 40 * i
        secs.append((u32(d, s + 12), u32(d, s + 8), u32(d, s + 20), u32(d, s + 16)))   # va, virtual size, raw ptr, raw size

    def off(r):
        for va, vs, ptr, rs in secs:
            if va <= r < va + max(vs, rs):
                return r - va + ptr
        raise SystemExit("bad RVA")
    if not rva:
        return {}, off
    base = off(rva)

    def entries(o):
        n = u16(d, o + 12) + u16(d, o + 14)
        return [(u32(d, o + 16 + 8 * i), u32(d, o + 20 + 8 * i)) for i in range(n)]
    found = {}
    for typ, ptr in entries(base):
        if not ptr & 0x80000000:
            continue
        leaves = []
        for _, p2 in entries(base + (ptr & 0x7FFFFFFF)):               # names/ids
            if p2 & 0x80000000:
                for _, p3 in entries(base + (p2 & 0x7FFFFFFF)):        # languages
                    e = base + (p3 & 0x7FFFFFFF)
                    leaves.append((u32(d, e), u32(d, e + 4)))
        found[typ] = leaves
    return found, off


def main(argv):
    if not argv:
        sys.exit(__doc__)
    d = open(argv[0], "rb").read()
    want = argv[argv.index("--version") + 1] if "--version" in argv else None
    res, off = read_resources(d)
    ok = True
    icons = len(res.get(RT_ICON, []))
    sizes = []
    for r, sz in res.get(RT_GROUP_ICON, []):
        g = off(r)
        for i in range(u16(d, g + 4)):
            w = d[g + 6 + 14 * i]
            sizes.append(w or 256)
    print(f"icon images: {icons}, sizes in the group: {sorted(set(sizes))}")
    if icons < 7 or not {16, 32, 48, 256} <= set(sizes):
        print("MISSING: application icon (expected 16/24/32/48/64/128/256)")
        ok = False
    text = b""
    for r, sz in res.get(RT_VERSION, []):
        text += d[off(r):off(r) + sz]
    wanted = ["Kasper Brandenburg", "s2mapgen", "Apache-2.0"] + ([want] if want else [])
    for w in wanted:
        hit = w.encode("utf-16-le") in text
        print(f"version info contains {w!r}: {'yes' if hit else 'NO'}")
        ok = ok and hit
    if b"@".decode().encode("utf-16-le") in text:
        print("version info contains an '@' (e-mail address?)")
        ok = False
    print("PE resources OK" if ok else "PE resources FAILED")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
