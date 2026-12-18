package gen

import "sort"

// Rocks you can carve into stone, in clumps (mirrors pick_stones in tools/s2m_gen5.py).
const (
	stoneSep     = 7  // minimum distance between rock clumps (nodes)
	stoneMinHome = 10 // every start gets at least this many rocks within R unless the slider is 0
	homeSitesMin = 3  // gate: large + medium building sites within R of every start
	stoneMinGate = 8  // gate: rocks within R of every start (slider above 0)
)

// rockDistance: hex distance (<= limit) of every node to the nearest Rock-class node; limit+1 where farther.
func rockDistance(g *Geo, pat []uint32, limit int) []int {
	dist := make([]int, g.N)
	var cur []int
	for i := range dist {
		dist[i] = limit + 1
		if pclass(pat[i]) == "Rock" {
			dist[i] = 0
			cur = append(cur, i)
		}
	}
	for d := 1; d <= limit; d++ {
		var next []int
		for _, i := range cur {
			g.hexNbrs(i%g.W, i/g.W, func(nx, ny int) {
				j := ny*g.W + nx
				if dist[j] > d {
					dist[j] = d
					next = append(next, j)
				}
			})
		}
		cur = next
	}
	return dist
}

func pickStones(cfg *Config, g *Geo, pat []uint32, elev []int32, coastal []bool, water []bool) map[int]uint32 {
	sl, fam := cfg.Sliders, family(cfg.Terrain)
	out := map[int]uint32{}
	if sl["stones"] == 0 {
		return out
	}
	ss := cfg.sseed("stones")
	R := radiusFor(g.W, g.Starts)
	f := max(50, R*R/4)
	home := max(stoneMinHome, (6+sl["stones"]*2/5)*f/100)
	extra := home * 18 / 10
	clear := min(clearRadius(sl)+3, max(9, R/2+1))
	rockd := rockDistance(g, pat, 4)
	type keyed struct {
		k, k2 uint64
		p     pt
	}
	sorted := func(list []pt, key func(p pt) uint64) []keyed {
		o := make([]keyed, len(list))
		for i, p := range list {
			o[i] = keyed{key(p), 0, p}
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
	for _, flt := range cellFilters(g) { // one pass for the canonical nodes, or one pass per player (free mode)
		var base, high []pt
		for i := 0; i < g.N; i++ {
			x, y := i%g.W, i/g.W
			if !flt(x, y) || g.inZone(i) || pclass(pat[i]) != "Meadow" || coastal[i] || !isDry(g, elev, water, x, y) || g.startDist(x, y) < clear {
				continue
			}
			base = append(base, pt{x, y})
			if nodeZ(elev, g.EW, x, y) >= 1800 {
				high = append(high, pt{x, y})
			}
		}
		var blocked []pt
		// greedy in a fixed priority order; returns the centres in placement order (prefixes are nested)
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
					if hexDist(o.p.x, o.p.y, q.x, q.y) < stoneSep {
						near = true
						break
					}
				}
				if near {
					continue
				}
				got = append(got, o.p)
				blocked = append(blocked, g.rep(o.p.x, o.p.y)...)
			}
			return got
		}
		// stable generation: home and extra clumps are computed for the largest slider value, the slider takes a prefix
		homeKey := func(p pt) uint64 { return hsh(ss+5, p.y*g.W+p.x, 0) }
		maxHome := max(stoneMinHome, (6+100*2/5)*f/100)
		nhMax := max(2, (maxHome+4)/8)
		nh := max(2, (home+4)/8)
		var first []pt
		if g.Free { // every player gets his nearest rocks at the same distance (the first clump is chosen by its distance to the start)
			o := make([]keyed, len(high))
			for i, p := range high {
				o[i] = keyed{uint64(abs(g.startDist(p.x, p.y) - (clear + 4))), hsh(ss+5, p.y*g.W+p.x, 0), p}
			}
			sort.Slice(o, func(a, b int) bool {
				if o[a].k != o[b].k {
					return o[a].k < o[b].k
				}
				if o[a].k2 != o[b].k2 {
					return o[a].k2 < o[b].k2
				}
				if o[a].p.x != o[b].p.x {
					return o[a].p.x < o[b].p.x
				}
				return o[a].p.y < o[b].p.y
			})
			first = place(o, 1, clear+1, R-2)
		}
		hom := append(first, place(sorted(high, homeKey), nhMax-len(first), clear+1, R-2)...)
		cand := high
		if len(hom) < nhMax {
			cand = base
			hom = append(hom, place(sorted(base, homeKey), nhMax-len(hom), clear+1, R-2)...)
		}
		if len(hom) < nhMax {
			hom = append(hom, place(sorted(base, homeKey), nhMax-len(hom), clear+1, R+3)...)
		}
		xtrMax := max(2, (maxHome*18/10+4)/8)
		xtr := place(sorted(cand, func(p pt) uint64 {
			v := hsh(ss+7, p.y*g.W+p.x, 0) % 1000
			if rockd[p.y*g.W+p.x] > 4 {
				v += 500
			}
			return v
		}), xtrMax, R-1, 1<<20)
		centres := append(append([]pt{}, hom[:min(nh, len(hom))]...), xtr[:min(max(2, (extra+4)/8), len(xtr))]...)
		for _, c := range centres {
			sz := 5 + int(hsh(ss+11, c.y*g.W+c.x, 0)%7)
			mem := sorted(cand, func(p pt) uint64 { return hsh(ss+13, p.y*g.W+p.x, 0) })
			n := 0
			for _, m := range mem {
				if n >= sz {
					break
				}
				i := m.p.y*g.W + m.p.x
				if _, taken := out[i]; taken || hexDist(m.p.x, m.p.y, c.x, c.y) > 3 {
					continue
				}
				out[i] = fam.Stones[int(hsh(ss+3, i, 0)%uint64(len(fam.Stones)))]
				n++
			}
		}
	}
	return out
}
