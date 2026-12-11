#!/usr/bin/env python3
"""Make patched COPIES of a 10th Anniversary `.s2m` map (route B: template-and-patch). Never modifies the input.

  python3 tools/s2m_patch.py TEMPLATE.s2m OUT.s2m [options]

Options (applied in this order; derived layers such as gridstates/continents are NOT recomputed - they are what the
experiments are meant to probe):
  --name NAME                 rename the map (stored once in MapInfo; keep it equal to the OUT file stem)
  --new-guid                  random 128-bit MapInfo id (the editor writes a fresh one on every save)
  --bump X0,Y0,X1,Y1,DELTA    add DELTA (elevation units, sea level 0) to the elevation grid under pattern cells X0..X1,Y0..Y1,
                              with a smooth cosine falloff to the rectangle border
  --pattern X0,Y0,X1,Y1,ID    set the terrain pattern id (u32, e.g. 0xbadeb00d = sand) for pattern cells X0..X1,Y0..Y1
  --start INDEX,X,Y           move start position INDEX to pattern cell (X,Y)
  --no-compress               literal-only LZSS (bigger file, simplest possible stream)
Also copies TEMPLATE's `.bmp` preview next to OUT if it exists (the game wants `<name>.bmp` beside the map).
"""
import math
import os
import shutil
import struct
import sys
import uuid

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import s2m_container  # noqa: E402
import s2m_layout  # noqa: E402


def _rect(spec):
    parts = spec.split(",")
    return [int(p, 0) for p in parts]


def patch(payload, args):
    d = bytearray(payload)
    i = 0
    compress = True
    while i < len(args):
        a = args[i]
        lay = s2m_layout.Layout(bytes(d))
        w, h = lay.i["width"], lay.i["height"]
        if a == "--name":
            name = args[i + 1].encode("utf-8")
            start, end = lay.i["name_len_off"], lay.i["name_off"] + len(lay.i["name"].encode("utf-8"))
            d[start:end] = struct.pack("<I", len(name)) + name
            i += 2
        elif a == "--new-guid":
            d[lay.i["guid_off"]:lay.i["guid_off"] + 16] = uuid.uuid4().bytes
            i += 1
        elif a == "--bump":
            x0, y0, x1, y1, delta = _rect(args[i + 1])
            ew, eh = lay.i["elev_dims"]
            gx0, gx1, gy0, gy1 = 4 * x0, 4 * x1 + 4, 4 * y0, 4 * y1 + 4
            cx, cy = (gx0 + gx1) / 2, (gy0 + gy1) / 2
            rx, ry = (gx1 - gx0) / 2, (gy1 - gy0) / 2
            base = lay.i["elev_off"]
            for gy in range(gy0, gy1 + 1):
                for gx in range(gx0, gx1 + 1):
                    t = max(abs(gx - cx) / rx, abs(gy - cy) / ry)
                    if t >= 1:
                        continue
                    off = base + 4 * (gy * ew + gx)
                    v = struct.unpack_from("<i", d, off)[0]
                    struct.pack_into("<i", d, off, v + int(delta * 0.5 * (1 + math.cos(math.pi * t))))
            i += 2
        elif a == "--pattern":
            x0, y0, x1, y1, pid = _rect(args[i + 1])
            base = lay.i["patterns_off"]
            for y in range(y0, y1 + 1):
                for x in range(x0, x1 + 1):
                    struct.pack_into("<I", d, base + 4 * (y * w + x), pid)
            i += 2
        elif a == "--start":
            idx, x, y = _rect(args[i + 1])
            o = lay.i["start_positions_off"] + 20 * idx + 12
            struct.pack_into("<II", d, o, x, y)
            i += 2
        elif a == "--no-compress":
            compress = False
            i += 1
        else:
            sys.exit(f"unknown option {a}")
    s2m_layout.Layout(bytes(d))  # sanity: result must still tile exactly
    return bytes(d), compress


def main(argv):
    if len(argv) < 3:
        sys.exit(__doc__)
    src, dst, opts = argv[1], argv[2], argv[3:]
    _, payload = s2m_container.decode(src)
    new_payload, compress = patch(payload, opts)
    blob = s2m_container.encode(new_payload, compress=compress)
    with open(dst, "wb") as f:
        f.write(blob)
    bmp = os.path.splitext(src)[0] + ".bmp"
    if os.path.exists(bmp):
        shutil.copyfile(bmp, os.path.splitext(dst)[0] + ".bmp")
    hdr, back = s2m_container.decode(dst)
    assert back == new_payload + b"\0" * (len(back) - len(new_payload)) and hdr["payload_crc_ok"]
    print(f"wrote {dst} ({len(blob)} bytes, payload {len(back)})")


if __name__ == "__main__":
    main(sys.argv)
