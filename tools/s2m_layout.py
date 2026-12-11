#!/usr/bin/env python3
"""Read-only layout parser for the decoded payload of 10th Anniversary `.s2m` maps (MapInfo version 7, game tag rc00).

Field order and type names follow the third-party description https://github.com/S2-modders/s2-map-format (no licence file:
used as a *fact* source only, no code copied). Every versioned struct is checked against crc32(name)+len(name), so a wrong
assumption raises immediately; on the 36 shipped GOG maps and an editor re-save the parse tiles the payload exactly.

Usage: python3 tools/s2m_layout.py map.s2m
"""
import re
import struct
import sys
import zlib

sys.path.insert(0, __file__.rsplit("/", 1)[0])
import s2m_container  # noqa: E402

# Doodad types that carry an extra u32 lifetime (resource signs) - from the third-party description.
_SIGN_NAMES = ("EmptySign WaterSign CoalSignS CoalSignM CoalSignL IronSignS IronSignM IronSignL GoldSignS GoldSignM "
               "GoldSignL GranitSignS GranitSignM GranitSignL").split()
SIGN_TYPES = {0x28F42343, 0x121AA343, 0x90EEB793, 0xC5096143, 0x00AD6FF3, 0x45DBE563, 0xD33A52E3, 0x4B82F123,
              0x96771AD3, 0xE06AC3A3, 0xE812D123, 0x3124A193, 0x8ECF0D53, 0x17684773}

GRID_BITS = ["blocked", "road", "water", "coastal", "for_mining", "territory_border", "height_blocked", "has_deposit",
             "building_footprint", "for_building", "large_doodad", "sadk_harbor_dock", "harbor", "sadk_harbor",
             "sadk_harbor_exit", "sadk_ship_route"]
GOOD_FISH, GOOD_COAL, GOOD_IRON, GOOD_GOLD, GOOD_STONE = 0x4012E5A3, 0x7068DCD3, 0xEC5020BE, 0x4F41C633, 0x55E952D3
PATTERN_NAMES = {0xBABEB00B: "seaground", 0xBFE4E8E3: "meadow", 0xFE6BD1B3: "water", 0xD00FAFFE: "rock", 0xBADEB00D: "sand",
                 0x0FADE0FF: "snow", 0x680004E4: "swamp", 0x76D31873: "border", 0xCA56701A: "acre"}


class Layout:
    """Offsets (into the decoded payload) of every section; `sections` is an ordered list of (name, start, end)."""

    def __init__(self, d):
        self.d = d
        self.sections = []
        self.i = {}
        self._parse()

    def u(self, o):
        return struct.unpack_from("<I", self.d, o)[0]

    def _ver(self, o, name, ext=0):
        if self.u(o + 4) != zlib.crc32(name.encode()) or self.u(o + 8) != len(name):
            raise ValueError(f"unexpected struct header at {o}, expected {name!r}")
        return 12 + ext

    def _find(self, name, start, ext=4):
        o = self.d.find(struct.pack("<II", zlib.crc32(name.encode()), len(name)), start)
        if o < 0:
            raise ValueError(f"{name!r} not found")
        return o - 4

    def _add(self, name, start, end):
        self.sections.append((name, start, end))

    def _parse(self):
        d, u = self.d, self.u
        o = 0
        self.i["mapinfo_version"] = u(0)
        o += self._ver(o, "MapInfo")
        n = u(o); o += 4
        self.i["start_positions_off"] = o
        self.i["start_positions"] = [(u(o + 20 * k + 12), u(o + 20 * k + 16)) for k in range(n)]
        o += 20 * n
        self.i["name_len_off"] = o
        nl = u(o); o += 4
        self.i["name_off"], self.i["name"] = o, d[o:o + nl].decode()
        o += nl
        self.i["width"], self.i["height"] = u(o), u(o + 4)
        self.i["dims_off"] = o
        o += 8 + 32 + 128 + 4 + 4
        self.i["file_type"] = u(o); o += 4
        o += self._ver(o, "Core UUID", 4)
        self.i["guid_off"] = o
        o += 16
        self._add("MapInfo", 0, o)
        s = o
        o += self._ver(o, "LogicSystem") + 8 + 4 + 12
        o += self._ver(o, "TriggerSystem", 4)
        nt = u(o); o += 4
        for _ in range(nt):
            o += self._ver(o, "TriggerObject", 4) + 20 + 4 + 24
            o += 4 + u(o) + 8
        o += 4
        self._add("Logic", s, o)
        s = o
        o += self._ver(o, "MapSystem", 4) + 8
        o += self._ver(o, "ElevationMap", 4)
        self.i["min_elevation"] = struct.unpack_from("<i", d, o)[0]; o += 4
        ew, eh = u(o), u(o + 4); o += 8
        self.i["elev_dims"], self.i["elev_off"] = (ew, eh), o
        o += 4 * ew * eh
        self._add("MapSys.elevation", s, o)
        for key, name, cell in (("patterns", "PatternMap", 4), ("gridstates", "GridStatesMap", 4)):
            s = o
            o += self._ver(o, name, 4)
            cnt = u(o); o += 4
            self.i[key + "_off"], self.i[key + "_count"] = o, cnt
            o += cnt * cell
            self._add("MapSys." + key, s, o)
        for key, name, cell in (("resources", "Map Resources", 8), ("territory", "Map Territory", 4),
                                ("exploration", "Map Exploration", 32)):
            s = o
            self.i[key + "_version"] = u(o)
            o += self._ver(o, name, 4)
            a, b = u(o), u(o + 4); o += 8
            self.i[key + "_off"] = o
            o += a * b * cell
            self._add("MapSys." + key, s, o)
        s = o
        o += self._ver(o, "Map Continents", 4)
        a, b = u(o), u(o + 4); o += 8 + 4 * a * b
        nc = u(o); o += 4
        for _ in range(nc):
            o += self._ver(o, "Map Continent") + 28
            o += 4 + 20 * u(o)
            o += 4 + 4 * u(o)
        o += 4
        self.i["continents"] = nc
        self._add("MapSys.continents", s, o)
        s = o
        o += self._ver(o, "resources", 4)
        nd = u(o); o += 4
        self.i["deposits_off"], self.i["deposits"] = o, nd
        o += 108 * nd
        self._add("Resources.deposits", s, o)
        dood = self._find("DoodadsSystem", o)
        self._add("Resources.animals+respawn (opaque)", o, dood)
        o = dood
        o += self._ver(o, "DoodadsSystem", 4)
        counts = []
        for _ in range(3):
            n = u(o); counts.append(n); o += 4
            for _ in range(n):
                t = u(o)
                o += 56 + (4 if t in SIGN_TYPES else 0)
        self.i["doodads"] = counts
        self._add("Doodads", dood, o)
        s = o
        o += self._ver(o, "Logic Ambients", 4)
        na = u(o); o += 4 + 24 * na
        self.i["ambients"] = na
        self._add("Ambients", s, o)
        self.end = o
        if any(d[o:]):
            raise ValueError("non-zero bytes after the last section")


if __name__ == "__main__":
    if len(sys.argv) < 2:
        sys.exit(__doc__)
    _, payload = s2m_container.decode(sys.argv[1])
    lay = Layout(payload)
    for name, a, b in lay.sections:
        print(f"{name:36} {a:9}..{b:9} {b - a:9} bytes")
    print(f"trailing zero padding: {len(payload) - lay.end} bytes; payload {len(payload)}")
    print({k: v for k, v in lay.i.items() if not k.endswith("_off")})
