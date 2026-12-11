package gen

import "sort"

// Geo is the geometry, symmetry group and start positions of a config.
type Geo struct {
	W, H, N, EW, C, Players int
	Starts                  []pt
	canon                   []int32
	// rotational layouts (3, 5, 6 players)
	Rot                           bool
	ks                            []int
	cx, cy, qc, rc, rho8, rhoLand int
	Rs, Sep, Radius               int
	SymStarts                     []pt
	Eis                           bool             // layout engine: Eisenstein metric for ore regions and node-level dryness
	oreSlots                      []oreSlot        // nodes of the mountains whose ore types rotate per player (ore_variety)
	oreMountain                   map[int][]string // mountain key -> ore name per patch
	harborZone                    []bool           // nodes within harborZone of a harbour pad: no trees, rocks or animals there (seafaring)
}

func (g *Geo) inZone(i int) bool { return g.harborZone != nil && g.harborZone[i] }

func newGeo(size, players int) *Geo {
	if players == 3 || players == 5 || players == 6 {
		return newRotGeo(size, players)
	}
	g := &Geo{W: size, H: size, N: size * size, EW: 4*size + 1, C: 2 * (size - 1), Players: players}
	s := size
	if players == 2 {
		p1 := pt{28 * s / 125, (s / 2) &^ 1}
		g.Starts = []pt{p1, g.pP(p1.x, p1.y)}
	} else {
		p1 := pt{30 * s / 125, 30 * s / 125}
		g.Starts = []pt{p1, g.pMX(p1.x, p1.y), g.pMY(p1.x, p1.y), g.pP(p1.x, p1.y)}
	}
	g.canon = make([]int32, g.N)
	for y := 0; y < g.H; y++ {
		for x := 0; x < g.W; x++ {
			o := g.orbit(x, y)[0]
			g.canon[y*g.W+x] = int32(o.y*g.W + o.x)
		}
	}
	return g
}

func (g *Geo) pMX(x, y int) pt { return pt{g.W - 1 - x - (y & 1), y} }
func (g *Geo) pMY(x, y int) pt { return pt{x, g.H - 1 - y} }
func (g *Geo) pP(x, y int) pt  { return pt{g.W - 1 - x - (y & 1), g.H - 1 - y} }

func (g *Geo) orbit(x, y int) []pt {
	if g.Rot {
		return g.orbitRot(x, y)
	}
	p := []pt{{x, y}, g.pP(x, y)}
	if g.Players == 4 {
		p = append(p, g.pMX(x, y), g.pMY(x, y))
	}
	in := p[:0]
	for _, q := range p {
		if q.x >= 0 && q.x < g.W && q.y >= 0 && q.y < g.H {
			in = append(in, q)
		}
	}
	p = in
	sortPts(p)
	return uniq(p)
}

// isCanon reports whether node index i is the canonical node of its orbit.
func (g *Geo) isCanon(i int) bool { return int(g.canon[i]) == i }

func (g *Geo) canonFine(X, Y int) (int, int) {
	C := g.C
	if g.Players == 2 {
		if Y > C || (Y == C && X > C) {
			return max(0, 2*C-X), max(0, 2*C-Y)
		}
		return X, Y
	}
	return max(0, min(X, 2*C-X)), max(0, min(Y, 2*C-Y))
}

type fpt struct{ x, y int }

func (g *Geo) fineImages(X, Y int) []fpt {
	C := g.C
	p := []fpt{{X, Y}, {2*C - X, 2*C - Y}}
	if g.Players == 4 {
		p = append(p, fpt{2*C - X, Y}, fpt{X, 2*C - Y})
	}
	sort.Slice(p, func(i, j int) bool {
		if p[i].x != p[j].x {
			return p[i].x < p[j].x
		}
		return p[i].y < p[j].y
	})
	out := p[:0]
	for i, v := range p {
		if i == 0 || v != p[i-1] {
			out = append(out, v)
		}
	}
	return out
}

func (g *Geo) startDist(x, y int) int {
	d := 1 << 30
	ss := g.Starts
	if g.Rot {
		ss = g.SymStarts
	}
	for _, s := range ss {
		d = min(d, hexDist(x, y, s.x, s.y))
	}
	return d
}
