package gen

import (
	"fmt"
	"sort"
)

// Seafaring layout (port of the "seafaring" section of tools/s2m_gen5.py, ADR 0017, docs/rules/harbours.md): neutral islands, the deep connected sea, harbour
// spots (7-node pavement stamps) and the validators of the user's design rules. Everything is integer arithmetic.
const (
	seaHomeFloor   = 14   // smallest home-land radius (the default start clearing + 3), fixed so the Start clearing slider never reshapes the land
	islePlace      = 14   // island radius assumed when placing (the drawn radius 7-14 never exceeds it)
	seaGapMin      = 6    // water nodes between any two land masses
	isletMin       = 12   // land specks below this size (no start on them) are flooded
	harborSeaMin   = 1500 // a harbour needs a real sea
	resIsland      = 60   // buildable nodes from which an island needs resources and a harbour spot
	harborZone     = 8    // no tree, rock or animal within this many nodes of a harbour pad centre
	harborSites    = 6    // gate: large/medium building sites within 10 nodes of every pad centre (pad nodes excluded)
	harborNear     = 2    // gate: ... and within 5 nodes
	harborExtraSep = 16   // extra coast spots keep this distance from every other pad (shipped maps: median nearest pad 16)
	harborExtraDiv = 34   // extra spots per player = harbors * size / (34 * 125)
	harborSep      = 12   // minimum distance between two harbour spots
	harborFar      = 9    // harbour ring at least this far from every start
	pavePattern    = 0xDECADE01
)

var seaDeep = [][2]int{{2, -3800}, {3, -5000}, {4, -5800}, {6, -6800}} // sea floor by land distance, medians of the shipped maps

// SeaMinSize: smallest map size with room for neutral islands (reflection geometries only).
var SeaMinSize = map[int]int{2: 121, 4: 201}

func seaGap(sl map[string]int) int { return seaGapMin + sl["sea_width"]*8/100 }

// distFrom: hex distance (<= limit) of every node to the nearest source; limit+1 where farther.
func distFrom(g *Geo, sources []int, limit int) []int {
	dist := make([]int, g.N)
	for i := range dist {
		dist[i] = limit + 1
	}
	var cur []int
	for _, i := range sources {
		if dist[i] != 0 {
			dist[i] = 0
			cur = append(cur, i)
		}
	}
	for d := 1; d <= limit; d++ {
		var nxt []int
		for _, i := range cur {
			for _, p := range neighbours(i%g.W, i/g.W, g.W, g.H) {
				j := p.y*g.W + p.x
				if dist[j] > d {
					dist[j] = d
					nxt = append(nxt, j)
				}
			}
		}
		cur = nxt
	}
	return dist
}

// nodeComps: hex-connected components of the nodes with member[i], in scan order of their first node.
func nodeComps(g *Geo, member []bool) [][]int {
	seen := make([]bool, g.N)
	var comps [][]int
	for i0 := 0; i0 < g.N; i0++ {
		if !member[i0] || seen[i0] {
			continue
		}
		seen[i0] = true
		st, comp := []int{i0}, []int{}
		for len(st) > 0 {
			i := st[len(st)-1]
			st = st[:len(st)-1]
			comp = append(comp, i)
			for _, p := range neighbours(i%g.W, i/g.W, g.W, g.H) {
				j := p.y*g.W + p.x
				if member[j] && !seen[j] {
					seen[j] = true
					st = append(st, j)
				}
			}
		}
		comps = append(comps, comp)
	}
	return comps
}

type isle struct{ x, y, r int }

// seaIslands: neutral islands (every image of every island), see sea_islands in the oracle.
func seaIslands(cfg *Config, g *Geo, c *layoutCtx, rh, rc, gap int) []isle {
	sl := cfg.Sliders
	n := 2 + sl["islands"]*4/100
	base := 7 + sl["island_size"]*7/100
	ss := cfg.sseed("isles")
	type cand struct {
		h    uint64
		x, y int
	}
	var order []cand
	for y := 0; y < g.H; y++ {
		for x := 0; x < g.W; x++ {
			if g.isCanon(y*g.W + x) {
				order = append(order, cand{hsh(ss, y*g.W+x, 0), x, y})
			}
		}
	}
	sort.Slice(order, func(a, b int) bool {
		if order[a].h != order[b].h {
			return order[a].h > order[b].h
		}
		if order[a].x != order[b].x {
			return order[a].x > order[b].x
		}
		return order[a].y > order[b].y
	})
	var chosen []isle
	count := 0
	for _, cd := range order {
		if count >= n {
			break
		}
		x, y := cd.x, cd.y
		rad := min(islePlace, base+int(hsh(ss+1, y*g.W+x, 0)%3)-1)
		rp := islePlace // places are tested with the largest island radius, so the island size slider never moves an island
		m := rp + gap + 4
		d1, dc := 1<<30, 1<<30
		for _, s := range c.lstarts {
			d1 = min(d1, hexDist(x, y, s.x, s.y))
		}
		for _, p := range c.cset {
			dc = min(dc, hexDist(x, y, p.x, p.y))
		}
		if d1 < rh+m || dc < rc+m || d1+dc-c.dsc < 2*m {
			continue
		}
		imgs := g.images(x, y)
		inside := true
		for _, q := range imgs {
			if !(rp+3 <= q.x && q.x < g.W-rp-3 && rp+3 <= q.y && q.y < g.H-rp-3) {
				inside = false
			}
		}
		if !inside {
			continue
		}
		ok := true
		for a := range imgs {
			for b := a + 1; b < len(imgs); b++ {
				if hexDist(imgs[a].x, imgs[a].y, imgs[b].x, imgs[b].y) < 2*rp+gap+4 {
					ok = false
				}
			}
			for _, o := range chosen {
				if hexDist(imgs[a].x, imgs[a].y, o.x, o.y) < 2*rp+gap+4 {
					ok = false
				}
			}
		}
		if ok {
			for _, q := range imgs {
				chosen = append(chosen, isle{q.x, q.y, rad})
			}
			count++
		}
	}
	return chosen
}

// seaFlood: node-level clean-up of the land masses (see sea_flood in the oracle).
func seaFlood(g *Geo, c *layoutCtx, z []int, NW, M, gap int) []int {
	W := g.W
	isStart := map[int]bool{}
	for _, s := range c.lstarts {
		isStart[s.y*W+s.x] = true
	}
	z = append([]int(nil), z...)
	for it := 0; it < 4; it++ {
		land := make([]bool, g.N)
		for i := range land {
			land[i] = z[(i/W+M)*NW+i%W+M] >= seaLevel
		}
		var main []int
		var isl [][]int
		for _, comp := range nodeComps(g, land) {
			has := false
			for _, i := range comp {
				if isStart[i] {
					has = true
					break
				}
			}
			if has {
				main = append(main, comp...)
			} else {
				isl = append(isl, comp)
			}
		}
		dm := distFrom(g, main, gap+1)
		flood := map[int]bool{}
		var alive [][]int
		for _, comp := range isl {
			near := false
			for _, i := range comp {
				if dm[i] <= gap {
					near = true
					break
				}
			}
			if len(comp) < isletMin || near {
				for _, i := range comp {
					flood[i] = true
				}
			} else {
				alive = append(alive, comp)
			}
		}
		for ci, comp := range alive {
			var src []int
			for di, d := range alive {
				if di != ci && len(d) >= len(comp) {
					src = append(src, d...)
				}
			}
			dk := distFrom(g, src, gap+1)
			for _, i := range comp {
				if dk[i] <= gap {
					for _, j := range comp {
						flood[j] = true
					}
					break
				}
			}
		}
		if len(flood) == 0 {
			break
		}
		for i := range flood {
			k := (i/W+M)*NW + i%W + M
			z[k] = min(z[k], -1500)
		}
	}
	return z
}

func seaDepth(d int) int {
	last := seaDeep[len(seaDeep)-1]
	if d >= last[0] {
		return last[1]
	}
	for k := 0; k+1 < len(seaDeep); k++ {
		d0, z0, d1, z1 := seaDeep[k][0], seaDeep[k][1], seaDeep[k+1][0], seaDeep[k+1][1]
		if d0 <= d && d <= d1 {
			return z0 + fdiv((z1-z0)*(d-d0), d1-d0)
		}
	}
	return seaDeep[0][1]
}

func biggest(comps [][]int) []int {
	var big []int
	for _, c := range comps {
		if len(c) > len(big) {
			big = c
		}
	}
	return big
}

// seaDeepen: deepens the biggest water body from land distance 2 outward to the shipped profile, interpolated over the fine grid (see sea_deepen).
func seaDeepen(g *Geo, in []int32) []int32 {
	W, H, EW := g.W, g.H, g.EW
	elev := append([]int32(nil), in...)
	water := deriveWater(elev, g)
	comps := nodeComps(g, water)
	if len(comps) == 0 {
		return elev
	}
	var land []int
	for i := 0; i < g.N; i++ {
		if !water[i] {
			land = append(land, i)
		}
	}
	wd := distFrom(g, land, 12)
	delta := make([]int, g.N)
	for _, c := range comps {
		if len(c) < harborSeaMin { // ponds and lakes keep their depth; every large water body is deepened
			continue
		}
		for _, i := range c {
			if wd[i] >= 2 {
				delta[i] = min(0, seaDepth(wd[i])-nodeZ(elev, EW, i%W, i/W))
			}
		}
	}
	row := func(r, X int) int {
		x4 := X - 2*(r&1)
		i0 := max(0, min(W-1, fdiv(x4, 4)))
		i1 := min(W-1, i0+1)
		f := max(0, min(4, x4-4*i0))
		return delta[r*W+i0]*(4-f) + delta[r*W+i1]*f
	}
	for Y := 0; Y < EW; Y++ {
		r0 := min(H-1, Y/4)
		r1 := min(H-1, r0+1)
		t := Y - 4*r0
		for X := 0; X < EW; X++ {
			num := row(r0, X)*(4-t) + row(r1, X)*t
			if num <= -32 {
				elev[Y*EW+X] += int32(-((-num) / 16))
			}
		}
	}
	return elev
}

// HarborSpot is one harbour spot (stamp centre).
type HarborSpot struct {
	X, Y int
	Kind string // "home" or "island"
	Mass int    // land mass index (-1 if none)
}

// IslandInfo describes one neutral land mass for the report (outcomes are reported, never gated).
type IslandInfo struct {
	Mass           int            `json:"mass"`
	Nodes          int            `json:"nodes"`
	Buildable      int            `json:"buildable"`
	ResourceIsland bool           `json:"resource_island"`
	Need           int            `json:"need"`
	Spots          int            `json:"spots"`
	Trees          int            `json:"trees"`
	Stones         int            `json:"stones"`
	Animals        int            `json:"animals"`
	Mountain       int            `json:"mountain"` // mountain (rock pattern) nodes of the island
	Ore            map[string]int `json:"ore"`      // ore nodes per type on the island
}

// HarborReport is what pickHarbors found.
type HarborReport struct {
	SeaNodes int
	Islands  []IslandInfo
	Short    []int
}

func harborRing(g *Geo, x, y int) []pt {
	r := []pt{{x, y}}
	return append(r, neighbours(x, y, g.W, g.H)...)
}

func inClass(cl string) bool { return cl == "Meadow" || cl == "Sand" || cl == "Earth" }

func pickHarbors(cfg *Config, g *Geo, pat []uint32, water, coastal []bool, elev []int32) ([]HarborSpot, HarborReport) {
	sl := cfg.Sliders
	var rep HarborReport
	if sl["harbors"] == 0 {
		return nil, rep
	}
	wcomps := nodeComps(g, water)
	if len(wcomps) == 0 {
		return nil, rep
	}
	rep.SeaNodes = len(biggest(wcomps))
	sea := make([]bool, g.N)
	var seaNodes []int
	for _, c := range wcomps {
		if len(c) >= harborSeaMin { // every large water body is a sea (a symmetric map can have one per player side)
			for _, i := range c {
				sea[i] = true
				seaNodes = append(seaNodes, i)
			}
		}
	}
	if len(seaNodes) == 0 {
		return nil, rep
	}
	wd := distFrom(g, seaNodes, 12)
	var ponds []int
	for i := 0; i < g.N; i++ {
		if water[i] && !sea[i] {
			ponds = append(ponds, i)
		}
	}
	pond := distFrom(g, ponds, 6)
	notWater := make([]bool, g.N)
	for i := range notWater {
		notWater[i] = !water[i]
	}
	landComps := nodeComps(g, notWater)
	mass := make([]int, g.N)
	for i := range mass {
		mass[i] = -1
	}
	for k, c := range landComps {
		for _, i := range c {
			mass[i] = k
		}
	}
	startMass := map[int]bool{}
	for _, s := range g.Starts {
		startMass[mass[s.y*g.W+s.x]] = true
	}
	ss := cfg.sseed("harbors")
	// candidate sites need room to build: the predicted large/medium sites round the pad (before trees; the zone round every pad stays free of them)
	pred := predictSites(g, flagsFor(g, pat, water, coastal, map[int]uint32{}), elev, 1150)
	isBS := func(x, y int) bool {
		return x >= 0 && x < g.W && y >= 0 && y < g.H && (pred[y*g.W+x] == SiteLarge || pred[y*g.W+x] == SiteMedium)
	}
	room := func(x, y int) bool {
		ring := map[pt]bool{}
		for _, q := range harborRing(g, x, y) {
			ring[q] = true
		}
		n10, n5 := 0, 0
		for dy := -10; dy <= 10; dy++ {
			for dx := -10; dx <= 10; dx++ {
				q := pt{x + dx, y + dy}
				if isBS(q.x, q.y) && !ring[q] {
					d := hexDist(x, y, q.x, q.y)
					if d <= 10 {
						n10++
						if d <= 5 {
							n5++
						}
					}
				}
			}
		}
		return n10 >= harborSites+2 && n5 >= harborNear+1
	}

	ringOK := func(x, y int) bool {
		i := y*g.W + x
		if pond[i] <= 5 {
			return false
		}
		ring := harborRing(g, x, y)
		if len(ring) != 7 || g.startDist(x, y) < harborFar {
			return false
		}
		for _, q := range ring {
			j := q.y*g.W + q.x
			if water[j] || !inClass(pclass(pat[j])) || g.startDist(q.x, q.y) < harborFar-2 {
				return false
			}
		}
		// the editor only accepts a stamp as a harbour position when open water (a sea node with six water neighbours) lies within 3 nodes
		nearOpen := false
		for dy := -3; dy <= 3 && !nearOpen; dy++ {
			for dx := -3; dx <= 3; dx++ {
				a, b := x+dx, y+dy
				if a >= 0 && a < g.W && b >= 0 && b < g.H && hexDist(x, y, a, b) <= 3 && sea[b*g.W+a] {
					nb := neighbours(a, b, g.W, g.H)
					all := len(nb) == 6
					for _, q := range nb {
						all = all && sea[q.y*g.W+q.x]
					}
					if all {
						nearOpen = true
						break
					}
				}
			}
		}
		if !nearOpen {
			return false
		}
		open := 0
		for dy := -6; dy <= 6; dy++ {
			for dx := -6; dx <= 6; dx++ {
				a, b := x+dx, y+dy
				if a >= 0 && a < g.W && b >= 0 && b < g.H && sea[b*g.W+a] && hexDist(x, y, a, b) <= 6 {
					open++
				}
			}
		}
		return open >= 30
	}

	selfApart := func(x, y int) bool { // the images of a pad on a mirror axis would overlap: every pair of images keeps the pad distance
		o := g.orbit(x, y)
		for i := range o {
			for j := i + 1; j < len(o); j++ {
				if hexDist(o[i].x, o[i].y, o[j].x, o[j].y) < harborSep {
					return false
				}
			}
		}
		return true
	}
	var cands []pt
	for y := 0; y < g.H; y++ {
		for x := 0; x < g.W; x++ {
			i := y*g.W + x
			if g.isCanon(i) && !water[i] && wd[i] == 2 && ringOK(x, y) && selfApart(x, y) && room(x, y) {
				cands = append(cands, pt{x, y})
			}
		}
	}
	candMass := map[int]bool{} // land masses that have a pad site with room to build (images included)
	for _, c := range cands {
		for _, q := range g.orbit(c.x, c.y) {
			candMass[mass[q.y*g.W+q.x]] = true
		}
	}
	var spots []HarborSpot
	var centres []pt
	place := func(x, y int, kind string) {
		for _, p := range g.orbit(x, y) {
			centres = append(centres, p)
			spots = append(spots, HarborSpot{p.x, p.y, kind, mass[p.y*g.W+p.x]})
		}
	}
	farEnough := func(x, y int) bool {
		for _, q := range centres {
			if hexDist(x, y, q.x, q.y) < harborSep {
				return false
			}
		}
		return true
	}
	type key struct {
		a    int
		h    uint64
		x, y int
	}
	sortKeys := func(ks []key) {
		sort.Slice(ks, func(i, j int) bool {
			a, b := ks[i], ks[j]
			if a.a != b.a {
				return a.a < b.a
			}
			if a.h != b.h {
				return a.h < b.h
			}
			if a.x != b.x {
				return a.x < b.x
			}
			return a.y < b.y
		})
	}
	want := 1 + (sl["harbors"]-1)/40
	D := 8 + sl["harbor_dist"]*16/100
	// stable generation: home spots and extra coast spots are computed for the largest slider values, the slider takes a prefix (nested)
	var home, extraOrder []key
	for _, p := range cands {
		if startMass[mass[p.y*g.W+p.x]] {
			home = append(home, key{abs(g.startDist(p.x, p.y) - D), hsh(ss, p.y*g.W+p.x, 0), p.x, p.y})
			extraOrder = append(extraOrder, key{0, hsh(ss+2, p.y*g.W+p.x, 0), p.x, p.y})
		}
	}
	sortKeys(home)
	sortKeys(extraOrder)
	greedy := func(order []key, count int, blocked []pt, sep int) ([]pt, []pt) {
		var got []pt
		bl := append([]pt(nil), blocked...)
		for _, k := range order {
			if len(got) >= count {
				break
			}
			ok := true
			for _, q := range bl {
				if hexDist(k.x, k.y, q.x, q.y) < sep {
					ok = false
					break
				}
			}
			if ok {
				got = append(got, pt{k.x, k.y})
				bl = append(bl, g.orbit(k.x, k.y)...)
			}
		}
		return got, bl
	}
	nExtra := func(v int) int { return (v * g.W) / (harborExtraDiv * 125) }
	if g.Free {
		// every player picks his own home spots by the same rule (distance harbor_dist from his start); all players get the same number (the smallest available)
		n := len(g.Starts)
		pool := make([][]key, n)
		for k := 0; k < n; k++ {
			for _, p := range cands {
				if startMass[mass[p.y*g.W+p.x]] && g.ownerOf(p.x, p.y) == k && g.startDist(p.x, p.y) <= 25 {
					pool[k] = append(pool[k], key{g.startDist(p.x, p.y), hsh(ss, p.y*g.W+p.x, 0), p.x, p.y})
				}
			}
		}
		// the distance every player's nearest home spot is aimed at: the one that all players can reach most closely (ties: nearest to harbor_dist)
		tgt, tv, td := 0, 0, 0
		for T := 8; T < 26; T++ {
			worst := 0
			for _, pl := range pool {
				m := 99
				for _, c := range pl {
					m = min(m, abs(c.a-T))
				}
				worst = max(worst, m)
			}
			if tgt == 0 || worst < tv || (worst == tv && abs(T-D) < td) {
				tgt, tv, td = T, worst, abs(T-D)
			}
		}
		var bl []pt
		homesBy := make([][]pt, n)
		for k := 0; k < n; k++ {
			ks := make([]key, len(pool[k]))
			for i, c := range pool[k] {
				ks[i] = key{abs(c.a - tgt), c.h, c.x, c.y}
			}
			sortKeys(ks)
			homesBy[k], bl = greedy(ks, 3, bl, harborSep)
		}
		nHome := want
		for _, h := range homesBy {
			nHome = min(nHome, len(h))
		}
		for _, h := range homesBy {
			for _, p := range h[:nHome] {
				place(p.x, p.y, "home")
			}
		}
		for k := 0; k < n; k++ {
			var ks []key
			for _, e := range extraOrder {
				if g.ownerOf(e.x, e.y) == k {
					ks = append(ks, e)
				}
			}
			var got []pt
			got, bl = greedy(ks, nExtra(100), bl, harborExtraSep)
			for _, p := range got[:min(nExtra(sl["harbors"]), len(got))] {
				place(p.x, p.y, "coast")
			}
		}
	} else {
		homeAll, bl := greedy(home, 3, nil, harborSep)
		extraAll, _ := greedy(extraOrder, nExtra(100), bl, harborExtraSep)
		for _, p := range homeAll[:min(want, len(homeAll))] {
			place(p.x, p.y, "home")
		}
		for _, p := range extraAll[:min(nExtra(sl["harbors"]), len(extraAll))] {
			place(p.x, p.y, "coast")
		}
	}
	var homes []pt
	for _, s := range spots {
		homes = append(homes, pt{s.X, s.Y})
	}
	var isl []int
	for k := range landComps {
		if !startMass[k] {
			isl = append(isl, k)
		}
	}
	sort.Slice(isl, func(a, b int) bool {
		ca, cb := landComps[isl[a]], landComps[isl[b]]
		if len(ca) != len(cb) {
			return len(ca) > len(cb)
		}
		return ca[0] < cb[0]
	})
	for _, k := range isl {
		comp := landComps[k]
		bld := 0
		for _, i := range comp {
			switch pclass(pat[i]) {
			case "Meadow", "Earth", "Stoneground", "Harbor":
				bld++
			}
		}
		info := IslandInfo{Mass: k, Nodes: len(comp), Buildable: bld, ResourceIsland: bld >= resIsland && candMass[k], Need: 1 + bld/400}
		rep.Islands = append(rep.Islands, info)
		if !info.ResourceIsland {
			continue
		}
		have := func() int {
			n := 0
			for _, s := range spots {
				if s.Mass == k {
					n++
				}
			}
			return n
		}
		var mine []key
		for _, p := range cands {
			if mass[p.y*g.W+p.x] == k {
				a := 0
				for hi, h := range homes {
					d := hexDist(p.x, p.y, h.x, h.y)
					if hi == 0 || d < a {
						a = d
					}
				}
				mine = append(mine, key{a, hsh(ss+1, p.y*g.W+p.x, 0), p.x, p.y})
			}
		}
		sortKeys(mine)
		for _, m := range mine {
			if have() >= info.Need {
				break
			}
			if farEnough(m.x, m.y) {
				place(m.x, m.y, "island")
			}
		}
	}
	for ii := range rep.Islands {
		in := &rep.Islands[ii]
		for _, s := range spots {
			if s.Mass == in.Mass {
				in.Spots++
			}
		}
		if in.ResourceIsland && in.Spots < in.Need {
			rep.Short = append(rep.Short, in.Mass)
		}
	}
	g.harborZone = make([]bool, g.N)
	for _, s := range spots {
		for _, q := range harborRing(g, s.X, s.Y) {
			pat[q.y*g.W+q.x] = pavePattern
		}
		for dy := -harborZone; dy <= harborZone; dy++ {
			for dx := -harborZone; dx <= harborZone; dx++ {
				a, b := s.X+dx, s.Y+dy
				if a >= 0 && a < g.W && b >= 0 && b < g.H && hexDist(s.X, s.Y, a, b) <= harborZone {
					g.harborZone[b*g.W+a] = true
				}
			}
		}
	}
	sort.Slice(spots, func(a, b int) bool {
		if spots[a].Y != spots[b].Y {
			return spots[a].Y < spots[b].Y
		}
		return spots[a].X < spots[b].X
	})
	return spots, rep
}

// stockIslands gives every island with buildable land but no tree and no rock a grove and a rock clump (canonical nodes, replicated).
func stockIslands(cfg *Config, g *Geo, pat []uint32, coastal []bool, elev []int32, water []bool, trees, stones map[int]uint32) (map[int]uint32, map[int]uint32) {
	fam, ss := family(cfg.Terrain), cfg.sseed("isleres")
	notWater := make([]bool, g.N)
	for i := range notWater {
		notWater[i] = !water[i]
	}
	startNodes := map[int]bool{}
	for _, s := range g.Starts {
		startNodes[s.y*g.W+s.x] = true
	}
	newT, newS := map[int]uint32{}, map[int]uint32{}
	for _, comp := range nodeComps(g, notWater) {
		hasStart, meadow, hasRes := false, 0, false
		for _, i := range comp {
			if startNodes[i] {
				hasStart = true
			}
			if pclass(pat[i]) == "Meadow" {
				meadow++
			}
			if _, ok := trees[i]; ok {
				hasRes = true
			}
			if _, ok := stones[i]; ok {
				hasRes = true
			}
		}
		hasPad := false
		for _, i := range comp {
			if pat[i] == pavePattern {
				hasPad = true
			}
		}
		if hasStart || meadow < resIsland/2 || hasRes || !hasPad { // bare decoration (no pad) and islands that already have resources get nothing
			continue
		}
		type hc struct {
			h uint64
			i int
		}
		var cand []hc
		for _, i := range comp {
			if g.isCanon(i) && pclass(pat[i]) == "Meadow" && !coastal[i] && !g.inZone(i) && isDry(g, elev, water, i%g.W, i/g.W) {
				cand = append(cand, hc{hsh(ss, i, 0), i})
			}
		}
		sort.Slice(cand, func(a, b int) bool {
			if cand[a].h != cand[b].h {
				return cand[a].h < cand[b].h
			}
			return cand[a].i < cand[b].i
		})
		used := map[int]bool{}
		free := func(i int) bool {
			if used[i] {
				return false
			}
			for _, p := range neighbours(i%g.W, i/g.W, g.W, g.H) {
				if used[p.y*g.W+p.x] {
					return false
				}
			}
			return true
		}
		for _, c := range cand {
			if len(used) >= 24 {
				break
			}
			if hsh(ss+1, c.i, 0)%100 < 40 && free(c.i) {
				pool := fam.Trees[0]
				newT[c.i] = pool[int(hsh(ss+2, c.i, 0)%uint64(len(pool)))]
				used[c.i] = true
			}
		}
		var pool []int
		for _, c := range cand {
			if !used[c.i] {
				pool = append(pool, c.i)
			}
		}
		if len(pool) > 0 {
			c := pool[len(pool)/2]
			js := []int{c}
			for _, p := range neighbours(c%g.W, c/g.W, g.W, g.H) {
				js = append(js, p.y*g.W+p.x)
			}
			for _, j := range js {
				if !used[j] && !g.inZone(j) && g.isCanon(j) && pclass(pat[j]) == "Meadow" && !coastal[j] {
					newS[j] = fam.Stones[int(hsh(ss+3, j, 0)%uint64(len(fam.Stones)))]
					used[j] = true
				}
			}
		}
	}
	return g.replicate(newT), g.replicate(newS)
}

// SeaReport is the seafaring part of the fairness report: the gated checks are in Problems, the island numbers are outcomes (reported only).
type SeaReport struct {
	SeaNodes int          `json:"sea_nodes"`
	Gap      int          `json:"gap"` // water nodes between the closest two land masses, -1 if there is only one
	Islands  []IslandInfo `json:"islands"`
	Pads     []PadInfo    `json:"pads"`
	// PadSitesMin / PadSitesNearMin: the smallest number of large/medium building sites within 10 / 5 nodes of any harbour pad (gated)
	PadSitesMin     int `json:"pad_sites_min"`
	PadSitesNearMin int `json:"pad_sites_near_min"`
}

// PadInfo is the room to build at one harbour pad.
type PadInfo struct {
	X       int    `json:"x"`
	Y       int    `json:"y"`
	Kind    string `json:"kind"`
	Sites10 int    `json:"sites10"`
	Sites5  int    `json:"sites5"`
}

func seaReport(r *Result) ([]string, SeaReport) {
	g := r.G
	var problems []string
	rep := SeaReport{SeaNodes: r.HarborRep.SeaNodes, Gap: -1}
	notWater := make([]bool, g.N)
	for i := range notWater {
		notWater[i] = !r.Water[i]
	}
	comps := nodeComps(g, notWater)
	mass := make([]int, g.N)
	for k, c := range comps {
		for _, i := range c {
			mass[i] = k
		}
	}
	sl := r.Cfg.Sliders
	rep.Islands = append([]IslandInfo(nil), r.HarborRep.Islands...)
	sf := r.Cfg.Layout == "seafaring" // the Seafaring layout is built for the sea route A to B; in every other layout the pads serve the coast (and any island there is)
	if sf && rep.SeaNodes < harborSeaMin {
		problems = append(problems, fmt.Sprintf("no real sea: the biggest water body has %d nodes (< %d)", rep.SeaNodes, harborSeaMin))
	}
	if sf && sl["harbors"] > 0 && len(r.Harbors) == 0 {
		problems = append(problems, "no harbour spot could be placed")
	}
	anyRes := false
	for _, in := range rep.Islands {
		anyRes = anyRes || in.ResourceIsland
	}
	if sf && sl["harbors"] > 0 && !anyRes {
		problems = append(problems, "no island big enough to sail to: harbours would have no purpose")
	} else if sf && len(r.Harbors) > 0 {
		masses := map[int]bool{}
		for _, s := range r.Harbors {
			masses[s.Mass] = true
		}
		if len(masses) < 2 {
			problems = append(problems, "no harbour spot pair on different land masses")
		}
	}
	for _, k := range r.HarborRep.Short {
		problems = append(problems, fmt.Sprintf("resource island %d has too few harbour spots", k))
	}
	// room to build at every harbour pad (home and island): large/medium sites within 10 and within 5 nodes of the pad centre, pad nodes excluded
	rep.PadSitesMin, rep.PadSitesNearMin = 1<<30, 1<<30
	for _, sp := range r.Harbors {
		ring := map[pt]bool{}
		for _, q := range harborRing(g, sp.X, sp.Y) {
			ring[q] = true
		}
		n10, n5 := 0, 0
		for dy := -10; dy <= 10; dy++ {
			for dx := -10; dx <= 10; dx++ {
				q := pt{sp.X + dx, sp.Y + dy}
				if q.x < 0 || q.x >= g.W || q.y < 0 || q.y >= g.H || ring[q] {
					continue
				}
				if v := r.Sites[q.y*g.W+q.x]; v != SiteLarge && v != SiteMedium {
					continue
				}
				if d := hexDist(sp.X, sp.Y, q.x, q.y); d <= 10 {
					n10++
					if d <= 5 {
						n5++
					}
				}
			}
		}
		rep.Pads = append(rep.Pads, PadInfo{sp.X, sp.Y, sp.Kind, n10, n5})
		rep.PadSitesMin, rep.PadSitesNearMin = min(rep.PadSitesMin, n10), min(rep.PadSitesNearMin, n5)
	}
	if len(r.Harbors) == 0 {
		rep.PadSitesMin, rep.PadSitesNearMin = 0, 0
	} else if rep.PadSitesMin < harborSites || rep.PadSitesNearMin < harborNear {
		problems = append(problems, fmt.Sprintf("a harbour pad has too little room to build: %d large/medium sites within 10 nodes (need %d), %d within 5 (need %d)", rep.PadSitesMin, harborSites, rep.PadSitesNearMin, harborNear))
	}
	gaps := 1 << 30
	for a, ca := range comps {
		if !sf {
			break
		}
		da := distFrom(g, ca, seaGap(sl)+1)
		for b := a + 1; b < len(comps); b++ {
			for _, i := range comps[b] {
				gaps = min(gaps, da[i])
			}
		}
	}
	if gaps < 1<<30 {
		rep.Gap = gaps - 1
		if gaps-1 < seaGapMin {
			problems = append(problems, fmt.Sprintf("two land masses are only %d water nodes apart (< %d)", gaps-1, seaGapMin))
		}
	}
	for ii := range rep.Islands {
		in := &rep.Islands[ii]
		hasRes := false
		in.Ore = map[string]int{"coal": 0, "iron": 0, "gold": 0, "stone": 0}
		for _, i := range comps[in.Mass] {
			if pclass(r.Pat[i]) == "Rock" {
				in.Mountain++
			}
			switch r.Res[i] {
			case GoodCoal:
				in.Ore["coal"]++
			case GoodIron:
				in.Ore["iron"]++
			case GoodGold:
				in.Ore["gold"]++
			case GoodStone:
				in.Ore["stone"]++
			}
			if _, ok := r.Trees[i]; ok {
				in.Trees++
			}
			if _, ok := r.Stones[i]; ok {
				in.Stones++
			}
			if _, ok := r.Res[i]; ok {
				hasRes = true
			}
		}
		for _, a := range r.Animals {
			if mass[a.Y*g.W+a.X] == in.Mass {
				in.Animals++
			}
		}
		if in.ResourceIsland && in.Trees == 0 && in.Stones == 0 && in.Animals == 0 && !hasRes {
			problems = append(problems, fmt.Sprintf("resource island %d has no resources", in.Mass))
		}
	}
	return problems, rep
}
