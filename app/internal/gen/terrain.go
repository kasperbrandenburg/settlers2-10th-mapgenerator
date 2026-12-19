package gen

import (
	"container/heap"
	"sort"

	"s2mapgen/internal/format"
)

type blob struct {
	fx, fy, rad, hgt int // fine coordinates, fine radius, height (rotational layouts: eighths of a node)
	bx, by, rad10    int // node coordinates and radius in tenths of nodes (ore region)
	aq, ar           int // axial coordinates (rotational layouts)
}

func makeBlobs(cfg *Config, g *Geo) (blobs []blob, central *blob) {
	sl := cfg.Sliders
	r := &rng{cfg.sseed("blobs")}
	n := mtChains(sl, r, 100)
	s := g.W
	p1 := g.Starts[0]
	type bn struct{ x, y, r int }
	var list []bn
	for tries := 0; len(list) < n && tries < 400; tries++ {
		_ = tries
		dx, dy := r.rangeInt(-30, 30), r.rangeInt(-30, 30)
		d2 := dx*dx + dy*dy
		if d2 < 17*17 || d2 > 30*30 {
			continue
		}
		bx, by := p1.x+fdiv(dx*s, 125), p1.y+fdiv(dy*s, 125)
		rad10 := mtRad10(sl, r)
		if g.Players == 4 {
			rad10 = rad10 * (100 + 30*sl["mountain_size"]/100) / 100
		}
		rad10 = rad10 * s / 125
		ymax := 110
		if g.Players == 4 {
			ymax = 54
		}
		if !(14*s/125 <= bx && bx <= 54*s/125 && 14*s/125 <= by && by <= ymax*s/125) {
			continue
		}
		near := false
		for _, q := range list {
			if m := mtSep(rad10, q.r) * s / 125; (bx-q.x)*(bx-q.x)+(by-q.y)*(by-q.y) < m*m {
				near = true
				break
			}
		}
		if near {
			continue
		}
		list = append(list, bn{bx, by, rad10})
	}
	for _, q := range list {
		fx, fy := fineOf(q.x, q.y)
		blobs = append(blobs, blob{fx, fy, q.r * 8 / 10, 4800 + 40*sl["mountain_size"], q.x, q.y, q.r, 0, 0})
	}
	if sl["ore_central"] >= 10 {
		rad10 := (60 + sl["ore_central"]) * s / 125
		central = &blob{g.C, g.C, rad10 * 8 / 10, 6500, g.W / 2, g.H / 2, rad10, 0, 0}
	}
	return
}

type image struct{ x, y, r, h int }

func buildElevation(cfg *Config, g *Geo, blobs []blob, central *blob) []int32 {
	sl, C, EW := cfg.Sliders, g.C, g.EW
	ts, ds := cfg.sseed("terrain"), cfg.sseed("detail")
	rx := C * (10100 - 18*sl["water"]) / 10000
	ry := rx
	mult := 11
	if g.Players == 2 {
		ry = rx * 86 / 100
		mult = 10
	}
	base := (4900 - 6*sl["water"]) * mult / 10
	coastAmp := 3000 + 4*sl["water"]
	detailAmp := 600 + 24*sl["ruggedness"]
	var images []image
	for _, b := range blobs {
		for _, p := range g.fineImages(b.fx, b.fy) {
			images = append(images, image{p.x, p.y, b.rad, b.hgt})
		}
	}
	if central != nil {
		images = append(images, image{central.fx, central.fy, central.rad, central.hgt})
	}
	sort.Slice(images, func(i, j int) bool {
		a, b := images[i], images[j]
		if a.x != b.x {
			return a.x < b.x
		}
		if a.y != b.y {
			return a.y < b.y
		}
		if a.r != b.r {
			return a.r < b.r
		}
		return a.h < b.h
	})
	uniqImgs := images[:0]
	for i, v := range images {
		if i == 0 || v != images[i-1] {
			uniqImgs = append(uniqImgs, v)
		}
	}
	images = uniqImgs

	raw := func(X, Y int) int {
		u, v := abs(X-C), abs(Y-C)
		ru, rv := u*1024/rx, v*1024/ry
		r := isqrt(ru*ru + rv*rv)
		coast := fbm(ts, X, Y, 85) - 32768
		h := fdiv(base*(1048-r), 1024) + fdiv(coastAmp*coast, 65536)
		if h > 0 {
			h += fdiv(detailAmp*(fbm(ds, X, Y, 55)-32768), 65536)
		}
		h = capBase(h)
		for _, im := range images {
			d2 := (X-im.x)*(X-im.x) + (Y-im.y)*(Y-im.y)
			R2 := im.r * im.r
			if d2 < R2 {
				t := (R2 - d2) * 1024 / R2
				f := ((t * t >> 10) * t) >> 10
				m := 768 + 512*fbm(ds+13, X, Y, 20)/65536
				h += im.h * f * m / (1024 * 1024)
			}
		}
		edge := min(min(X, 4*(g.W-1)-X), min(Y, 4*(g.H-1)-Y))
		h = min(h, 150*(edge-16))
		return max(h, -9000)
	}
	elev := make([]int, EW*EW)
	for Y := 0; Y < EW; Y++ {
		for X := 0; X < EW; X++ {
			cX, cY := g.canonFine(X, Y)
			if cX == X && cY == Y {
				elev[Y*EW+X] = raw(X, Y)
			} else {
				elev[Y*EW+X] = elev[cY*EW+cX]
			}
		}
	}
	for _, st := range g.Starts {
		sx, sy := fineOf(st.x, st.y)
		for Y := max(0, sy-60); Y < min(EW, sy+61); Y++ {
			for X := max(0, sx-60); X < min(EW, sx+61); X++ {
				d := isqrt((X-sx)*(X-sx) + (Y-sy)*(Y-sy))
				if d < 56 {
					t := 1024
					if d >= 30 {
						t = 1024 - (d-30)*1024/26
					}
					t = (t * t * (3072 - 2*t)) >> 20
					elev[Y*EW+X] = fdiv(elev[Y*EW+X]*(1024-t)+1500*t, 1024)
				}
			}
		}
	}
	return limitSlope(elev, EW, 900, -400)
}

type hitem struct{ v, i int }
type hp []hitem

func (h hp) Len() int            { return len(h) }
func (h hp) Less(i, j int) bool  { return h[i].v < h[j].v }
func (h hp) Swap(i, j int)       { h[i], h[j] = h[j], h[i] }
func (h *hp) Push(x interface{}) { *h = append(*h, x.(hitem)) }
func (h *hp) Pop() interface{} {
	o := *h
	n := len(o)
	x := o[n-1]
	*h = o[:n-1]
	return x
}

func limitSlope(elev []int, EW, limit, floor int) []int32 {
	c := make([]int, len(elev))
	h := make(hp, len(elev))
	for i, v := range elev {
		c[i] = max(v, floor)
		h[i] = hitem{c[i], i}
	}
	heap.Init(&h)
	offs := [6][2]int{{4, 0}, {-4, 0}, {2, 4}, {-2, 4}, {2, -4}, {-2, -4}}
	for h.Len() > 0 {
		it := heap.Pop(&h).(hitem)
		if it.v > c[it.i] {
			continue
		}
		X, Y := it.i%EW, it.i/EW
		nv := it.v + limit
		for _, o := range offs {
			a, b := X+o[0], Y+o[1]
			if a >= 0 && a < EW && b >= 0 && b < EW {
				j := b*EW + a
				if c[j] > nv {
					c[j] = nv
					heap.Push(&h, hitem{nv, j})
				}
			}
		}
	}
	out := make([]int32, len(elev))
	for i, v := range elev {
		if v >= floor {
			out[i] = int32(min(v, c[i]))
		} else {
			out[i] = int32(v)
		}
	}
	return out
}

func nodeZ(elev []int32, ew, x, y int) int { return int(elev[4*y*ew+4*x+2*(y&1)]) }

func deriveWater(elev []int32, g *Geo) []bool {
	w := make([]bool, g.N)
	for i := range w {
		w[i] = nodeZ(elev, g.EW, i%g.W, i/g.W) < seaLevel
	}
	return w
}

func deriveCoastal(water []bool, g *Geo) []bool {
	out := make([]bool, g.N)
	for y := 0; y < g.H; y++ {
		for x := 0; x < g.W; x++ {
			i := y*g.W + x
			if water[i] {
				continue
			}
			for _, p := range neighbours(x, y, g.W, g.H) {
				if water[p.y*g.W+p.x] {
					out[i] = true
					break
				}
			}
		}
	}
	return out
}

func pclass(p uint32) string { return format.PatternClass[p] }

func buildPatterns(cfg *Config, g *Geo, elev []int32, water, coastal []bool) []uint32 {
	fam := family(cfg.Terrain)
	ps := cfg.sseed("patterns")
	_ = ps
	ms, rs := cfg.sseed("meadow"), cfg.sseed("rock")
	pat := make([]uint32, g.N)
	for y := 0; y < g.H; y++ {
		for x := 0; x < g.W; x++ {
			i := y*g.W + x
			ci := g.canonIdx(x, y)
			X, Y := fineOf(ci%g.W, ci/g.W)
			z := nodeZ(elev, g.EW, x, y)
			switch {
			case water[i]:
				pat[i] = fam.Sea
			case z > 8400:
				pat[i] = fam.Snow
			case z > 4800:
				k := fbm(rs, X, Y, 20)
				pat[i] = fam.RockHigh[min(len(fam.RockHigh)-1, k*len(fam.RockHigh)/65536)]
			case z > 3600:
				if fbm(rs+1, X, Y, 24) > 32768 {
					pat[i] = fam.RockLow[1]
				} else {
					pat[i] = fam.RockLow[0]
				}
			case z < 260 || coastal[i]:
				pat[i] = fam.Sand
			default:
				k := fbm(ms, X, Y, 36)
				m := fam.Meadow
				if k > 13107 {
					pat[i] = m[min(len(m)-1, k*len(m)/65536)]
				} else {
					pat[i] = m[0]
				}
			}
		}
	}
	return pat
}

func flagsFor(g *Geo, pat []uint32, water, coastal []bool, deposits map[int]uint32) []uint32 {
	out := make([]uint32, g.N)
	for i := 0; i < g.N; i++ {
		cl := pclass(pat[i])
		var v uint32
		if (cl == "Snow" || cl == "Swamp" || cl == "Lava") && !water[i] {
			v |= 1
		}
		if water[i] {
			v |= 1 << 2
		}
		if coastal[i] {
			v |= 1 << 3
		}
		if cl == "Rock" && !water[i] {
			v |= 1 << 4
		}
		if _, ok := deposits[i]; ok {
			v |= 1 << 7
		}
		if (cl == "Meadow" || cl == "Earth" || cl == "Stoneground" || cl == "Harbor") && !water[i] {
			v |= 1 << 9
		}
		if pat[i] == 0xDECADE01 {
			v |= 1 << 12
		}
		out[i] = v
	}
	return out
}

func buildContinents(g *Geo, water []bool, grid []uint32) ([]uint32, []format.Continent) {
	n, W := g.N, g.W
	ids := make([]uint32, n)
	for i := range ids {
		ids[i] = 0xFFFFFFFF
	}
	passable := make([]bool, n)
	for i := range passable {
		passable[i] = grid[i]&((1<<6)|1) == 0
	}
	var recs []format.Continent
	var cellsOf [][]int
	for start := 0; start < n; start++ {
		if !passable[start] || ids[start] != 0xFFFFFFFF {
			continue
		}
		kind := water[start]
		nid := len(recs)
		stack := []int{start}
		var cells []int
		ids[start] = uint32(nid)
		for len(stack) > 0 {
			i := stack[len(stack)-1]
			stack = stack[:len(stack)-1]
			cells = append(cells, i)
			for _, p := range neighbours(i%W, i/W, W, g.H) {
				j := p.y*W + p.x
				if passable[j] && ids[j] == 0xFFFFFFFF && water[j] == kind {
					ids[j] = uint32(nid)
					stack = append(stack, j)
				}
			}
		}
		minx, miny, maxx, maxy := 1<<30, 1<<30, -1, -1
		for _, c := range cells {
			minx, maxx = min(minx, c%W), max(maxx, c%W)
			miny, maxy = min(miny, c/W), max(maxy, c/W)
		}
		recs = append(recs, format.Continent{ID: nid, Water: kind, Tiles: len(cells), Region: [4]int{minx, miny, maxx, maxy}})
		cellsOf = append(cellsOf, cells)
	}
	for k := range recs {
		adj := map[int]bool{}
		for _, i := range cellsOf[k] {
			for _, p := range neighbours(i%W, i/W, W, g.H) {
				j := p.y*W + p.x
				if ids[j] != 0xFFFFFFFF && int(ids[j]) != recs[k].ID && int(ids[j]) < recs[k].ID {
					adj[int(ids[j])] = true
				}
			}
		}
		for a := range adj {
			recs[k].Adj = append(recs[k].Adj, a)
		}
		sort.Ints(recs[k].Adj)
	}
	return ids, recs
}
