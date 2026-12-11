#!/usr/bin/env python3
"""Read-only inspector for Settlers II WORLD_V1.0 (.SWD/.WLD) maps.

Layout follows https://settlers2.net/documentation/map-files/wld-and-swd/
Usage: python3 tools/swd_inspect.py path/to/map.swd [--json]
Pure standard library; never modifies the input file.
"""
import json
import struct
import sys
from collections import Counter

HEADER_SIZE = 2352
BLOCK_NAMES = [
    "height", "texture_a", "texture_b", "roads", "object_index", "object_type",
    "animals", "unknown7", "build_sites", "fog_of_war", "icon", "resources",
    "shading", "areas",
]
TERRAIN = {0: "Greenland", 1: "Wasteland", 2: "Winter"}


def cstr(b):
    return b.split(b"\0", 1)[0].decode("cp437")


def parse(data):
    if data[:10] != b"WORLD_V1.0":
        raise ValueError("not a WORLD_V1.0 file")
    m = {
        "title": cstr(data[0x0A:0x1E]),
        "ui_width": struct.unpack_from("<H", data, 0x1E)[0],
        "ui_height": struct.unpack_from("<H", data, 0x20)[0],
        "terrain_id": data[0x22],
        "players": data[0x23],
        "author": cstr(data[0x24:0x38]),
        "hq_x": list(struct.unpack_from("<7H", data, 0x38)),
        "hq_y": list(struct.unpack_from("<7H", data, 0x46)),
        "invalid_flag": data[0x54],
        "player_faces": list(data[0x55:0x5C]),
    }
    areas = []
    for i in range(250):
        t, x, y, size = struct.unpack_from("<BHHI", data, 0x5C + 9 * i)
        if t:
            areas.append({"type": "land" if t == 1 else "water", "x": x, "y": y, "size": size})
    m["areas_header"] = areas
    # Verified on a real file: the end-of-header record is 10 bytes (no 0x0001
    # field, contrary to the settlers2.net table), so the header ends at 0x930.
    ident, zero, w, h = struct.unpack_from("<HIHH", data, 0x926)
    assert ident == 0x2711 and zero == 0, "bad end-of-header marker"
    m["width"], m["height"] = w, h
    off = HEADER_SIZE
    blocks = {}
    for name in BLOCK_NAMES:
        bid, z, bw, bh, one, length = struct.unpack_from("<HIHHHI", data, off)
        assert bid == 0x2710 and (bw, bh) == (w, h) and length == w * h, f"bad block header for {name} @ {off}"
        blocks[name] = data[off + 16:off + 16 + length]
        off += 16 + length
    m["blocks"] = blocks
    m["footer_offset"] = off
    m["trailer"] = data[off:]
    return m


def summarize(m):
    b = m["blocks"]
    w, h = m["width"], m["height"]
    hv = b["height"]
    out = {
        "title": m["title"], "author": m["author"], "size": [w, h],
        "ui_size": [m["ui_width"], m["ui_height"]],
        "terrain": TERRAIN.get(m["terrain_id"], m["terrain_id"]),
        "players": m["players"],
        "hq": list(zip(m["hq_x"], m["hq_y"]))[: m["players"]],
        "invalid_flag": m["invalid_flag"],
        "areas_header_count": len(m["areas_header"]),
        "areas_header_head": m["areas_header"][:6],
        "height_min_max": [min(hv), max(hv)],
        "height_hist": sorted(Counter(hv).items())[:12],
        "texture_a_hist": sorted(Counter(v & 0x3F for v in b["texture_a"]).items()),
        "texture_flags_set": sorted(Counter(v & 0xC0 for v in b["texture_a"]).items()),
        "object_type_hist": sorted(Counter(b["object_type"]).items()),
        "build_sites_hist": sorted(Counter(b["build_sites"]).items()),
        "resource_hist": sorted(Counter(b["resources"]).items()),
        "animal_hist": sorted(Counter(b["animals"]).items()),
        "unknown7_hist": sorted(Counter(b["unknown7"]).items()),
        "fog_hist": sorted(Counter(b["fog_of_war"]).items()),
        "icon_hist": sorted(Counter(b["icon"]).items()),
        "shading_min_max": [min(b["shading"]), max(b["shading"])],
        "areas_block_hist": sorted(Counter(b["areas"]).items())[:12],
        "trailer_bytes": m["trailer"].hex(),
        "file_size_expected": m["footer_offset"] + len(m["trailer"]),
    }
    hqs = [(x, y) for x, y in out["hq"]]
    out["hq_objects"] = [
        (b["object_type"][y * w + x], b["object_index"][y * w + x],
         b["height"][y * w + x], b["build_sites"][y * w + x]) for x, y in hqs
    ]
    return out


if __name__ == "__main__":
    if len(sys.argv) < 2:
        sys.exit(__doc__)
    with open(sys.argv[1], "rb") as f:
        raw = f.read()
    meta = parse(raw)
    s = summarize(meta)
    s["actual_file_size"] = len(raw)
    if "--json" in sys.argv:
        print(json.dumps(s, indent=1, default=str))
    else:
        for k, v in s.items():
            print(f"{k}: {v}")
