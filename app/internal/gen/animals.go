package gen

import (
	"sort"

	"s2mapgen/internal/format"
)

// Animals to hunt (mirrors pick_animals in tools/s2m_gen5.py).
const (
	animalSep     = 4 // minimum distance between animal groups (nodes)
	animalMinHome = 6 // every start gets at least this many animals within R unless the slider is 0
	animalMinGate = 4 // gate: animals within R of every start (slider above 0)
)

var allTreeIDs = func() map[uint32]bool {
	m := map[uint32]bool{}
	for _, f := range Families {
		for _, grp := range f.Trees {
			for _, t := range grp {
				m[t] = true
			}
		}
	}
	return m
}()

var animalIDs = map[string]uint32{"deer": 0x4A9BEF83, "rabbit": 0x41797B76, "elk": 0x706E7C94}

func pickAnimals(cfg *Config, g *Geo, pat []uint32, coastal, water []bool, deposits map[int]uint32, elev []int32) []format.Animal {
	sl := cfg.Sliders
	if sl["animals"] == 0 {
		return nil
	}
	ss := cfg.sseed("animals")
	R := radiusFor(g.W, g.Starts)
	f := max(50, R*R/4)
	home := max(animalMinHome, (4+sl["animals"]*20/100)*f/100)
	extra := home * 2
	// forests as they look at the default tree settings, so animals stay where they are when the tree sliders change (stable generation)
	ref := *cfg
	ref.Sliders = map[string]int{}
	for k, v := range cfg.Sliders {
		ref.Sliders[k] = v
	}
	ref.Sliders["trees"], ref.Sliders["forest_clumping"], ref.Sliders["tree_barrier"] = 50, 60, 0
	treed := map[int]bool{}
	for i := range pickTrees(&ref, g, pat, coastal, elev, water, map[int]uint32{}) {
		x, y := i%g.W, i/g.W
		for dy := -3; dy <= 3; dy++ {
			for dx := -3; dx <= 3; dx++ {
				if x+dx >= 0 && x+dx < g.W && y+dy >= 0 && y+dy < g.H {
					treed[(y+dy)*g.W+x+dx] = true
				}
			}
		}
	}
	var cand0, cand []pt // group centres do not avoid trees (they would move with every tree); group members need a free node
	for i := 0; i < g.N; i++ {
		x, y := i%g.W, i/g.W
		if !g.isCanon(i) || g.inZone(i) || pclass(pat[i]) != "Meadow" || coastal[i] || water[i] || g.startDist(x, y) < 6 {
			continue
		}
		cand0 = append(cand0, pt{x, y})
		if _, d := deposits[i]; !d {
			cand = append(cand, pt{x, y})
		}
	}
	type keyed struct {
		k uint64
		p pt
	}
	sorted := func(seedOff uint64) []keyed {
		o := make([]keyed, len(cand0))
		for i, p := range cand0 {
			k := hsh(ss+seedOff, p.y*g.W+p.x, 0) % 1000
			if !treed[p.y*g.W+p.x] {
				k += 400
			}
			o[i] = keyed{k, p}
		}
		sort.Slice(o, func(a, b int) bool {
			if o[a].k != o[b].k {
				return o[a].k < o[b].k
			}
			if o[a].p.x != o[b].p.x {
				return o[a].p.x < o[b].p.x
			}
			return o[a].p.y < o[b].p.y
		})
		return o
	}
	var blocked []pt
	place := func(order []keyed, count, lo, hi int) []pt {
		var got []pt
		for _, o := range order {
			if len(got) >= count {
				break
			}
			sd := g.startDist(o.p.x, o.p.y)
			if sd < lo || sd > hi {
				continue
			}
			near := false
			for _, q := range blocked {
				if hexDist(o.p.x, o.p.y, q.x, q.y) < animalSep {
					near = true
					break
				}
			}
			if near {
				continue
			}
			got = append(got, o.p)
			blocked = append(blocked, g.images(o.p.x, o.p.y)...)
		}
		return got
	}
	// nested: computed for the largest slider value, the slider takes a prefix
	homeMax := max(animalMinHome, (4+100*20/100)*f/100)
	hom := place(sorted(5), max(2, (homeMax+1)/2), 6, R)
	xtr := place(sorted(7), max(2, homeMax*2/2), R+1, 1<<20)
	centres := append(append([]pt{}, hom[:min(max(2, (home+1)/2), len(hom))]...), xtr[:min(max(2, extra/2), len(xtr))]...)
	var out []format.Animal
	used := map[int]bool{}
	for _, c := range centres {
		ci := c.y*g.W + c.x
		sz := 1 + int(hsh(ss+11, ci, 0)%3)
		typ := animalIDs["rabbit"]
		if hsh(ss+17, ci, 0)%100 < 40 {
			typ = animalIDs["deer"]
		}
		type hk struct {
			h uint64
			p pt
		}
		var mem []hk
		for _, p := range cand {
			if hexDist(p.x, p.y, c.x, c.y) <= 2 && !used[p.y*g.W+p.x] {
				mem = append(mem, hk{hsh(ss+13, p.y*g.W+p.x, 0), p})
			}
		}
		sort.Slice(mem, func(a, b int) bool {
			if mem[a].h != mem[b].h {
				return mem[a].h < mem[b].h
			}
			if mem[a].p.x != mem[b].p.x {
				return mem[a].p.x < mem[b].p.x
			}
			return mem[a].p.y < mem[b].p.y
		})
		for _, m := range mem[:min(sz, len(mem))] {
			used[m.p.y*g.W+m.p.x] = true
			for _, q := range g.orbit(m.p.x, m.p.y) {
				out = append(out, format.Animal{Type: typ, X: q.x, Y: q.y, Random: int(hsh(ss+19, q.y*g.W+q.x, 0) % 100)})
			}
		}
	}
	sort.Slice(out, func(a, b int) bool {
		if out[a].Y != out[b].Y {
			return out[a].Y < out[b].Y
		}
		if out[a].X != out[b].X {
			return out[a].X < out[b].X
		}
		return out[a].Type < out[b].Type
	})
	return out
}
