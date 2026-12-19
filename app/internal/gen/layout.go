package gen

import (
	"container/heap"
	"sort"
)

// Layout engine (decision 0013): node-level shape potential for every player count. Port of the "layout engine" section of tools/s2m_gen5.py.

// layoutSlope is the node-to-node height limit of the layout engine (the editor demotes building sites on steeper ground).
const layoutSlope = 550

var dirs6 = [6][2]int{{1, 0}, {1, -1}, {0, -1}, {-1, 0}, {-1, 1}, {0, 1}}

func (g *Geo) blobImages(x, y int) []pt {
	if g.Rot {
		out := make([]pt, 0, len(g.ks))
		for _, k := range g.ks {
			a, b := g.image(x, y, k)
			out = append(out, pt{a, b})
		}
		return out
	}
	p := []pt{{x, y}, g.pP(x, y)}
	if g.Players == 4 {
		p = append(p, g.pMX(x, y), g.pMY(x, y))
	}
	sortPts(p)
	return uniq(p)
}

type layoutCtx struct {
	cfg     *Config
	g       *Geo
	lstarts []pt
	sep     int
	cx, cy  int
	cset    []pt
	nmax    int
	rot     bool
	dsc     int
	// ore regions of the neutral islands' mountains (algorithm v12, see islandMountain)
	islandBlobs []blob
}

func newLayoutCtx(cfg *Config, g *Geo) *layoutCtx {
	c := &layoutCtx{cfg: cfg, g: g, rot: g.Rot}
	c.lstarts = g.Starts
	if g.Rot {
		c.lstarts = g.SymStarts
	}
	c.sep = 1 << 30
	for i, a := range c.lstarts {
		for _, b := range c.lstarts[i+1:] {
			c.sep = min(c.sep, hexDist(a.x, a.y, b.x, b.y))
		}
	}
	c.cx, c.cy = (g.W-1)/2, (g.W-1)/2
	c.cset = g.blobImages(c.cx, c.cy)
	c.nmax = (g.W-1)/2 - 3
	if !c.rot {
		g.Eis = true
	}
	c.dsc = 1 << 30
	for _, p := range c.cset {
		c.dsc = min(c.dsc, hexDist(c.lstarts[0].x, c.lstarts[0].y, p.x, p.y))
	}
	return c
}

func (c *layoutCtx) rn(x, y int) int {
	g := c.g
	if c.rot {
		return min(hexDist(x, y, c.cx, c.cy)*1024/c.nmax, 4096)
	}
	X, Y := fineOf(x, y)
	a, b := abs(X-g.C)*1024/g.C, abs(Y-g.C)*1024/g.C
	hi, lo := max(a, b), min(a, b)
	return hi + (3*lo*lo)/(8*max(1, hi))
}

func (c *layoutCtx) edge(x, y int) int {
	X, Y := fineOf(x, y)
	g := c.g
	return min(min(X, 4*(g.W-1)-X), min(Y, 4*(g.H-1)-Y))
}

func (c *layoutCtx) noise(seed uint64, x, y, cell int) int {
	g := c.g
	if c.rot {
		Q, R := g.rel8(x, y)
		return sfbm(seed, Q, R, cell*8, g.ks)
	}
	i := int(g.canon[y*g.W+x])
	X, Y := fineOf(i%g.W, i/g.W)
	return fbm(seed, X, Y, cell*4)
}

func eisAx(a, b int) int { return eis(a, b) }

// makeBlobsLayout returns the mountain chains (9-field blobs, rad == 0 marks an ore-only region) and the optional central mountain.
func makeBlobsLayout(cfg *Config, g *Geo, c *layoutCtx) (out []blob, central *blob) {
	sl := cfg.Sliders
	r := &rng{cfg.sseed("blobs")}
	legacy := cfg.Layout == "seafaring" // the home mountains of the Seafaring layout keep the v11 count, radii and spacing (they shape the home land)
	var n int
	if legacy {
		n = (sl["mountains"]*5 + r.below(100)) / 100
	} else {
		n = mtChains(sl, r, 100)
	}
	sepOf := func(r1, r2 int) int {
		if legacy {
			return 14
		}
		return mtSep(r1, r2)
	}
	if cfg.Layout == "walls" {
		n /= 2
	}
	sp := max(70, min(150, c.sep*100/68))
	D := 30*sp/100 + 1
	q0, r0 := toAxial(g.Starts[0].x, g.Starts[0].y)
	type ax struct{ q, r int }
	var axs []ax
	for _, s := range c.lstarts {
		q, rr := toAxial(s.x, s.y)
		axs = append(axs, ax{q, rr})
	}
	var chains []int
	ok := func(aq, ar, own, rad10 int) bool {
		bx, by := fromAxial(aq, ar)
		if !(bx >= 0 && bx < g.W && by >= 0 && by < g.H) || c.rn(bx, by) > 900 {
			return false
		}
		o := eis(aq-q0, ar-r0)
		for _, a2 := range axs[1:] {
			if eis(aq-a2.q, ar-a2.r) <= o {
				return false
			}
		}
		for _, p := range g.blobImages(bx, by) {
			iq, ir := toAxial(p.x, p.y)
			if m := sepOf(rad10, rad10) * sp / 100; (iq != aq || ir != ar) && eis(iq-aq, ir-ar) < m*m {
				return false
			}
		}
		for k, ob := range out {
			if chains[k] == own {
				continue
			}
			for _, p := range g.blobImages(ob.bx, ob.by) {
				oq, orr := toAxial(p.x, p.y)
				if m := sepOf(rad10, ob.rad10) * sp / 100; eis(aq-oq, ar-orr) < m*m {
					return false
				}
			}
		}
		return true
	}
	chainID, tries := 0, 0
	for chainID < n && tries < 400 {
		tries++
		dq, dr := r.rangeInt(-D, D), r.rangeInt(-D, D)
		N := eis(dq, dr)
		var rad10 int
		if legacy {
			rad10 = r.rangeInt(50+sl["mountain_size"]*3/10, 80+sl["mountain_size"]*5/10) * sp / 100
		} else {
			rad10 = mtRad10(sl, r) * sp / 100
		}
		clen, dk := 1+r.below(3), r.below(6)
		if N*10000 < (17*sp)*(17*sp) || N*10000 > (30*sp)*(30*sp) {
			continue
		}
		step := mtStep(rad10)
		if legacy {
			step = max(3, rad10/10)
		}
		added := 0
		for j := 0; j < clen; j++ {
			aq, ar := q0+dq+dirs6[dk][0]*step*j, r0+dr+dirs6[dk][1]*step*j
			if !ok(aq, ar, chainID, rad10) {
				break
			}
			bx, by := fromAxial(aq, ar)
			out = append(out, blob{rad: rad10 * 16 / 10, hgt: 4800 + 40*sl["mountain_size"], bx: bx, by: by, rad10: rad10, aq: aq, ar: ar})
			chains = append(chains, chainID)
			added++
		}
		if added > 0 {
			chainID++
		}
	}
	if sl["ore_central"] >= 10 {
		rad10 := min((60+sl["ore_central"])*sp/100, max(30, c.dsc*4))
		central = &blob{rad: rad10 * 16 / 10, hgt: 6500, bx: c.cx, by: c.cy, rad10: rad10}
	}
	if cfg.Layout == "walls" {
		s0 := c.lstarts[0]
		for _, s2 := range c.lstarts[1:] {
			if hexDist(s0.x, s0.y, s2.x, s2.y) <= c.sep*115/100 {
				a1, b1 := toAxial(s0.x, s0.y)
				a2, b2 := toAxial(s2.x, s2.y)
				bx, by := fromAxial(fdiv(a1+a2, 2), fdiv(b1+b2, 2))
				out = append(out, blob{bx: bx, by: by, rad10: max(40, c.sep*3-40)})
			}
		}
	}
	return
}

type hexd struct{ d, k int }

func buildElevationLayout(cfg *Config, g *Geo, c *layoutCtx, blobs []blob, central *blob) []int32 {
	sl, layout := cfg.Sliders, cfg.Layout
	W, H, M := g.W, g.H, 2
	NW, NH := W+2*M, H+2*M
	ts, ds := cfg.sseed("terrain"), cfg.sseed("detail")
	base := (4900 - 6*sl["water"]) * 5 / 10
	detailAmp := 600 + 24*sl["ruggedness"]
	A := 100 + 6*sl["coast"]
	if layout == "ragged" {
		A += 150
	}
	if c.rot {
		A *= 2
	}
	s0 := 993 - 36*sl["water"]/10
	type img struct{ q, r, rad, h int }
	var images []img
	for _, b := range blobs {
		if b.rad == 0 {
			continue
		}
		for _, p := range g.blobImages(b.bx, b.by) {
			iq, ir := toAxial(p.x, p.y)
			images = append(images, img{iq, ir, b.rad, b.hgt})
		}
	}
	if central != nil {
		for _, p := range c.cset {
			iq, ir := toAxial(p.x, p.y)
			images = append(images, img{iq, ir, central.rad, central.hgt})
		}
	}
	type st struct{ q, r int }
	var sts []st
	for _, s := range c.lstarts {
		q, r := toAxial(s.x, s.y)
		sts = append(sts, st{q, r})
	}
	sep, clear := c.sep, clearRadius(sl)
	cw := 2 + sl["channels"]/25
	fw := 1 + sl["fords"]/8
	rh := max(clear+3, sep*(34+sl["islands"]/10)/100)
	rc := max(8, sep*25/100)
	rl := 0
	if sl["ore_central"] < 10 {
		rl = sep * sl["lakes"] / 300
	}
	var isl []isle
	if layout == "seafaring" {
		pcts := []int{32, 27, 22, 18} // the home land shrinks until the neutral islands fit; "near" harbours need a small home land
		if sl["harbor_dist"] <= 20 {
			pcts = []int{18}
		}
		// decided with the DEFAULT island sliders, so the island sliders never reshape the home land (stable generation)
		ref := *cfg
		ref.Sliders = map[string]int{}
		for k, v := range sl {
			ref.Sliders[k] = v
		}
		ref.Sliders["islands"], ref.Sliders["island_size"], ref.Sliders["sea_width"] = 50, 50, 50
		k0 := len(pcts) - 1
		for k, pct := range pcts {
			rh = max(seaHomeFloor, sep*pct/100)
			if len(seaIslands(&ref, g, c, rh, rc, seaGap(ref.Sliders))) >= 2*len(g.images(0, 0)) || k == len(pcts)-1 {
				k0 = k
				break
			}
		}
		for k, pct := range pcts[k0:] {
			rh = max(seaHomeFloor, sep*pct/100)
			isl = seaIslands(cfg, g, c, rh, rc, seaGap(sl))
			if len(isl) >= 2*len(g.images(0, 0)) || k0+k == len(pcts)-1 {
				break
			}
		}
	}
	c.islandBlobs = nil
	var islImages []img
	for _, is := range isl {
		rad10 := islandMountain(is.r)
		iq, ir0 := toAxial(is.x, is.y)
		islImages = append(islImages, img{iq, ir0, rad10 * 16 / 10, isleHgt})
		c.islandBlobs = append(c.islandBlobs, blob{bx: is.x, by: is.y, rad10: rad10, aq: iq, ar: ir0})
	}
	field := func(isl []isle, onlyIsl bool) []int {
		z := make([]int, NW*NH)
		for i := range z {
			z[i] = -9000
		}
		slopeK := 900
		if c.rot {
			slopeK = 1045
		}
		for yy := M; yy < NH-M; yy++ {
			y := yy - M
			for xx := M; xx < NW-M; xx++ {
				x := xx - M
				rn := c.rn(x, y)
				edge := c.edge(x, y)
				if rn > 1024 && c.rot {
					z[yy*NW+xx] = -2500
					continue
				}
				w1 := c.noise(ts, x, y, 24) - 32768
				w2 := c.noise(ts+1, x, y, 9) - 32768
				w0 := c.noise(ts+6, x, y, 48) - 32768
				if onlyIsl { // the neutral islands as a field of their own (stable generation: they never touch the home land)
					warp := fdiv(A*w1, 32768)
					u := 1 << 20
					for _, is := range isl {
						u = min(u, hexDist(x, y, is.x, is.y)*1024/is.r)
					}
					S := -1000
					if u < 1600 {
						S = 1000 - u - warp
					}
					h := fdiv(base*S, 1024)
					if h > 0 {
						h += fdiv(detailAmp*(c.noise(ds, x, y, 14)-32768), 65536)
					}
					h = capBase(h)
					q, r := toAxial(x, y)
					mod := -1
					for _, im := range islImages { // the island's own mountain
						d2e := 64 * eis(q-im.q, r-im.r)
						R2 := im.rad * im.rad
						if d2e < R2 {
							if mod < 0 {
								mod = 768 + 512*c.noise(ds+13, x, y, 5)/65536
							}
							t := (R2 - d2e) * 1024 / R2
							f := ((t * t >> 10) * t) >> 10
							h += im.h * f * mod / (1024 * 1024)
						}
					}
					z[yy*NW+xx] = max(h, -9000)
					continue
				}
				rnw := rn + fdiv(A*w1, 32768) + fdiv((A*3/4)*w0, 32768) + fdiv((A/3)*w2, 32768)
				S := s0 - fdiv(rnw*slopeK, 1024)
				if !c.rot {
					S -= max(0, 48-edge) * 30
				}
				var d []hexd
				for k, s2 := range c.lstarts {
					d = append(d, hexd{hexDist(x, y, s2.x, s2.y), k})
				}
				sort.Slice(d, func(i, j int) bool {
					if d[i].d != d[j].d {
						return d[i].d < d[j].d
					}
					return d[i].k < d[j].k
				})
				d1, d2 := d[0].d, d[0].d
				if len(d) > 1 {
					d2 = d[1].d
				}
				dc := 1 << 30
				for _, p := range c.cset {
					dc = min(dc, hexDist(x, y, p.x, p.y))
				}
				ridge := 0
				if layout == "ragged" || layout == "river" || layout == "lakes" || layout == "walls" {
					bw := max(0, min(1024, (rn-300)*1024/300))
					b := c.noise(ts+2, x, y, 12) - 32768
					if b > 20000 {
						div := 90
						if layout == "ragged" {
							div = 60
						}
						S -= (b - 20000) * sl["coast"] / div * bw / 1024
					}
				}
				switch layout {
				case "river", "walls":
					cc := d2 - d1 + fdiv((c.noise(ts+7, x, y, 14)-32768)*(14+sl["channels"]/4), 32768)
					d12 := 0
					if len(d) > 1 {
						d12 = hexDist(c.lstarts[d[0].k].x, c.lstarts[d[0].k].y, c.lstarts[d[1].k].x, c.lstarts[d[1].k].y)
					}
					ford := d1+d2-d12 <= fw || c.noise(ts+3, x, y, 6) > 64500-sl["fords"]*60
					if layout == "river" && cc < cw && !ford {
						S -= 4096
					}
					if layout == "walls" {
						rw := 4 + sl["mountains"]/12
						pw := 1 + sl["fords"]/25
						if cc < rw && d1+d2-d12 > pw {
							ridge = (rw - cc) * 1024 / rw
						}
					}
				case "archipelago", "seafaring":
					warp := fdiv(A*w1, 32768)
					sHome := 1000 - (d1 * 1024 / rh) - warp
					sC := 1000 - (dc * 1024 / rc) - warp
					sI := -1000
					if layout == "seafaring" {
						u := 1 << 20
						for _, is := range isl {
							u = min(u, hexDist(x, y, is.x, is.y)*1024/is.r)
						}
						if u < 1600 {
							sI = 1000 - u - warp
						}
					} else {
						b3 := c.noise(ts+4, x, y, 7) - 32768
						thr := 30000 - sl["islands"]*200
						if b3 > thr {
							sI = (b3 - thr) * 1000 / (32768 - thr)
						}
					}
					sB := -1000
					if d1+dc-c.dsc <= max(0, sl["fords"]/12) {
						sB = 600
					}
					S = max(max(sHome, sC), max(sI, sB))
					if !c.rot {
						S -= max(0, 48-edge) * 30
					}
				case "lakes":
					if rl > 0 && dc < rl+fdiv(w2*6, 32768) {
						S -= 4096
					}
					b4 := c.noise(ts+5, x, y, 8)
					if b4 > 53000-sl["lakes"]*100 && d1 > clear+5 && dc > rl+2 {
						S -= 4096
					}
				}
				h := fdiv(base*S, 1024)
				if h > 0 {
					h += fdiv(detailAmp*(c.noise(ds, x, y, 14)-32768), 65536)
				}
				h = capBase(h)
				q, r := toAxial(x, y)
				mod := -1
				for _, im := range images {
					d2e := 64 * eis(q-im.q, r-im.r)
					R2 := im.rad * im.rad
					if d2e < R2 {
						if mod < 0 {
							mod = 768 + 512*c.noise(ds+13, x, y, 5)/65536
						}
						t := (R2 - d2e) * 1024 / R2
						f := ((t * t >> 10) * t) >> 10
						h += im.h * f * mod / (1024 * 1024)
					}
				}
				if ridge != 0 && h > 0 {
					h += (3800 + 40*sl["mountain_size"]) * ridge / 1024
				}
				for _, s := range sts {
					dd := isqrt(64 * eis(q-s.q, r-s.r))
					if dd < 112 {
						t := 1024
						if dd >= 60 {
							t = 1024 - (dd-60)*1024/52
						}
						t = (t * t * (3072 - 2*t)) >> 20
						h = fdiv(h*(1024-t)+1500*t, 1024)
					}
				}
				z[yy*NW+xx] = max(h, -9000)
			}
		}

		lim := layoutSlope // the mountain of a small island needs steeper flanks than the home land's gentle slopes
		if onlyIsl {
			lim = 2 * layoutSlope
		}
		return liftNodes(limitSlopeNodes(z, NW, NH, M, lim, -400), NW, NH, M, lim)
	}
	var z []int
	if layout == "seafaring" {
		z = field(nil, false)
		zi := field(isl, true)
		for i := range z {
			z[i] = max(z[i], zi[i])
		}
		z = seaFlood(g, c, z, NW, M, seaGap(sl))
		return seaDeepen(g, nodesToFine(z, g, M, NW))
	}
	z = field(isl, false)
	return nodesToFine(z, g, M, NW)
}

func nodesToFine(z []int, g *Geo, M, NW int) []int32 {
	EW := g.EW
	elev := make([]int32, EW*EW)
	type vtx struct{ q, r, w int }
	for Y := 0; Y < EW; Y++ {
		r0, fr := Y/4, (Y%4)*2
		for X := 0; X < EW; X++ {
			Q := 2*X - Y
			q0 := fdiv(Q, 8)
			fq := Q - 8*q0
			var ps [3]vtx
			if fq+fr <= 8 {
				ps = [3]vtx{{q0, r0, 8 - fq - fr}, {q0 + 1, r0, fq}, {q0, r0 + 1, fr}}
			} else {
				ps = [3]vtx{{q0 + 1, r0 + 1, fq + fr - 8}, {q0 + 1, r0, 8 - fr}, {q0, r0 + 1, 8 - fq}}
			}
			acc := 0
			for _, p := range ps {
				if p.w != 0 {
					nx, ny := fromAxial(p.q, p.r)
					acc += p.w * z[(ny+M)*NW+nx+M]
				}
			}
			elev[Y*EW+X] = int32(fdiv(acc+4, 8))
		}
	}
	return elev
}

type maxItem struct{ v, i int }
type maxHeap []maxItem

func (h maxHeap) Len() int            { return len(h) }
func (h maxHeap) Less(i, j int) bool  { return h[i].v > h[j].v }
func (h maxHeap) Swap(i, j int)       { h[i], h[j] = h[j], h[i] }
func (h *maxHeap) Push(x interface{}) { *h = append(*h, x.(maxItem)) }
func (h *maxHeap) Pop() interface{} {
	o := *h
	n := len(o)
	x := o[n-1]
	*h = o[:n-1]
	return x
}

// liftNodes lifts the sea floor to the cone envelope max_q(h_q - limit*dist) (two-sided slope limit, see tools/s2m_gen5.py lift_nodes).
func liftNodes(z []int, NW, NH, M, limit int) []int {
	c := append([]int{}, z...)
	h := make(maxHeap, len(c))
	for i, v := range c {
		h[i] = maxItem{v, i}
	}
	heap.Init(&h)
	for h.Len() > 0 {
		it := heap.Pop(&h).(maxItem)
		if it.v < c[it.i] {
			continue
		}
		xx, yy := it.i%NW, it.i/NW
		o := (yy - M) & 1
		nv := it.v - limit
		for _, p := range [6][2]int{{xx + 1, yy}, {xx - 1, yy}, {xx + o, yy - 1}, {xx - 1 + o, yy - 1}, {xx + o, yy + 1}, {xx - 1 + o, yy + 1}} {
			if p[0] >= 0 && p[0] < NW && p[1] >= 0 && p[1] < NH {
				j := p[1]*NW + p[0]
				if c[j] < nv {
					c[j] = nv
					heap.Push(&h, maxItem{nv, j})
				}
			}
		}
	}
	return c
}
