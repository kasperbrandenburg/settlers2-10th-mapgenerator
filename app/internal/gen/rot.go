package gen

import "container/heap"

// Rotational layouts for 3, 5 and 6 players (docs/decisions/0012). The axial rotation (q, r) -> (-r, q+r) is an exact order-6 automorphism of the
// node lattice; 3 players use C3, 5 and 6 use C6. Coordinates relative to the centre are kept in eighths of a node. Port of the "rotational
// layouts" section of tools/s2m_gen5.py.

const noiseOff = 1 << 15

func rotRel(k, Q, R int) (int, int) {
	for i := 0; i < k%6; i++ {
		Q, R = -R, Q+R
	}
	return Q, R
}

func toAxial(x, y int) (int, int)   { return x - fdiv(y-(y&1), 2), y }
func fromAxial(q, r int) (int, int) { return q + fdiv(r-(r&1), 2), r }

func newRotGeo(size, players int) *Geo {
	g := &Geo{W: size, H: size, N: size * size, EW: 4*size + 1, Players: players, Rot: true}
	if players == 3 {
		g.ks = []int{0, 2, 4}
	} else {
		g.ks = []int{0, 1, 2, 3, 4, 5}
	}
	g.cx, g.cy = (size-1)/2, (size-1)/2
	g.qc, g.rc = toAxial(g.cx, g.cy)
	g.rho8 = (size - 1) * 3464 / 1000
	g.rhoLand = (size-1)*433/1000 - 4
	g.Rs = g.rhoLand * 62 / 100
	order := g.ks
	if players != 3 {
		order = order[:players]
	}
	for _, k := range order {
		x, y := g.image(g.cx+g.Rs, g.cy, k)
		g.Starts = append(g.Starts, pt{x, y})
	}
	for _, k := range g.ks {
		x, y := g.image(g.cx+g.Rs, g.cy, k)
		g.SymStarts = append(g.SymStarts, pt{x, y})
	}
	g.Sep = 1 << 30
	for i, a := range g.Starts {
		for _, b := range g.Starts[i+1:] {
			g.Sep = min(g.Sep, hexDist(a.x, a.y, b.x, b.y))
		}
	}
	g.Radius = max(10, min(20*size/125, g.Sep*55/100))
	g.canon = make([]int32, g.N)
	for y := 0; y < g.H; y++ {
		for x := 0; x < g.W; x++ {
			o := g.orbit(x, y)[0]
			g.canon[y*g.W+x] = int32(o.y*g.W + o.x)
		}
	}
	return g
}

func (g *Geo) image(x, y, k int) (int, int) {
	q, r := toAxial(x, y)
	a, b := rotRel(k, q-g.qc, r-g.rc)
	return fromAxial(g.qc+a, g.rc+b)
}

func (g *Geo) orbitRot(x, y int) []pt {
	var p []pt
	for _, k := range g.ks {
		a, b := g.image(x, y, k)
		if a >= 0 && a < g.W && b >= 0 && b < g.H {
			p = append(p, pt{a, b})
		}
	}
	sortPts(p)
	return uniq(p)
}

func (g *Geo) rel8(x, y int) (int, int) {
	q, r := toAxial(x, y)
	return 8 * (q - g.qc), 8 * (r - g.rc)
}

func sfbm(seed uint64, Q, R, cell int, ks []int) int {
	t := 0
	for _, k := range ks {
		a, b := rotRel(k, Q, R)
		t += fbm(seed, a+noiseOff, b+noiseOff, cell)
	}
	return t / len(ks)
}

func eis(a, b int) int { return a*a + a*b + b*b }

func makeBlobsRot(cfg *Config, g *Geo) (blobs []blob, central *blob) {
	sl := cfg.Sliders
	r := &rng{cfg.sseed("blobs")}
	n := (sl["mountains"]*5 + r.below(100)) / 100
	sp := max(70, min(150, g.Sep*100/68))
	D := 30*sp/100 + 1
	q0, r0 := toAxial(g.Starts[0].x, g.Starts[0].y)
	m2 := (14 * sp / 100) * (14 * sp / 100)
	for tries := 0; len(blobs) < n && tries < 400; tries++ {
		dq, dr := r.rangeInt(-D, D), r.rangeInt(-D, D)
		N := eis(dq, dr)
		if N*10000 < (17*sp)*(17*sp) || N*10000 > (30*sp)*(30*sp) {
			continue
		}
		rad10 := r.rangeInt(50+sl["mountain_size"]*3/10, 80+sl["mountain_size"]*5/10) * sp / 100
		aq, ar := q0+dq, r0+dr
		bx, by := fromAxial(aq, ar)
		rq, rr := aq-g.qc, ar-g.rc
		if !(bx >= 0 && bx < g.W && by >= 0 && by < g.H) {
			continue
		}
		if isqrt(64*eis(rq, rr)) > g.rho8*80/100-32 {
			continue
		}
		bad := false
		for _, s2 := range g.SymStarts[1:] {
			a2, b2 := toAxial(s2.x, s2.y)
			if eis(aq-a2, ar-b2) <= N {
				bad = true
			}
		}
		for _, k := range g.ks {
			iq, ir := rotRel(k, rq, rr)
			for oi := -1; oi < len(blobs); oi++ {
				if oi < 0 && k == 0 {
					continue
				}
				oq, or := rq, rr
				if oi >= 0 {
					oq, or = blobs[oi].fx/8, blobs[oi].fy/8
				}
				if eis(iq-oq, ir-or) < m2 {
					bad = true
				}
			}
		}
		if bad {
			continue
		}
		blobs = append(blobs, blob{fx: 8 * rq, fy: 8 * rr, rad: rad10 * 16 / 10, hgt: 4800 + 40*sl["mountain_size"], bx: bx, by: by, rad10: rad10, aq: aq, ar: ar})
	}
	if sl["ore_central"] >= 10 {
		rad10 := min((60+sl["ore_central"])*sp/100, g.Rs*4)
		central = &blob{fx: 0, fy: 0, rad: rad10 * 16 / 10, hgt: 6500, bx: g.cx, by: g.cy, rad10: rad10, aq: g.qc, ar: g.rc}
	}
	return
}

func limitSlopeNodes(z []int, NW, NH, M, limit, floor int) []int {
	c := make([]int, len(z))
	h := make(hp, len(z))
	for i, v := range z {
		c[i] = max(v, floor)
		h[i] = hitem{c[i], i}
	}
	heap.Init(&h)
	for h.Len() > 0 {
		it := heap.Pop(&h).(hitem)
		if it.v > c[it.i] {
			continue
		}
		xx, yy := it.i%NW, it.i/NW
		o := (yy - M) & 1
		nv := it.v + limit
		for _, p := range [6][2]int{{xx + 1, yy}, {xx - 1, yy}, {xx + o, yy - 1}, {xx - 1 + o, yy - 1}, {xx + o, yy + 1}, {xx - 1 + o, yy + 1}} {
			if p[0] >= 0 && p[0] < NW && p[1] >= 0 && p[1] < NH {
				j := p[1]*NW + p[0]
				if c[j] > nv {
					c[j] = nv
					heap.Push(&h, hitem{nv, j})
				}
			}
		}
	}
	out := make([]int, len(z))
	for i, v := range z {
		if v >= floor {
			out[i] = min(v, c[i])
		} else {
			out[i] = v
		}
	}
	return out
}

func buildElevationRot(cfg *Config, g *Geo, blobs []blob, central *blob) []int32 {
	sl := cfg.Sliders
	W, H, EW, M := g.W, g.H, g.EW, 2
	NW, NH := W+2*M, H+2*M
	ts, ds := cfg.sseed("terrain"), cfg.sseed("detail")
	ks := g.ks
	rx8 := g.rho8 * (9200 - 22*sl["water"]) / 10000
	base := (4900 - 6*sl["water"]) * 5 / 10
	coastAmp := 3000 + 4*sl["water"]
	detailAmp := 600 + 24*sl["ruggedness"]
	type img struct{ q, r, rad, h int }
	var images []img
	for _, b := range blobs {
		for _, k := range g.ks {
			Q, R := rotRel(k, b.fx, b.fy)
			images = append(images, img{Q, R, b.rad, b.hgt})
		}
	}
	if central != nil {
		images = append(images, img{0, 0, central.rad, central.hgt})
	}
	type s8 struct{ q, r int }
	var starts8 []s8
	for _, s := range g.SymStarts {
		q, r := g.rel8(s.x, s.y)
		starts8 = append(starts8, s8{q, r})
	}
	z := make([]int, NW*NH)
	for yy := 0; yy < NH; yy++ {
		y := yy - M
		for xx := 0; xx < NW; xx++ {
			x := xx - M
			q, r := toAxial(x, y)
			Q, R := 8*(q-g.qc), 8*(r-g.rc)
			d8 := isqrt(eis(Q, R))
			rr := d8 * 1024 / rx8
			h := fdiv(base*(1048-rr), 1024) + fdiv(coastAmp*(sfbm(ts, Q, R, 168, ks)-32768), 65536)
			if h > 0 {
				h += fdiv(detailAmp*(sfbm(ds, Q, R, 112, ks)-32768), 65536)
			}
			mod := -1
			for _, im := range images {
				d2 := eis(Q-im.q, R-im.r)
				R2 := im.rad * im.rad
				if d2 < R2 {
					if mod < 0 {
						mod = 768 + 512*sfbm(ds+13, Q, R, 40, ks)/65536
					}
					t := (R2 - d2) * 1024 / R2
					f := ((t * t >> 10) * t) >> 10
					h += im.h * f * mod / (1024 * 1024)
				}
			}
			h = min(h, 75*(g.rho8-32-d8))
			h = max(h, -9000)
			for _, s := range starts8 {
				dd := isqrt(eis(Q-s.q, R-s.r))
				if dd < 112 {
					t := 1024
					if dd >= 60 {
						t = 1024 - (dd-60)*1024/52
					}
					t = (t * t * (3072 - 2*t)) >> 20
					h = fdiv(h*(1024-t)+1500*t, 1024)
				}
			}
			z[yy*NW+xx] = h
		}
	}
	z = limitSlopeNodes(z, NW, NH, M, 900, -400)
	elev := make([]int32, EW*EW)
	for Y := 0; Y < EW; Y++ {
		r0, fr := Y/4, (Y%4)*2
		for X := 0; X < EW; X++ {
			Q := 2*X - Y
			q0 := fdiv(Q, 8)
			fq := Q - 8*q0
			type vtx struct{ q, r, w int }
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

func dryRot(g *Geo, water []bool, x, y int) bool {
	for _, a := range neighbours(x, y, g.W, g.H) {
		if water[a.y*g.W+a.x] {
			return false
		}
		for _, c := range neighbours(a.x, a.y, g.W, g.H) {
			if water[c.y*g.W+c.x] {
				return false
			}
		}
	}
	return true
}
