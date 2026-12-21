package gen

import "testing"

// Stable generation (ADR 0018, docs/rules/stable-generation.md): a slider changes what it governs and leaves the rest of the map alone.
type layerSet struct {
	home                                       map[int][2]int // land mass of player 1: node -> height, pattern
	trees, stones, ore, fish, animals, doodads map[int]bool
}

func layersOf(r *Result) layerSet {
	g := r.G
	l := layerSet{home: map[int][2]int{}, trees: map[int]bool{}, stones: map[int]bool{}, ore: map[int]bool{}, fish: map[int]bool{}, animals: map[int]bool{}, doodads: map[int]bool{}}
	s := g.Starts[0]
	st := []int{s.y*g.W + s.x}
	l.home[st[0]] = [2]int{NodeHeight(r, st[0]), int(r.Pat[st[0]])}
	for len(st) > 0 {
		i := st[len(st)-1]
		st = st[:len(st)-1]
		for _, p := range neighbours(i%g.W, i/g.W, g.W, g.H) {
			j := p.y*g.W + p.x
			if _, seen := l.home[j]; !seen && !r.Water[j] {
				l.home[j] = [2]int{NodeHeight(r, j), int(r.Pat[j])}
				st = append(st, j)
			}
		}
	}
	for i := range r.Trees {
		l.trees[i] = true
	}
	for i := range r.Stones {
		l.stones[i] = true
	}
	for i, t := range r.Res {
		if t == goodFishID() {
			l.fish[i] = true
		} else {
			l.ore[i] = true
		}
	}
	for _, a := range r.Animals {
		l.animals[a.Y*g.W+a.X] = true
	}
	for _, d := range r.Doodads {
		l.doodads[d.Node] = true
	}
	return l
}

func goodFishID() uint32 { return GoodFish }

func sameFraction(a, b map[int]bool) float64 {
	u := len(a)
	for i := range b {
		if !a[i] {
			u++
		}
	}
	if u == 0 {
		return 1
	}
	n := 0
	for i := range a {
		if b[i] {
			n++
		}
	}
	return float64(n) / float64(u)
}

func keptFraction(a, b map[int]bool) float64 {
	if len(a) == 0 {
		return 1
	}
	n := 0
	for i := range a {
		if b[i] {
			n++
		}
	}
	return float64(n) / float64(len(a))
}

func homeSame(a, b layerSet) float64 {
	n := 0
	for i, v := range a.home {
		if b.home[i] == v {
			n++
		}
	}
	return float64(n) / float64(len(a.home))
}

func gen(t *testing.T, layout string, size int, sl map[string]int, rolls map[string]uint32) layerSet {
	t.Helper()
	r, err := Generate(Config{Seed: 1, Preset: "free", Players: 2, Size: size, Layout: layout, Sliders: sl, Rolls: rolls})
	if err != nil {
		t.Fatal(err)
	}
	return layersOf(r)
}

func TestStableGeneration(t *testing.T) {
	for _, layout := range []string{"classic", "seafaring"} {
		base := gen(t, layout, 125, nil, nil)
		// raising a density slider only adds objects: everything that was there stays (nested sampling)
		for _, k := range []struct {
			slider string
			pick   func(layerSet) map[int]bool
		}{{"ore", func(l layerSet) map[int]bool { return l.ore }}, {"stones", func(l layerSet) map[int]bool { return l.stones }},
			{"animals", func(l layerSet) map[int]bool { return l.animals }}, {"fish", func(l layerSet) map[int]bool { return l.fish }},
			{"doodads", func(l layerSet) map[int]bool { return l.doodads }}, {"trees", func(l layerSet) map[int]bool { return l.trees }}} {
			up := gen(t, layout, 125, map[string]int{k.slider: 70}, nil)
			if f := keptFraction(k.pick(base), k.pick(up)); f < 0.99 {
				t.Errorf("%s: raising %s keeps only %.0f %% of the existing objects", layout, k.slider, 100*f)
			}
			if f := homeSame(base, up); f < 0.999 {
				t.Errorf("%s: %s changed the land (%.1f %% same)", layout, k.slider, 100*f)
			}
		}
		// independent layers: ore settings never move trees, rocks, animals or the land
		for _, sl := range []map[string]int{{"ore": 80}, {"ore_mixing": 60}, {"ore_variety": 60}} {
			b := gen(t, layout, 125, sl, nil)
			if homeSame(base, b) < 0.999 || sameFraction(base.trees, b.trees) < 0.99 || sameFraction(base.stones, b.stones) < 0.99 || sameFraction(base.animals, b.animals) < 0.99 {
				t.Errorf("%s: %v moved something other than ore", layout, sl)
			}
		}
		b := gen(t, layout, 125, map[string]int{"animals": 80}, nil)
		if sameFraction(base.trees, b.trees) < 0.99 || sameFraction(base.stones, b.stones) < 0.99 || sameFraction(base.ore, b.ore) < 0.99 {
			t.Errorf("%s: animals moved something else", layout)
		}
		// re-rolling one group leaves the others alone
		for _, g := range []struct {
			group string
			same  []string
		}{{"ore", []string{"land", "trees", "stones", "animals"}}, {"forest", []string{"land", "ore", "stones"}}, {"stones", []string{"land", "ore"}},
			{"animals", []string{"land", "trees", "stones", "ore"}}, {"decor", []string{"land", "trees", "stones", "ore"}}} {
			b := gen(t, layout, 125, nil, map[string]uint32{g.group: 12345})
			for _, s := range g.same {
				ok := true
				switch s {
				case "land":
					ok = homeSame(base, b) > 0.999
				case "trees":
					ok = sameFraction(base.trees, b.trees) > 0.99
				case "stones":
					ok = sameFraction(base.stones, b.stones) > 0.99
				case "ore":
					ok = sameFraction(base.ore, b.ore) > 0.99
				case "animals":
					ok = sameFraction(base.animals, b.animals) > 0.99
				}
				if !ok {
					t.Errorf("%s: re-rolling %q changed %s", layout, g.group, s)
				}
			}
		}
		if b := gen(t, layout, 125, nil, map[string]uint32{"land": 7}); homeSame(base, b) > 0.9 {
			t.Errorf("%s: re-rolling the land changed nothing", layout)
		}
	}
	// seafaring: the island sliders and the start clearing never reshape the home land
	base := gen(t, "seafaring", 125, nil, nil)
	for _, sl := range []map[string]int{{"island_size": 100}, {"island_size": 0}, {"sea_width": 100}, {"islands": 100}, {"harbors": 100}, {"harbor_dist": 70}, {"start_clear": 90}} {
		if f := homeSame(base, gen(t, "seafaring", 125, sl, nil)); f < 0.96 { // the harbour pads (and their cleared zone) move with harbor_dist; the land and mountains do not
			t.Errorf("seafaring %v reshaped the home land (%.1f %% same)", sl, 100*f)
		}
	}
	if b := gen(t, "seafaring", 125, nil, map[string]uint32{"islands": 3}); homeSame(base, b) < 0.999 {
		t.Error("re-rolling the islands changed the home land")
	}
}
