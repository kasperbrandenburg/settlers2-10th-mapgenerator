#!/usr/bin/env python3
"""Golden fixtures for the generator oracle: config -> sha256 of the .s2m and .bmp (hashes only; nothing from the game is stored).

  python3 tools/s2m_golden.py --update   # rewrite tests/golden/golden.json from this Python oracle (after an intentional algo change)
  python3 tools/s2m_golden.py            # verify the Python oracle against the file (all CPUs)
  python3 tools/s2m_golden.py --quick    # only maps up to 125x125 (CI on every push; the release runs the full set)
The Go test (app/internal/gen/golden_test.go) checks the same file, so Python and Go are byte-identical for every listed config.
"""
import hashlib
import json
import multiprocessing
import os
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import s2m_container  # noqa: E402
import s2m_format  # noqa: E402
import s2m_gen5 as G  # noqa: E402

FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "tests", "golden", "golden.json")
CONFIGS = [
    dict(seed=1, preset="islands"),
    dict(seed=2, preset="continent"),
    dict(seed=3, preset="highlands"),
    dict(seed=4, preset="gold_rush"),
    dict(seed=5, preset="in_the_woods"),
    dict(seed=6, preset="continent", players=4),
    dict(seed=7, preset="gold_rush", players=4, size=151),
    dict(seed=8, preset="islands", size=81),
    dict(seed=9, preset="highlands", size=171),
    dict(seed=10, preset="continent", terrain="mediterran"),
    dict(seed=11, preset="free", terrain="desert", players=4, size=101),
    dict(seed=12, preset="islands", terrain="lava"),
    dict(seed=13, preset="free", sliders=dict(water=0, ruggedness=0, mountains=0, mountain_size=0, ore=0, stones=0, fish=0, trees=0, doodads=0, start_clear=0)),
    dict(seed=14, preset="free", sliders=dict(water=100, ruggedness=100, mountains=100, mountain_size=100, ore=100, ore_central=100, stones=100, fish=100,
                                              trees=100, forest_clumping=100, tree_barrier=100, doodads=100, start_clear=100)),
    dict(seed=4294967295, preset="gold_rush", players=2, size=255),
    dict(seed=15, preset="continent", players=3, size=101),
    dict(seed=16, preset="gold_rush", players=3, size=151),
    dict(seed=17, preset="islands", players=5),
    dict(seed=18, preset="in_the_woods", players=5, size=151),
    dict(seed=19, preset="highlands", players=6),
    dict(seed=20, preset="gold_rush", players=6, size=175, terrain="mediterran"),
    dict(seed=22, preset="continent", players=2, layout="ragged"),
    dict(seed=23, preset="highlands", players=2, layout="river", size=151),
    dict(seed=24, preset="islands", players=4, layout="walls"),
    dict(seed=25, preset="gold_rush", players=4, layout="archipelago", size=151),
    dict(seed=26, preset="in_the_woods", players=3, layout="lakes", size=125),
    dict(seed=27, preset="continent", players=6, layout="river", size=151),
    dict(seed=28, preset="highlands", players=5, layout="ragged", sliders=dict(ore_variety=60, coast=90)),
    dict(seed=29, preset="highlands", players=2, layout="classic", sliders=dict(ore_variety=100)),
    dict(seed=30, preset="continent", players=4, layout="river", sliders=dict(ore_variety=100, channels=100, fords=100)),
    dict(seed=31, preset="islands", players=3, layout="archipelago", sliders=dict(islands=100, fords=0, ore_variety=40)),
    dict(seed=32, preset="gold_rush", players=6, layout="walls", terrain="desert", size=175),
    dict(seed=33, preset="highlands", players=2, layout="walls", sliders=dict(mountains=100, fords=0, coast=0)),
    dict(seed=34, preset="highlands", players=2, sliders=dict(ore_mixing=100)),
    dict(seed=35, preset="gold_rush", players=4, layout="ragged", sliders=dict(ore_variety=100, ore_mixing=30)),
    dict(seed=36, preset="continent", players=6, sliders=dict(ore_variety=100, ore=100)),
    dict(seed=37, preset="highlands", players=3, layout="walls", size=151, sliders=dict(ore_variety=100, mountain_size=100, ore=30)),
    dict(seed=40, preset="islands", players=2, layout="seafaring", size=125),
    dict(seed=41, preset="continent", players=2, layout="seafaring", size=151, sliders=dict(islands=100, island_size=80, sea_width=20, harbors=100, harbor_dist=0)),
    dict(seed=42, preset="highlands", players=4, layout="seafaring", size=201, sliders=dict(harbors=20, sea_width=100)),
    dict(seed=43, preset="islands", players=2, layout="seafaring", size=125, terrain="mediterran", sliders=dict(ore_variety=50, harbor_dist=100)),
    dict(seed=44, preset="highlands", players=2, layout="seafaring", size=125, rolls=dict(land=3, ore=7, forest=1, stones=2, animals=5, decor=9, islands=4, harbors=6)),
    dict(seed=45, preset="continent", players=4, rolls=dict(ore=4294967295, stones=11), sliders=dict(stones=80, animals=70)),
    dict(seed=46, preset="in_the_woods", players=2, layout="seafaring", size=125, sliders=dict(trees=100, tree_barrier=100, stones=100, animals=100, start_clear=100)),
    dict(seed=47, preset="continent", players=2, layout="ragged", sliders=dict(harbors=100, harbor_dist=0)),
    dict(seed=48, preset="islands", players=3, layout="river", size=151, sliders=dict(harbors=70)),
    dict(seed=49, preset="highlands", players=5, layout="lakes", size=151, sliders=dict(harbors=0)),
    dict(seed=50, preset="gold_rush", players=6, layout="walls", size=175, rolls=dict(harbors=9)),
    dict(seed=21, preset="free", players=6, size=125, sliders=dict(water=0, ruggedness=100, mountains=100, mountain_size=100, ore=100, ore_central=100,
                                                                 stones=100, fish=100, trees=100, forest_clumping=0, tree_barrier=100, doodads=100, start_clear=100)),
    # free layout (algorithm v11): 2 and 3 players on the ragged layout, Land shape above 0 (the default)
    dict(seed=51, preset="gold_rush", players=3, layout="ragged", size=125, sliders=dict(start_dist=20, res_variety=80)),
    dict(seed=52, preset="continent", players=2, layout="ragged", size=101, sliders=dict(start_dist=100, water=70, harbors=70)),
    dict(seed=53, preset="highlands", players=2, layout="ragged", size=125, sliders=dict(res_variety=0, mountains=80, trees=70)),
    dict(seed=54, preset="islands", players=3, layout="ragged", size=151, sliders=dict(start_dist=70)),
    # mountain sliders and island mountains (algorithm v12)
    dict(seed=55, preset="free", players=2, layout="ragged", sliders=dict(mountains=100, mountain_size=0)),
    dict(seed=56, preset="free", players=2, layout="classic", sliders=dict(mountains=0, ore=80)),
    dict(seed=57, preset="islands", players=2, layout="seafaring", size=151, sliders=dict(mountains=70, mountain_size=20, island_size=100, ore=80)),
    dict(seed=58, preset="highlands", players=3, layout="river", size=125, sliders=dict(mountains=60, mountain_size=10)),
]
# the same ragged configs with Land shape 0 (exact mirror copies)
CONFIGS += [dict(c, sliders=dict(c.get("sliders", {}), land_shape=0)) for c in CONFIGS[:50] if c.get("layout") == "ragged" and c.get("players", 2) in (2, 3)]


def digest(cfg):
    r = G.generate(cfg)
    payload = G.payload_of(r)
    s2m = s2m_container.encode(payload)
    bmp = s2m_format.build_bmp(G.preview_pixels(r))
    return {"config": r.cfg, "sha256_s2m": hashlib.sha256(s2m).hexdigest(), "sha256_bmp": hashlib.sha256(bmp).hexdigest(), "fair": r.report["fair"]}


def main(a):
    if "--update" in a:
        t = time.time()
        with multiprocessing.Pool() as pool:
            out = pool.map(digest, CONFIGS)
        print(f"{len(out)} configs, {time.time() - t:.0f}s")
        json.dump({"algo": G.ALGO, "cases": out}, open(FILE, "w"), indent=1)
        open(FILE, "a").write("\n")
        return
    want = json.load(open(FILE))
    cases = want["cases"]
    if "--quick" in a:
        cases = [c for c in cases if c["config"].get("size", 125) <= 125]
    with multiprocessing.Pool() as pool:
        gots = pool.map(digest, [c["config"] for c in cases])
    bad = 0
    for case, got in zip(cases, gots):
        ok = got["sha256_s2m"] == case["sha256_s2m"] and got["sha256_bmp"] == case["sha256_bmp"]
        bad += not ok
        print("OK  " if ok else "FAIL", case["config"]["name"])
    sys.exit(1 if bad else 0)


if __name__ == "__main__":
    main(sys.argv[1:])
