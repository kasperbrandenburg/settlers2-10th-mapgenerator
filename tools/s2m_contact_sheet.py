#!/usr/bin/env python3
"""Contact sheet of generated maps as a PNG (standard library only): one column per seed, one row per land-shape setting, optionally with the metrics under it.

  python3 tools/s2m_contact_sheet.py OUT.png [--seeds 1,2,3] [--shapes 0,70] [--players 2] [--layout ragged] [--preset gold_rush] [--size 125] [--scale 2]

Each cell is the 128x128 thumbnail of the map (the style of the skirmish menu: no ore, rocks or animals) scaled up; the row label is the land_shape value
(0 = mirrored copies, higher = varied land). Used for the before/after sheets of the varied land shape (issue #28).
"""
import os
import struct
import sys
import zlib

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import s2m_gen5 as G  # noqa: E402


def png(w, h, rgb):
    raw = b"".join(b"\0" + bytes(rgb[y * w * 3:(y + 1) * w * 3]) for y in range(h))

    def chunk(t, d):
        c = struct.pack(">I", len(d)) + t + d
        return c + struct.pack(">I", zlib.crc32(t + d) & 0xFFFFFFFF)
    return b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", w, h, 8, 2, 0, 0, 0)) + chunk(b"IDAT", zlib.compress(raw, 9)) + chunk(b"IEND", b"")


def main(a):
    if not a:
        sys.exit(__doc__)
    out = a[0]
    opt = {"--seeds": "1,2,3", "--shapes": "0,70", "--players": "2", "--layout": "ragged", "--preset": "gold_rush", "--size": "125", "--scale": "2"}
    for i in range(1, len(a) - 1, 2):
        opt[a[i]] = a[i + 1]
    seeds = [int(x) for x in opt["--seeds"].split(",")]
    shapes = [int(x) for x in opt["--shapes"].split(",")]
    sc, gap = int(opt["--scale"]), 6
    cw = 128 * sc
    W, H = len(seeds) * (cw + gap) + gap, len(shapes) * (cw + gap) + gap
    img = bytearray([24, 28, 34] * (W * H))
    for row, shape in enumerate(shapes):
        for col, seed in enumerate(seeds):
            cfg = dict(seed=seed, players=int(opt["--players"]), layout=opt["--layout"], preset=opt["--preset"], size=int(opt["--size"]), sliders=dict(land_shape=shape))
            r = G.generate(cfg)
            px = G.preview_pixels(r)
            rep = r.report
            print(f"land_shape {shape:3d} seed {seed}: fair={rep['fair']} attempt={rep.get('attempt', '-')} mirror={rep.get('mirror')} imbalance={rep.get('imbalance', 0):.2f}")
            x0, y0 = gap + col * (cw + gap), gap + row * (cw + gap)
            for py in range(cw):
                srow = py // sc
                for pxx in range(cw):
                    b, g, rr = px[srow * 128 + pxx // sc]
                    o = ((y0 + py) * W + x0 + pxx) * 3
                    img[o:o + 3] = bytes((rr, g, b))
    open(out, "wb").write(png(W, H, img))
    print("wrote", out, W, "x", H)


if __name__ == "__main__":
    main(sys.argv[1:])
