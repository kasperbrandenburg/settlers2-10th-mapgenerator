package gen

import "sort"

// Ore as coherent patches (decision 0014); mirrors tools/s2m_gen5.py (pick_ore and helpers) exactly.

var oreTypes = [4]string{"coal", "iron", "gold", "stone"}
var oreShareWeights = [4]int{53, 21, 16, 10} // share of all ore nodes in the shipped maps (docs/rules/ore-distribution.md)

type oreCount struct {
	limit int
	cum   [4]int
}

// number of ore patches of a mountain by its size: cumulative per cent for 1, 2, 3, 4 patches
var orePatchCount = []oreCount{{150, [4]int{57, 88, 100, 100}}, {350, [4]int{33, 67, 90, 100}}, {700, [4]int{8, 62, 91, 100}}, {1 << 30, [4]int{0, 30, 80, 100}}}
var orePatchShare = map[int][]int{1: {100}, 2: {100, 70}, 3: {100, 75, 55}, 4: {100, 80, 65, 55}}

func (g *Geo) images(x, y int) []pt {
	if g.Rot {
		out := make([]pt, 0, len(g.ks))
		for _, k := range g.ks {
			a, b := g.image(x, y, k)
			out = append(out, pt{a, b})
		}
		return out
	}
	if g.Players == 2 {
		return []pt{{x, y}, g.pP(x, y)}
	}
	return []pt{{x, y}, g.pMX(x, y), g.pMY(x, y), g.pP(x, y)}
}

func (g *Geo) canonIdx(x, y int) int {
	if g.Free {
		return y*g.W + x
	}
	return int(g.canon[y*g.W+x])
}

func (g *Geo) hexNbrs(x, y int, f func(nx, ny int)) {
	o := y & 1
	for _, d := range [6][2]int{{x + 1, y}, {x - 1, y}, {x + o, y - 1}, {x - 1 + o, y - 1}, {x + o, y + 1}, {x - 1 + o, y + 1}} {
		if d[0] >= 0 && d[0] < g.W && d[1] >= 0 && d[1] < g.H {
			f(d[0], d[1])
		}
	}
}

// nodeComponents: hex-connected components of a node set, each in scan order, components in scan order of their first node.
func (g *Geo) nodeComponents(nodes map[int]bool) [][]pt {
	idx := make([]int, 0, len(nodes))
	for i := range nodes {
		idx = append(idx, i)
	}
	sort.Ints(idx)
	seen := map[int]bool{}
	var comps [][]pt
	for _, i0 := range idx {
		if seen[i0] {
			continue
		}
		seen[i0] = true
		stack := []int{i0}
		var comp []pt
		for len(stack) > 0 {
			i := stack[len(stack)-1]
			stack = stack[:len(stack)-1]
			comp = append(comp, pt{i % g.W, i / g.W})
			g.hexNbrs(i%g.W, i/g.W, func(nx, ny int) {
				j := ny*g.W + nx
				if nodes[j] && !seen[j] {
					seen[j] = true
					stack = append(stack, j)
				}
			})
		}
		sort.Slice(comp, func(a, b int) bool {
			if comp[a].y != comp[b].y {
				return comp[a].y < comp[b].y
			}
			return comp[a].x < comp[b].x
		})
		comps = append(comps, comp)
	}
	return comps
}

func orePatchPartition(g *Geo, comp []pt, m int, ns, os uint64, equal, central bool) []int {
	n := len(comp)
	sc := make([]uint64, n)
	for k, p := range comp {
		sc[k] = hsh(os+5, g.canonIdx(p.x, p.y), 0)
	}
	first := 0
	for k := 1; k < n; k++ {
		a, b := comp[k], comp[first]
		if sc[k] < sc[first] || (sc[k] == sc[first] && (a.y < b.y || (a.y == b.y && a.x < b.x))) {
			first = k
		}
	}
	seeds := []pt{comp[first]}
	mind := make([]int, n)
	for k, p := range comp {
		mind[k] = hexDist(p.x, p.y, comp[first].x, comp[first].y)
	}
	for len(seeds) < m {
		nx := 0
		for k := 1; k < n; k++ {
			a, b := comp[k], comp[nx]
			better := false
			switch {
			case mind[k] != mind[nx]:
				better = mind[k] > mind[nx]
			case sc[k] != sc[nx]:
				better = sc[k] > sc[nx]
			case a.y != b.y:
				better = a.y < b.y
			default:
				better = a.x < b.x
			}
			if better {
				nx = k
			}
		}
		seeds = append(seeds, comp[nx])
		for k, p := range comp {
			mind[k] = min(mind[k], hexDist(p.x, p.y, comp[nx].x, comp[nx].y))
		}
	}
	wts := make([]int, m)
	for i := range wts {
		wts[i] = 100
		switch {
		case equal:
		case central:
			wts[i] = [2]int{100, 45}[i]
		default:
			wts[i] = orePatchShare[m][i]
		}
	}
	type pair struct{ e, n, i int }
	pairs := make([]pair, 0, n*m)
	for k, p := range comp {
		X, Y := fineOf(p.x, p.y)
		for i, sd := range seeds {
			pairs = append(pairs, pair{(hexDist(p.x, p.y, sd.x, sd.y)*64 + fbm(ns+31+uint64(i), X, Y, 24)*384/65536) * 100 / wts[i], k, i})
		}
	}
	out := make([]int, n)
	if !equal {
		best := make([]int, n)
		for k := range best {
			best[k] = -1
		}
		for _, pr := range pairs {
			if best[pr.n] < 0 || pr.e < best[pr.n] {
				best[pr.n], out[pr.n] = pr.e, pr.i
			}
		}
		return out
	}
	sort.Slice(pairs, func(a, b int) bool {
		if pairs[a].e != pairs[b].e {
			return pairs[a].e < pairs[b].e
		}
		if pairs[a].n != pairs[b].n {
			return pairs[a].n < pairs[b].n
		}
		return pairs[a].i < pairs[b].i
	})
	capn := n / m
	cnt := make([]int, m)
	for k := range out {
		out[k] = -1
	}
	for _, pr := range pairs {
		if out[pr.n] < 0 && cnt[pr.i] < capn {
			out[pr.n] = pr.i
			cnt[pr.i]++
		}
	}
	return out
}

// shuffleOK: a mountain may rotate its ore types only if the symmetry does not map it onto itself and every start's fairness disc (2R) contains
// either all or none of the nodes of each of its images.
func shuffleOK(g *Geo, comp []pt) bool {
	nodes := map[pt]bool{}
	for _, p := range comp {
		nodes[p] = true
	}
	for _, p := range comp {
		for _, q := range g.images(p.x, p.y) {
			if q != p && nodes[q] {
				return false
			}
		}
	}
	cells := g.Starts
	if g.Rot {
		cells = g.SymStarts
	}
	r2 := 2 * radiusFor(g.W, g.Starts)
	ne := len(g.images(comp[0].x, comp[0].y))
	for e := 0; e < ne; e++ {
		for _, s := range cells {
			in := 0
			for _, p := range comp {
				q := g.images(p.x, p.y)[e]
				if hexDist(s.x, s.y, q.x, q.y) <= r2 {
					in++
				}
			}
			if in != 0 && in != len(comp) {
				return false
			}
		}
	}
	return true
}

type oreClass struct {
	key     int
	comp    []pt
	part    []int
	sizes   []int
	central bool
	shuffle bool
}

type oreSlot struct{ x, y, key, pi int }

func pickOre(cfg *Config, g *Geo, pat []uint32, blobs []blob, central *blob) map[int]uint32 {
	sl := cfg.Sliders
	os, ns := cfg.sseed("ore"), cfg.sseed("orenoise")
	pOre := 350 + 6*sl["ore"]
	mixing, variety := sl["ore_mixing"], sl["ore_variety"]
	wts := oreShareWeights
	if !g.Free { // the free layout has no central mountain: the balancer places the gold
		wts[2] = wts[2] * (100 - sl["ore_central"]) / 100
	}
	type region struct {
		bx, by, rad10 int
		central       bool
	}
	var regions []region
	for _, b := range blobs {
		regions = append(regions, region{b.bx, b.by, b.rad10, false})
	}
	if central != nil {
		regions = append(regions, region{g.W / 2, g.H / 2, central.rad10, true})
	}
	var classes []oreClass
	claimed := map[int]bool{}
	for _, rg := range regions {
		bq, br := toAxial(rg.bx, rg.by)
		r2 := (rg.rad10 + 40) * (rg.rad10 + 40)
		near := map[int]bool{}
		for y := 0; y < g.H; y++ {
			for x := 0; x < g.W; x++ {
				i := y*g.W + x
				if pclass(pat[i]) != "Rock" {
					continue
				}
				var d2 int
				if g.Rot || g.Eis {
					qx, rx := toAxial(x, y)
					d2 = eis(qx-bq, rx-br)
				} else {
					d2 = (x-rg.bx)*(x-rg.bx) + (y-rg.by)*(y-rg.by)
				}
				if d2*100 > r2 {
					continue
				}
				if !claimed[g.canonIdx(x, y)] {
					near[i] = true
				}
			}
		}
		for i := range near {
			claimed[g.canonIdx(i%g.W, i/g.W)] = true
		}
		for _, comp := range g.nodeComponents(near) {
			if len(comp) < 6 {
				continue
			}
			key := comp[0].y*g.W + comp[0].x
			n := len(comp)
			draw := int(hsh(os+7, key, 0) % 100)
			var cum [4]int
			for _, oc := range orePatchCount {
				if n < oc.limit {
					cum = oc.cum
					break
				}
			}
			m := 4
			for k, c := range cum {
				if draw < c {
					m = k + 1
					break
				}
			}
			m = max(1, min(m, n/12))
			if rg.central {
				m = 1
				if n >= 36 {
					m = 2
				}
			}
			shuffle := !g.Free && !rg.central && variety > 0 && m >= 2 && int(hsh(os, 900+key, 0)%100) < variety && shuffleOK(g, comp)
			part := orePatchPartition(g, comp, m, ns, os, shuffle, rg.central)
			sizes := make([]int, m)
			for _, p := range part {
				if p >= 0 {
					sizes[p]++
				}
			}
			classes = append(classes, oreClass{key, comp, part, sizes, rg.central, shuffle})
		}
	}
	types := map[[2]int]string{}
	for _, c := range classes {
		if c.central {
			order := make([]int, len(c.sizes))
			for i := range order {
				order[i] = i
			}
			sort.Slice(order, func(a, b int) bool {
				if c.sizes[order[a]] != c.sizes[order[b]] {
					return c.sizes[order[a]] > c.sizes[order[b]]
				}
				return order[a] < order[b]
			})
			for r, i := range order {
				types[[2]int{c.key, i}] = [4]string{"gold", "coal", "iron", "stone"}[r%4]
			}
		}
	}
	type patch struct{ size, key, i int }
	var pats []patch
	for _, c := range classes {
		if !c.central {
			for i, sz := range c.sizes {
				pats = append(pats, patch{sz, c.key, i})
			}
		}
	}
	sort.Slice(pats, func(a, b int) bool {
		if pats[a].size != pats[b].size {
			return pats[a].size > pats[b].size
		}
		if pats[a].key != pats[b].key {
			return pats[a].key < pats[b].key
		}
		return pats[a].i < pats[b].i
	})
	var ranked []int
	for t := 0; t < 4; t++ {
		if wts[t] > 0 {
			ranked = append(ranked, t)
		}
	}
	sort.SliceStable(ranked, func(a, b int) bool { return wts[ranked[a]] > wts[ranked[b]] })
	var load [4]int
	used := map[int]map[int]bool{}
	for j, p := range pats {
		if used[p.key] == nil {
			used[p.key] = map[int]bool{}
		}
		uk := used[p.key]
		var t int
		if j < len(ranked) {
			t = ranked[j]
		} else {
			var cand, all []int
			for tt := 0; tt < 4; tt++ {
				if wts[tt] > 0 {
					all = append(all, tt)
					if !uk[tt] {
						cand = append(cand, tt)
					}
				}
			}
			if len(cand) == 0 {
				cand = all
			}
			bt, bv := -1, 0
			for _, tt := range cand {
				v := (load[tt] + p.size) * (1000 + int(hsh(os+3, p.key*8+p.i, 0)%200) + tt*7%3) / wts[tt]
				if bt < 0 || v < bv {
					bt, bv = tt, v
				}
			}
			t = bt
		}
		load[t] += p.size
		uk[t] = true
		types[[2]int{p.key, p.i}] = oreTypes[t]
	}
	res := map[int]uint32{}
	taken := map[int]bool{}
	g.oreSlots = nil
	g.oreMountain = map[int][]string{}
	for _, c := range classes {
		var quota []map[pt]bool
		if c.shuffle {
			mt := make([]string, len(c.sizes))
			for i := range mt {
				mt[i] = types[[2]int{c.key, i}]
			}
			g.oreMountain[c.key] = mt
			for i := range c.sizes {
				q := (c.sizes[i]*pOre + 500) / 1000
				type hp struct {
					h uint64
					p pt
				}
				var nodes []hp
				for k, p := range c.comp {
					if c.part[k] == i {
						nodes = append(nodes, hp{hsh(os, g.canonIdx(p.x, p.y), 0), p})
					}
				}
				sort.Slice(nodes, func(a, b int) bool {
					if nodes[a].h != nodes[b].h {
						return nodes[a].h < nodes[b].h
					}
					if nodes[a].p.x != nodes[b].p.x {
						return nodes[a].p.x < nodes[b].p.x
					}
					return nodes[a].p.y < nodes[b].p.y
				})
				set := map[pt]bool{}
				for _, h := range nodes[:min(q, len(nodes))] {
					set[h.p] = true
				}
				quota = append(quota, set)
			}
		}
		for k, p := range c.comp {
			pi := c.part[k]
			if pi < 0 {
				continue
			}
			ci := g.canonIdx(p.x, p.y)
			if taken[ci] {
				continue
			}
			taken[ci] = true
			if c.shuffle {
				if !quota[pi][p] {
					continue
				}
			} else if hsh(os, ci, 0)%1000 >= uint64(pOre) {
				continue
			}
			name := types[[2]int{c.key, pi}]
			if mixing > 0 && int(hsh(os+9, ci, 0)%100) < mixing {
				tt := int(hsh(os+10, ci, 0) % 100)
				for t := 0; t < 4; t++ {
					if tt < oreShareWeights[t] {
						name = oreTypes[t]
						break
					}
					tt -= oreShareWeights[t]
				}
			} else if c.shuffle {
				g.oreSlots = append(g.oreSlots, oreSlot{p.x, p.y, c.key, pi})
			}
			res[ci] = goodByName[name]
		}
	}
	return res
}

// applyOreVariety: the patches of a mountain (exactly equal size) pass their ore types on cyclically; the image of the mountain under group element e is
// shifted by e. Geometry and every mountain's totals per ore stay equal; only the arrangement differs per player.
func applyOreVariety(g *Geo, res map[int]uint32) map[int]uint32 {
	for _, s := range g.oreSlots {
		types := g.oreMountain[s.key]
		for e, q := range g.images(s.x, s.y) {
			if q.x >= 0 && q.x < g.W && q.y >= 0 && q.y < g.H {
				res[q.y*g.W+q.x] = goodByName[types[(s.pi+e)%len(types)]]
			}
		}
	}
	return res
}

// oreAgreement: share of adjacent ore-node pairs that carry the same ore.
func oreAgreement(g *Geo, res map[int]uint32) float64 {
	same, all := 0, 0
	for i, a := range res {
		if a == GoodFish {
			continue
		}
		g.hexNbrs(i%g.W, i/g.W, func(nx, ny int) {
			if b, ok := res[ny*g.W+nx]; ok && b != GoodFish {
				all++
				if a == b {
					same++
				}
			}
		})
	}
	if all == 0 {
		return 1
	}
	return float64(same) / float64(all)
}
