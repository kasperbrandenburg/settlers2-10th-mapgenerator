package gen

import "testing"

// rockRegions are the hex-connected mountain (rock pattern) regions of at least 6 nodes: their count and the number of nodes.
func rockRegions(r *Result) (count, nodes int, sizes []int) {
	g := r.G
	set := map[int]bool{}
	for i := 0; i < g.N; i++ {
		if pclass(r.Pat[i]) == "Rock" && !r.Water[i] {
			set[i] = true
		}
	}
	for _, c := range g.nodeComponents(set) {
		if len(c) >= 6 {
			count++
			nodes += len(c)
			sizes = append(sizes, len(c))
		}
	}
	return
}

func mountainStats(t *testing.T, layout string, mt, ms int, seeds uint32) (meanCount, meanSize, smallShare float64) {
	t.Helper()
	regions, nodes, small := 0, 0, 0
	for seed := uint32(1); seed <= seeds; seed++ {
		r, err := Generate(Config{Seed: seed, Preset: "free", Players: 2, Layout: layout, Size: 125, Sliders: map[string]int{"mountains": mt, "mountain_size": ms}})
		if err != nil {
			t.Fatal(err)
		}
		c, n, sizes := rockRegions(r)
		regions += c
		nodes += n
		for _, s := range sizes {
			if s < 60 {
				small++
			}
		}
	}
	if regions == 0 {
		return 0, 0, 0
	}
	return float64(regions) / float64(seeds), float64(nodes) / float64(regions), float64(small) / float64(regions)
}

// TestMountainSliders (algorithm v12, docs/rules/mountains.md, issue #29): Mountains = number of mountains, Mountain size = their size, "none" is none, and lots of
// small mountains give many small mountains, in the round island and in the free layout.
func TestMountainSliders(t *testing.T) {
	seeds := uint32(6)
	if testing.Short() {
		seeds = 4
	}
	for _, layout := range []string{"classic", "ragged"} {
		if c, _, _ := mountainStats(t, layout, 0, 50, seeds); c != 0 {
			t.Errorf("%s: Mountains 0 still gives %.1f mountain regions", layout, c)
		}
		c25, _, _ := mountainStats(t, layout, 25, 0, seeds)
		c50, _, _ := mountainStats(t, layout, 50, 0, seeds)
		c100, _, small := mountainStats(t, layout, 100, 0, seeds)
		if !(c25 < c50 && c50 < c100) {
			t.Errorf("%s: the number of small mountains does not rise with the Mountains slider: %.1f %.1f %.1f", layout, c25, c50, c100)
		}
		if c100 < 3*c25/2 || c100 < 6 {
			t.Errorf("%s: Mountains 100 with small size gives only %.1f mountains (25: %.1f)", layout, c100, c25)
		}
		if small < 0.5 {
			t.Errorf("%s: only %.0f %% of the small mountains are small (< 60 nodes)", layout, 100*small)
		}
		_, s0, _ := mountainStats(t, layout, 50, 0, seeds)
		_, s50, _ := mountainStats(t, layout, 50, 50, seeds)
		_, s100, _ := mountainStats(t, layout, 50, 100, seeds)
		if !(s0*2 < s50 && s50*1.5 < s100) {
			t.Errorf("%s: the mean mountain size does not rise with the Mountain size slider: %.0f %.0f %.0f", layout, s0, s50, s100)
		}
	}
}

// TestIslandMountains: the neutral islands of the Seafaring layout get a mountain with ore (neutral islands may differ, every resource island is worth sailing to).
func TestIslandMountains(t *testing.T) {
	seeds := 10
	if testing.Short() {
		seeds = 6
	}
	islands, withOre, types := 0, 0, map[string]bool{}
	for seed := 1; seed <= seeds; seed++ {
		r, err := Generate(Config{Seed: uint32(seed), Preset: "islands", Players: 2, Layout: "seafaring", Size: 125})
		if err != nil {
			t.Fatal(err)
		}
		if r.Report.Sea == nil {
			continue
		}
		for _, in := range r.Report.Sea.Islands {
			if !in.ResourceIsland {
				continue
			}
			islands++
			n := 0
			for ty, c := range in.Ore {
				if c > 0 {
					types[ty] = true
					n += c
				}
			}
			if n > 0 && in.Mountain >= 6 {
				withOre++
			}
		}
	}
	if islands < 6 {
		t.Fatalf("only %d resource islands in %d seafaring maps", islands, seeds)
	}
	if float64(withOre) < 0.9*float64(islands) {
		t.Errorf("only %d of %d resource islands have a mountain with ore", withOre, islands)
	}
	if len(types) < 3 {
		t.Errorf("the ore on the islands is not varied: %v", types)
	}
}

// TestMainLandMountainsKeptAtDefaults (owner feedback on #31): at the default sliders the land of the players has at least as much mountain (rock nodes) as the
// previous algorithm v11 gave; the island mountains are an addition. Reference = mean over seeds 1-6 of v11 (tools/s2m_gen5.py of v0.2.0-dev, 2026-12).
func TestMainLandMountainsKeptAtDefaults(t *testing.T) {
	cases := []struct {
		layout  string
		players int
		size    int
		sl      map[string]int
		rock    float64
	}{
		{"classic", 2, 125, nil, 1944}, {"classic", 4, 125, nil, 4150}, {"classic", 3, 125, nil, 1580}, {"classic", 6, 175, nil, 1597},
		{"ragged", 2, 125, map[string]int{"land_shape": 0}, 1598}, {"ragged", 2, 125, nil, 1509}, {"ragged", 3, 125, nil, 1701},
		{"river", 2, 125, nil, 1339}, {"archipelago", 2, 125, nil, 1288}, {"lakes", 2, 125, nil, 534}, {"walls", 2, 125, nil, 728},
		{"seafaring", 2, 125, nil, 924}, {"seafaring", 2, 151, nil, 2169},
	}
	for _, c := range cases {
		if testing.Short() && c.size > 125 {
			continue
		}
		sum := 0
		for seed := uint32(1); seed <= 6; seed++ {
			r, err := Generate(Config{Seed: seed, Preset: "free", Players: c.players, Layout: c.layout, Size: c.size, Sliders: c.sl})
			if err != nil {
				t.Fatal(err)
			}
			g := r.G
			member := make([]bool, g.N)
			for i := range member {
				member[i] = !r.Water[i]
			}
			mass := map[int]int{}
			for k, comp := range nodeComps(g, member) {
				for _, i := range comp {
					mass[i] = k + 1
				}
			}
			home := map[int]bool{}
			for _, s := range g.Starts {
				home[mass[s.y*g.W+s.x]] = true
			}
			for i := 0; i < g.N; i++ {
				if pclass(r.Pat[i]) == "Rock" && !r.Water[i] && home[mass[i]] {
					sum++
				}
			}
		}
		if mean := float64(sum) / 6; mean < c.rock {
			t.Errorf("%s %dp size %d %v: %.0f rock nodes on the home land, v11 had %.0f", c.layout, c.players, c.size, c.sl, mean, c.rock)
		}
	}
}
