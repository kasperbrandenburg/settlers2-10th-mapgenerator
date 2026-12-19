#!/usr/bin/env python3
"""Map generator v5 (the app's oracle, decision 0011): deterministic, parameterised, fair by construction, template-free.

  python3 tools/s2m_gen5.py OUTDIR [--config c.json] [--seed N] [--preset NAME] [--size N] [--players 2|4] [--terrain standard|...] [--name NAME]
                            [--set slider=value ...] [--hash]

Everything is integer arithmetic (SplitMix64 hashes, fixed-point value noise, integer square roots, polynomial falloffs), so the Go port
(`app/`) must reproduce every array and file byte for byte. Rules for portable code: floor division only on non-negative operands (or via
`fdiv`), no floats, no libm, no `random`, per-node decisions come from `hsh(stage_seed, node)` so changing one slider never reshuffles an
unrelated stage. Fairness: all content is generated for one canonical node per symmetry orbit and replicated; the finished map is then measured
(`fairness_report`).

Sizes: odd only (the lattice reflection used for symmetry is exact only then, docs/rules/coordinates-and-hex-grid.md). Players: 2 (point reflection),
4 (both mirrors). Terrain families other than `standard` are experimental (docs/rules/climate-families.md).
"""
import hashlib
import json
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import heapq  # noqa: E402

import s2m_container  # noqa: E402
import s2m_fairness as FM  # noqa: E402
import s2m_format  # noqa: E402
import s2m_preview  # noqa: E402
from s2m_catalog import PATTERN_CLASS  # noqa: E402

ALGO = "v12"
MIN_SIZE = {3: 101, 5: 125, 6: 125}   # rotational layouts need room for the starts
M64 = (1 << 64) - 1
SEA_LEVEL = -100

SLIDER_DEFAULTS = dict(water=45, ruggedness=50, mountains=50, mountain_size=50, ore=50, ore_central=0, stones=40, trees=50, forest_clumping=60,
                       tree_barrier=0, fish=50, doodads=50, start_clear=50, coast=50, channels=40, fords=40, lakes=50, islands=50, ore_variety=0, ore_mixing=0, animals=50,
                       island_size=50, sea_width=50, harbors=50, harbor_dist=40, land_shape=100, start_dist=100, res_variety=50)
LAYOUTS = ("classic", "ragged", "river", "archipelago", "lakes", "walls", "seafaring")
SEA_MIN_SIZE = {2: 121, 4: 201}   # smallest size with room for neutral islands; only the reflection geometries (2, 4 players) so far
PRESETS = {
    "free": {},
    "islands": dict(water=75, mountains=45, fish=60),
    "continent": dict(water=20, mountains=60, fish=40),
    "highlands": dict(water=35, mountains=85, mountain_size=70, ruggedness=70, trees=40),
    "gold_rush": dict(water=35, mountains=45, ore=55, ore_central=100, trees=45),
    "in_the_woods": dict(water=25, mountains=40, trees=100, forest_clumping=15, tree_barrier=100, start_clear=15, doodads=40, stones=30),
}

# --- terrain families: pattern ladder, trees, stones (docs/rules/climate-families.md) -----------------------------------------------------
FAMILIES = {
    "standard": dict(
        sea=0xBABEB00B, sand=0xBADEB00D, meadow=(0xBFE4E8E3, 0x4545FAC5, 0x4545FAC4, 0x4545FAC2, 0x4545FAC6, 0x4545FAC1, 0x4545FAC3, 0x4545FAC7),
        rock_low=(0xCAFECAFF, 0xCAFECB02), rock_high=(0xDEADBEEF, 0xD00FAFFE, 0xCAFECAFE, 0xDEADBEEF), snow=0x0FADE0FF,
        trees=((0x732D0E73, 0x732D0E73, 0xE6CF0E73), (0x119F47B3, 0x119F47B3, 0xE6CF21D3, 0xADEF44C3),
               (0x7E99CE73, 0x063287B3, 0x489CCB83, 0x119F47B3)),
        stones=(0x9F1BD60E, 0x5BB1115E, 0x21EF5BEE, 0x1946CD8E, 0x5D936A9E, 0xE42BA2FE), doodads=True),
    "mediterran": dict(
        sea=0xFA1CA590, sand=0xBADEB010, meadow=(0xFA1CA560, 0xFA1CA561, 0xFA1CA562, 0xFA1CA563),
        rock_low=(0xFA1CA581, 0xFA1CA582), rock_high=(0xFA1CA583, 0xFA1CA584, 0xFA1CA585, 0xFA1CA586), snow=0xFA1CA589,
        trees=((0xE7CF1E74, 0xE8CF2E75), (0xE8CF2E76, 0xE8CF2E77), (0xE8CF2E78, 0xE7CF1E74)),
        stones=(0x1DAB7FD0, 0x1DAB7FD1, 0x1DAB7FD2, 0x1DAB7FD3, 0x1DAB7FD4, 0x1DAB7FD5), doodads=False),
    "desert": dict(
        sea=0xFA1CA590, sand=0xBADEB00F, meadow=(0x4545FAC9, 0x4545FAC9, 0xFA1CA560),
        rock_low=(0xFA1CA581, 0xFA1CA582), rock_high=(0xFA1CA583, 0xFA1CA584, 0xFA1CA585, 0xFA1CA586), snow=0xFA1CA589,
        trees=((0xE8CF2E78,), (0xE7CF1E74,), (0xE8CF2E77,)),
        stones=(0x1DAB7FD0, 0x1DAB7FD1, 0x1DAB7FD2, 0x1DAB7FD3, 0x1DAB7FD4, 0x1DAB7FD5), doodads=False),
    "lava": dict(
        sea=0xBABEB00B, sand=0xF1CABB70, meadow=(0xF67ADB70, 0xF67ADB70),
        rock_low=(0xDECADE04, 0xDECADE05), rock_high=(0xDECADE06, 0xDECADE06), snow=0xDECADE03,
        trees=((0xE8CF2E79, 0xE8CF2E7A), (0xE8CF2E7B,), (0x119F47B3,)),
        stones=(0x9F1BD60E, 0x5BB1115E, 0x21EF5BEE, 0x1946CD8E, 0x5D936A9E, 0xE42BA2FE), doodads=False),
}
GOODS = {"coal": 0x7068DCD3, "iron": 0xEC5020BE, "gold": 0x4F41C633, "stone": 0x55E952D3, "fish": 0x4012E5A3}
GOOD_NAMES = {v: k for k, v in GOODS.items()}
# non-blocking ground doodads (grass tufts, flowers), weights = counts in shipped meadow maps
DOODAD_TYPES = ((0x0FA1AFEA, 367), (0x0FA1AFF0, 253), (0x0FA1AFEB, 228), (0x0FA1AFF1, 167), (0xACADEFF1, 115), (0x0FA1AFE7, 61), (0x89F5AE33, 60))
TREE_NAMES = {0x732D0E73: "FirA", 0xE6CF0E73: "FirB", 0x119F47B3: "BroadLeafA", 0xE6CF21D3: "BroadLeafB", 0xADEF44C3: "BroadLeafC",
              0x7E99CE73: "BirchA", 0x063287B3: "BirchB", 0x489CCB83: "BirchC"}
STATS_PATTERN_NAMES = {0xBABEB00B: "seaground", 0xBADEB00D: "sand", 0xDEADBEEF: "rock big", 0xBFE4E8E3: "meadow", 0x4545FAC5: "meadow leaf",
                       0x4545FAC4: "leaf", 0x4545FAC2: "earth", 0x4545FAC6: "meadow dark small", 0x4545FAC1: "meadow yellow flowers",
                       0x4545FAC3: "meadow bright", 0x4545FAC7: "meadow red flowers", 0xCAFECAFF: "(RES) rocky earth",
                       0xCAFECB02: "(RES) rocky earth big", 0xD00FAFFE: "rock", 0xCAFECAFE: "rock small", 0xCAFECB04: "(0xcafecb04)", 0x0FADE0FF: "snow"}


# --- deterministic primitives ---------------------------------------------------------------------------------------------------------------
def mix64(z):
    z = (z + 0x9E3779B97F4A7C15) & M64
    z = ((z ^ (z >> 30)) * 0xBF58476D1CE4E5B9) & M64
    z = ((z ^ (z >> 27)) * 0x94D049BB133111EB) & M64
    return z ^ (z >> 31)


def hsh(seed, a, b=0):
    return mix64(mix64((seed ^ (a & M64)) & M64) ^ ((b * 0x2545F4914F6CDD1D) & M64))


STAGES = {"terrain": 1, "detail": 2, "blobs": 3, "patterns": 4, "ore": 5, "orenoise": 6, "fish": 7, "trees": 8, "treezone": 9, "treespecies": 10,
          "stones": 11, "doodads": 12, "doodadzone": 13, "jitter": 14, "guid": 15, "meadow": 16, "rock": 17, "stonezone": 18, "animals": 19, "isles": 20, "harbors": 21, "isleres": 22, "freeland": 23, "starts": 24, "balance": 25}


def stage_seed(seed, stage):
    return mix64((seed & 0xFFFFFFFF) * 0x100000001B3 + STAGES[stage] * 0x9E3779B1)


# Stable generation (ADR 0018): every stage draws from its own hashed stream; a "roll" per group re-rolls that group alone (0 = the plain seed)
ROLL_GROUPS = {"land": ("terrain", "detail", "blobs", "patterns", "meadow", "rock", "freeland", "starts"), "islands": ("isles", "isleres"), "harbors": ("harbors",), "ore": ("ore", "orenoise", "balance"),
               "forest": ("trees", "treezone", "treespecies"), "stones": ("stones", "stonezone"), "animals": ("animals",),
               "decor": ("doodads", "doodadzone", "fish", "jitter")}
STAGE_GROUP = {st: grp for grp, sts in ROLL_GROUPS.items() for st in sts}


def sseed(cfg, stage):
    s = stage_seed(cfg["seed"], stage)
    t = cfg.get("_try", 0)                       # varied land shape: the land stages are drawn again when a land does not meet the fairness tolerances
    if t and STAGE_GROUP.get(stage) == "land":
        s = mix64((s + t * 0xD1B54A32D192ED03) & M64)
    r = cfg.get("rolls", {}).get(STAGE_GROUP.get(stage, ""), 0)
    return s if not r else mix64((s + r * 0xA24BAED4963EE407) & M64)


class Rng:
    """SplitMix64 stream used only for the few sequential decisions (mountain placement)."""

    def __init__(self, seed):
        self.s = seed & M64

    def next(self):
        self.s = (self.s + 0x9E3779B97F4A7C15) & M64
        z = self.s
        z = ((z ^ (z >> 30)) * 0xBF58476D1CE4E5B9) & M64
        z = ((z ^ (z >> 27)) * 0x94D049BB133111EB) & M64
        return z ^ (z >> 31)

    def below(self, n):
        return ((self.next() >> 32) * n) >> 32

    def range(self, lo, hi):
        return lo + self.below(hi - lo + 1)


def vnoise(seed, x, y, cell):
    """Value noise 0..65535 at integer point (x, y >= 0) with lattice spacing `cell`."""
    xi, fx = x // cell, x % cell
    yi, fy = y // cell, y % cell
    tx, ty = fx * 1024 // cell, fy * 1024 // cell
    sx, sy = (tx * tx * (3072 - 2 * tx)) >> 20, (ty * ty * (3072 - 2 * ty)) >> 20
    a, b = hsh(seed, xi, yi) >> 48, hsh(seed, xi + 1, yi) >> 48
    c, d = hsh(seed, xi, yi + 1) >> 48, hsh(seed, xi + 1, yi + 1) >> 48
    top = a + (((b - a) * sx) >> 10)
    bot = c + (((d - c) * sx) >> 10)
    return top + (((bot - top) * sy) >> 10)


def fbm(seed, x, y, cell):
    """Three octaves, 0..65535."""
    return (4 * vnoise(seed, x, y, cell) + 2 * vnoise(seed + 101, x, y, max(1, cell >> 1)) + vnoise(seed + 202, x, y, max(1, cell >> 2))) // 7


# --- configuration --------------------------------------------------------------------------------------------------------------------------
def resolve(cfg):
    """Complete config: defaults < preset < explicit sliders. Returns a new dict (the canonical form that is hashed/serialised)."""
    c = dict(seed=1, size=125, players=2, terrain="standard", preset="islands", name=None, sliders={}, layout="classic", rolls={})
    c.update({k: v for k, v in cfg.items() if v is not None})
    for k in c["rolls"]:
        if k not in ROLL_GROUPS:
            raise ValueError("unknown roll group " + str(k))
    c["rolls"] = {k: int(v) & 0xFFFFFFFF for k, v in sorted(c["rolls"].items()) if int(v) & 0xFFFFFFFF}
    if c["layout"] not in LAYOUTS:
        raise ValueError("unknown layout " + str(c["layout"]))
    if c["preset"] not in PRESETS:
        raise ValueError("unknown preset " + str(c["preset"]))
    if c["terrain"] not in FAMILIES:
        raise ValueError("unknown terrain " + str(c["terrain"]))
    if c["players"] not in (2, 3, 4, 5, 6):
        raise ValueError("players must be 2 to 6")
    if c["size"] < MIN_SIZE.get(c["players"], 81):
        raise ValueError(f"{c['players']} players need a size of at least {MIN_SIZE[c['players']]}")
    if not (81 <= c["size"] <= 255) or c["size"] % 2 == 0:
        raise ValueError("size must be odd, 81..255")
    if c["layout"] == "seafaring":
        if c["players"] not in SEA_MIN_SIZE:
            raise ValueError("seafaring is available for 2 and 4 players")
        if c["size"] < SEA_MIN_SIZE[c["players"]]:
            raise ValueError(f"seafaring with {c['players']} players needs a size of at least {SEA_MIN_SIZE[c['players']]} (room for the sea between the lands)")
    sl = dict(SLIDER_DEFAULTS)
    sl.update(PRESETS[c["preset"]])
    sl.update(c.get("sliders") or {})
    for k, v in sl.items():
        if k not in SLIDER_DEFAULTS:
            raise ValueError("unknown slider " + k)
        sl[k] = max(0, min(100, int(v)))
    c["sliders"] = sl
    c["seed"] = int(c["seed"]) & 0xFFFFFFFF
    if not c["name"]:
        c["name"] = f"s2gen_{c['preset']}_{c['seed']}" if c["layout"] == "classic" else f"s2gen_{c['layout']}_{c['preset']}_{c['seed']}"
    return c


class Geo:
    """Geometry, symmetry group and start positions for one config."""

    def __init__(self, size, players):
        self.W = self.H = size
        self.N = size * size
        self.EW = 4 * size + 1
        self.C = 2 * (size - 1)
        self.players = players
        s = size
        if players == 2:
            self.starts = [(28 * s // 125, (s // 2) & ~1)]
            self.starts.append(self.P(*self.starts[0]))
        else:
            p1 = (30 * s // 125, 30 * s // 125)
            self.starts = [p1, self.mx(*p1), self.my(*p1), self.P(*p1)]

    def mx(self, x, y):
        return self.W - 1 - x - (y & 1), y

    def my(self, x, y):
        return x, self.H - 1 - y

    def P(self, x, y):
        return self.W - 1 - x - (y & 1), self.H - 1 - y

    def images(self, x, y):
        """Images under the group elements in the order of the players' starts."""
        return [(x, y), self.P(x, y)] if self.players == 2 else [(x, y), self.mx(x, y), self.my(x, y), self.P(x, y)]

    free = False        # free layout (algorithm v11, docs/rules/free-layout.md): no node is a copy of another, the players' access is balanced instead

    def sym_orbit(self, x, y):
        pts = {(x, y), self.P(x, y)}
        if self.players == 4:
            pts |= {self.mx(x, y), self.my(x, y)}
        return sorted((p for p in pts if 0 <= p[0] < self.W and 0 <= p[1] < self.H), key=lambda p: (p[1], p[0]))

    def orbit(self, x, y):
        return [(x, y)] if self.free else self.sym_orbit(x, y)

    def canon(self, x, y):
        return (x, y) if self.free else self.sym_orbit(x, y)[0]

    def rep(self, x, y):
        """Nodes that receive a copy of what is placed on (x, y): the symmetry images, or only the node itself in free mode."""
        return [(x, y)] if self.free else self.images(x, y)

    def canon_fine(self, X, Y):
        C = self.C
        # the elevation grid has 4 extra rows/columns beyond 2C (4w+1 points): their mirror images would be negative, so they are clamped to 0
        if self.players == 2:
            return (max(0, 2 * C - X), max(0, 2 * C - Y)) if (Y, X) > (C, C) else (X, Y)
        return max(0, min(X, 2 * C - X)), max(0, min(Y, 2 * C - Y))

    def fine_images(self, X, Y):
        C = self.C
        pts = {(X, Y), (2 * C - X, 2 * C - Y)}
        if self.players == 4:
            pts |= {(2 * C - X, Y), (X, 2 * C - Y)}
        return sorted(pts)


# --- rotational layouts: 3, 5 and 6 players (decision 0012) ---------------------------------------------------------------------------------
# The 60-degree rotation (q, r) -> (-r, q + r) of the axial coordinates q = x - (y - (y & 1)) // 2, r = y is an exact, order-6 automorphism of the game's
# node lattice (checked in the self-test). 3 players use C3, 5 and 6 players use C6 (5 players: the sixth sector stays unoccupied). Fine-grid points
# do NOT map onto fine-grid points, so the elevation is defined per node and interpolated barycentrically (equivariant). Coordinates relative to the
# centre node are kept in eighths of a node (Q = 8 dq, R = 8 dr); N = Q^2 + QR + R^2 is the rotation-invariant squared distance.
NOISE_OFF = 1 << 15


def rot_rel(k, Q, R):
    for _ in range(k % 6):
        Q, R = -R, Q + R
    return Q, R


def to_axial(x, y):
    return x - (y - (y & 1)) // 2, y


def from_axial(q, r):
    return q + (r - (r & 1)) // 2, r


class RotGeo:
    rot = True

    def __init__(self, size, players):
        self.W = self.H = size
        self.N = size * size
        self.EW = 4 * size + 1
        self.players = players
        self.ks = (0, 2, 4) if players == 3 else (0, 1, 2, 3, 4, 5)       # group elements
        self.cx = self.cy = (size - 1) // 2
        self.qc, self.rc = to_axial(self.cx, self.cy)
        self.rho8 = (size - 1) * 3464 // 1000                              # inscribed circle in eighths of a node
        self.rho_land = (size - 1) * 433 // 1000 - 4                       # land radius in nodes
        self.Rs = self.rho_land * 62 // 100                                # start radius in nodes
        starts = []
        for k in ((0, 2, 4) if players == 3 else range(players)):
            starts.append(self.image(self.cx + self.Rs, self.cy, k))
        self.starts = starts
        # all group images of the start: with 5 players the sixth sector is an unoccupied neutral base (flat, tree-free) so that every sector is identical
        self.sym_starts = [self.image(self.cx + self.Rs, self.cy, k) for k in self.ks]
        self.sep = min(hex_dist(a, b) for i, a in enumerate(starts) for b in starts[i + 1:])
        self.radius = max(10, min(20 * size // 125, self.sep * 55 // 100))
        self.canon_tab = []
        for y in range(size):
            for x in range(size):
                self.canon_tab.append(self.orbit(x, y)[0])

    free = False

    def rep(self, x, y):
        return self.images(x, y)

    def image(self, x, y, k):
        q, r = to_axial(x, y)
        a, b = rot_rel(k, q - self.qc, r - self.rc)
        return from_axial(self.qc + a, self.rc + b)

    def images(self, x, y):
        return [self.image(x, y, k) for k in self.ks]

    def orbit(self, x, y):
        pts = set()
        for k in self.ks:
            p = self.image(x, y, k)
            if 0 <= p[0] < self.W and 0 <= p[1] < self.H:
                pts.add(p)
        return sorted(pts, key=lambda p: (p[1], p[0]))

    def canon(self, x, y):
        return self.canon_tab[y * self.W + x]

    def rel8(self, x, y):
        q, r = to_axial(x, y)
        return 8 * (q - self.qc), 8 * (r - self.rc)


def sfbm(seed, Q, R, cell, ks):
    t = 0
    for k in ks:
        a, b = rot_rel(k, Q, R)
        t += fbm(seed, a + NOISE_OFF, b + NOISE_OFF, cell)
    return t // len(ks)


# --- mountain sliders (algorithm v12, docs/rules/mountains.md) ------------------------------------------------------------------------------------
MT_CAP = 2400            # the base terrain never reaches rock height by itself (rock starts at 3600): without a mountain there is no rock


def cap_base(h):
    """Soft cap of the base terrain (land value + detail) below the rock height: only a mountain makes rock."""
    return h if h <= MT_CAP else MT_CAP + (h - MT_CAP) // 8


def mt_chains(sl, rng, boost=100):
    """Number of mountain chains per start (Mountains slider, 0-10); boost (percent) for makers whose spacing rules reject many chains."""
    return (sl["mountains"] * 10 * boost // 100 + rng.below(100)) // 100


def mt_rad10(sl, rng):
    """Hump radius in tenths of a node (Mountain size slider): single-hump rock regions of about 10 nodes (size 0) to 350 nodes (size 100)."""
    return rng.range(30 + sl["mountain_size"] * 45 // 100, 50 + sl["mountain_size"] * 80 // 100) * (100 + 30 * sl["mountain_size"] // 100) // 100


def mt_step(rad10):
    return max(3, rad10 // 6)


def mt_sep(r1, r2):
    """Smallest distance (nodes) between two mountain chains: their humps do not merge into one region."""
    return (r1 + r2) // 10 + 4


def make_blobs_rot(cfg, g):
    """Mountains of the canonical sector around start 1; returns (blobs, central) with blobs = [(Q8, R8, rad8, height, bx, by, rad10)]."""
    sl, seed = cfg["sliders"], cfg["seed"]
    rng = Rng(sseed(cfg, "blobs"))
    n = mt_chains(sl, rng)
    sp = max(70, min(150, g.sep * 100 // 68))
    D = 30 * sp // 100 + 1
    p0 = g.starts[0]
    q0, r0 = to_axial(*p0)
    out, tries = [], 0
    while len(out) < n and tries < 400:
        tries += 1
        dq, dr = rng.range(-D, D), rng.range(-D, D)
        N = dq * dq + dq * dr + dr * dr
        if N * 10000 < (17 * sp) ** 2 or N * 10000 > (30 * sp) ** 2:
            continue
        rad10 = mt_rad10(sl, rng) * sp // 100
        aq, ar = q0 + dq, r0 + dr
        bx, by = from_axial(aq, ar)
        rq, rr = aq - g.qc, ar - g.rc
        if not (0 <= bx < g.W and 0 <= by < g.H):
            continue
        if isqrt(8 * 8 * (rq * rq + rq * rr + rr * rr)) > g.rho8 * 80 // 100 - 32:
            continue
        own = dq * dq + dq * dr + dr * dr
        bad = False
        for s2 in g.sym_starts[1:]:
            a2, b2 = to_axial(*s2)
            eq, er = aq - a2, ar - b2
            if eq * eq + eq * er + er * er <= own:
                bad = True
        for k in g.ks:
            iq, ir = rot_rel(k, rq, rr)
            for oi, o in enumerate([None] + out):
                if o is None and k == 0:
                    continue
                oq, orr = (rq, rr) if o is None else (o[0] // 8, o[1] // 8)
                eq, er = iq - oq, ir - orr
                if eq * eq + eq * er + er * er < (mt_sep(rad10, rad10 if o is None else o[6]) * sp // 100) ** 2:
                    bad = True
        if bad:
            continue
        out.append((8 * rq, 8 * rr, rad10 * 16 // 10, 4800 + 40 * sl["mountain_size"], bx, by, rad10, aq, ar))
    central = None
    if sl["ore_central"] >= 10:
        rad10 = min((60 + sl["ore_central"]) * sp // 100, g.Rs * 4)
        central = (0, 0, rad10 * 16 // 10, 6500, g.cx, g.cy, rad10, g.qc, g.rc)
    return [b[:7] + (b[7], b[8]) for b in out], central


def limit_slope_nodes(z, NW, NH, M, limit=900, floor=-400):
    c = [max(v, floor) for v in z]
    heap = [(v, i) for i, v in enumerate(c)]
    heapq.heapify(heap)
    while heap:
        v, i = heapq.heappop(heap)
        if v > c[i]:
            continue
        xx, yy = i % NW, i // NW
        y = yy - M
        o = y & 1
        nv = v + limit
        for a, b in ((xx + 1, yy), (xx - 1, yy), (xx + o, yy - 1), (xx - 1 + o, yy - 1), (xx + o, yy + 1), (xx - 1 + o, yy + 1)):
            if 0 <= a < NW and 0 <= b < NH:
                j = b * NW + a
                if c[j] > nv:
                    c[j] = nv
                    heapq.heappush(heap, (nv, j))
    return [min(h, cv) if h >= floor else h for h, cv in zip(z, c)]


def build_elevation_rot(cfg, g, blobs, central):
    sl, seed = cfg["sliders"], cfg["seed"]
    W, H, EW, M = g.W, g.H, g.EW, 2
    NW, NH = W + 2 * M, H + 2 * M
    ts, ds = sseed(cfg, "terrain"), sseed(cfg, "detail")
    ks = g.ks if g.players == 3 else (0, 1, 2, 3, 4, 5)
    rx8 = g.rho8 * (9200 - 22 * sl["water"]) // 10000
    base = (4900 - 6 * sl["water"]) * 5 // 10
    coast_amp = 3000 + 4 * sl["water"]
    detail_amp = 600 + 24 * sl["ruggedness"]
    images = []
    for b in blobs:
        for k in g.ks:
            Q, R = rot_rel(k, b[0], b[1])
            images.append((Q, R, b[2], b[3]))
    if central is not None:
        images.append((0, 0, central[2], central[3]))
    starts8 = [g.rel8(*s) for s in g.sym_starts]
    z = [0] * (NW * NH)
    for yy in range(NH):
        y = yy - M
        for xx in range(NW):
            x = xx - M
            q, r = to_axial(x, y)
            Q, R = 8 * (q - g.qc), 8 * (r - g.rc)
            N = Q * Q + Q * R + R * R
            d8 = isqrt(N)
            rr = d8 * 1024 // rx8
            h = base * (1048 - rr) // 1024 + coast_amp * (sfbm(ts, Q, R, 168, ks) - 32768) // 65536
            if h > 0:
                h += detail_amp * (sfbm(ds, Q, R, 112, ks) - 32768) // 65536
            h = cap_base(h)
            mod = None
            for bq, br, rad, hgt in images:
                d2 = (Q - bq) ** 2 + (Q - bq) * (R - br) + (R - br) ** 2
                R2 = rad * rad
                if d2 < R2:
                    if mod is None:
                        mod = 768 + 512 * sfbm(ds + 13, Q, R, 40, ks) // 65536
                    t = (R2 - d2) * 1024 // R2
                    f = ((t * t >> 10) * t) >> 10
                    h += hgt * f * mod // (1024 * 1024)
            h = min(h, 75 * (g.rho8 - 32 - d8))
            h = max(h, -9000)
            for sq, sr in starts8:
                dd = isqrt((Q - sq) ** 2 + (Q - sq) * (R - sr) + (R - sr) ** 2)
                if dd < 112:
                    t = 1024 if dd < 60 else 1024 - (dd - 60) * 1024 // 52
                    t = (t * t * (3072 - 2 * t)) >> 20
                    h = (h * (1024 - t) + 1500 * t) // 1024
            z[yy * NW + xx] = h
    z = limit_slope_nodes(z, NW, NH, M)
    elev = [0] * (EW * EW)
    for Y in range(EW):
        r0, fr = Y // 4, (Y % 4) * 2
        for X in range(EW):
            Q = 2 * X - Y
            q0 = Q // 8
            fq = Q - 8 * q0
            if fq + fr <= 8:
                ps = ((q0, r0, 8 - fq - fr), (q0 + 1, r0, fq), (q0, r0 + 1, fr))
            else:
                ps = ((q0 + 1, r0 + 1, fq + fr - 8), (q0 + 1, r0, 8 - fr), (q0, r0 + 1, 8 - fq))
            acc = 0
            for a, b, w in ps:
                if w:
                    nx, ny = from_axial(a, b)
                    acc += w * z[(ny + M) * NW + nx + M]
            elev[Y * EW + X] = (acc + 4) // 8
    return elev


# --- layout engine (decision 0013): node-level shape potential for every player count -------------------------------------------------------
def eis(a, b):
    return a * a + a * b + b * b


LAYOUT_SLOPE = 550       # node-to-node height limit of the layout engine; the editor demotes sites whose radius-2 neighbourhood differs by ~2400+ (E-APP-6)
DIRS6 = ((1, 0), (1, -1), (0, -1), (-1, 0), (-1, 1), (0, 1))


def blob_images(g, x, y):
    """All images of a node under the symmetry group (rotation images may lie outside the array)."""
    if getattr(g, "rot", False):
        return [g.image(x, y, k) for k in g.ks]
    pts = {(x, y), g.P(x, y)}
    if g.players == 4:
        pts |= {g.mx(x, y), g.my(x, y)}
    return sorted(pts)


class LayoutCtx:
    def __init__(self, cfg, g):
        self.cfg, self.g = cfg, g
        self.lstarts = g.sym_starts if getattr(g, "rot", False) else g.starts
        self.sep = min(hex_dist(a, b) for i, a in enumerate(self.lstarts) for b in self.lstarts[i + 1:])
        self.cx = self.cy = (g.W - 1) // 2
        self.cset = blob_images(g, self.cx, self.cy)
        self.nmax = (g.W - 1) // 2 - 3
        self.rot = getattr(g, "rot", False)
        if not self.rot:
            g.eis = True
        self.dsc = min(hex_dist(self.lstarts[0], c) for c in self.cset)

    def rn(self, x, y):
        g = self.g
        if self.rot:
            return min(hex_dist((x, y), (self.cx, self.cy)) * 1024 // self.nmax, 4096)
        X, Y = fine_of(x, y)
        a, b = abs(X - g.C) * 1024 // g.C, abs(Y - g.C) * 1024 // g.C
        hi, lo = max(a, b), min(a, b)
        return hi + (3 * lo * lo) // (8 * max(1, hi))

    def edge(self, x, y):
        X, Y = fine_of(x, y)
        g = self.g
        return min(X, 4 * (g.W - 1) - X, Y, 4 * (g.H - 1) - Y)

    def noise(self, seed, x, y, cell):
        g = self.g
        if self.rot:
            Q, R = g.rel8(x, y)
            return sfbm(seed, Q, R, cell * 8, g.ks)
        cx, cy = g.canon(x, y)
        X, Y = fine_of(cx, cy)
        return fbm(seed, X, Y, cell * 4)


def make_blobs_layout(cfg, g, ctx):
    """Mountain chains of the canonical sector around start 1: returns (blobs, central) in the 9-tuple form of make_blobs_rot
    (0, 0, rad8, height, bx, by, rad10, aq, ar); rad8 == 0 marks an ore-only region."""
    sl, seed = cfg["sliders"], cfg["seed"]
    rng = Rng(sseed(cfg, "blobs"))
    legacy = cfg["layout"] == "seafaring"        # the home mountains of the Seafaring layout keep the v11 count, radii and spacing (they shape the home land)
    n = (sl["mountains"] * 5 + rng.below(100)) // 100 if legacy else mt_chains(sl, rng)
    if cfg["layout"] == "walls":
        n //= 2
    sp = max(70, min(150, ctx.sep * 100 // 68))
    D = 30 * sp // 100 + 1
    p0 = g.starts[0]
    q0, r0 = to_axial(*p0)
    ax = [to_axial(*s2) for s2 in ctx.lstarts]
    out, chains, tries = [], [], 0

    def ok(aq, ar, own_chain, rad10):
        bx, by = from_axial(aq, ar)
        if not (0 <= bx < g.W and 0 <= by < g.H) or ctx.rn(bx, by) > 900:
            return False
        own = eis(aq - q0, ar - r0)
        for (a2, b2) in ax[1:]:
            if eis(aq - a2, ar - b2) <= own:
                return False
        for (iq, ir) in [to_axial(*p) for p in blob_images(g, bx, by)]:
            if (iq, ir) != (aq, ar) and eis(iq - aq, ir - ar) < ((14 if legacy else mt_sep(rad10, rad10)) * sp // 100) ** 2:
                return False
        for k, o in enumerate(out):
            if chains[k] == own_chain:
                continue
            for (oq, orr) in [to_axial(*p) for p in blob_images(g, o[4], o[5])]:
                if eis(aq - oq, ar - orr) < ((14 if legacy else mt_sep(rad10, o[6])) * sp // 100) ** 2:
                    return False
        return True

    chain_id = 0
    while chain_id < n and tries < 400:
        tries += 1
        dq, dr = rng.range(-D, D), rng.range(-D, D)
        N = eis(dq, dr)
        rad10 = (rng.range(50 + sl["mountain_size"] * 3 // 10, 80 + sl["mountain_size"] * 5 // 10) if legacy else mt_rad10(sl, rng)) * sp // 100
        clen, dk = 1 + rng.below(3), rng.below(6)
        if N * 10000 < (17 * sp) ** 2 or N * 10000 > (30 * sp) ** 2:
            continue
        step = max(3, rad10 // 10) if legacy else mt_step(rad10)
        added = 0
        for j in range(clen):
            aq, ar = q0 + dq + DIRS6[dk][0] * step * j, r0 + dr + DIRS6[dk][1] * step * j
            if not ok(aq, ar, chain_id, rad10):
                break
            bx, by = from_axial(aq, ar)
            out.append((0, 0, rad10 * 16 // 10, 4800 + 40 * sl["mountain_size"], bx, by, rad10, aq, ar))
            chains.append(chain_id)
            added += 1
        if added:
            chain_id += 1
    central = None
    if sl["ore_central"] >= 10:
        rad10 = min((60 + sl["ore_central"]) * sp // 100, max(30, ctx.dsc * 4))
        central = (0, 0, rad10 * 16 // 10, 6500, g.cx if ctx.rot else ctx.cx, g.cy if ctx.rot else ctx.cy, rad10, 0, 0)
    if cfg["layout"] == "walls":
        s0 = ctx.lstarts[0]
        for s2 in ctx.lstarts[1:]:
            if hex_dist(s0, s2) <= ctx.sep * 115 // 100:
                (a1, b1), (a2, b2) = to_axial(*s0), to_axial(*s2)
                bx, by = from_axial((a1 + a2) // 2, (b1 + b2) // 2)
                out.append((0, 0, 0, 0, bx, by, max(40, ctx.sep * 3 - 40), 0, 0))
    return out, central


def lift_nodes(z, NW, NH, M, limit):
    """Two-sided slope limit: lift the sea floor to the cone envelope max_q(h_q - limit * dist), so no steep drop-off lies within two nodes of buildable land.
    After limit_slope_nodes the envelope only ever lifts nodes below -400, i.e. water stays water."""
    c = list(z)
    heap = [(-v, i) for i, v in enumerate(c)]
    heapq.heapify(heap)
    while heap:
        v, i = heapq.heappop(heap)
        v = -v
        if v < c[i]:
            continue
        xx, yy = i % NW, i // NW
        o = (yy - M) & 1
        nv = v - limit
        for a, b in ((xx + 1, yy), (xx - 1, yy), (xx + o, yy - 1), (xx - 1 + o, yy - 1), (xx + o, yy + 1), (xx - 1 + o, yy + 1)):
            if 0 <= a < NW and 0 <= b < NH:
                j = b * NW + a
                if c[j] < nv:
                    c[j] = nv
                    heapq.heappush(heap, (-nv, j))
    return c


def build_elevation_layout(cfg, g, ctx, blobs, central):
    sl, seed, layout = cfg["sliders"], cfg["seed"], cfg["layout"]
    W, H, EW, M = g.W, g.H, g.EW, 2
    NW, NH = W + 2 * M, H + 2 * M
    ts, ds = sseed(cfg, "terrain"), sseed(cfg, "detail")
    base = (4900 - 6 * sl["water"]) * 5 // 10
    detail_amp = 600 + 24 * sl["ruggedness"]
    A = 100 + 6 * sl["coast"] + (150 if layout == "ragged" else 0)
    if ctx.rot:
        A *= 2                                   # averaging the noise over 3 or 6 rotations flattens it
    s0 = 993 - 36 * sl["water"] // 10
    images = []
    for b in blobs:
        if b[2] == 0:
            continue
        for (ix, iy) in blob_images(g, b[4], b[5]):
            iq, ir = to_axial(ix, iy)
            images.append((iq, ir, b[2], b[3]))
    if central is not None:
        for (ix, iy) in ctx.cset:
            iq, ir = to_axial(ix, iy)
            images.append((iq, ir, central[2], central[3]))
    st = [(to_axial(*s2), s2) for s2 in ctx.lstarts]
    sep, clear = ctx.sep, clear_radius(sl)
    cw = 2 + sl["channels"] // 25
    fw = 1 + sl["fords"] // 8
    rh = max(clear + 3, sep * (34 + sl["islands"] // 10) // 100)
    rc = max(8, sep * 25 // 100)
    rl = sep * sl["lakes"] // 300 if sl["ore_central"] < 10 else 0
    isl = []
    if layout == "seafaring":
        pcts = (18,) if sl["harbor_dist"] <= 20 else (32, 27, 22, 18)
        # the home land shrinks until the neutral islands fit - decided with the DEFAULT island sliders, so the island sliders never reshape the home land
        # (stable generation); only if the requested islands do not fit even then does the land shrink further
        refcfg = dict(cfg, sliders=dict(sl, islands=50, island_size=50, sea_width=50))
        k0 = len(pcts) - 1
        for k, pct in enumerate(pcts):
            rh = max(SEA_HOME_FLOOR, sep * pct // 100)
            if len(sea_islands(refcfg, g, ctx, rh, rc, sea_gap(refcfg["sliders"]))) >= 2 * len(g.images(0, 0)) or k == len(pcts) - 1:
                k0 = k
                break
        for k, pct in enumerate(pcts[k0:]):
            rh = max(SEA_HOME_FLOOR, sep * pct // 100)
            isl = sea_islands(cfg, g, ctx, rh, rc, sea_gap(sl))
            if len(isl) >= 2 * len(g.images(0, 0)) or k0 + k == len(pcts) - 1:
                break
    ctx.island_blobs = []                            # ore regions of the neutral islands' mountains (see island_mountain)
    isl_images = []
    for ix, iy, irad in isl:
        rad10 = island_mountain(irad)
        iq, ir0 = to_axial(ix, iy)
        isl_images.append((iq, ir0, rad10 * 16 // 10, ISLE_HGT))
        ctx.island_blobs.append((0, 0, 0, 0, ix, iy, rad10, iq, ir0))

    def field(isl, only_isl):
        z = [-9000] * (NW * NH)                      # virtual margin nodes: the deepest sea, so they lift nothing (the margin is not mirror-symmetric)
        for yy in range(M, NH - M):
            y = yy - M
            for xx in range(M, NW - M):
                x = xx - M
                rn = ctx.rn(x, y)
                edge = ctx.edge(x, y)
                if rn > 1024 and ctx.rot:
                    z[yy * NW + xx] = -2500
                    continue
                w1 = ctx.noise(ts, x, y, 24) - 32768
                w2 = ctx.noise(ts + 1, x, y, 9) - 32768
                w0 = ctx.noise(ts + 6, x, y, 48) - 32768
                if only_isl:                         # the neutral islands as a field of their own (stable generation: they never touch the home land)
                    warp = (A * w1) // 32768
                    u = min([hex_dist((x, y), (ix, iy)) * 1024 // ir for ix, iy, ir in isl] or [1 << 20])
                    S = 1000 - u - warp if u < 1600 else -1000
                    h = base * S // 1024
                    if h > 0:
                        h += detail_amp * (ctx.noise(ds, x, y, 14) - 32768) // 65536
                    h = cap_base(h)
                    q, r = to_axial(x, y)
                    mod = None
                    for iq, ir0, rad8, hgt in isl_images:    # the island's own mountain
                        d2e = 64 * eis(q - iq, r - ir0)
                        R2 = rad8 * rad8
                        if d2e < R2:
                            if mod is None:
                                mod = 768 + 512 * ctx.noise(ds + 13, x, y, 5) // 65536
                            t = (R2 - d2e) * 1024 // R2
                            f = ((t * t >> 10) * t) >> 10
                            h += hgt * f * mod // (1024 * 1024)
                    z[yy * NW + xx] = max(h, -9000)
                    continue
                rnw = rn + (A * w1) // 32768 + (A * 3 // 4 * w0) // 32768 + (A // 3 * w2) // 32768
                S = s0 - rnw * (1045 if ctx.rot else 900) // 1024
                if not ctx.rot:
                    S -= max(0, 48 - edge) * 30
                d = sorted((hex_dist((x, y), s2), k) for k, s2 in enumerate(ctx.lstarts))
                d1, d2 = d[0][0], (d[1][0] if len(d) > 1 else d[0][0])
                dc = min(hex_dist((x, y), c) for c in ctx.cset)
                ridge = 0
                if layout in ("ragged", "river", "lakes", "walls"):
                    bw = max(0, min(1024, (rn - 300) * 1024 // 300))
                    b = ctx.noise(ts + 2, x, y, 12) - 32768
                    if b > 20000:
                        S -= (b - 20000) * sl["coast"] // (60 if layout == "ragged" else 90) * bw // 1024
                if layout in ("river", "walls"):
                    c = d2 - d1 + (ctx.noise(ts + 7, x, y, 14) - 32768) * (14 + sl["channels"] // 4) // 32768
                    d12 = hex_dist(ctx.lstarts[d[0][1]], ctx.lstarts[d[1][1]]) if len(d) > 1 else 0
                    ford = (d1 + d2 - d12 <= fw) or ctx.noise(ts + 3, x, y, 6) > 64500 - sl["fords"] * 60
                    if layout == "river" and c < cw and not ford:
                        S -= 4096
                    if layout == "walls":
                        rw = 4 + sl["mountains"] // 12
                        pw = 1 + sl["fords"] // 25
                        if c < rw and d1 + d2 - d12 > pw:
                            ridge = (rw - c) * 1024 // rw
                elif layout in ("archipelago", "seafaring"):
                    warp = (A * w1) // 32768
                    S_home = 1000 - (d1 * 1024 // rh) - warp
                    S_c = 1000 - (dc * 1024 // rc) - warp
                    if layout == "seafaring":
                        u = min([hex_dist((x, y), (ix, iy)) * 1024 // ir for ix, iy, ir in isl] or [1 << 20])
                        S_i = 1000 - u - warp if u < 1600 else -1000
                    else:
                        b3 = ctx.noise(ts + 4, x, y, 7) - 32768
                        thr = 30000 - sl["islands"] * 200
                        S_i = ((b3 - thr) * 1000 // (32768 - thr)) if b3 > thr else -1000
                    S_b = -1000
                    if d1 + dc - ctx.dsc <= max(0, sl["fords"] // 12):
                        S_b = 600
                    S = max(S_home, S_c, S_i, S_b)
                    if not ctx.rot:
                        S -= max(0, 48 - edge) * 30
                elif layout == "lakes":
                    if rl and dc < rl + (w2 * 6) // 32768:
                        S -= 4096
                    b4 = ctx.noise(ts + 5, x, y, 8)
                    if b4 > 53000 - sl["lakes"] * 100 and d1 > clear + 5 and dc > rl + 2:
                        S -= 4096
                h = base * S // 1024
                if h > 0:
                    h += detail_amp * (ctx.noise(ds, x, y, 14) - 32768) // 65536
                h = cap_base(h)
                q, r = to_axial(x, y)
                mod = None
                for iq, ir, rad10_8, hgt in images:
                    d2e = 64 * eis(q - iq, r - ir)
                    R2 = rad10_8 * rad10_8
                    if d2e < R2:
                        if mod is None:
                            mod = 768 + 512 * ctx.noise(ds + 13, x, y, 5) // 65536
                        t = (R2 - d2e) * 1024 // R2
                        f = ((t * t >> 10) * t) >> 10
                        h += hgt * f * mod // (1024 * 1024)
                if ridge and h > 0:
                    h += (3800 + 40 * sl["mountain_size"]) * ridge // 1024
                for (sq, sr), _ in st:
                    dd = isqrt(64 * eis(q - sq, r - sr))
                    if dd < 112:
                        t = 1024 if dd < 60 else 1024 - (dd - 60) * 1024 // 52
                        t = (t * t * (3072 - 2 * t)) >> 20
                        h = (h * (1024 - t) + 1500 * t) // 1024
                z[yy * NW + xx] = max(h, -9000)
        lim = 2 * LAYOUT_SLOPE if only_isl else LAYOUT_SLOPE        # the mountain of a small island needs steeper flanks than the home land's gentle slopes
        return lift_nodes(limit_slope_nodes(z, NW, NH, M, lim), NW, NH, M, lim)
    if layout == "seafaring":
        z = field([], False)
        zi = field(isl, True)
        z = [max(a, b) for a, b in zip(z, zi)]
        z = sea_flood(g, ctx, z, NW, M, sea_gap(sl))
        return sea_deepen(g, nodes_to_fine(z, g, M, NW))
    z = field(isl, False)
    return nodes_to_fine(z, g, M, NW)


def nodes_to_fine(z, g, M, NW):
    EW = g.EW
    elev = [0] * (EW * EW)
    for Y in range(EW):
        r0, fr = Y // 4, (Y % 4) * 2
        for X in range(EW):
            Q = 2 * X - Y
            q0 = Q // 8
            fq = Q - 8 * q0
            if fq + fr <= 8:
                ps = ((q0, r0, 8 - fq - fr), (q0 + 1, r0, fq), (q0, r0 + 1, fr))
            else:
                ps = ((q0 + 1, r0 + 1, fq + fr - 8), (q0 + 1, r0, 8 - fr), (q0, r0 + 1, 8 - fq))
            acc = 0
            for a, b, w in ps:
                if w:
                    nx, ny = from_axial(a, b)
                    acc += w * z[(ny + M) * NW + nx + M]
            elev[Y * EW + X] = (acc + 4) // 8
    return elev


def isqrt(n):
    return math.isqrt(n)


def fine_of(x, y):
    return 4 * x + 2 * (y & 1), 4 * y


def neighbours(x, y, w, h):
    o = y & 1
    out = []
    for a, b in ((x + 1, y), (x - 1, y), (x + o, y - 1), (x - 1 + o, y - 1), (x + o, y + 1), (x - 1 + o, y + 1)):
        if 0 <= a < w and 0 <= b < h:
            out.append((a, b))
    return out


def hex_dist(a, b):
    (ax, ay), (bx, by) = fine_of(*a), fine_of(*b)
    dy = abs(ay - by) // 4
    dx = max(0, abs(ax - bx) - 2 * dy) // 4
    return dy + dx


# --- stage: mountains (blob centres, fine coordinates) --------------------------------------------------------------------------------------
def make_blobs(cfg, g):
    """Returns (blobs, central): blobs = [(fx, fy, radius_fine, height)] for the canonical player-1 mountains; central = same tuple or None."""
    sl, seed = cfg["sliders"], cfg["seed"]
    rng = Rng(sseed(cfg, "blobs"))
    n = mt_chains(sl, rng)
    s = g.W
    p1 = g.starts[0]
    blobs = []
    tries = 0
    while len(blobs) < n and tries < 400:
        tries += 1
        dx, dy = rng.range(-30, 30), rng.range(-30, 30)
        d2 = dx * dx + dy * dy
        if d2 < 17 * 17 or d2 > 30 * 30:
            continue
        bx, by = p1[0] + dx * s // 125, p1[1] + dy * s // 125
        rad10 = mt_rad10(sl, rng) * (100 + 30 * sl["mountain_size"] // 100 if g.players == 4 else 100) // 100 * s // 125
        ymax = 110 if g.players == 2 else 54
        if not (14 * s // 125 <= bx <= 54 * s // 125 and 14 * s // 125 <= by <= ymax * s // 125):
            continue
        if any((bx - a) ** 2 + (by - b) ** 2 < (mt_sep(rad10, r2) * s // 125) ** 2 for a, b, r2 in blobs):
            continue
        blobs.append((bx, by, rad10))
    out = []
    for bx, by, rad10 in blobs:
        fx, fy = fine_of(bx, by)
        out.append((fx, fy, rad10 * 8 // 10, 4800 + 40 * sl["mountain_size"], bx, by, rad10))
    central = None
    if sl["ore_central"] >= 10:
        rad10 = (60 + sl["ore_central"]) * s // 125
        central = (g.C, g.C, rad10 * 8 // 10, 6500, g.W // 2, g.H // 2, rad10)
    return out, central


# --- stage: elevation -----------------------------------------------------------------------------------------------------------------------
def build_elevation(cfg, g, blobs, central):
    sl, seed, C, EW = cfg["sliders"], cfg["seed"], g.C, g.EW
    ts, ds = sseed(cfg, "terrain"), sseed(cfg, "detail")
    rx = C * (10100 - 18 * sl["water"]) // 10000
    ry = rx * 86 // 100 if g.players == 2 else rx
    base = (4900 - 6 * sl["water"]) * (10 if g.players == 2 else 11) // 10
    coast_amp = 3000 + 4 * sl["water"]
    detail_amp = 600 + 24 * sl["ruggedness"]
    images = []
    for fx, fy, r, hgt, *_ in blobs:
        for ix, iy in g.fine_images(fx, fy):
            images.append((ix, iy, r, hgt))
    if central is not None:
        images.append((central[0], central[1], central[2], central[3]))
    # exact duplicates (blobs on an axis) are counted once so the height does not double
    images = sorted(set(images))

    def raw(X, Y):
        u, v = abs(X - C), abs(Y - C)
        ru, rv = u * 1024 // rx, v * 1024 // ry
        r = isqrt(ru * ru + rv * rv)
        coast = fbm(ts, X, Y, 85) - 32768
        h = base * (1048 - r) // 1024 + (coast_amp * coast) // 65536
        if h > 0:
            h += (detail_amp * (fbm(ds, X, Y, 55) - 32768)) // 65536
        h = cap_base(h)
        for bx, by, rad, hgt in images:
            d2 = (X - bx) ** 2 + (Y - by) ** 2
            R2 = rad * rad
            if d2 < R2:
                t = (R2 - d2) * 1024 // R2
                f = (t * t >> 10) * t >> 10
                m = 768 + 512 * fbm(ds + 13, X, Y, 20) // 65536
                h += hgt * f * m // (1024 * 1024)
        edge = min(X, 4 * (g.W - 1) - X, Y, 4 * (g.H - 1) - Y)
        h = min(h, 150 * (edge - 16))
        return max(h, -9000)

    elev = [0] * (EW * EW)
    for Y in range(EW):
        for X in range(EW):
            cX, cY = g.canon_fine(X, Y)
            if (cX, cY) == (X, Y):
                elev[Y * EW + X] = raw(X, Y)
            else:
                elev[Y * EW + X] = elev[cY * EW + cX]
    for sx, sy in [fine_of(*p) for p in g.starts]:
        for Y in range(max(0, sy - 60), min(EW, sy + 61)):
            for X in range(max(0, sx - 60), min(EW, sx + 61)):
                d = isqrt((X - sx) ** 2 + (Y - sy) ** 2)
                if d < 56:
                    t = 1024 if d < 30 else 1024 - (d - 30) * 1024 // 26
                    t = (t * t * (3072 - 2 * t)) >> 20
                    elev[Y * EW + X] = (elev[Y * EW + X] * (1024 - t) + 1500 * t) // 1024
    return limit_slope(elev, EW)


def limit_slope(elev, EW, limit=900, floor=-400):
    c = [max(v, floor) for v in elev]
    heap = [(v, i) for i, v in enumerate(c)]
    heapq.heapify(heap)
    offs = ((4, 0), (-4, 0), (2, 4), (-2, 4), (2, -4), (-2, -4))
    while heap:
        v, i = heapq.heappop(heap)
        if v > c[i]:
            continue
        X, Y = i % EW, i // EW
        nv = v + limit
        for dx, dy in offs:
            a, b = X + dx, Y + dy
            if 0 <= a < EW and 0 <= b < EW:
                j = b * EW + a
                if c[j] > nv:
                    c[j] = nv
                    heapq.heappush(heap, (nv, j))
    return [min(h, cv) if h >= floor else h for h, cv in zip(elev, c)]


def node_z(elev, EW, x, y):
    return elev[4 * y * EW + 4 * x + 2 * (y & 1)]


# --- stage: patterns, flags, continents ------------------------------------------------------------------------------------------------------
def derive_water(elev, g):
    return [node_z(elev, g.EW, i % g.W, i // g.W) < SEA_LEVEL for i in range(g.N)]


def derive_coastal(water, g):
    out = [False] * g.N
    for y in range(g.H):
        for x in range(g.W):
            i = y * g.W + x
            if not water[i] and any(water[b * g.W + a] for a, b in neighbours(x, y, g.W, g.H)):
                out[i] = True
    return out


def build_patterns(cfg, g, elev, water, coastal):
    fam, seed = FAMILIES[cfg["terrain"]], cfg["seed"]
    ps, ms, rs = sseed(cfg, "patterns"), sseed(cfg, "meadow"), sseed(cfg, "rock")
    pat = [0] * g.N
    for y in range(g.H):
        for x in range(g.W):
            i = y * g.W + x
            cx, cy = g.canon(x, y)
            X, Y = fine_of(cx, cy)
            z = node_z(elev, g.EW, x, y)
            if water[i]:
                pat[i] = fam["sea"]
            elif z > 8400:
                pat[i] = fam["snow"]
            elif z > 4800:
                k = fbm(rs, X, Y, 20)
                pat[i] = fam["rock_high"][min(len(fam["rock_high"]) - 1, k * len(fam["rock_high"]) // 65536)]
            elif z > 3600:
                pat[i] = fam["rock_low"][1 if fbm(rs + 1, X, Y, 24) > 32768 else 0]
            elif z < 260 or coastal[i]:
                pat[i] = fam["sand"]
            else:
                k = fbm(ms, X, Y, 36)
                m = fam["meadow"]
                pat[i] = m[min(len(m) - 1, k * len(m) // 65536)] if k > 13107 else m[0]
    return pat


def pclass(p):
    return PATTERN_CLASS.get(p, "")


def flags_for(g, pat, water, coastal, elev, deposits):
    out = []
    for i in range(g.N):
        cl = pclass(pat[i])
        v = 0
        if cl in ("Snow", "Swamp", "Lava") and not water[i]:
            v |= 1
        if water[i]:
            v |= 1 << 2
        if coastal[i]:
            v |= 1 << 3
        if cl == "Rock" and not water[i]:
            v |= 1 << 4
        if i in deposits:
            v |= 1 << 7
        if cl in ("Meadow", "Earth", "Stoneground", "Harbor") and not water[i]:
            v |= 1 << 9
        if pat[i] == 0xDECADE01:
            v |= 1 << 12
        out.append(v)
    return out


def build_continents(g, water, grid):
    n, W = g.N, g.W
    ids = [0xFFFFFFFF] * n
    passable = [not (grid[i] & ((1 << 6) | 1)) for i in range(n)]
    recs, nid = [], 0
    for start in range(n):
        if not passable[start] or ids[start] != 0xFFFFFFFF:
            continue
        kind = water[start]
        stack, cells = [start], []
        ids[start] = nid
        while stack:
            i = stack.pop()
            cells.append(i)
            for a, b in neighbours(i % W, i // W, W, g.H):
                j = b * W + a
                if passable[j] and ids[j] == 0xFFFFFFFF and water[j] == kind:
                    ids[j] = nid
                    stack.append(j)
        xs, ys = [c % W for c in cells], [c // W for c in cells]
        recs.append({"id": nid, "water": kind, "tiles": len(cells), "region": (min(xs), min(ys), max(xs), max(ys)), "cells": cells, "pos": []})
        nid += 1
    for r in recs:
        adj = set()
        for i in r["cells"]:
            for a, b in neighbours(i % W, i // W, W, g.H):
                j = b * W + a
                if ids[j] != 0xFFFFFFFF and ids[j] != r["id"]:
                    adj.add(ids[j])
        r["adj"] = sorted(j for j in adj if j < r["id"])
    return ids, recs


# --- stage: content (ore, fish, trees, stones, doodads) -------------------------------------------------------------------------------------
def replicate(g, items):
    """{canonical node index: value} -> the same value on every node of its orbit."""
    out = {}
    for i, v in items.items():
        for a, b in g.orbit(i % g.W, i // g.W):
            out[b * g.W + a] = v
    return out


ORE_TYPES = ("coal", "iron", "gold", "stone")
ORE_SHARE_WEIGHTS = (53, 21, 16, 10)  # share of all ore nodes in the shipped maps (docs/rules/ore-distribution.md)
# number of ore patches of a mountain by its size (rock nodes): cumulative per cent for 1, 2, 3, 4 patches (shipped-map survey)
ORE_PATCH_COUNT = ((150, (57, 88, 100, 100)), (350, (33, 67, 90, 100)), (700, (8, 62, 91, 100)), (1 << 30, (0, 30, 80, 100)))
ORE_PATCH_SHARE = {1: (100,), 2: (100, 70), 3: (100, 75, 55), 4: (100, 80, 65, 55)}  # Voronoi weights: dominant patch first
ORE_GROUP = 4  # patches per rotation group of the shuffled slots (ore_variety)


def hex_nbrs(g, x, y):
    o = y & 1
    for nx, ny in ((x + 1, y), (x - 1, y), (x + o, y - 1), (x - 1 + o, y - 1), (x + o, y + 1), (x - 1 + o, y + 1)):
        if 0 <= nx < g.W and 0 <= ny < g.H:
            yield nx, ny


def node_components(g, nodes):
    """Hex-connected components of a node set (indices), each a list of (x, y) in scan order, components in scan order of their first node."""
    seen, comps = set(), []
    for i0 in sorted(nodes):
        if i0 in seen:
            continue
        seen.add(i0)
        stack, comp = [i0], []
        while stack:
            i = stack.pop()
            comp.append((i % g.W, i // g.W))
            for nx, ny in hex_nbrs(g, i % g.W, i // g.W):
                j = ny * g.W + nx
                if j in nodes and j not in seen:
                    seen.add(j)
                    stack.append(j)
        comp.sort(key=lambda p: (p[1], p[0]))
        comps.append(comp)
    return comps


def ore_patch_partition(g, comp, m, ns, os_, equal, central=False):
    """Splits a mountain into m coherent patches: seeds by farthest-point sampling from a hashed start, then a noise-warped, weighted Voronoi.
    equal=True makes the patches exactly equal in size (capacity-limited Voronoi; the n mod m left-over nodes get patch -1 = no ore). Returns [patch per node]."""
    sc = {p: hsh(os_ + 5, g.canon(*p)[1] * g.W + g.canon(*p)[0]) for p in comp}
    first = min(comp, key=lambda p: (sc[p], p[1], p[0]))
    seeds = [first]
    mind = {p: hex_dist(p, first) for p in comp}
    while len(seeds) < m:
        nxt = max(comp, key=lambda p: (mind[p], sc[p], -p[1], -p[0]))
        seeds.append(nxt)
        for p in comp:
            mind[p] = min(mind[p], hex_dist(p, nxt))
    wts = (100,) * m if equal else (100, 45) if central else ORE_PATCH_SHARE[m]
    pairs = []
    for n, p in enumerate(comp):
        X, Y = fine_of(*p)
        for i, sd in enumerate(seeds):
            pairs.append(((hex_dist(p, sd) * 64 + fbm(ns + 31 + i, X, Y, 24) * 384 // 65536) * 100 // wts[i], n, i))
    if not equal:
        out, best = [0] * len(comp), [None] * len(comp)
        for e, n, i in pairs:
            if best[n] is None or e < best[n]:
                best[n], out[n] = e, i
        return out
    pairs.sort()
    cap, out, cnt = len(comp) // m, [-1] * len(comp), [0] * m
    for e, n, i in pairs:
        if out[n] < 0 and cnt[i] < cap:
            out[n] = i
            cnt[i] += 1
    return out


def shuffle_ok(g, comp):
    """A mountain may rotate its ore types only if it is not mapped onto itself by the symmetry and if, for every start, all nodes of each of its images lie
    either inside or outside the fairness disc (2R around the start): then the ore totals in the discs stay exactly equal (docs/layout-design.md section 6)."""
    nodes = set(comp)
    if any(q != p and q in nodes for p in comp for q in g.images(*p)):
        return False
    cells = g.sym_starts if getattr(g, "rot", False) else g.starts
    r2 = 2 * FM.radius_for(g.W, g.starts)
    for e in range(len(g.images(*comp[0]))):
        for s in cells:
            if len({hex_dist(s, g.images(*p)[e]) <= r2 for p in comp}) > 1:
                return False
    return True


def pick_ore(cfg, g, pat, blobs, central):
    """Ore as coherent patches (decision 0014): every mountain is a hex-connected rock component split into 1-4 patches with one ore each; the first
    component of every orbit class decides, the rest follows by replication, so all players get identical patches. Returns {canonical node: good}."""
    sl, seed = cfg["sliders"], cfg["seed"]
    os_, ns = sseed(cfg, "ore"), sseed(cfg, "orenoise")
    p_ore = 350 + 6 * sl["ore"]
    mixing = sl["ore_mixing"]
    var = sl["ore_variety"]
    wts = list(ORE_SHARE_WEIGHTS)
    if not g.free:                               # the free layout has no central mountain: the balancer places the gold
        wts[2] = wts[2] * (100 - sl["ore_central"]) // 100
    regions = [(b[4], b[5], b[6], False) for b in blobs]
    if central is not None:
        regions.append((g.W // 2, g.H // 2, central[6], True))
    classes, claimed = [], set()
    for bx, by, rad10, is_central in regions:
        bq, br = to_axial(bx, by)
        r2 = (rad10 + 40) ** 2
        near = set()
        for y in range(g.H):
            for x in range(g.W):
                i = y * g.W + x
                if pclass(pat[i]) != "Rock":
                    continue
                if getattr(g, "rot", False) or getattr(g, "eis", False):
                    dq, dr = to_axial(x, y)[0] - bq, to_axial(x, y)[1] - br
                    d2 = dq * dq + dq * dr + dr * dr
                else:
                    d2 = (x - bx) ** 2 + (y - by) ** 2
                if d2 * 100 > r2:
                    continue
                cx, cy = g.canon(x, y)
                if cy * g.W + cx not in claimed:
                    near.add(i)
        for i in near:
            cx, cy = g.canon(i % g.W, i // g.W)
            claimed.add(cy * g.W + cx)
        for comp in node_components(g, near):
            if len(comp) < 6:
                continue
            key = comp[0][1] * g.W + comp[0][0]
            n = len(comp)
            draw = hsh(os_ + 7, key) % 100
            m = next(k + 1 for k, c in enumerate(next(cum for lim, cum in ORE_PATCH_COUNT if n < lim)) if draw < c)
            m = max(1, min(m, n // 12))
            if is_central:
                m = 2 if n >= 36 else 1
            shuffle = not g.free and not is_central and var > 0 and m >= 2 and hsh(os_, 900 + key) % 100 < var and shuffle_ok(g, comp)
            part = ore_patch_partition(g, comp, m, ns, os_, shuffle, is_central)
            sizes = [part.count(i) for i in range(m)]
            classes.append((key, comp, part, sizes, is_central, shuffle))
    types = {}                                   # (key, patch) -> ore name
    for key, comp, part, sizes, is_central, shuffle in classes:
        if is_central:
            order = sorted(range(len(sizes)), key=lambda i: (-sizes[i], i))
            for r, i in enumerate(order):
                types[(key, i)] = ("gold", "coal", "iron", "stone")[r % 4]
    pats = sorted(((-sz, key, i) for key, comp, part, sizes, c, sh in classes if not c for i, sz in enumerate(sizes)))
    ranked = [t for _, t in sorted(((-wts[t], t) for t in range(4) if wts[t] > 0))]
    load, used = [0] * 4, {}
    for j, (nsz, key, i) in enumerate(pats):
        size, ukey = -nsz, used.setdefault(key, set())
        if j < len(ranked):
            t = ranked[j]
        else:
            cand = [t for t in range(4) if wts[t] > 0 and t not in ukey] or [t for t in range(4) if wts[t] > 0]
            t = min(cand, key=lambda t: ((load[t] + size) * (1000 + hsh(os_ + 3, key * 8 + i) % 200 + t * 7 % 3) // wts[t], t))
        load[t] += size
        ukey.add(t)
        types[(key, i)] = ORE_TYPES[t]
    res, taken = {}, set()
    g.ore_slots = {}                             # node -> (mountain key, patch) of the nodes that take part in ore_variety
    g.ore_mountain = {}                          # mountain key -> ore name per patch
    for key, comp, part, sizes, is_central, shuffle in classes:
        quota = {}
        if shuffle:                              # exactly the same number of ore nodes in every patch: any rotation of the types keeps the totals
            g.ore_mountain[key] = [types[(key, i)] for i in range(len(sizes))]
            for i in range(len(sizes)):
                q = (sizes[i] * p_ore + 500) // 1000
                nodes = sorted((hsh(os_, g.canon(*p)[1] * g.W + g.canon(*p)[0]), p) for p, pi in zip(comp, part) if pi == i)
                quota[i] = {p for _, p in nodes[:q]}
        for (x, y), pi in zip(comp, part):
            if pi < 0:
                continue
            ci = g.canon(x, y)
            ci = ci[1] * g.W + ci[0]
            if ci in taken:
                continue
            taken.add(ci)
            if (x, y) not in quota[pi] if shuffle else hsh(os_, ci) % 1000 >= p_ore:
                continue
            name = types[(key, pi)]
            if mixing and hsh(os_ + 9, ci) % 100 < mixing:
                tt = hsh(os_ + 10, ci) % sum(ORE_SHARE_WEIGHTS)
                for t in range(4):
                    if tt < ORE_SHARE_WEIGHTS[t]:
                        name = ORE_TYPES[t]
                        break
                    tt -= ORE_SHARE_WEIGHTS[t]
            elif shuffle:
                g.ore_slots[(x, y)] = (key, pi)
            res[ci] = GOODS[name]
    return res


def apply_ore_variety(cfg, g, res):
    """Shuffled slots: the patches of a mountain (exactly equal size) pass their ore types on cyclically; the image of the mountain under group element e
    (= the mountain of player e) is shifted by e. Geometry and every mountain's totals per ore stay equal; only the arrangement differs per player."""
    for (x, y), (key, pi) in g.ore_slots.items():
        types = g.ore_mountain[key]
        for e, (a, b) in enumerate(g.images(x, y)):
            if 0 <= a < g.W and 0 <= b < g.H:
                res[b * g.W + a] = GOODS[types[(pi + e) % len(types)]]
    return res


def vary_species(cfg, g, items, kind):
    """Tree / stone species per node from the same pool (decorative: positions, counts and accessibility are untouched)."""
    var = cfg["sliders"]["ore_variety"]
    if not var:
        return items
    fam, ss = FAMILIES[cfg["terrain"]], sseed(cfg, "stones" if kind == "stone" else "treespecies")
    groups = [list(t) for t in fam["trees"]] if kind == "tree" else [list(fam["stones"])]
    out = {}
    for i, t in items.items():
        grp = next((q for q in groups if t in q), groups[0])
        out[i] = grp[hsh(ss + 11, i) % len(grp)] if hsh(ss + 13, i) % 100 < var else t
    return out


def vary_doodads(cfg, g, dood):
    var = cfg["sliders"]["ore_variety"]
    if not var or not dood:
        return dood
    ds = sseed(cfg, "doodads")
    total = sum(w for _, w in DOODAD_TYPES)
    out = []
    for i, typ in dood:
        if hsh(ds + 17, i) % 100 < var:
            t = hsh(ds + 19, i) % total
            for typ2, w in DOODAD_TYPES:
                if t < w:
                    typ = typ2
                    break
                t -= w
        out.append((i, typ))
    return out


def pick_fish(cfg, g, water):
    fs = sseed(cfg, "fish")
    p = 30 + 5 * cfg["sliders"]["fish"]
    res = {}
    for i in range(g.N):
        if not water[i]:
            continue
        x, y = i % g.W, i // g.W
        if g.canon(x, y) != (x, y):
            continue
        near = False
        for a, b in neighbours(x, y, g.W, g.H):
            if not water[b * g.W + a]:
                near = True
                break
            for c, d in neighbours(a, b, g.W, g.H):
                if not water[d * g.W + c]:
                    near = True
                    break
            if near:
                break
        if near and hsh(fs, i) % 1000 < p:
            res[i] = GOODS["fish"]
    return res


def ring_point(d, u):
    """Axial offset of the u-th node (0 <= u < 6d) of the hex ring of radius d."""
    q, r = DIRS6[4][0] * d, DIRS6[4][1] * d
    for side in range(6):
        for _ in range(d):
            if u == 0:
                return q, r
            u -= 1
            q, r = q + DIRS6[side][0], r + DIRS6[side][1]
    return q, r


def owner_of(g, x, y):
    """Free mode: index of the player whose start is nearest to the node (ties: the lower number)."""
    t = g.__dict__.get("owner_tab")
    if t is None:
        t = g.owner_tab = [min(range(len(g.starts)), key=lambda k: (hex_dist((i % g.W, i // g.W), g.starts[k]), k)) for i in range(g.N)]
    return t[y * g.W + x]


def cell_filters(g):
    """The node filters content is generated for: the canonical nodes (one pass, replicated) or, in free mode, one pass per player over his own nodes."""
    if not g.free:
        return [lambda x, y: g.canon(x, y) == (x, y)]
    return [(lambda k: lambda x, y: owner_of(g, x, y) == k)(k) for k in range(len(g.starts))]


def start_dist(g, x, y):
    return min(hex_dist((x, y), s) for s in getattr(g, "sym_starts", g.starts))


def clear_radius(sl):
    return 8 + sl["start_clear"] * 6 // 100


def dry_rot(g, water, x, y):
    """Rotational layouts: no water node within hex distance 2 (the fine cells of a footprint lie inside that hexagon, and are interpolated from its nodes)."""
    for a, b in neighbours(x, y, g.W, g.H):
        if water[b * g.W + a]:
            return False
        for c, d in neighbours(a, b, g.W, g.H):
            if water[d * g.W + c]:
                return False
    return True


def dry(g, elev, x, y):
    """True when no fine cell within 6 units of the node is under water: the editor's Validate Map checks the deposit's footprint cells (E-APP-1)."""
    fx, fy = fine_of(x, y)
    EW = g.EW
    for Y in range(max(0, fy - 6), min(EW, fy + 7)):
        row = Y * EW
        for X in range(max(0, fx - 6), min(EW, fx + 7)):
            if elev[row + X] < SEA_LEVEL:
                return False
    return True


def pick_trees(cfg, g, pat, coastal, elev, stones):
    sl, seed, fam = cfg["sliders"], cfg["seed"], FAMILIES[cfg["terrain"]]
    ts, zs, ss = sseed(cfg, "trees"), sseed(cfg, "treezone"), sseed(cfg, "treespecies")
    cov = sl["trees"]
    thr = (52000 - cov * 280) * sl["forest_clumping"] // 100
    p_in = min(950, 300 + 5 * cov)
    clear = clear_radius(sl)
    ring = sl["tree_barrier"] * 25 // 100
    cell = 28 + (100 - sl["forest_clumping"]) // 4
    out = {}
    for i in range(g.N):
        x, y = i % g.W, i // g.W
        if g.canon(x, y) != (x, y) or i in stones or i in getattr(g, "harbor_zone", ()) or pclass(pat[i]) != "Meadow" or coastal[i] or not (dry_rot(g, g.water, x, y) if (getattr(g, "rot", False) or getattr(g, "eis", False)) else dry(g, elev, x, y)):
            continue
        d = start_dist(g, x, y)
        if d < clear:
            continue
        X, Y = fine_of(x, y)
        in_ring = ring > 0 and d < clear + ring
        if in_ring:
            ok = hsh(ts, i) % 1000 < 950
        else:
            ok = fbm(zs, X, Y, cell) > thr and hsh(ts, i) % 1000 < p_in
        if ok:
            z = fbm(ss, X, Y, 104)
            pool = fam["trees"][0] if z < 27500 else (fam["trees"][1] if z < 44500 else fam["trees"][2])
            out[i] = pool[hsh(ss + 7, i) % len(pool)]
    return out


STONE_SEP = 7          # minimum distance between rock clumps (nodes)
STONE_MIN_GATE = 8     # gate: rocks within R of every start (slider above 0)
HOME_SITES_MIN = 3     # gate: large + medium building sites within R of every start, so the first buildings (woodcutter, quarry...) can be placed whatever the sliders
STONE_MIN_HOME = 10    # every start gets at least this many rocks within R unless the slider is 0


def rock_distance(g, pat, limit):
    """Hex distance (<= limit) of every node to the nearest Rock-class (mountain) node; limit + 1 where farther."""
    dist = [limit + 1] * g.N
    cur = [i for i in range(g.N) if pclass(pat[i]) == "Rock"]
    for i in cur:
        dist[i] = 0
    for d in range(1, limit + 1):
        nxt = []
        for i in cur:
            for nx, ny in hex_nbrs(g, i % g.W, i // g.W):
                j = ny * g.W + nx
                if dist[j] > d:
                    dist[j] = d
                    nxt.append(j)
        cur = nxt
    return dist


def pick_stones(cfg, g, pat, elev, coastal):
    """Rocks you can carve into stone, in clumps of 5-11 (shipped maps: 2-4 clumps per 1000 land nodes, nearest rock to a start about 4 nodes, 82 % within
    3 nodes of a mountain; docs/rules/ore-distribution.md). Clump centres are chosen among canonical nodes only and replicated, so every player gets the
    same rocks: `home` rocks in 3+ clumps within R of every start (never fewer than STONE_MIN_HOME while the slider is above 0), `extra` rocks in clumps
    farther out (mostly beside mountains). Slider 0 = none."""
    sl, seed, fam = cfg["sliders"], cfg["seed"], FAMILIES[cfg["terrain"]]
    if sl["stones"] == 0:
        return {}
    ss = sseed(cfg, "stones")
    R = FM.radius_for(g.W, g.starts)
    f = max(50, R * R // 4)
    home = max(STONE_MIN_HOME, (6 + sl["stones"] * 2 // 5) * f // 100)
    extra = home * 18 // 10
    clear = min(clear_radius(sl) + 3, max(9, R // 2 + 1))
    rotlike = getattr(g, "rot", False) or getattr(g, "eis", False)
    rockd = rock_distance(g, pat, 4)
    out = {}
    for flt in cell_filters(g):                  # one pass for the canonical nodes, or one pass per player (free mode)
        base = [(i % g.W, i // g.W) for i in range(g.N)
                if flt(i % g.W, i // g.W) and pclass(pat[i]) == "Meadow" and not coastal[i] and i not in getattr(g, "harbor_zone", ())
                and (dry_rot(g, g.water, i % g.W, i // g.W) if rotlike else dry(g, elev, i % g.W, i // g.W)) and start_dist(g, i % g.W, i // g.W) >= clear]
        high = [p for p in base if node_z(elev, g.EW, p[0], p[1]) >= 1800]   # off the flat start plateau; the whole meadow is used only if that leaves too few
        blocked = []

        def place(order, count, lo, hi):
            """Greedy in a fixed priority order; returns the centres in placement order (prefixes are nested: more count = the same centres plus new ones)."""
            got = []
            for key, (x, y) in order:
                if len(got) >= count:
                    break
                sd = start_dist(g, x, y)
                if sd < lo or sd > hi or any(hex_dist((x, y), q) < STONE_SEP for q in blocked):
                    continue
                got.append((x, y))
                blocked.extend(g.rep(x, y))
            return got

        # stable generation: the home and extra clumps are computed for the largest slider value and the slider only takes a prefix, so raising it adds clumps
        # and never moves existing ones (the extra clumps never depend on how many home clumps are active)
        nh_max = max(2, (max(STONE_MIN_HOME, (6 + 100 * 2 // 5) * f // 100) + 4) // 8)
        nh = max(2, (home + 4) // 8)
        first = []
        if g.free:                               # every player gets his nearest rocks at the same distance (the first clump is chosen by its distance to the start)
            first = place(sorted(((abs(start_dist(g, x, y) - (clear + 4)), hsh(ss + 5, y * g.W + x)), (x, y)) for x, y in high), 1, clear + 1, R - 2)
        hom = first + place(sorted((hsh(ss + 5, y * g.W + x), (x, y)) for x, y in high), nh_max - len(first), clear + 1, R - 2)
        cand = high if len(hom) >= nh_max else base
        if len(hom) < nh_max:
            hom += place(sorted((hsh(ss + 5, y * g.W + x), (x, y)) for x, y in base), nh_max - len(hom), clear + 1, R - 2)
        if len(hom) < nh_max:
            hom += place(sorted((hsh(ss + 5, y * g.W + x), (x, y)) for x, y in base), nh_max - len(hom), clear + 1, R + 3)
        xtr_max = max(2, (max(STONE_MIN_HOME, (6 + 100 * 2 // 5) * f // 100) * 18 // 10 + 4) // 8)
        xtr = place(sorted((hsh(ss + 7, y * g.W + x) % 1000 + (0 if rockd[y * g.W + x] <= 4 else 500), (x, y)) for x, y in cand), xtr_max, R - 1, 1 << 20)
        centres = hom[:nh] + xtr[:max(2, (extra + 4) // 8)]
        for cx, cy in centres:
            sz = 5 + hsh(ss + 11, cy * g.W + cx) % 7
            mem = sorted((hsh(ss + 13, y * g.W + x), (x, y)) for x, y in cand if hex_dist((x, y), (cx, cy)) <= 3 and y * g.W + x not in out)
            for _, (x, y) in mem[:sz]:
                i = y * g.W + x
                out[i] = fam["stones"][hsh(ss + 3, i) % len(fam["stones"])]
    return out


ALL_TREE_IDS = {t for fam in FAMILIES.values() for grp in fam["trees"] for t in grp}
ANIMAL_IDS = s2m_format.ANIMAL_TYPES
ANIMAL_SEP = 4         # minimum distance between animal groups (nodes)
ANIMAL_MIN_HOME = 6    # every start gets at least this many animals within R unless the slider is 0
ANIMAL_MIN_GATE = 4    # gate: animals within R of every start (slider above 0)


def pick_animals(cfg, g, pat, coastal, deposits, elev):
    """Animals to hunt (deer 40 %, rabbits 60 %) in groups of 1-3 beside forests, replicated to every player (docs/rules/animals.md): shipped maps have a
    median of 14 animals within R of a start, 26 within 2R, about 12 per 1000 land nodes, 92 % within 3 nodes of trees. `home` animals in groups with centres
    6..R from every start (at least ANIMAL_MIN_HOME while the slider is above 0), `extra` (2 x home) beyond. Returns [(type id, x, y, random)] sorted."""
    sl, seed = cfg["sliders"], cfg["seed"]
    if sl["animals"] == 0:
        return []
    ss = sseed(cfg, "animals")
    R = FM.radius_for(g.W, g.starts)
    f = max(50, R * R // 4)
    home = max(ANIMAL_MIN_HOME, (4 + sl["animals"] * 20 // 100) * f // 100)
    extra = home * 2
    # forests as they look at the default tree settings, so the animals stay where they are when the tree sliders change (stable generation, ADR 0018)
    ref = dict(cfg, sliders=dict(cfg["sliders"], trees=50, forest_clumping=60, tree_barrier=0))
    treed = set()
    for i in pick_trees(ref, g, pat, coastal, elev, {}):
        x, y = i % g.W, i // g.W
        for dy in range(-3, 4):
            for dx in range(-3, 4):
                if 0 <= x + dx < g.W and 0 <= y + dy < g.H:
                    treed.add((y + dy) * g.W + x + dx)
    out, used = [], set()
    for flt in cell_filters(g):                  # one pass for the canonical nodes, or one pass per player (free mode)
        cand0 = [(i % g.W, i // g.W) for i in range(g.N)
                 if flt(i % g.W, i // g.W) and pclass(pat[i]) == "Meadow" and not coastal[i] and not g.water[i]
                 and i not in getattr(g, "harbor_zone", ()) and start_dist(g, i % g.W, i // g.W) >= 6]
        cand = [p for p in cand0 if p[1] * g.W + p[0] not in deposits]   # members need a free node; group centres do not (they would move with every tree)
        blocked = []

        def place(order, count, lo, hi):
            got = []
            for key, (x, y) in order:
                if len(got) >= count:
                    break
                sd = start_dist(g, x, y)
                if sd < lo or sd > hi or any(hex_dist((x, y), q) < ANIMAL_SEP for q in blocked):
                    continue
                got.append((x, y))
                blocked.extend(g.rep(x, y))
            return got

        # nested: computed for the largest slider value, the slider takes a prefix (raising it adds groups, nothing moves)
        home_max = max(ANIMAL_MIN_HOME, (4 + 100 * 20 // 100) * f // 100)
        first = []
        if g.free:                               # every player gets his nearest animals at the same distance
            first = place(sorted(((abs(start_dist(g, x, y) - 10), hsh(ss + 5, y * g.W + x) % 1000 + (0 if y * g.W + x in treed else 400)), (x, y)) for x, y in cand0), 1, 6, R)
        hom = first + place(sorted((hsh(ss + 5, y * g.W + x) % 1000 + (0 if y * g.W + x in treed else 400), (x, y)) for x, y in cand0), max(2, (home_max + 1) // 2) - len(first), 6, R)
        xtr = place(sorted((hsh(ss + 7, y * g.W + x) % 1000 + (0 if y * g.W + x in treed else 400), (x, y)) for x, y in cand0), max(2, home_max * 2 // 2), R + 1, 1 << 20)
        centres = hom[:max(2, (home + 1) // 2)] + xtr[:max(2, extra // 2)]
        for cx, cy in centres:
            ci = cy * g.W + cx
            sz = 1 + hsh(ss + 11, ci) % 3
            typ = ANIMAL_IDS["deer"] if hsh(ss + 17, ci) % 100 < 40 else ANIMAL_IDS["rabbit"]
            mem = sorted((hsh(ss + 13, y * g.W + x), (x, y)) for x, y in cand if hex_dist((x, y), (cx, cy)) <= 2 and y * g.W + x not in used)
            for _, (x, y) in mem[:sz]:
                used.add(y * g.W + x)
                for a, b in g.orbit(x, y):
                    out.append((typ, a, b, hsh(ss + 19, b * g.W + a) % 100))
    return sorted(out, key=lambda t: (t[2], t[1], t[0]))


def pick_doodads(cfg, g, pat, water, deposits):
    sl, seed = cfg["sliders"], cfg["seed"]
    if not FAMILIES[cfg["terrain"]]["doodads"]:
        return []
    ds, zs = sseed(cfg, "doodads"), sseed(cfg, "doodadzone")
    p = sl["doodads"] * 6
    total = sum(w for _, w in DOODAD_TYPES)
    out = []
    for i in range(g.N):
        x, y = i % g.W, i // g.W
        if g.canon(x, y) != (x, y) or pclass(pat[i]) != "Meadow" or water[i]:
            continue
        X, Y = fine_of(x, y)
        if fbm(zs, X, Y, 24) <= 29491 or hsh(ds, i) % 1000 >= p:
            continue
        t = hsh(ds + 5, i) % total
        for typ, w in DOODAD_TYPES:
            if t < w:
                break
            t -= w
        for a, b in g.orbit(x, y):
            j = b * g.W + a
            if j not in deposits:
                out.append((j, typ))
    return sorted(out)


# --- fairness -------------------------------------------------------------------------------------------------------------------------------
def predict_sites(g, grid, elev, thr=1150):
    W, H, EW = g.W, g.H, g.EW

    def ok(x, y):
        if not (0 <= x < W and 0 <= y < H):
            return False
        v = grid[y * W + x]
        return bool(v >> 9 & 1) and not v >> 7 & 1 and not v >> 10 & 1

    res = {}
    for y in range(H):
        o = y & 1
        for x in range(W):
            if not ok(x, y):
                continue
            nb = ((x + 1, y), (x - 1, y), (x + o, y - 1), (x - 1 + o, y - 1), (x + o, y + 1), (x - 1 + o, y + 1))
            if not ok(*nb[2]):
                res[(x, y)] = "flag"
                continue
            size = "large" if ok(*nb[1]) and ok(*nb[5]) and ok(*nb[4]) else "medium"
            h = node_z(elev, EW, x, y)
            if any(0 <= p[0] < W and 0 <= p[1] < H and abs(node_z(elev, EW, *p) - h) > thr for p in nb):
                size = "small"
            res[(x, y)] = size
    return res


SITE_TOL = 4.0          # % imbalance allowed for large / large+medium sites (residual of the non-invariant site rule, docs/rules/hex-rotation.md)
EXACT_TOL = 0.5          # % residual allowed for the metrics that are exact by construction (ties on Voronoi borders, clipping at the array edge)
NEAREST_TOL_VARIETY = 6  # nodes: nearest-ore distance may differ this much between players when ore_variety rotates the patch types (exact amounts)
MIN_BOTTLENECK = 3      # narrowest passage (nodes) between a start and its nearest opponent


def fairness_report(r):
    """Per-player metrics (s2m_fairness.py) on the finished map + the gate. Exact by construction: terrain, trees, stones, ore, fish, home land, coast
    distance, centre distance, path length (tolerance 0); measured: large / buildable sites (SITE_TOL); with ore_variety the nearest-ore distance (NEAREST_TOL_VARIETY)."""
    g, cfg = r.g, r.cfg
    W = g.W
    rot = getattr(g, "rot", False)
    cells = g.sym_starts if rot else g.starts
    centre = [(g.cx, g.cy)] if rot else [(W // 2, W // 2)] if g.free else blob_images(g, (W - 1) // 2, (W - 1) // 2)
    names = {GOODS[k]: k for k in GOODS}
    m = FM.metrics(W, g.H, g.starts, cells, r.water, [bool(v & 1) for v in r.grid], r.sites, set(r.trees), set(r.stones),
                   {i: names[t] for i, t in r.res.items()}, FM.radius_for(W, g.starts), centre,
                   [bool(v >> 9 & 1) and not v >> 7 & 1 and not v >> 10 & 1 for v in r.grid], [(x, y) for _, x, y, _ in r.animals])
    if g.free:
        return free_report(r, m)
    variety = cfg["sliders"].get("ore_variety", 0) > 0
    problems = []
    for key in FM.MAIN_KEYS + ("path", "animals"):
        tol = SITE_TOL if key in ("large", "buildable") else EXACT_TOL
        if m["dev"][key] > tol + 1e-9:
            problems.append(f"{key} differs between players: {[p[key] for p in m['players']]}")
    for key in ("coast", "centre", "stone_nearest", "animal_nearest"):
        if m["dev"][key] > 0:
            problems.append(f"{key} distance differs between players: {[p[key] for p in m['players']]}")
    if min(p["buildable"] for p in m["players"]) < HOME_SITES_MIN:
        problems.append(f"a start has fewer than {HOME_SITES_MIN} large/medium building sites within {m['radius']} nodes: {[p['buildable'] for p in m['players']]}")
    if cfg["sliders"]["stones"] > 0 and min(p["stones"] for p in m["players"]) < STONE_MIN_GATE:
        problems.append(f"a start has fewer than {STONE_MIN_GATE} rocks (stone deposits) within {m['radius']} nodes: {[p['stones'] for p in m['players']]}")
    if cfg["sliders"]["animals"] > 0 and min(p["animals"] for p in m["players"]) < ANIMAL_MIN_GATE:
        problems.append(f"a start has fewer than {ANIMAL_MIN_GATE} animals within {m['radius']} nodes: {[p['animals'] for p in m['players']]}")
    for good in ("coal", "iron", "gold", "stone"):
        vals = [p["goods_nearest"][good] for p in m["players"]]
        if min(vals) < 0 and max(vals) >= 0:
            problems.append(f"{good} missing for some players")
        elif min(vals) >= 0 and max(vals) - min(vals) > (NEAREST_TOL_VARIETY if variety else 2):
            problems.append(f"nearest {good} differs: {vals}")
    if any(p["path"] < 0 for p in m["players"]):
        problems.append("a start cannot reach its nearest opponent by land")
    elif min(p["bottleneck"] for p in m["players"]) < MIN_BOTTLENECK:
        problems.append(f"passage to the nearest opponent narrower than {MIN_BOTTLENECK} nodes")
    for p in m["players"]:
        sx, sy = p["start"]
        p["continent"] = r.ids[sy * W + sx]
        p["start_site"] = r.sites.get((sx, sy))
        if p["start_site"] != "large":
            problems.append(f"P{p['player']} start is not a large site")
    if len({p["continent"] for p in m["players"]}) != 1:
        problems.append("starts are not on one continent")
    if cfg["layout"] == "seafaring" or r.harbors:
        # equal opportunity, not equal outcome: the home harbour options are gated, the islands are only reported
        for p in m["players"]:
            hs = sorted(hex_dist((p["start"][0], p["start"][1]), (sp["x"], sp["y"])) for sp in r.harbors if sp["kind"] == "home")
            p["harbors"] = sum(1 for d in hs if d <= 25)
            p["harbor_nearest"] = hs[0] if hs else -1
        for key in ("harbors", "harbor_nearest"):
            vals = [p[key] for p in m["players"]]
            if max(vals) != min(vals):
                problems.append(f"home harbour options differ between players: {key} {vals}")
        sp_problems, m["sea"] = sea_report(r)
        problems += sp_problems
    m["problems"] = problems
    m["fair"] = not problems
    m["free"] = False
    m["mirror"] = mirror_similarity(r)
    return m


def symmetry_errors(r):
    """Number of node orbits whose members differ in elevation (sea floor below the water line is not compared: the lift of the deep sea depends on the array edge), water, pattern, deposit or good (must be 0 for every layout)."""
    g = r.g
    bad = 0
    for i in range(g.N):
        x, y = i % g.W, i // g.W
        for a, b in g.orbit(x, y):
            j = b * g.W + a
            if j <= i:
                continue
            var = r.cfg["sliders"]["ore_variety"] > 0
            dep = (i in r.deposits) != (j in r.deposits) if var else r.deposits.get(i) != r.deposits.get(j)
            gd = (i in r.res) != (j in r.res) if var else r.res.get(i) != r.res.get(j)
            if (node_z(r.elev, g.EW, x, y) != node_z(r.elev, g.EW, a, b) and not (r.water[i] and r.water[j])) or r.water[i] != r.water[j] or r.pat[i] != r.pat[j] or dep or gd:
                bad += 1
    return bad


# --- seafaring: neutral islands, deep sea, harbour spots (ADR 0017, docs/rules/harbours.md) -----------------------------------------------------
SEA_HOME_FLOOR = 14    # smallest home-land radius (= the default start clearing + 3); fixed so the Start clearing slider never reshapes the land
ISLE_PLACE = 14        # island radius assumed when placing (the drawn radius 7-14 never exceeds it)
SEA_GAP_MIN = 6        # water nodes between any two land masses (user: islands must not connect by accident)
ISLE_HGT = 5200        # height of the mountain on a neutral island (algorithm v12)
ISLET_MIN = 12         # land specks below this size (no start on them) are flooded: crisp coasts instead of mosaics of one-node islets
HARBOR_SEA_MIN = 1500  # a harbour needs a real sea: connected water of at least this many nodes (shipped sea bodies: 2900-24000)
RES_ISLAND = 60        # buildable nodes from which an island is a "resource island": it needs resources and one or more harbour spots
HARBOR_ZONE = 8        # no tree, rock, deposit or animal within this many nodes of a harbour pad centre (guaranteed room to build)
HARBOR_SITES_MIN = 6   # gate: large/medium building sites within 10 nodes of every pad centre (pad nodes excluded)
HARBOR_SITES_NEAR = 2  # gate: ... and within 5 nodes (room for the shipyard/warehouse right at the pad)
HARBOR_EXTRA_SEP = 16   # extra coast spots keep this distance from every other pad (shipped maps: median nearest pad 16)
HARBOR_EXTRA_DIV = 34  # extra spots per player = harbors * size / (34 * 125)
HARBOR_SEP = 12        # minimum distance between two harbour spots
HARBOR_FAR = 9         # harbour ring at least this far from every start (the start plateau, HQ site)
SEA_DEEP = ((2, -3800), (3, -5000), (4, -5800), (6, -6800))   # sea floor by land distance, medians of the shipped maps (docs/rules/harbours.md)
PAVE = 0xDECADE01
HARBOR_OK = ("Meadow", "Sand", "Earth")


def sea_gap(sl):
    return SEA_GAP_MIN + sl["sea_width"] * 8 // 100


def dist_from(g, sources, limit):
    """Hex distance (<= limit) of every node to the nearest source node (indices); limit + 1 where farther."""
    dist = [limit + 1] * g.N
    cur = sorted(set(sources))
    for i in cur:
        dist[i] = 0
    for d in range(1, limit + 1):
        nxt = []
        for i in cur:
            for nx, ny in hex_nbrs(g, i % g.W, i // g.W):
                j = ny * g.W + nx
                if dist[j] > d:
                    dist[j] = d
                    nxt.append(j)
        cur = nxt
    return dist


def node_comps(g, member):
    """Hex-connected components of the nodes with member[i] true: lists of indices, components in scan order of their first node."""
    seen, comps = [False] * g.N, []
    for i0 in range(g.N):
        if not member[i0] or seen[i0]:
            continue
        seen[i0] = True
        st, comp = [i0], []
        while st:
            i = st.pop()
            comp.append(i)
            for nx, ny in hex_nbrs(g, i % g.W, i // g.W):
                j = ny * g.W + nx
                if member[j] and not seen[j]:
                    seen[j] = True
                    st.append(j)
        comps.append(comp)
    return comps


def island_mountain(irad):
    """Hump radius (tenths of a node) of the mountain of a neutral island of radius irad: about 15 % of the island, never below a 20-node rock patch."""
    return (irad // 2 + 5) * 5


def sea_islands(cfg, g, ctx, rh, rc, gap):
    """Neutral islands [(x, y, radius)] (every image of every island): canonical centres in hash order, far from every home disc, the centre disc and the bridge
    between them, in the sea with `gap` + 4 nodes to everything else, in mirrored/rotated sets so every player has the same sea access."""
    sl = cfg["sliders"]
    n = 2 + sl["islands"] * 4 // 100
    base = 7 + sl["island_size"] * 7 // 100
    ss = sseed(cfg, "isles")
    order = sorted(((hsh(ss, y * g.W + x), x, y) for y in range(g.H) for x in range(g.W) if g.canon(x, y) == (x, y)), reverse=True)
    chosen, count = [], 0
    for _, x, y in order:
        if count >= n:
            break
        rad = min(ISLE_PLACE, base + hsh(ss + 1, y * g.W + x) % 3 - 1)
        rp = ISLE_PLACE      # places are tested with the largest island radius, so the island size slider never moves an island (stable generation)
        m = rp + gap + 4
        d1 = min(hex_dist((x, y), s) for s in ctx.lstarts)
        dc = min(hex_dist((x, y), c) for c in ctx.cset)
        if d1 < rh + m or dc < rc + m or d1 + dc - ctx.dsc < 2 * m:
            continue
        imgs = g.images(x, y)
        if any(not (rp + 3 <= qx < g.W - rp - 3 and rp + 3 <= qy < g.H - rp - 3) for qx, qy in imgs):
            continue
        ok = True
        for a in range(len(imgs)):
            if any(hex_dist(imgs[a], imgs[b]) < 2 * rp + gap + 4 for b in range(a + 1, len(imgs))):
                ok = False
            if any(hex_dist(imgs[a], (cx, cy)) < 2 * rp + gap + 4 for cx, cy, cr in chosen):
                ok = False
        if ok:
            chosen += [(qx, qy, rad) for qx, qy in imgs]
            count += 1
    return chosen


def sea_flood(g, ctx, z, NW, M, gap):
    """Node-level clean-up of the land masses: flood specks (< ISLET_MIN nodes, no start) and every island that lies within `gap` water nodes of the land with the
    starts or of a bigger-or-equal island (equal ones flood together, so the result stays symmetric). Repeats until stable."""
    W = g.W
    starts = {y * W + x for x, y in ctx.lstarts}
    z = list(z)
    for _ in range(4):
        land = [z[(i // W + M) * NW + i % W + M] >= SEA_LEVEL for i in range(g.N)]
        comps = node_comps(g, land)
        main = [i for c in comps if starts & set(c) for i in c]
        isl = [c for c in comps if not (starts & set(c))]
        dm = dist_from(g, main, gap + 1)
        flood, alive = set(), []
        for c in isl:
            if len(c) < ISLET_MIN or any(dm[i] <= gap for i in c):
                flood.update(c)
            else:
                alive.append(c)
        for c in alive:
            dk = dist_from(g, [i for d in alive if d is not c and len(d) >= len(c) for i in d], gap + 1)
            if any(dk[i] <= gap for i in c):
                flood.update(c)
        if not flood:
            break
        for i in sorted(flood):
            k = (i // W + M) * NW + i % W + M
            z[k] = min(z[k], -1500)
    return z


def sea_depth(d):
    if d >= SEA_DEEP[-1][0]:
        return SEA_DEEP[-1][1]
    for (d0, z0), (d1, z1) in zip(SEA_DEEP, SEA_DEEP[1:]):
        if d0 <= d <= d1:
            return z0 + (z1 - z0) * (d - d0) // (d1 - d0)
    return SEA_DEEP[0][1]


def water_comps(g, water):
    return node_comps(g, water)


def sea_deepen(g, elev):
    """Deepens every large water body (>= HARBOR_SEA_MIN nodes) from land distance 2 outward to the shipped-map profile (SEA_DEEP). The per-node deltas are interpolated over the fine grid,
    so the slope stays continuous (stepwise deepening made terraces)."""
    W, H, EW = g.W, g.H, g.EW
    elev = list(elev)
    water = derive_water(elev, g)
    comps = water_comps(g, water)
    if not comps:
        return elev
    wd = dist_from(g, [i for i in range(g.N) if not water[i]], 12)
    delta = [0] * g.N
    for c in comps:
        if len(c) < HARBOR_SEA_MIN:               # ponds and lakes keep their depth; every large water body is deepened (symmetric maps can have one per side)
            continue
        for i in c:
            if wd[i] >= 2:
                delta[i] = min(0, sea_depth(wd[i]) - node_z(elev, EW, i % W, i // W))

    def row(r, X):
        x4 = X - 2 * (r & 1)
        i0 = max(0, min(W - 1, x4 // 4))
        i1 = min(W - 1, i0 + 1)
        f = max(0, min(4, x4 - 4 * i0))
        return delta[r * W + i0] * (4 - f) + delta[r * W + i1] * f
    for Y in range(EW):
        r0 = min(H - 1, Y // 4)
        r1 = min(H - 1, r0 + 1)
        t = Y - 4 * r0
        for X in range(EW):
            num = row(r0, X) * (4 - t) + row(r1, X) * t
            if num <= -32:
                elev[Y * EW + X] += -((-num) // 16)
    return elev


def harbor_ring(g, x, y):
    return [(x, y)] + [q for q in hex_nbrs(g, x, y)]


def pick_harbors(cfg, g, pat, water, coastal, elev):
    """Harbour spots = 7-node pavement stamps (centre + 6 neighbours), written into `pat`. Rules (docs/rules/harbours.md): only on the coast of the biggest, connected
    sea (>= HARBOR_SEA_MIN nodes), never beside ponds or inlets; every player gets the same home spots (symmetric copies of the canonical ones, `harbors` per player,
    `harbor_dist` from the start); every resource island (>= RES_ISLAND buildable nodes) gets 1 + buildable // 400 spots (no equality between islands is required).
    Returns (spots [{x, y, kind, mass}], report)."""
    sl = cfg["sliders"]
    rep = dict(sea_nodes=0, islands=[], short=[])
    if sl["harbors"] == 0:
        return [], rep
    comps = water_comps(g, water)
    if not comps:
        return [], rep
    rep["sea_nodes"] = len(max(comps, key=len))
    seas = [c for c in comps if len(c) >= HARBOR_SEA_MIN]     # every large water body is a sea (a symmetric map can have one per player side)
    if not seas:
        return [], rep
    sea = [False] * g.N
    for c in seas:
        for i in c:
            sea[i] = True
    wd = dist_from(g, [i for c in seas for i in c], 12)
    pond = dist_from(g, [i for i in range(g.N) if water[i] and not sea[i]], 6)
    land_comps = node_comps(g, [not w for w in water])
    mass = {}
    for k, c in enumerate(land_comps):
        for i in c:
            mass[i] = k
    start_mass = {mass[y * g.W + x] for x, y in g.starts}
    ss = sseed(cfg, "harbors")
    # candidate sites need room to build: the predicted large/medium sites round the pad (before trees; the zone round every pad stays free of them)
    pred = predict_sites(g, flags_for(g, pat, water, coastal, elev, {}), elev)
    bs = {q for q, v in pred.items() if v in ("large", "medium")}

    def room(x, y):
        ring = set(harbor_ring(g, x, y))
        n10 = n5 = 0
        for dy in range(-10, 11):
            for dx in range(-10, 11):
                q = (x + dx, y + dy)
                if q in bs and q not in ring:
                    d = hex_dist((x, y), q)
                    if d <= 10:
                        n10 += 1
                        n5 += d <= 5
        return n10 >= HARBOR_SITES_MIN + 2 and n5 >= HARBOR_SITES_NEAR + 1

    def ring_ok(x, y):
        i = y * g.W + x
        if pond[i] <= 5:
            return False
        ring = harbor_ring(g, x, y)
        if len(ring) != 7 or start_dist(g, x, y) < HARBOR_FAR:
            return False
        if any(water[b * g.W + a] or pclass(pat[b * g.W + a]) not in HARBOR_OK or start_dist(g, a, b) < HARBOR_FAR - 2 for a, b in ring):
            return False
        # the editor only accepts a stamp as a harbour position when open water (a sea node with six water neighbours) lies within 3 nodes (E-APP-14)
        near_open = False
        for dy in range(-3, 4):
            for dx in range(-3, 4):
                a, b = x + dx, y + dy
                if 0 <= a < g.W and 0 <= b < g.H and hex_dist((x, y), (a, b)) <= 3 and sea[b * g.W + a]:
                    nb = list(hex_nbrs(g, a, b))
                    if len(nb) == 6 and all(sea[nb_y * g.W + nb_x] for nb_x, nb_y in nb):
                        near_open = True
        if not near_open:
            return False
        open_sea = 0
        for dy in range(-6, 7):
            for dx in range(-6, 7):
                a, b = x + dx, y + dy
                if 0 <= a < g.W and 0 <= b < g.H and sea[b * g.W + a] and hex_dist((x, y), (a, b)) <= 6:
                    open_sea += 1
        return open_sea >= 30

    def self_apart(x, y):                                       # the images of a pad on a mirror axis would overlap: every pair of images keeps the pad distance
        o = g.orbit(x, y)
        return all(hex_dist(o[i], o[j]) >= HARBOR_SEP for i in range(len(o)) for j in range(i + 1, len(o)))
    cands = [(x, y) for y in range(g.H) for x in range(g.W) if g.canon(x, y) == (x, y) and not water[y * g.W + x] and wd[y * g.W + x] == 2 and ring_ok(x, y) and self_apart(x, y) and room(x, y)]
    cand_masses = {mass[b * g.W + a] for x, y in cands for a, b in g.orbit(x, y)}   # land masses that have a pad site with room to build (images included)
    spots, centres = [], []

    def place(x, y, kind):
        for ax, ay in g.orbit(x, y):
            centres.append((ax, ay))
            spots.append(dict(x=ax, y=ay, kind=kind, mass=mass.get(ay * g.W + ax)))

    far_enough = lambda x, y: all(hex_dist((x, y), q) >= HARBOR_SEP for q in centres)
    want = 1 + (sl["harbors"] - 1) // 40
    D = 8 + sl["harbor_dist"] * 16 // 100
    home_order = sorted(((abs(start_dist(g, x, y) - D), hsh(ss, y * g.W + x), x, y) for x, y in cands if mass.get(y * g.W + x) in start_mass))
    # stable generation: the home spots and the extra coast spots are computed for the largest slider values, the slider takes a prefix (nested)
    extra_order = sorted((hsh(ss + 2, y * g.W + x), x, y) for x, y in cands if mass.get(y * g.W + x) in start_mass)

    def greedy(order, count, blocked, sep):
        got, bl = [], list(blocked)
        for item in order:
            if len(got) >= count:
                break
            x, y = item[-2], item[-1]
            if all(hex_dist((x, y), q) >= sep for q in bl):
                got.append((x, y))
                bl += g.orbit(x, y)
        return got, bl
    n_extra = lambda v: (v * g.W) // (HARBOR_EXTRA_DIV * 125)           # extra coast spots per player: 1 at the default slider on 125x125, more on bigger maps (shipped: 2-60 per map)
    if g.free:
        # every player picks his own home spots by the same rule (distance `harbor_dist` from his start); all players get the same number (the smallest available)
        pool = [[(start_dist(g, x, y), hsh(ss, y * g.W + x), x, y) for x, y in cands if mass.get(y * g.W + x) in start_mass and owner_of(g, x, y) == k
                 and start_dist(g, x, y) <= 25] for k in range(len(g.starts))]
        # the distance every player's nearest home spot is aimed at: the one that all players can reach most closely (ties: nearest to harbor_dist)
        tgt = min(range(8, 26), key=lambda T: (max(min([abs(c[0] - T) for c in pl] or [99]) for pl in pool), abs(T - D)))
        homes_by, bl = [], []
        for k in range(len(g.starts)):
            got, bl = greedy(sorted((abs(c[0] - tgt), c[1], c[2], c[3]) for c in pool[k]), 3, bl, HARBOR_SEP)
            homes_by.append(got)
        n_home = min(want, min(len(h) for h in homes_by))
        for got in homes_by:
            for x, y in got[:n_home]:
                place(x, y, "home")
        for k in range(len(g.starts)):
            got, bl = greedy([t for t in extra_order if owner_of(g, t[-2], t[-1]) == k], n_extra(100), bl, HARBOR_EXTRA_SEP)
            for x, y in got[:n_extra(sl["harbors"])]:
                place(x, y, "coast")
    else:
        home_all, bl = greedy(home_order, 3, [], HARBOR_SEP)
        extra_all, _ = greedy(extra_order, n_extra(100), bl, HARBOR_EXTRA_SEP)
        for x, y in home_all[:want]:
            place(x, y, "home")
        for x, y in extra_all[:n_extra(sl["harbors"])]:
            place(x, y, "coast")
    homes = [(s["x"], s["y"]) for s in spots]
    isl_order = sorted((k for k in range(len(land_comps)) if k not in start_mass), key=lambda k: (-len(land_comps[k]), land_comps[k][0]))
    for k in isl_order:
        comp = land_comps[k]
        bld = sum(1 for i in comp if pclass(pat[i]) in ("Meadow", "Earth", "Stoneground", "Harbor"))
        mine = [(min([hex_dist((x, y), h) for h in homes] or [0]), hsh(ss + 1, y * g.W + x), x, y) for x, y in cands if mass.get(y * g.W + x) == k]
        # an island big enough for resources but without any pad site that has room to build stays bare decoration (no pad, no resources)
        info = dict(mass=k, nodes=len(comp), buildable=bld, resource_island=bld >= RES_ISLAND and k in cand_masses, need=1 + bld // 400, spots=0)
        rep["islands"].append(info)
        if not info["resource_island"]:
            continue
        have = lambda: sum(1 for s in spots if s["mass"] == k)
        for _, _, x, y in sorted(mine):
            if have() >= info["need"]:
                break
            if far_enough(x, y):
                place(x, y, "island")
    for info in rep["islands"]:
        info["spots"] = sum(1 for s in spots if s["mass"] == info["mass"])
        if info["resource_island"] and info["spots"] < info["need"]:
            rep["short"].append(info["mass"])
    zone = set()
    for s in spots:
        for a, b in harbor_ring(g, s["x"], s["y"]):
            pat[b * g.W + a] = PAVE
        for dy in range(-HARBOR_ZONE, HARBOR_ZONE + 1):
            for dx in range(-HARBOR_ZONE, HARBOR_ZONE + 1):
                a, b = s["x"] + dx, s["y"] + dy
                if 0 <= a < g.W and 0 <= b < g.H and hex_dist((s["x"], s["y"]), (a, b)) <= HARBOR_ZONE:
                    zone.add(b * g.W + a)
    g.harbor_zone = zone
    spots.sort(key=lambda s: (s["y"], s["x"]))
    return spots, rep


def stock_islands(cfg, g, pat, coastal, elev, trees, stones):
    """Every island with buildable land but no tree and no rock gets a tree grove and a rock clump (canonical nodes, replicated) - 'bigger islands should always have
    some form of resource'. Returns (new trees, new stones) to add."""
    fam, ss = FAMILIES[cfg["terrain"]], sseed(cfg, "isleres")
    comps = node_comps(g, [not w for w in g.water])
    start_nodes = {y * g.W + x for x, y in (g.sym_starts if getattr(g, "rot", False) else g.starts)}
    rotlike = getattr(g, "rot", False) or getattr(g, "eis", False)
    new_t, new_s = {}, {}
    for comp in comps:
        if start_nodes & set(comp):
            continue
        if sum(1 for i in comp if pclass(pat[i]) == "Meadow") < RES_ISLAND // 2 or any(i in trees or i in stones for i in comp) or not any(pat[i] == PAVE for i in comp):
            continue                             # bare decoration (no pad) and islands that already have resources get nothing
        zone = getattr(g, "harbor_zone", ())
        cand = sorted((hsh(ss, i), i) for i in comp if g.canon(i % g.W, i // g.W) == (i % g.W, i // g.W) and pclass(pat[i]) == "Meadow" and not coastal[i] and i not in zone
                      and (dry_rot(g, g.water, i % g.W, i // g.W) if rotlike else dry(g, elev, i % g.W, i // g.W)))
        used = set()
        free = lambda i: i not in used and not any((ny * g.W + nx) in used for nx, ny in hex_nbrs(g, i % g.W, i // g.W))
        for _, i in cand:
            if len(used) >= 24:
                break
            if hsh(ss + 1, i) % 100 < 40 and free(i):
                new_t[i] = fam["trees"][0][hsh(ss + 2, i) % len(fam["trees"][0])]
                used.add(i)
        pool = [i for _, i in cand if i not in used]
        if pool:
            c = pool[len(pool) // 2]
            cx, cy = c % g.W, c // g.W
            for j in [c] + [ny * g.W + nx for nx, ny in hex_nbrs(g, cx, cy)]:
                if j not in used and j not in zone and g.canon(j % g.W, j // g.W) == (j % g.W, j // g.W) and pclass(pat[j]) == "Meadow" and not coastal[j]:
                    new_s[j] = fam["stones"][hsh(ss + 3, j) % len(fam["stones"])]
                    used.add(j)
    return replicate(g, new_t), replicate(g, new_s)


def sea_report(r):
    """Validators and report of the seafaring layout (the gates of ADR 0017): returns (problems, report dict)."""
    g = r.g
    spots, hrep = r.harbors, r.harbor_report
    problems = []
    comps = node_comps(g, [not w for w in r.water])
    mass = {i: k for k, c in enumerate(comps) for i in c}
    start_mass = {mass[y * g.W + x] for x, y in g.starts}
    rep = dict(sea_nodes=hrep.get("sea_nodes", 0), islands=hrep.get("islands", []), gap=None)
    sf = r.cfg["layout"] == "seafaring"        # the Seafaring layout is built for the sea route A to B; in every other layout the pads serve the coast (and any island there is)
    if sf and rep["sea_nodes"] < HARBOR_SEA_MIN:
        problems.append(f"no real sea: the biggest water body has {rep['sea_nodes']} nodes (< {HARBOR_SEA_MIN})")
    if sf and r.cfg["sliders"]["harbors"] > 0 and not spots:
        problems.append("no harbour spot could be placed")
    if sf and r.cfg["sliders"]["harbors"] > 0 and not any(i["resource_island"] for i in rep["islands"]):
        problems.append("no island big enough to sail to: harbours would have no purpose (map too small or too crowded for seafaring)")
    elif sf and spots and len({s["mass"] for s in spots}) < 2:
        problems.append("no harbour spot pair on different land masses: a ship route A to B does not exist")
    for k in hrep.get("short", []):
        info = next(i for i in rep["islands"] if i["mass"] == k)
        problems.append(f"resource island {k} ({info['buildable']} buildable nodes) has {info['spots']} of {info['need']} harbour spots")
    # room to build at every harbour pad (home and island): large/medium sites within 10 and within 5 nodes of the pad centre, pad nodes excluded
    pads = []
    for sp in spots:
        ring = set(harbor_ring(g, sp["x"], sp["y"]))
        n10 = n5 = 0
        for dy in range(-10, 11):
            for dx in range(-10, 11):
                q = (sp["x"] + dx, sp["y"] + dy)
                if q in ring or r.sites.get(q) not in ("large", "medium"):
                    continue
                d = hex_dist((sp["x"], sp["y"]), q)
                if d <= 10:
                    n10 += 1
                    n5 += d <= 5
        pads.append(dict(x=sp["x"], y=sp["y"], kind=sp["kind"], sites10=n10, sites5=n5))
    rep["pads"] = pads
    rep["pad_sites_min"] = min([p["sites10"] for p in pads] or [0])
    rep["pad_sites_near_min"] = min([p["sites5"] for p in pads] or [0])
    if pads and (rep["pad_sites_min"] < HARBOR_SITES_MIN or rep["pad_sites_near_min"] < HARBOR_SITES_NEAR):
        problems.append(f"a harbour pad has too little room to build: {rep['pad_sites_min']} large/medium sites within 10 nodes (need {HARBOR_SITES_MIN}), "
                        f"{rep['pad_sites_near_min']} within 5 (need {HARBOR_SITES_NEAR})")
    gaps = []
    for x_, ca in enumerate(comps if sf else []):
        da = dist_from(g, ca, sea_gap(r.cfg["sliders"]) + 1)
        for y_ in range(x_ + 1, len(comps)):
            gaps.append(min(da[i] for i in comps[y_]))
    if gaps:
        rep["gap"] = min(gaps) - 1
        if min(gaps) - 1 < SEA_GAP_MIN:
            problems.append(f"two land masses are only {min(gaps) - 1} water nodes apart (< {SEA_GAP_MIN})")
    for info in rep["islands"]:
        k = info["mass"]
        info["trees"] = sum(1 for i in comps[k] if i in r.trees)
        info["stones"] = sum(1 for i in comps[k] if i in r.stones)
        info["animals"] = sum(1 for _, x, y, _ in r.animals if mass.get(y * g.W + x) == k)
        info["mountain"] = sum(1 for i in comps[k] if pclass(r.pat[i]) == "Rock")          # mountain (rock pattern) nodes and ore nodes per type of the island
        info["ore"] = {n: sum(1 for i in comps[k] if r.res.get(i) == GOODS[n]) for n in ("coal", "iron", "gold", "stone")}
        if info["resource_island"] and not (info["trees"] or info["stones"] or info["animals"] or any(i in r.res for i in comps[k])):
            problems.append(f"resource island {k} has no resources")
    return problems, rep


# --- driver ---------------------------------------------------------------------------------------------------------------------------------
# --- free layout (algorithm v11, docs/rules/free-layout.md) -----------------------------------------------------------------------------------
# 2 and 3 players on the generic "ragged" terrain with Land shape > 0: asymmetric land, start positions searched on it, and a deterministic balancer that
# evens out what every player can REACH (access model) instead of copying the land. All integer / hash based, so Python = Go.
FREE_TRIES = 48
FREE_MARGIN = 2
LOBE = (45, 95)                  # size of the land lobes in per cent of half the map
ITEM_TYPES = ("coal", "iron", "gold", "granite", "rocks", "fish", "animals", "trees")
ORES = ("coal", "iron", "gold", "granite")
ORE_GOOD = {"coal": "coal", "iron": "iron", "gold": "gold", "granite": "stone"}
# value model: weight of a type, and the amount (within VALUE_RADIUS path nodes, contested patches count half) at which half of its value is reached
ACC_WEIGHT = {"coal": 2, "iron": 2, "gold": 3, "granite": 1, "rocks": 1, "fish": 1, "animals": 1, "trees": 1}
ACC_HALF = {"coal": 25, "iron": 15, "gold": 14, "granite": 10, "rocks": 14, "fish": 25, "animals": 8, "trees": 60}
# gate: every player must own (be at least as near as any opponent to) a patch of every type within this path distance
ACC_MAXD = {"coal": 45, "iron": 45, "gold": 50, "granite": 50, "rocks": 32, "animals": 40, "fish": 45, "trees": 14, "coast": 40}
ACC_RADII = (25, 40, 60)
VALUE_RADIUS = 40
CONTEST = 6                      # a patch is contested when an opponent reaches it within this many nodes of the owner
INF = 10 ** 6
FREE_PLATEAU_TOL = 6000          # thousandths of a per cent: large sites within 10 nodes of a start
FREE_ROOM_TOL = 25000            # large sites within R of a start
FREE_HARBOR_DIST = 45


def free_applicable(cfg):
    return cfg["players"] in (2, 3) and cfg["layout"] == "ragged" and cfg["sliders"].get("land_shape", 0) > 0


def value_tol(cfg):
    return 10 + cfg["sliders"]["res_variety"] * 12 // 100


def spread(v):
    """Imbalance of a metric over the players in thousandths of a per cent: (max - min) / max(max, 20)."""
    return (max(v) - min(v)) * 100000 // max(max(v), 20)


def fnoise(seed, x, y, cell):
    X, Y = fine_of(x, y)
    return fbm(seed, X, Y, cell * 4)


class Land:
    """The base shape of the land: a union of 2-3 off-centre, sheared, differently sized rounded squares (the noise then warps the coast)."""

    def __init__(self, cfg, g):
        W = g.W
        self.ts = sseed(cfg, "freeland")
        r = lambda k, lo, hi: lo + hsh(self.ts, 900 + k) % (hi - lo + 1)
        self.cn = (W - 1) // 2
        n = 2 + hsh(self.ts, 899) % 2
        self.lobes = []
        for j in range(n):
            o = 10 * j
            self.lobes.append((self.cn + r(o + 1, -W // 4, W // 4), self.cn + r(o + 2, -W // 4, W // 4), r(o + 3, LOBE[0], LOBE[1]), r(o + 4, LOBE[0], LOBE[1]), r(o + 5, -45, 45)))

    def rn(self, x, y):
        best = 1 << 30
        for cx, cy, sx, sy, shear in self.lobes:
            u = (x - cx) * 100 // sx
            v = (y - cy) * 100 // sy
            u += v * shear // 100
            a, b = abs(u) * 1024 // self.cn, abs(v) * 1024 // self.cn
            hi, lo = max(a, b), min(a, b)
            best = min(best, hi + (3 * lo * lo) // (8 * max(1, hi)))
        return best


def land_field(cfg, g, land):
    """The raw land value of every node (lobes warped by noise, bays, lakes) and the offset s0 that gives exactly the share of land asked for by the Water slider
    (land = 70 - water / 2 per cent: a quantile of the field, so it never depends on the seed)."""
    sl = cfg["sliders"]
    W, H, M = g.W, g.H, FREE_MARGIN
    NW, NH = W + 2 * M, H + 2 * M
    ts = land.ts
    A = 100 + 6 * sl["coast"] + 150
    sr = [-(1 << 30)] * (NW * NH)
    vals = []
    for yy in range(M, NH - M):
        y = yy - M
        for xx in range(M, NW - M):
            x = xx - M
            rn = land.rn(x, y)
            X, Y = fine_of(x, y)
            edge = min(X, 4 * (W - 1) - X, Y, 4 * (H - 1) - Y)
            w1 = fnoise(ts, x, y, 24) - 32768
            w2 = fnoise(ts + 1, x, y, 9) - 32768
            w0 = fnoise(ts + 6, x, y, 48) - 32768
            w3 = fnoise(ts + 9, x, y, 70) - 32768
            rnw = rn + (A * w1) // 32768 + (A * 3 // 4 * w0) // 32768 + (A // 3 * w2) // 32768 + (A * w3) // 32768
            S = -rnw * 900 // 1024 - max(0, 48 - edge) * 30
            bw = max(0, min(1024, (rn - 300) * 1024 // 300))
            b = fnoise(ts + 2, x, y, 12) - 32768
            if b > 20000:
                S -= (b - 20000) * sl["coast"] // 60 * bw // 1024
            if rn < 650 and fnoise(ts + 5, x, y, 8) > 61000 - sl["lakes"] * 120:
                S -= 4096
            sr[yy * NW + xx] = S
            vals.append(S)
    vals.sort(reverse=True)
    target = 70 - sl["water"] // 2
    s0 = -vals[target * len(vals) // 100]
    return sr, s0, vals[0] + s0


def free_field(cfg, g, lf, blobs, starts):
    """The elevation of the free land (node grid with a margin, like the layout engine): land value, detail noise, mountain humps, flat start plateaus."""
    sl = cfg["sliders"]
    W, H, M = g.W, g.H, FREE_MARGIN
    NW, NH = W + 2 * M, H + 2 * M
    sr, s0, smax = lf
    ds = sseed(cfg, "detail")
    base = (4900 - 6 * sl["water"]) * 5 // 10
    detail_amp = 600 + 24 * sl["ruggedness"]
    images = [(to_axial(b[4], b[5]), b[2], b[3]) for b in blobs]
    st = [to_axial(*s) for s in starts]
    z = [-9000] * (NW * NH)
    for yy in range(M, NH - M):
        y = yy - M
        for xx in range(M, NW - M):
            x = xx - M
            S = sr[yy * NW + xx] + s0
            if S > 0:
                S = S * 1000 // max(400, smax)       # the interior is as high as on a land-rich map, whatever the Water slider says
            h = base * S // 1024
            if h > 0:
                h += detail_amp * (fnoise(ds, x, y, 14) - 32768) // 65536
            h = cap_base(h)
            q, r = to_axial(x, y)
            mod = None
            for (iq, ir), rad8, hgt in images:
                d2e = 64 * eis(q - iq, r - ir)
                R2 = rad8 * rad8
                if d2e < R2:
                    if mod is None:
                        mod = 768 + 512 * fnoise(ds + 13, x, y, 5) // 65536
                    tt = (R2 - d2e) * 1024 // R2
                    f = ((tt * tt >> 10) * tt) >> 10
                    h += hgt * f * mod // (1024 * 1024)
            for sq, sr_ in st:
                dd = isqrt(64 * eis(q - sq, r - sr_))
                if dd < 112:
                    tt = 1024 if dd < 60 else 1024 - (dd - 60) * 1024 // 52
                    tt = (tt * tt * (3072 - 2 * tt)) >> 20
                    h = (h * (1024 - tt) + 1500 * tt) // 1024
            z[yy * NW + xx] = max(h, -9000)
    return lift_nodes(limit_slope_nodes(z, NW, NH, M, LAYOUT_SLOPE), NW, NH, M, LAYOUT_SLOPE)


def land_bfs(g, ok, src):
    d = [-1] * g.N
    d[src] = 0
    cur = [src]
    while cur:
        nxt = []
        for i in cur:
            for x, y in hex_nbrs(g, i % g.W, i // g.W):
                j = y * g.W + x
                if d[j] < 0 and ok[j]:
                    d[j] = d[i] + 1
                    nxt.append(j)
        cur = nxt
    return d


START_POOL = 56


def pick_starts(cfg, g, zb):
    """Start positions searched on the base land (before mountains): a pool of hash-ranked candidates with a dry flat disc round them; every feasible set (pairwise
    distance in the window of the Start distance slider, connected by land and not much farther by land than in the air) is scored by its smallest pairwise land
    path (the slider sets the wanted path length; far = as long as possible), and the set is drawn by hash among the near-best. None when no set fits."""
    sl = cfg["sliders"]
    ss = sseed(cfg, "starts")
    W, N = g.W, g.N
    NW = W + 2 * FREE_MARGIN
    zn = lambda i: zb[(i // W + FREE_MARGIN) * NW + i % W + FREE_MARGIN]
    good = [150 <= zn(i) <= 2800 for i in range(N)]
    dist = dist_from(g, [i for i in range(N) if not good[i]], 12)
    cand = [i for i in range(N) if dist[i] >= 9 and 12 <= i % W < W - 12 and 12 <= i // W < W - 12]
    land = [zn(i) >= -50 for i in range(N)]
    sd, n = sl["start_dist"], g.players
    sc = 85 if n == 3 else 100
    dmin, dmax = (20 + 40 * sd // 100) * sc // 100 * W // 125, (40 + 100 * sd // 100) * W // 125
    tgt = (30 + 110 * sd // 100) * W // 125
    pool = sorted(cand, key=lambda i: (hsh(ss, i), i))[:START_POOL]
    bfs = [land_bfs(g, land, i) for i in pool]
    m = len(pool)
    pd = [[-1] * m for _ in range(m)]
    for a in range(m):
        for b in range(a + 1, m):
            h = hex_dist((pool[a] % W, pool[a] // W), (pool[b] % W, pool[b] // W))
            d = bfs[a][pool[b]]
            if dmin <= h <= dmax and 0 <= d <= 2 * h + 12:
                pd[a][b] = pd[b][a] = d
    sets = []
    if n == 2:
        sets = [((a, b), pd[a][b]) for a in range(m) for b in range(a + 1, m) if pd[a][b] >= 0]
    else:
        for a in range(m):
            for b in range(a + 1, m):
                if pd[a][b] < 0:
                    continue
                for c in range(b + 1, m):
                    if pd[a][c] >= 0 and pd[b][c] >= 0:
                        sets.append(((a, b, c), min(pd[a][b], pd[a][c], pd[b][c])))
    if not sets:
        return None
    score = lambda d: -abs(d - tgt)
    best = max(score(d) for _, d in sets)
    near = [(hsh(ss + 1, sum(pool[k] * (j + 1) for j, k in enumerate(t))), t) for t, d in sets if score(d) >= best - 4 * W // 125]
    t = min(near)[1]
    return [(pool[k] % W, pool[k] // W) for k in t]


# Calibration against v11: the base terrain used to make rock by itself, so the main land keeps its mountain area by a larger default hump (percent) and chain count (percent)
FREE_MT_BOOST = 160


def free_mt_rad(sl):
    return 140 + 20 * sl["mountain_size"] // 100




def free_blobs(cfg, g, zb, starts):
    """Mountain chains: half of them lie 20-36 nodes from a start (every player gets some, at random angles), the rest anywhere on the inland; always on land
    (>= 500 high before the mountains), spaced from each other and clear of the starts. Nobody owns them: ore types are assigned over all of them."""
    sl = cfg["sliders"]
    rng = Rng(sseed(cfg, "blobs"))
    n = mt_chains(sl, rng, FREE_MT_BOOST) * len(starts)
    homes = max(n // 2, min(n, len(starts)))          # every start gets a mountain near it even when there are few
    W = g.W
    out, chains, cid = [], [], 0
    zat = lambda x, y: zb[(y + FREE_MARGIN) * (W + 2 * FREE_MARGIN) + x + FREE_MARGIN]
    for j in range(n):
        for _ in range(150):
            rad10 = mt_rad10(sl, rng) * free_mt_rad(sl) // 100
            clen, dk = 1 + rng.below(3), rng.below(6)
            if j < homes:
                d = rng.range(20, 36)
                dq, dr = ring_point(d, rng.below(6 * d))
                q0, r0 = to_axial(*starts[j % len(starts)])
                q0, r0 = q0 + dq, r0 + dr
            else:
                q0, r0 = to_axial(rng.range(6, W - 7), rng.range(6, W - 7))
            step = mt_step(rad10)
            added = 0
            for k in range(clen):
                aq, ar = q0 + DIRS6[dk][0] * step * k, r0 + DIRS6[dk][1] * step * k
                x, y = from_axial(aq, ar)
                if not (0 <= x < W and 0 <= y < W) or zat(x, y) < 500:
                    break
                if any(hex_dist((x, y), s) < rad10 * 16 // 10 // 8 + 8 for s in starts):
                    break
                if any(chains[i] != cid and eis(aq - o[7], ar - o[8]) < mt_sep(rad10, o[6]) ** 2 for i, o in enumerate(out)):
                    break
                out.append((0, 0, rad10 * 16 // 10, 4800 + 40 * sl["mountain_size"], x, y, rad10, aq, ar))
                chains.append(cid)
                added += 1
            if added:
                cid += 1
                break
    return out


def free_terrain(cfg):
    """The terrain of one attempt: (g, blobs, elev) or None when no start positions fit."""
    g = Geo(cfg["size"], 2)
    g.free, g.eis, g.players = True, True, cfg["players"]
    land = Land(cfg, g)
    lf = land_field(cfg, g, land)
    starts = pick_starts(cfg, g, free_field(cfg, g, lf, [], []))
    if starts is None:
        return None
    g.starts = starts
    g.__dict__.pop("owner_tab", None)
    blobs = free_blobs(cfg, g, free_field(cfg, g, lf, [], []), starts)
    z = free_field(cfg, g, lf, blobs, starts)
    return g, blobs, nodes_to_fine(z, g, FREE_MARGIN, g.W + 2 * FREE_MARGIN)


def terrain_problems(g, pat, water, coastal, elev):
    """Early check of a free land before any content exists: equal start plateau, similar building land within R."""
    sites = predict_sites(g, flags_for(g, pat, water, coastal, elev, {}), elev)
    R = FM.radius_for(g.W, g.starts)
    l12 = [sum(1 for p, v in sites.items() if v == "large" and hex_dist(s, p) <= 10) for s in g.starts]
    lR = [sum(1 for p, v in sites.items() if v == "large" and hex_dist(s, p) <= R) for s in g.starts]
    pr = []
    if spread(l12) > FREE_PLATEAU_TOL or min(l12) < 25:
        pr.append("start plateau")
    if spread(lR) > FREE_ROOM_TOL:
        pr.append("building land")
    return pr


def item_dist(g, d, i):
    """Path distance of an item node: its own, or for fish (water) one more than the nearest land neighbour; INF when unreachable."""
    if d[i] >= 0:
        return d[i]
    best = INF
    for x, y in hex_nbrs(g, i % g.W, i // g.W):
        j = y * g.W + x
        if d[j] >= 0:
            best = min(best, d[j] + 1)
    return best


def items_of(g, res, stones, trees, animals):
    name = {v: k for k, v in GOODS.items()}
    it = {t: [] for t in ITEM_TYPES}
    for i in sorted(res):
        n = name[res[i]]
        if n == "stone":
            it["granite"].append(i)
        elif n in ("coal", "iron", "gold", "fish"):
            it[n].append(i)
    it["rocks"] = sorted(stones)
    it["trees"] = sorted(trees)
    it["animals"] = sorted({y * g.W + x for _, x, y, _ in animals})
    return it


def access(g, coastal, water, items, dists):
    """Per player: the reach (path distance to the nearest patch of a type that is at least as near to him as to any opponent), the amounts within the path
    radii, the contested patches and the value (0-1000) of what he can use: weighted, saturating sum over the types (patches within VALUE_RADIUS; a patch an
    opponent reaches within CONTEST nodes of the owner counts half, one he reaches clearly first not at all)."""
    n = len(dists)
    out = [dict(reach={}, near={}, amt={}, eff2={}, contested={}) for _ in range(n)]
    coast_nodes = [i for i in range(g.N) if coastal[i] and not water[i]]
    for t, ids in list(items.items()) + [("coast", coast_nodes)]:
        for o in out:
            o["reach"][t] = INF
            o["near"][t] = INF
            o["amt"][t] = [0, 0, 0]
            o["eff2"][t] = 0
            o["contested"][t] = 0
        for i in ids:
            ds = [item_dist(g, dists[k], i) for k in range(n)]
            for k in range(n):
                dk = ds[k]
                if dk >= INF:
                    continue
                oth = min([ds[j] for j in range(n) if j != k] or [INF])
                o = out[k]
                o["near"][t] = min(o["near"][t], dk)
                if dk <= oth:
                    o["reach"][t] = min(o["reach"][t], dk)
                for ri, R in enumerate(ACC_RADII):
                    if dk <= R:
                        o["amt"][t][ri] += 1
                if dk <= VALUE_RADIUS and t != "coast":
                    share = 2 if dk + CONTEST <= oth else (1 if dk - CONTEST < oth else 0)
                    o["eff2"][t] += share
                    o["contested"][t] += share == 1
    for o in out:
        tot = 0
        o["sat"] = {}
        for t in ITEM_TYPES:
            e = o["eff2"][t]
            o["sat"][t] = e * 1000 // (e + 2 * ACC_HALF[t])
            tot += ACC_WEIGHT[t] * o["sat"][t]
        o["value"] = tot // sum(ACC_WEIGHT.values())
    return out


def access_problems(acc, tol, present):
    """The hard gates of the access model: list of (kind, player, type) - 'missing' (a type is not owned within its distance) and 'value' (poorest, richest).
    An ore type that exists nowhere on the map (few or no mountains: the user's choice) is nobody's advantage and not required; `present` lists the types that exist."""
    pr = []
    for k, o in enumerate(acc):
        for t in tuple(t for t in ORES if t in present) + ("rocks", "trees", "coast"):
            if o["reach"][t] > ACC_MAXD[t]:
                pr.append(("missing", k, t))
        if o["reach"]["animals"] > ACC_MAXD["animals"] and o["reach"]["fish"] > ACC_MAXD["fish"]:
            pr.append(("missing", k, "animals"))
    vals = [o["value"] for o in acc]
    if (max(vals) - min(vals)) * 100 // max(1, max(vals)) > tol:
        pr.append(("value", vals.index(min(vals)), vals.index(max(vals))))
    return pr


def ore_patches(g, res):
    """Ore patches: hex-connected groups of ore nodes of one type -> list of (type, [node ids])."""
    out = []
    for t in ORES:
        nodes = {i for i, v in res.items() if v == GOODS[ORE_GOOD[t]]}
        for comp in node_components(g, nodes):
            out.append((t, [y * g.W + x for x, y in comp]))
    return out


def ores_present(g, res):
    return {t for t in ORES if any(v == GOODS[ORE_GOOD[t]] for v in res.values())}


def balance_free(cfg, g, pat, water, coastal, res, stones, trees, animals, dists):
    """The deterministic balancer of the access model: while a gate fails, retype a patch next to the player who lacks a type, start a patch on free rock nodes
    in his reach, grow a patch of the poorer player's scarcest ore, or thin the richer player's most saturated ore (fixed hash priorities, ore only).
    Returns (res, access, ok)."""
    n = len(g.starts)
    tol = value_tol(cfg)
    hk = hsh(sseed(cfg, "balance"), g.W)
    res = dict(res)
    for _ in range(60):
        acc = access(g, coastal, water, items_of(g, res, stones, trees, animals), dists)
        pr = access_problems(acc, tol, ores_present(g, res))
        if not pr:
            return res, acc, True
        pats = ore_patches(g, res)
        if pr[0][0] == "missing":
            _, k, t = pr[0]
            if t not in ORES:
                return res, acc, False
            cnt = {}
            for pt, _ids in pats:
                cnt[pt] = cnt.get(pt, 0) + 1
            best = None
            for pi, (pt, ids) in enumerate(pats):
                if pt == t or cnt[pt] < 2:
                    continue
                dk = min([dists[k][i] for i in ids if dists[k][i] >= 0] or [INF])
                dother = min([dists[j][i] for j in range(n) if j != k for i in ids if dists[j][i] >= 0] or [INF])
                if dk <= ACC_MAXD[t] - 3 and dk <= dother and (best is None or (dk, pi) < best[:2]):
                    best = (dk, pi, ids)
            if best is not None:
                for i in best[2]:
                    res[i] = GOODS[ORE_GOOD[t]]
                continue
            seeds = [i for i in range(g.N) if i not in res and pclass(pat[i]) == "Rock" and not water[i] and 0 <= dists[k][i] <= ACC_MAXD[t] - 3
                     and all(not (0 <= dists[j][i] < dists[k][i]) for j in range(n) if j != k)]
            if not seeds:
                return res, acc, False
            start = min(seeds, key=lambda i: (dists[k][i], i))
            patch, frontier = [start], [start]
            while frontier and len(patch) < 14:
                nxt = []
                for i in frontier:
                    for x, y in sorted(hex_nbrs(g, i % g.W, i // g.W), key=lambda q: (hsh(hk + 2, q[1] * g.W + q[0]), q[1] * g.W + q[0])):
                        j = y * g.W + x
                        if j not in res and j not in patch and pclass(pat[j]) == "Rock" and not water[j] and len(patch) < 14:
                            patch.append(j)
                            nxt.append(j)
                frontier = nxt
            for i in patch:
                res[i] = GOODS[ORE_GOOD[t]]
            continue
        _, p, r = pr[0]
        sat = acc[p]["sat"]
        grown = False
        for t in sorted(ORES, key=lambda t: (sat[t], ORES.index(t))):
            for pt, ids in pats:
                if pt != t:
                    continue
                dp = min([dists[p][i] for i in ids if dists[p][i] >= 0] or [INF])
                dr = min([dists[r][i] for i in ids if dists[r][i] >= 0] or [INF])
                if dp > VALUE_RADIUS - 6 or dp + CONTEST > dr:
                    continue
                cand = set()
                for i in ids:
                    for x, y in hex_nbrs(g, i % g.W, i // g.W):
                        j = y * g.W + x
                        if j not in res and pclass(pat[j]) == "Rock" and not water[j] and 0 <= dists[p][j] <= VALUE_RADIUS:
                            cand.add(j)
                if cand:
                    for j in sorted(cand, key=lambda j: (hsh(hk, j), j))[:10]:
                        res[j] = GOODS[ORE_GOOD[t]]
                    grown = True
                    break
            if grown:
                break
        if grown:
            continue
        sat_r = acc[r]["sat"]
        t = max(ORES, key=lambda t: (sat_r[t], ORES.index(t)))
        ids = [i for pt, pids in pats if pt == t for i in pids if 0 <= dists[r][i] <= VALUE_RADIUS
               and dists[r][i] + CONTEST <= min(dists[j][i] if dists[j][i] >= 0 else INF for j in range(n) if j != r)]
        if len(ids) <= 6:
            return res, acc, False
        keep = min(ids, key=lambda i: (dists[r][i], i))
        for i in sorted((i for i in ids if i != keep), key=lambda i: (-hsh(hk + 1, i), i))[:6]:
            del res[i]
    acc = access(g, coastal, water, items_of(g, res, stones, trees, animals), dists)
    return res, acc, not access_problems(acc, tol, ores_present(g, res))


def passable_nodes(g, water, grid):
    return [not water[i] and not grid[i] & 1 for i in range(g.N)]


def free_report(r, m):
    """Gate of the free layout on the finished map: start room and reach as for every layout, plus the access model (what every player can use)."""
    g, cfg = r.g, r.cfg
    W = g.W
    acc, dists = r.access
    problems = []
    if min(p["buildable"] for p in m["players"]) < HOME_SITES_MIN:
        problems.append(f"a start has fewer than {HOME_SITES_MIN} large/medium building sites within {m['radius']} nodes: {[p['buildable'] for p in m['players']]}")
    if cfg["sliders"]["stones"] > 0 and min(p["stones"] for p in m["players"]) < STONE_MIN_GATE:
        problems.append(f"a start has fewer than {STONE_MIN_GATE} rocks (stone deposits) within {m['radius']} nodes: {[p['stones'] for p in m['players']]}")
    if cfg["sliders"]["animals"] > 0 and min(p["animals"] for p in m["players"]) < ANIMAL_MIN_GATE:
        problems.append(f"a start has fewer than {ANIMAL_MIN_GATE} animals within {m['radius']} nodes: {[p['animals'] for p in m['players']]}")
    if any(p["path"] < 0 for p in m["players"]):
        problems.append("a start cannot reach its nearest opponent by land")
    elif min(p["bottleneck"] for p in m["players"]) < MIN_BOTTLENECK:
        problems.append(f"passage to the nearest opponent narrower than {MIN_BOTTLENECK} nodes")
    for p in m["players"]:
        sx, sy = p["start"]
        p["continent"] = r.ids[sy * W + sx]
        p["start_site"] = r.sites.get((sx, sy))
        if p["start_site"] != "large":
            problems.append(f"P{p['player']} start is not a large site")
    if len({p["continent"] for p in m["players"]}) != 1:
        problems.append("starts are not on one continent")
    l12 = [sum(1 for q, v in r.sites.items() if v == "large" and hex_dist(s, q) <= 10) for s in g.starts]
    if spread(l12) > FREE_PLATEAU_TOL:
        problems.append(f"start plateau differs: large sites within 10 nodes {l12}")
    if spread([p["large"] for p in m["players"]]) > FREE_ROOM_TOL:
        problems.append(f"large building sites within {m['radius']} nodes differ: {[p['large'] for p in m['players']]}")
    for kind, a, b in access_problems(acc, value_tol(cfg), ores_present(g, r.res)):
        if kind == "missing":
            problems.append(f"P{a + 1} cannot reach {b} within {ACC_MAXD[b if b in ACC_MAXD else 'coast']} nodes")
        else:
            problems.append(f"resource value differs by more than {value_tol(cfg)} % (P{a + 1} {acc[a]['value'] // 10} vs P{b + 1} {acc[b]['value'] // 10})")
    if r.harbors:
        homes = [sp for sp in r.harbors if sp["kind"] == "home"]
        for k, p in enumerate(m["players"]):
            ds = sorted(item_dist(g, dists[k], sp["y"] * W + sp["x"]) for sp in homes)
            p["harbors"] = sum(1 for d in ds if d <= 25)
            p["harbor_nearest"] = ds[0] if ds else -1
            if homes and (not ds or ds[0] > FREE_HARBOR_DIST):
                problems.append(f"P{k + 1} has no harbour spot within {FREE_HARBOR_DIST} nodes")
        sp_problems, m["sea"] = sea_report(r)
        problems += sp_problems
    vals = [o["value"] for o in acc]
    m["free"] = True
    m["tolerance"] = value_tol(cfg)
    m["balance_score"] = max(0, 100 - 2 * ((max(vals) - min(vals)) * 100 // max(1, max(vals))))
    m["access"] = [dict(reach={t: (-1 if v >= INF else v) for t, v in o["reach"].items()}, near={t: (-1 if v >= INF else v) for t, v in o["near"].items()},
                        amount=o["amt"], contested=o["contested"], sat=o["sat"], value=o["value"]) for o in acc]
    m["problems"] = problems
    m["fair"] = not problems
    m["mirror"] = mirror_similarity(r)
    return m


def mirror_similarity(r):
    """How much the map is a copy of itself under the symmetry of its player count (point reflection for 2 players, 120 degree rotation for 3), chance-corrected
    (Cohen's kappa in per cent: 100 = a perfect copy, about 0 = unrelated): land = land / water, rock = mountain / no mountain; trees = per cent of the trees whose
    image carries a tree."""
    g = r.g
    if g.players not in (2, 3):
        return None
    if g.players == 2:
        imgs = [Geo(g.W, 2).P(i % g.W, i // g.W) for i in range(g.N)]
    else:
        gr = RotGeo(g.W, 3)
        imgs = [gr.image(i % g.W, i // g.W, 2) for i in range(g.N)]

    def kappa(flags):
        a = b = n = 0
        for i, (x, y) in enumerate(imgs):
            if 0 <= x < g.W and 0 <= y < g.H:
                f1, f2 = flags[i], flags[y * g.W + x]
                n += 1
                a += f1 == f2
                b += f1
        pe = (b * b + (n - b) * (n - b)) * 1000 // (n * n)
        return round((a * 1000 // n - pe) * 100 / max(1, 1000 - pe), 1)
    tr = list(r.trees)
    hit = sum(1 for i in tr if 0 <= imgs[i][0] < g.W and 0 <= imgs[i][1] < g.H and (imgs[i][1] * g.W + imgs[i][0]) in r.trees)
    return dict(land=kappa([not w for w in r.water]), rock=kappa([pclass(p) == "Rock" for p in r.pat]), trees=round(100.0 * hit / max(1, len(tr)), 1) if tr else 100.0)


class Result:
    pass


def generate(cfg, elev_hook=None):
    """The map for a config. Free layout (algorithm v11): the land is drawn up to FREE_TRIES times until its start rooms agree and the access gates pass; the first
    attempt that passes wins, otherwise the attempt with the fewest problems (reported as unfair). elev_hook(g, elev) -> elev is a research hook
    (tools/s2m_harbor_probe.py) applied to the finished elevation; None for the product."""
    cfg = resolve(cfg)
    if not free_applicable(cfg):
        return generate_once(cfg, elev_hook)
    best = None
    for t in range(FREE_TRIES):
        r = generate_once(dict(cfg, _try=t), elev_hook, early=True)
        if r is None:
            continue
        r.report["attempt"] = t
        if r.report["fair"]:
            best = r
            break
        if best is None or len(r.report["problems"]) < len(best.report["problems"]):
            best = r
    t = FREE_TRIES
    while best is None and t < FREE_TRIES + 40:      # no attempt passed the early check: take the first land that has start positions at all
        best = generate_once(dict(cfg, _try=t), elev_hook)
        t += 1
    if best is None:
        raise ValueError("no start positions fit on this land: try another seed or a larger map")
    best.report.setdefault("attempt", t - 1)
    best.cfg = cfg
    return best


def generate_once(cfg, elev_hook=None, early=False):
    """One pass of the pipeline for a resolved config; with early=True a free land whose start rooms differ is rejected (None) before the content is generated."""
    if free_applicable(cfg):
        ft = free_terrain(cfg)
        if ft is None:
            return None
        g, blobs, elev = ft
        central = None
    elif cfg["layout"] != "classic":
        g = RotGeo(cfg["size"], cfg["players"]) if cfg["players"] in (3, 5, 6) else Geo(cfg["size"], cfg["players"])
        ctx = LayoutCtx(cfg, g)
        blobs, central = make_blobs_layout(cfg, g, ctx)
        elev = build_elevation_layout(cfg, g, ctx, blobs, central)
        blobs = blobs + ctx.island_blobs
    elif cfg["players"] in (3, 5, 6):
        g = RotGeo(cfg["size"], cfg["players"])
        blobs, central = make_blobs_rot(cfg, g)
        elev = build_elevation_rot(cfg, g, blobs, central)
    else:
        g = Geo(cfg["size"], cfg["players"])
        blobs, central = make_blobs(cfg, g)
        elev = build_elevation(cfg, g, blobs, central)
    if cfg["layout"] != "seafaring":
        elev = sea_deepen(g, elev)               # shipped-like deep sea for every layout (the Seafaring layout deepens inside its elevation stage)
    if elev_hook is not None:
        elev = elev_hook(g, elev)
    water = derive_water(elev, g)
    coastal = derive_coastal(water, g)
    g.water = water
    pat = build_patterns(cfg, g, elev, water, coastal)
    if early and g.free and terrain_problems(g, pat, water, coastal, elev):
        return None
    harbors, harbor_report = pick_harbors(cfg, g, pat, water, coastal, elev)
    ore = pick_ore(cfg, g, pat, blobs, central)
    fish = pick_fish(cfg, g, water)
    stones = pick_stones(cfg, g, pat, elev, coastal)
    trees = pick_trees(cfg, g, pat, coastal, elev, stones)
    res = replicate(g, {**ore, **fish})
    res = apply_ore_variety(cfg, g, res)
    trees = vary_species(cfg, g, replicate(g, trees), "tree")
    stones = vary_species(cfg, g, replicate(g, stones), "stone")
    if harbors:
        more_t, more_s = stock_islands(cfg, g, pat, coastal, elev, trees, stones)
        trees, stones = {**trees, **vary_species(cfg, g, more_t, "tree")}, {**stones, **vary_species(cfg, g, more_s, "stone")}
    deposits = {**trees, **stones}
    dood = vary_doodads(cfg, g, pick_doodads(cfg, g, pat, water, deposits))
    animals = pick_animals(cfg, g, pat, coastal, deposits, elev)
    grid = flags_for(g, pat, water, coastal, elev, deposits)
    if g.free:                                   # the balancer evens out what the players can reach by moving ore only
        ok = passable_nodes(g, water, grid)
        dists = [land_bfs(g, ok, y * g.W + x) for x, y in g.starts]
        res, acc, _ = balance_free(cfg, g, pat, water, coastal, res, stones, trees, animals, dists)
    ids, recs = build_continents(g, water, grid)
    for sp in harbors:
        ids[sp["y"] * g.W + sp["x"]]
        recs[ids[sp["y"] * g.W + sp["x"]]]["pos"].append((sp["x"], sp["y"]))
    sites = predict_sites(g, grid, elev)
    r = Result()
    r.cfg, r.g, r.elev, r.water, r.coastal, r.pat, r.res, r.trees, r.stones, r.deposits = cfg, g, elev, water, coastal, pat, res, trees, stones, deposits
    r.doodads, r.grid, r.ids, r.recs, r.sites, r.blobs, r.central = dood, grid, ids, recs, sites, blobs, central
    r.animals = animals
    r.harbors, r.harbor_report = harbors, harbor_report
    if g.free:
        r.access = (acc, dists)
    r.report = fairness_report(r)
    return r


def payload_of(r):
    g, cfg = r.g, r.cfg
    js = sseed(cfg, "jitter")
    deps = [(t, i % g.W, i // g.W, hsh(js, i) % 3) for i, t in sorted(r.deposits.items())]
    dood = [(t, i % g.W, i // g.W, hsh(js + 1, i) % 4, hsh(js + 2, i) % 4) for i, t in r.doodads]
    guid = (hsh(sseed(cfg, "guid"), 1).to_bytes(8, "little") + hsh(sseed(cfg, "guid"), 2).to_bytes(8, "little"))
    return s2m_format.build_payload(g.W, g.H, g.starts, cfg["name"], guid, r.elev, r.pat, r.grid, r.res, r.ids, r.recs, deps, dood, r.animals)


def preview_pixels(r):
    """128x128 thumbnail (tools/s2m_preview.py): pattern palette, depth-shaded water, relief, tree and flower tints, bilinear; never ore, rocks, fish, animals or starts."""
    g = r.g
    W = g.W
    z = [node_z(r.elev, g.EW, i % W, i // W) for i in range(g.N)]
    cls = [pclass(p) for p in r.pat]
    tint = [0] * g.N
    for i, t in r.trees.items():
        nm = TREE_NAMES.get(t, "")
        tint[i] = 1 if nm.startswith("Fir") else (3 if nm.startswith("Birch") else 2)
    for i, _ in r.doodads:
        if not tint[i]:
            tint[i] = 5
    return s2m_preview.render(W, s2m_preview.node_colours(W, r.pat, cls, z, r.water, tint), [t if t in (1, 2, 3) else 0 for t in tint])


def write(r, outdir):
    os.makedirs(outdir, exist_ok=True)
    name = r.cfg["name"]
    s2m = s2m_container.encode(payload_of(r))
    bmp = s2m_format.build_bmp(preview_pixels(r))
    open(os.path.join(outdir, name + ".s2m"), "wb").write(s2m)
    open(os.path.join(outdir, name + ".bmp"), "wb").write(bmp)
    open(os.path.join(outdir, name + "_fairness.json"), "w").write(json.dumps({"config": r.cfg, "algo": ALGO, "fairness": r.report}, indent=1, default=list) + "\n")
    return s2m, bmp


def main(a):
    if not a:
        sys.exit(__doc__)
    out, cfg, show_hash = a[0], {}, False
    i = 1
    while i < len(a):
        k = a[i]
        if k == "--config":
            cfg.update(json.load(open(a[i + 1]))); i += 2
        elif k in ("--seed", "--size", "--players"):
            cfg[k[2:]] = int(a[i + 1]); i += 2
        elif k in ("--preset", "--terrain", "--name", "--layout"):
            cfg[k[2:]] = a[i + 1]; i += 2
        elif k == "--roll":                      # re-roll one group of random streams: --roll ore=7
            g_, v = a[i + 1].split("=")
            cfg.setdefault("rolls", {})[g_] = int(v); i += 2
        elif k == "--set":
            s, v = a[i + 1].split("=")
            cfg.setdefault("sliders", {})[s] = int(v); i += 2
        elif k == "--hash":
            show_hash = True; i += 1
        else:
            sys.exit("unknown option " + k)
    r = generate(cfg)
    s2m, bmp = write(r, out)
    rep = r.report
    print(f"{r.cfg['name']}: {r.g.W}x{r.g.W}, {r.cfg['players']}p, water {sum(r.water)}, deposits {len(r.deposits)} (stones {len(r.stones)}), goods {len(r.res)}, "
          f"doodads {len(r.doodads)}, continents {len(r.recs)}; fair={rep['fair']} {rep['problems']}")
    if show_hash:
        print("sha256 s2m", hashlib.sha256(s2m).hexdigest())
        print("sha256 bmp", hashlib.sha256(bmp).hexdigest())


if __name__ == "__main__":
    main(sys.argv[1:])
