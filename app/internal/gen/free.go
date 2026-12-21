package gen

import (
	"math"
	"sort"

	"s2mapgen/internal/format"
)

// Free layout (algorithm v11, docs/rules/free-layout.md): 2 and 3 players on the generic "ragged" terrain with Land shape above 0: asymmetric land, start
// positions searched on it, and a deterministic balancer that evens out what every player can REACH (access model) instead of copying the land. Mirrors the
// "free layout" block of tools/s2m_gen5.py exactly: integer arithmetic only, floor division (fdiv) wherever a numerator can be negative.

const (
	freeTries      = 48
	freeMargin     = 2
	lobeMin        = 45 // size of the land lobes in per cent of half the map
	lobeMax        = 95
	accRadiusCount = 3
	valueRadius    = 40
	contest        = 6 // a patch is contested when an opponent reaches it within this many nodes of the owner
	inf            = 1000000
	freePlateauTol = 6000  // thousandths of a per cent: large sites within 10 nodes of a start
	freeRoomTol    = 25000 // large sites within R of a start
	freeHarborDist = 45
)

// itemTypes are the resource types of the access model in the order of the oracle; the coast follows as the last index.
var itemTypes = [8]string{"coal", "iron", "gold", "granite", "rocks", "fish", "animals", "trees"}

const (
	tCoal = iota
	tIron
	tGold
	tGranite
	tRocks
	tFish
	tAnimals
	tTrees
	tCoast
	nTypes
)

var oreGood = [4]uint32{GoodCoal, GoodIron, GoodGold, GoodStone}

var accWeight = [8]int{2, 2, 3, 1, 1, 1, 1, 1}
var accHalf = [8]int{25, 15, 14, 10, 14, 25, 8, 60}
var accMaxD = [nTypes]int{45, 45, 50, 50, 32, 45, 40, 14, 40}
var accRadii = [accRadiusCount]int{25, 40, 60}

func freeApplicable(cfg *Config) bool {
	return (cfg.Players == 2 || cfg.Players == 3) && cfg.Layout == "ragged" && cfg.Sliders["land_shape"] > 0
}

func valueTol(cfg *Config) int { return 10 + cfg.Sliders["res_variety"]*12/100 }

// spread is the imbalance of a metric over the players in thousandths of a per cent: (max - min) / max(max, 20).
func spread(v []int) int {
	hi, lo := v[0], v[0]
	for _, x := range v {
		hi, lo = max(hi, x), min(lo, x)
	}
	return (hi - lo) * 100000 / max(hi, 20)
}

func fnoise(seed uint64, x, y, cell int) int {
	X, Y := fineOf(x, y)
	return fbm(seed, X, Y, cell*4)
}

// freeLand is the base shape of the land: a union of 2-3 off-centre, sheared, differently sized rounded squares (the noise then warps the coast).
type freeLand struct {
	ts    uint64
	cn    int
	lobes [][5]int
}

func newFreeLand(cfg *Config, g *Geo) *freeLand {
	W := g.W
	l := &freeLand{ts: cfg.sseed("freeland"), cn: (W - 1) / 2}
	r := func(k, lo, hi int) int { return lo + int(hsh(l.ts, 900+k, 0)%uint64(hi-lo+1)) }
	n := 2 + int(hsh(l.ts, 899, 0)%2)
	for j := 0; j < n; j++ {
		o := 10 * j
		l.lobes = append(l.lobes, [5]int{l.cn + r(o+1, fdiv(-W, 4), W/4), l.cn + r(o+2, fdiv(-W, 4), W/4), r(o+3, lobeMin, lobeMax), r(o+4, lobeMin, lobeMax), r(o+5, -45, 45)})
	}
	return l
}

func (l *freeLand) rn(x, y int) int {
	best := 1 << 30
	for _, lb := range l.lobes {
		u := fdiv((x-lb[0])*100, lb[2])
		v := fdiv((y-lb[1])*100, lb[3])
		u += fdiv(v*lb[4], 100)
		a, b := abs(u)*1024/l.cn, abs(v)*1024/l.cn
		hi, lo := max(a, b), min(a, b)
		best = min(best, hi+(3*lo*lo)/(8*max(1, hi)))
	}
	return best
}

type landFieldT struct {
	sr       []int
	s0, smax int
}

// landField: the raw land value of every node and the offset s0 that gives exactly the share of land asked for by the Water slider (a quantile of the field).
func landField(cfg *Config, g *Geo, land *freeLand) landFieldT {
	sl := cfg.Sliders
	W, H, M := g.W, g.H, freeMargin
	NW, NH := W+2*M, H+2*M
	ts := land.ts
	A := 100 + 6*sl["coast"] + 150
	sr := make([]int, NW*NH)
	for i := range sr {
		sr[i] = -(1 << 30)
	}
	vals := make([]int, 0, W*H)
	for yy := M; yy < NH-M; yy++ {
		y := yy - M
		for xx := M; xx < NW-M; xx++ {
			x := xx - M
			rn := land.rn(x, y)
			X, Y := fineOf(x, y)
			edge := min(min(X, 4*(W-1)-X), min(Y, 4*(H-1)-Y))
			w1 := fnoise(ts, x, y, 24) - 32768
			w2 := fnoise(ts+1, x, y, 9) - 32768
			w0 := fnoise(ts+6, x, y, 48) - 32768
			w3 := fnoise(ts+9, x, y, 70) - 32768
			rnw := rn + fdiv(A*w1, 32768) + fdiv(A*3/4*w0, 32768) + fdiv(A/3*w2, 32768) + fdiv(A*w3, 32768)
			S := fdiv(-rnw*900, 1024) - max(0, 48-edge)*30
			bw := max(0, min(1024, fdiv((rn-300)*1024, 300)))
			b := fnoise(ts+2, x, y, 12) - 32768
			if b > 20000 {
				S -= (b - 20000) * sl["coast"] / 60 * bw / 1024
			}
			if rn < 650 && fnoise(ts+5, x, y, 8) > 61000-sl["lakes"]*120 {
				S -= 4096
			}
			sr[yy*NW+xx] = S
			vals = append(vals, S)
		}
	}
	sort.Sort(sort.Reverse(sort.IntSlice(vals)))
	target := 70 - sl["water"]/2
	s0 := -vals[target*len(vals)/100]
	return landFieldT{sr, s0, vals[0] + s0}
}

// freeField is the elevation of the free land (node grid with a margin): land value, detail noise, mountain humps, flat start plateaus.
func freeField(cfg *Config, g *Geo, lf landFieldT, blobs []blob, starts []pt) []int {
	sl := cfg.Sliders
	W, H, M := g.W, g.H, freeMargin
	NW, NH := W+2*M, H+2*M
	ds := cfg.sseed("detail")
	base := (4900 - 6*sl["water"]) * 5 / 10
	detailAmp := 600 + 24*sl["ruggedness"]
	type img struct{ q, r, rad, h int }
	var images []img
	for _, b := range blobs {
		q, r := toAxial(b.bx, b.by)
		images = append(images, img{q, r, b.rad, b.hgt})
	}
	type st struct{ q, r int }
	var sts []st
	for _, s := range starts {
		q, r := toAxial(s.x, s.y)
		sts = append(sts, st{q, r})
	}
	z := make([]int, NW*NH)
	for i := range z {
		z[i] = -9000
	}
	for yy := M; yy < NH-M; yy++ {
		y := yy - M
		for xx := M; xx < NW-M; xx++ {
			x := xx - M
			S := lf.sr[yy*NW+xx] + lf.s0
			if S > 0 {
				S = S * 1000 / max(400, lf.smax) // the interior is as high as on a land-rich map, whatever the Water slider says
			}
			h := fdiv(base*S, 1024)
			if h > 0 {
				h += fdiv(detailAmp*(fnoise(ds, x, y, 14)-32768), 65536)
			}
			h = capBase(h)
			q, r := toAxial(x, y)
			mod := -1
			for _, im := range images {
				d2e := 64 * eis(q-im.q, r-im.r)
				R2 := im.rad * im.rad
				if d2e < R2 {
					if mod < 0 {
						mod = 768 + 512*fnoise(ds+13, x, y, 5)/65536
					}
					tt := (R2 - d2e) * 1024 / R2
					f := ((tt * tt >> 10) * tt) >> 10
					h += im.h * f * mod / (1024 * 1024)
				}
			}
			for _, s := range sts {
				dd := isqrt(64 * eis(q-s.q, r-s.r))
				if dd < 112 {
					tt := 1024
					if dd >= 60 {
						tt = 1024 - (dd-60)*1024/52
					}
					tt = (tt * tt * (3072 - 2*tt)) >> 20
					h = fdiv(h*(1024-tt)+1500*tt, 1024)
				}
			}
			z[yy*NW+xx] = max(h, -9000)
		}
	}
	return liftNodes(limitSlopeNodes(z, NW, NH, M, layoutSlope, -400), NW, NH, M, layoutSlope)
}

// landBFS: path distance over the nodes with ok set from src (-1 where unreachable).
func landBFS(g *Geo, ok []bool, src int) []int {
	d := make([]int, g.N)
	for i := range d {
		d[i] = -1
	}
	d[src] = 0
	cur := []int{src}
	for len(cur) > 0 {
		var nxt []int
		for _, i := range cur {
			g.hexNbrs(i%g.W, i/g.W, func(nx, ny int) {
				j := ny*g.W + nx
				if d[j] < 0 && ok[j] {
					d[j] = d[i] + 1
					nxt = append(nxt, j)
				}
			})
		}
		cur = nxt
	}
	return d
}

type hashIdx struct {
	h uint64
	i int
}

func sortHashIdx(l []hashIdx) {
	sort.Slice(l, func(a, b int) bool {
		if l[a].h != l[b].h {
			return l[a].h < l[b].h
		}
		return l[a].i < l[b].i
	})
}

const startPool = 56

// pickStarts: start positions searched on the base land (before the mountains): a pool of hash-ranked candidates with a dry flat disc round them; every feasible
// set (pairwise distance in the window of the Start distance slider, connected by land and not much farther by land than in the air) is scored by its smallest
// pairwise land path (the slider sets the wanted path length; far = as long as possible), and the set is drawn by hash among the near-best. nil when no set fits.
func pickStarts(cfg *Config, g *Geo, zb []int) []pt {
	sl := cfg.Sliders
	ss := cfg.sseed("starts")
	W, N := g.W, g.N
	NW := W + 2*freeMargin
	zn := func(i int) int { return zb[(i/W+freeMargin)*NW+i%W+freeMargin] }
	var bad []int
	for i := 0; i < N; i++ {
		if !(zn(i) >= 150 && zn(i) <= 2800) {
			bad = append(bad, i)
		}
	}
	dist := distFrom(g, bad, 12)
	var cand []int
	land := make([]bool, N)
	for i := 0; i < N; i++ {
		if dist[i] >= 9 && i%W >= 12 && i%W < W-12 && i/W >= 12 && i/W < W-12 {
			cand = append(cand, i)
		}
		land[i] = zn(i) >= -50
	}
	sd, n := sl["start_dist"], g.Players
	sc := 100
	if n == 3 {
		sc = 85
	}
	dmin, dmax := (20+40*sd/100)*sc/100*W/125, (40+100*sd/100)*W/125
	tgt := (30 + 110*sd/100) * W / 125
	order := make([]hashIdx, len(cand))
	for k, i := range cand {
		order[k] = hashIdx{hsh(ss, i, 0), i}
	}
	sortHashIdx(order)
	pool := make([]int, 0, startPool)
	for _, o := range order[:min(startPool, len(order))] {
		pool = append(pool, o.i)
	}
	m := len(pool)
	pd := make([][]int, m)
	for a := range pd {
		pd[a] = make([]int, m)
		for b := range pd[a] {
			pd[a][b] = -1
		}
	}
	for a := 0; a < m; a++ {
		bfs := landBFS(g, land, pool[a])
		for b := a + 1; b < m; b++ {
			h := hexDist(pool[a]%W, pool[a]/W, pool[b]%W, pool[b]/W)
			if d := bfs[pool[b]]; h >= dmin && h <= dmax && d >= 0 && d <= 2*h+12 {
				pd[a][b], pd[b][a] = d, d
			}
		}
	}
	type set struct {
		t [3]int
		d int
	}
	var sets []set
	if n == 2 {
		for a := 0; a < m; a++ {
			for b := a + 1; b < m; b++ {
				if pd[a][b] >= 0 {
					sets = append(sets, set{[3]int{a, b, 0}, pd[a][b]})
				}
			}
		}
	} else {
		for a := 0; a < m; a++ {
			for b := a + 1; b < m; b++ {
				if pd[a][b] < 0 {
					continue
				}
				for c := b + 1; c < m; c++ {
					if pd[a][c] >= 0 && pd[b][c] >= 0 {
						sets = append(sets, set{[3]int{a, b, c}, min(pd[a][b], pd[a][c], pd[b][c])})
					}
				}
			}
		}
	}
	if len(sets) == 0 {
		return nil
	}
	score := func(d int) int { return -abs(d - tgt) }
	best := score(sets[0].d)
	for _, s := range sets {
		best = max(best, score(s.d))
	}
	var bt [3]int
	var bh uint64
	found := false
	for _, s := range sets {
		if score(s.d) < best-4*W/125 {
			continue
		}
		sum := 0
		for j := 0; j < n; j++ {
			sum += pool[s.t[j]] * (j + 1)
		}
		h := hsh(ss+1, sum, 0)
		if !found || h < bh || (h == bh && lessT(s.t, bt, n)) {
			found, bh, bt = true, h, s.t
		}
	}
	out := make([]pt, n)
	for j := 0; j < n; j++ {
		out[j] = pt{pool[bt[j]] % W, pool[bt[j]] / W}
	}
	return out
}

func lessT(a, b [3]int, n int) bool {
	for j := 0; j < n; j++ {
		if a[j] != b[j] {
			return a[j] < b[j]
		}
	}
	return false
}

// ringPoint is the axial offset of the u-th node (0 <= u < 6d) of the hex ring of radius d.
func ringPoint(d, u int) (int, int) {
	q, r := dirs6[4][0]*d, dirs6[4][1]*d
	for side := 0; side < 6; side++ {
		for i := 0; i < d; i++ {
			if u == 0 {
				return q, r
			}
			u--
			q, r = q+dirs6[side][0], r+dirs6[side][1]
		}
	}
	return q, r
}

// freeBlobs: mountain chains; half of them lie 20-36 nodes from a start (every player gets some, at random angles), the rest anywhere on the inland; always on
// land (>= 500 high before the mountains), spaced from each other and clear of the starts. Nobody owns them: ore types are assigned over all of them.
func freeBlobs(cfg *Config, g *Geo, zb []int, starts []pt) []blob {
	sl := cfg.Sliders
	rg := &rng{cfg.sseed("blobs")}
	n := mtChains(sl, rg, freeMtBoost) * len(starts)
	homes := max(n/2, min(n, len(starts))) // every start gets a mountain near it even when there are few
	W := g.W
	var out []blob
	var chains []int
	cid := 0
	zat := func(x, y int) int { return zb[(y+freeMargin)*(W+2*freeMargin)+x+freeMargin] }
	for j := 0; j < n; j++ {
		for try := 0; try < 150; try++ {
			rad10 := mtRad10(sl, rg) * freeMtRad(sl) / 100
			clen := 1 + rg.below(3)
			dk := rg.below(6)
			var q0, r0 int
			if j < homes {
				d := rg.rangeInt(20, 36)
				dq, dr := ringPoint(d, rg.below(6*d))
				s := starts[j%len(starts)]
				q0, r0 = toAxial(s.x, s.y)
				q0, r0 = q0+dq, r0+dr
			} else {
				bx := rg.rangeInt(6, W-7)
				by := rg.rangeInt(6, W-7)
				q0, r0 = toAxial(bx, by)
			}
			step := mtStep(rad10)
			added := 0
			for k := 0; k < clen; k++ {
				aq, ar := q0+dirs6[dk][0]*step*k, r0+dirs6[dk][1]*step*k
				x, y := fromAxial(aq, ar)
				if !(x >= 0 && x < W && y >= 0 && y < W) || zat(x, y) < 500 {
					break
				}
				stop := false
				for _, s := range starts {
					if hexDist(x, y, s.x, s.y) < rad10*16/10/8+8 {
						stop = true
						break
					}
				}
				if !stop {
					for i, o := range out {
						if m := mtSep(rad10, o.rad10); chains[i] != cid && eis(aq-o.aq, ar-o.ar) < m*m {
							stop = true
							break
						}
					}
				}
				if stop {
					break
				}
				out = append(out, blob{rad: rad10 * 16 / 10, hgt: 4800 + 40*sl["mountain_size"], bx: x, by: y, rad10: rad10, aq: aq, ar: ar})
				chains = append(chains, cid)
				added++
			}
			if added > 0 {
				cid++
				break
			}
		}
	}
	return out
}

// freeTerrain is the terrain of one attempt: nil when no start positions fit.
func freeTerrain(cfg *Config) (*Geo, []blob, []int32) {
	g := newGeo(cfg.Size, 2)
	g.Free, g.Eis, g.Players = true, true, cfg.Players
	land := newFreeLand(cfg, g)
	lf := landField(cfg, g, land)
	starts := pickStarts(cfg, g, freeField(cfg, g, lf, nil, nil))
	if starts == nil {
		return nil, nil, nil
	}
	g.Starts = starts
	g.owner = nil
	blobs := freeBlobs(cfg, g, freeField(cfg, g, lf, nil, nil), starts)
	z := freeField(cfg, g, lf, blobs, starts)
	return g, blobs, nodesToFine(z, g, freeMargin, g.W+2*freeMargin)
}

// terrainProblems is the early check of a free land before any content exists: equal start plateau, similar building land within R.
func terrainProblems(g *Geo, pat []uint32, water, coastal []bool, elev []int32) bool {
	sites := predictSites(g, flagsFor(g, pat, water, coastal, map[int]uint32{}), elev, 1150)
	R := radiusFor(g.W, g.Starts)
	l10, lR := make([]int, len(g.Starts)), make([]int, len(g.Starts))
	for k, s := range g.Starts {
		for i, v := range sites {
			if v == SiteLarge {
				d := hexDist(s.x, s.y, i%g.W, i/g.W)
				if d <= 10 {
					l10[k]++
				}
				if d <= R {
					lR[k]++
				}
			}
		}
	}
	return spread(l10) > freePlateauTol || minInts(l10) < 25 || spread(lR) > freeRoomTol
}

func minInts(v []int) int {
	m := v[0]
	for _, x := range v {
		m = min(m, x)
	}
	return m
}

// itemDist is the path distance of an item node: its own, or for fish (water) one more than the nearest land neighbour; inf when unreachable.
func itemDist(g *Geo, d []int, i int) int {
	if d[i] >= 0 {
		return d[i]
	}
	best := inf
	g.hexNbrs(i%g.W, i/g.W, func(nx, ny int) {
		j := ny*g.W + nx
		if d[j] >= 0 {
			best = min(best, d[j]+1)
		}
	})
	return best
}

func sortedKeys(m map[int]uint32) []int {
	o := make([]int, 0, len(m))
	for i := range m {
		o = append(o, i)
	}
	sort.Ints(o)
	return o
}

func itemsOf(g *Geo, res, stones, trees map[int]uint32, animals []format.Animal) [8][]int {
	var it [8][]int
	for _, i := range sortedKeys(res) {
		switch res[i] {
		case GoodCoal:
			it[tCoal] = append(it[tCoal], i)
		case GoodIron:
			it[tIron] = append(it[tIron], i)
		case GoodGold:
			it[tGold] = append(it[tGold], i)
		case GoodStone:
			it[tGranite] = append(it[tGranite], i)
		case GoodFish:
			it[tFish] = append(it[tFish], i)
		}
	}
	it[tRocks] = sortedKeys(stones)
	it[tTrees] = sortedKeys(trees)
	seen := map[int]bool{}
	for _, a := range animals {
		i := a.Y*g.W + a.X
		if !seen[i] {
			seen[i] = true
			it[tAnimals] = append(it[tAnimals], i)
		}
	}
	sort.Ints(it[tAnimals])
	return it
}

type accP struct {
	reach, near [nTypes]int
	amt         [nTypes][accRadiusCount]int
	eff2        [nTypes]int
	contested   [nTypes]int
	sat         [8]int
	value       int
}

// access: per player the reach (path distance to the nearest patch of a type that is at least as near to him as to any opponent), the amounts within the path
// radii, the contested patches and the value (0-1000) of what he can use: weighted, saturating sum over the types (patches within valueRadius; a patch an
// opponent reaches within contest nodes of the owner counts half, one he reaches clearly first not at all).
func access(g *Geo, coastal, water []bool, items [8][]int, dists [][]int) []accP {
	n := len(dists)
	out := make([]accP, n)
	for k := range out {
		for t := 0; t < nTypes; t++ {
			out[k].reach[t], out[k].near[t] = inf, inf
		}
	}
	var coastNodes []int
	for i := 0; i < g.N; i++ {
		if coastal[i] && !water[i] {
			coastNodes = append(coastNodes, i)
		}
	}
	ds := make([]int, n)
	for t := 0; t < nTypes; t++ {
		ids := coastNodes
		if t < 8 {
			ids = items[t]
		}
		for _, i := range ids {
			for k := 0; k < n; k++ {
				ds[k] = itemDist(g, dists[k], i)
			}
			for k := 0; k < n; k++ {
				dk := ds[k]
				if dk >= inf {
					continue
				}
				oth := inf
				for j := 0; j < n; j++ {
					if j != k {
						oth = min(oth, ds[j])
					}
				}
				o := &out[k]
				o.near[t] = min(o.near[t], dk)
				if dk <= oth {
					o.reach[t] = min(o.reach[t], dk)
				}
				for ri, R := range accRadii {
					if dk <= R {
						o.amt[t][ri]++
					}
				}
				if dk <= valueRadius && t != tCoast {
					share := 0
					if dk+contest <= oth {
						share = 2
					} else if dk-contest < oth {
						share = 1
					}
					o.eff2[t] += share
					if share == 1 {
						o.contested[t]++
					}
				}
			}
		}
	}
	wsum := 0
	for _, w := range accWeight {
		wsum += w
	}
	for k := range out {
		o := &out[k]
		tot := 0
		for t := 0; t < 8; t++ {
			e := o.eff2[t]
			o.sat[t] = e * 1000 / (e + 2*accHalf[t])
			tot += accWeight[t] * o.sat[t]
		}
		o.value = tot / wsum
	}
	return out
}

type accProblem struct {
	missing bool
	a, b    int // missing: player, type; value: poorest, richest
}

// orePresent reports for every ore type whether it exists anywhere on the map: a type that exists nowhere (few or no mountains: the user's choice) is nobody's
// advantage and not required.
func orePresent(res map[int]uint32) [4]bool {
	var p [4]bool
	for _, v := range res {
		for t, good := range oreGood {
			if v == good {
				p[t] = true
			}
		}
	}
	return p
}

// accessProblems are the hard gates of the access model.
func accessProblems(acc []accP, tol int, present [4]bool) []accProblem {
	var pr []accProblem
	for k, o := range acc {
		for _, t := range [7]int{tCoal, tIron, tGold, tGranite, tRocks, tTrees, tCoast} {
			if t < 4 && !present[t] {
				continue
			}
			if o.reach[t] > accMaxD[t] {
				pr = append(pr, accProblem{true, k, t})
			}
		}
		if o.reach[tAnimals] > accMaxD[tAnimals] && o.reach[tFish] > accMaxD[tFish] {
			pr = append(pr, accProblem{true, k, tAnimals})
		}
	}
	lo, hi := 0, 0
	for k, o := range acc {
		if o.value < acc[lo].value {
			lo = k
		}
		if o.value > acc[hi].value {
			hi = k
		}
	}
	if (acc[hi].value-acc[lo].value)*100/max(1, acc[hi].value) > tol {
		pr = append(pr, accProblem{false, lo, hi})
	}
	return pr
}

type orePatch struct {
	t   int
	ids []int
}

func orePatches(g *Geo, res map[int]uint32) []orePatch {
	var out []orePatch
	for t, good := range oreGood {
		nodes := map[int]bool{}
		for i, v := range res {
			if v == good {
				nodes[i] = true
			}
		}
		for _, comp := range g.nodeComponents(nodes) {
			ids := make([]int, len(comp))
			for k, p := range comp {
				ids[k] = p.y*g.W + p.x
			}
			out = append(out, orePatch{t, ids})
		}
	}
	return out
}

func minDist(d []int, ids []int) int {
	m := inf
	for _, i := range ids {
		if d[i] >= 0 {
			m = min(m, d[i])
		}
	}
	return m
}

// balanceFree is the deterministic balancer of the access model: while a gate fails, retype a patch next to the player who lacks a type, start a patch on free
// rock nodes in his reach, grow a patch of the poorer player's scarcest ore, or thin the richer player's most saturated ore (fixed hash priorities, ore only).
func balanceFree(cfg *Config, g *Geo, pat []uint32, water, coastal []bool, res0, stones, trees map[int]uint32, animals []format.Animal, dists [][]int) (map[int]uint32, []accP, bool) {
	n := len(g.Starts)
	tol := valueTol(cfg)
	hk := hsh(cfg.sseed("balance"), g.W, 0)
	res := make(map[int]uint32, len(res0))
	for i, v := range res0 {
		res[i] = v
	}
	for it := 0; it < 60; it++ {
		acc := access(g, coastal, water, itemsOf(g, res, stones, trees, animals), dists)
		pr := accessProblems(acc, tol, orePresent(res))
		if len(pr) == 0 {
			return res, acc, true
		}
		pats := orePatches(g, res)
		if pr[0].missing {
			k, t := pr[0].a, pr[0].b
			if t > tGranite {
				return res, acc, false
			}
			var cnt [4]int
			for _, p := range pats {
				cnt[p.t]++
			}
			bi, bd := -1, 0
			for pi, p := range pats {
				if p.t == t || cnt[p.t] < 2 {
					continue
				}
				dk := minDist(dists[k], p.ids)
				dother := inf
				for j := 0; j < n; j++ {
					if j != k {
						dother = min(dother, minDist(dists[j], p.ids))
					}
				}
				if dk <= accMaxD[t]-3 && dk <= dother && (bi < 0 || dk < bd) {
					bi, bd = pi, dk
				}
			}
			if bi >= 0 {
				for _, i := range pats[bi].ids {
					res[i] = oreGood[t]
				}
				continue
			}
			start := -1
			for i := 0; i < g.N; i++ {
				if _, taken := res[i]; taken || pclass(pat[i]) != "Rock" || water[i] || dists[k][i] < 0 || dists[k][i] > accMaxD[t]-3 {
					continue
				}
				ok := true
				for j := 0; j < n; j++ {
					if j != k && dists[j][i] >= 0 && dists[j][i] < dists[k][i] {
						ok = false
						break
					}
				}
				if ok && (start < 0 || dists[k][i] < dists[k][start]) {
					start = i
				}
			}
			if start < 0 {
				return res, acc, false
			}
			patch, frontier := []int{start}, []int{start}
			inPatch := map[int]bool{start: true}
			for len(frontier) > 0 && len(patch) < 14 {
				var nxt []int
				for _, i := range frontier {
					var nb []hashIdx
					g.hexNbrs(i%g.W, i/g.W, func(nx, ny int) {
						j := ny*g.W + nx
						nb = append(nb, hashIdx{hsh(hk+2, j, 0), j})
					})
					sortHashIdx(nb)
					for _, q := range nb {
						j := q.i
						if _, taken := res[j]; !taken && !inPatch[j] && pclass(pat[j]) == "Rock" && !water[j] && len(patch) < 14 {
							patch = append(patch, j)
							inPatch[j] = true
							nxt = append(nxt, j)
						}
					}
				}
				frontier = nxt
			}
			for _, i := range patch {
				res[i] = oreGood[t]
			}
			continue
		}
		p, r := pr[0].a, pr[0].b
		sat := acc[p].sat
		order := []int{0, 1, 2, 3}
		sort.Slice(order, func(a, b int) bool {
			if sat[order[a]] != sat[order[b]] {
				return sat[order[a]] < sat[order[b]]
			}
			return order[a] < order[b]
		})
		grown := false
		for _, t := range order {
			for _, pa := range pats {
				if pa.t != t {
					continue
				}
				dp, dr := minDist(dists[p], pa.ids), minDist(dists[r], pa.ids)
				if dp > valueRadius-6 || dp+contest > dr {
					continue
				}
				cand := map[int]bool{}
				for _, i := range pa.ids {
					g.hexNbrs(i%g.W, i/g.W, func(nx, ny int) {
						j := ny*g.W + nx
						if _, taken := res[j]; !taken && pclass(pat[j]) == "Rock" && !water[j] && dists[p][j] >= 0 && dists[p][j] <= valueRadius {
							cand[j] = true
						}
					})
				}
				if len(cand) > 0 {
					cl := make([]hashIdx, 0, len(cand))
					for j := range cand {
						cl = append(cl, hashIdx{hsh(hk, j, 0), j})
					}
					sortHashIdx(cl)
					for _, c := range cl[:min(10, len(cl))] {
						res[c.i] = oreGood[t]
					}
					grown = true
					break
				}
			}
			if grown {
				break
			}
		}
		if grown {
			continue
		}
		satR := acc[r].sat
		t := 0
		for tt := 1; tt < 4; tt++ {
			if satR[tt] >= satR[t] {
				t = tt
			}
		}
		var ids []int
		for _, pa := range pats {
			if pa.t != t {
				continue
			}
			for _, i := range pa.ids {
				if dists[r][i] < 0 || dists[r][i] > valueRadius {
					continue
				}
				oth := inf
				for j := 0; j < n; j++ {
					if j != r && dists[j][i] >= 0 {
						oth = min(oth, dists[j][i])
					}
				}
				if dists[r][i]+contest <= oth {
					ids = append(ids, i)
				}
			}
		}
		if len(ids) <= 6 {
			return res, acc, false
		}
		keep := ids[0]
		for _, i := range ids {
			if dists[r][i] < dists[r][keep] || (dists[r][i] == dists[r][keep] && i < keep) {
				keep = i
			}
		}
		var rest []hashIdx
		for _, i := range ids {
			if i != keep {
				rest = append(rest, hashIdx{hsh(hk+1, i, 0), i})
			}
		}
		sort.Slice(rest, func(a, b int) bool {
			if rest[a].h != rest[b].h {
				return rest[a].h > rest[b].h
			}
			return rest[a].i < rest[b].i
		})
		for _, c := range rest[:6] {
			delete(res, c.i)
		}
	}
	acc := access(g, coastal, water, itemsOf(g, res, stones, trees, animals), dists)
	return res, acc, len(accessProblems(acc, tol, orePresent(res))) == 0
}

func passableNodes(g *Geo, water []bool, grid []uint32) []bool {
	ok := make([]bool, g.N)
	for i := range ok {
		ok[i] = !water[i] && grid[i]&1 == 0
	}
	return ok
}

// AccessPlayer is the access of one player as reported: path distance to the nearest owned patch per type (-1 = none), the amounts within 25 / 40 / 60 path
// nodes, the contested patches, the saturation per type and the value (0-1000).
type AccessPlayer struct {
	Reach     map[string]int    `json:"reach"`
	Near      map[string]int    `json:"near"`
	Amount    map[string][3]int `json:"amount"`
	Contested map[string]int    `json:"contested"`
	Sat       map[string]int    `json:"sat"`
	Value     int               `json:"value"`
}

func typeName(t int) string {
	if t == tCoast {
		return "coast"
	}
	return itemTypes[t]
}

func accessReport(acc []accP) []AccessPlayer {
	out := make([]AccessPlayer, len(acc))
	neg := func(v int) int {
		if v >= inf {
			return -1
		}
		return v
	}
	for k, o := range acc {
		ap := AccessPlayer{Reach: map[string]int{}, Near: map[string]int{}, Amount: map[string][3]int{}, Contested: map[string]int{}, Sat: map[string]int{}, Value: o.value}
		for t := 0; t < nTypes; t++ {
			n := typeName(t)
			ap.Reach[n], ap.Near[n], ap.Amount[n], ap.Contested[n] = neg(o.reach[t]), neg(o.near[t]), o.amt[t], o.contested[t]
			if t < 8 {
				ap.Sat[n] = o.sat[t]
			}
		}
		out[k] = ap
	}
	return out
}

// freeReport is the gate of the free layout on the finished map: start room and reach as for every layout, plus the access model.
func freeReport(r *Result, rep Fairness) Fairness {
	g, cfg := r.G, &r.Cfg
	W := g.W
	acc, dists := r.acc, r.dists
	add := func(s string) { rep.Problems = append(rep.Problems, s) }
	minB, minS, minA, minPath, minBn := 1<<30, 1<<30, 1<<30, 1<<30, 1<<30
	for _, p := range rep.Players {
		minB, minS, minA, minPath, minBn = min(minB, p.Buildable), min(minS, p.Stones), min(minA, p.Animals), min(minPath, p.Path), min(minBn, p.Bottleneck)
	}
	if minB < homeSitesMin {
		add("a start has fewer than 3 large/medium building sites")
	}
	if cfg.Sliders["stones"] > 0 && minS < stoneMinGate {
		add("a start has fewer than 8 rocks (stone deposits) within reach")
	}
	if cfg.Sliders["animals"] > 0 && minA < animalMinGate {
		add("a start has fewer than 4 animals within reach")
	}
	if minPath < 0 {
		add("a start cannot reach its nearest opponent by land")
	} else if minBn < minBottleneck {
		add("passage to the nearest opponent narrower than 3 nodes")
	}
	same := true
	for _, p := range rep.Players {
		if p.StartSite != SiteLarge {
			add("a start is not a large site")
		}
		if p.Continent != rep.Players[0].Continent {
			same = false
		}
	}
	if !same {
		add("starts are not on one continent")
	}
	l10 := make([]int, len(g.Starts))
	large := make([]int, len(g.Starts))
	for k, s := range g.Starts {
		for i, v := range r.Sites {
			if v == SiteLarge && hexDist(s.x, s.y, i%W, i/W) <= 10 {
				l10[k]++
			}
		}
		large[k] = rep.Players[k].Large
	}
	if spread(l10) > freePlateauTol {
		add("start plateau differs")
	}
	if spread(large) > freeRoomTol {
		add("large building sites within reach differ")
	}
	for _, p := range accessProblems(acc, valueTol(cfg), orePresent(r.Res)) {
		if p.missing {
			add("a player cannot reach " + typeName(p.b) + " within its distance")
		} else {
			add("resource value differs by more than the tolerance")
		}
	}
	if len(r.Harbors) > 0 {
		var homes []HarborSpot
		for _, sp := range r.Harbors {
			if sp.Kind == "home" {
				homes = append(homes, sp)
			}
		}
		for k := range rep.Players {
			p := &rep.Players[k]
			ds := make([]int, 0, len(homes))
			for _, sp := range homes {
				ds = append(ds, itemDist(g, dists[k], sp.Y*W+sp.X))
			}
			sort.Ints(ds)
			p.Harbors, p.HarborNearest = 0, -1
			for _, d := range ds {
				if d <= 25 {
					p.Harbors++
				}
			}
			if len(ds) > 0 {
				p.HarborNearest = ds[0]
			}
			if len(homes) > 0 && (len(ds) == 0 || ds[0] > freeHarborDist) {
				add("a player has no harbour spot within reach")
			}
		}
		probs, sea := seaReport(r)
		for _, s := range probs {
			add(s)
		}
		rep.Sea = &sea
	}
	lo, hi := acc[0].value, acc[0].value
	for _, o := range acc {
		lo, hi = min(lo, o.value), max(hi, o.value)
	}
	rep.Free = true
	rep.Tolerance = valueTol(cfg)
	rep.BalanceScore = max(0, 100-2*((hi-lo)*100/max(1, hi)))
	rep.Score = rep.BalanceScore
	rep.Access = accessReport(acc)
	rep.Fair = len(rep.Problems) == 0
	rep.Mirror = mirrorSimilarity(r)
	return rep
}

// mirrorSimilarity: how much the map is a copy of itself under the symmetry of its player count (point reflection for 2 players, 120 degree rotation for 3),
// chance-corrected (Cohen's kappa, per cent) for land and mountains; trees = per cent of the trees whose image carries a tree.
func mirrorSimilarity(r *Result) *Mirror {
	g := r.G
	if g.Players != 2 && g.Players != 3 {
		return nil
	}
	imgs := make([]pt, g.N)
	if g.Players == 2 {
		g2 := newGeo(g.W, 2)
		for i := range imgs {
			imgs[i] = g2.pP(i%g.W, i/g.W)
		}
	} else {
		gr := newGeo(g.W, 3)
		for i := range imgs {
			a, b := gr.image(i%g.W, i/g.W, 2)
			imgs[i] = pt{a, b}
		}
	}
	kappa := func(flags []bool) float64 {
		a, b, n := 0, 0, 0
		for i, q := range imgs {
			if q.x >= 0 && q.x < g.W && q.y >= 0 && q.y < g.H {
				n++
				f1, f2 := flags[i], flags[q.y*g.W+q.x]
				if f1 == f2 {
					a++
				}
				if f1 {
					b++
				}
			}
		}
		if n == 0 {
			return 0
		}
		po := float64(a) / float64(n)
		pe := math.Pow(float64(b)/float64(n), 2) + math.Pow(1-float64(b)/float64(n), 2)
		return math.Round(1000*100*(po-pe)/math.Max(1e-9, 1-pe)) / 1000
	}
	land := make([]bool, g.N)
	rock := make([]bool, g.N)
	for i := range land {
		land[i] = !r.Water[i]
		rock[i] = pclass(r.Pat[i]) == "Rock"
	}
	hit := 0
	for i := range r.Trees {
		q := imgs[i]
		if q.x >= 0 && q.x < g.W && q.y >= 0 && q.y < g.H {
			if _, ok := r.Trees[q.y*g.W+q.x]; ok {
				hit++
			}
		}
	}
	m := &Mirror{Land: kappa(land), Rock: kappa(rock), Trees: 100}
	if len(r.Trees) > 0 {
		m.Trees = math.Round(1000*100*float64(hit)/float64(len(r.Trees))) / 1000
	}
	return m
}

// AccessModel describes the access model for the UI and the report: weights, half-saturation amounts and the distances every player must reach.
func AccessModel() map[string]interface{} {
	maxd, weight, half := map[string]int{}, map[string]int{}, map[string]int{}
	for t := 0; t < nTypes; t++ {
		maxd[typeName(t)] = accMaxD[t]
		if t < 8 {
			weight[typeName(t)], half[typeName(t)] = accWeight[t], accHalf[t]
		}
	}
	return map[string]interface{}{"maxd": maxd, "weight": weight, "half": half, "value_radius": valueRadius, "contest": contest, "radii": accRadii}
}
