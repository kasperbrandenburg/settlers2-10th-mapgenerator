package gen

import (
	"encoding/binary"
	"fmt"
	"sort"

	"s2mapgen/internal/container"
	"s2mapgen/internal/format"
)

// Site classes of the building-site model (docs/rules/building-sites.md).
const (
	SiteNone = iota
	SiteFlag
	SiteSmall
	SiteMedium
	SiteLarge
)

// Result holds every layer of a generated map.
type Result struct {
	Cfg       Config
	G         *Geo
	Elev      []int32
	Water     []bool
	Coastal   []bool
	Pat       []uint32
	Res       map[int]uint32
	Trees     map[int]uint32
	Stones    map[int]uint32
	Deposits  map[int]uint32
	Doodads   []DoodadPos
	Animals   []format.Animal
	Grid      []uint32
	IDs       []uint32
	Recs      []format.Continent
	Sites     []int8
	Report    Fairness
	Harbors   []HarborSpot
	HarborRep HarborReport
	acc       []accP // free layout: the access of every player and the path distances it was measured on
	dists     [][]int
}

// Generate runs the whole pipeline. Free layout (algorithm v11): the land is drawn up to freeTries times until its start rooms agree and the access gates pass;
// the first attempt that passes wins, otherwise the attempt with the fewest problems (reported as unfair).
func Generate(in Config) (*Result, error) {
	cfg, err := Resolve(in)
	if err != nil {
		return nil, err
	}
	if !freeApplicable(&cfg) {
		return generateOnce(cfg, false), nil
	}
	var best *Result
	for t := 0; t < freeTries; t++ {
		c := cfg
		c.Try = t
		r := generateOnce(c, true)
		if r == nil {
			continue
		}
		r.Report.Attempt = t
		if r.Report.Fair {
			best = r
			break
		}
		if best == nil || len(r.Report.Problems) < len(best.Report.Problems) {
			best = r
		}
	}
	t := freeTries
	for best == nil && t < freeTries+40 { // no attempt passed the early check: take the first land that has start positions at all
		c := cfg
		c.Try = t
		best = generateOnce(c, false)
		t++
	}
	if best == nil {
		return nil, fmt.Errorf("no start positions fit on this land: try another seed or a larger map")
	}
	if best.Report.Attempt == 0 && !best.Report.Fair {
		best.Report.Attempt = t - 1
	}
	best.Cfg = cfg
	return best, nil
}

// generateOnce is one pass of the pipeline for a resolved config; with early a free land whose start rooms differ is rejected (nil) before the content is generated.
func generateOnce(cfg Config, early bool) *Result {
	var g *Geo
	var blobs []blob
	var central *blob
	var elev []int32
	if freeApplicable(&cfg) {
		g, blobs, elev = freeTerrain(&cfg)
		if g == nil {
			return nil
		}
	} else if g = newGeo(cfg.Size, cfg.Players); cfg.Layout != "classic" {
		lc := newLayoutCtx(&cfg, g)
		blobs, central = makeBlobsLayout(&cfg, g, lc)
		elev = buildElevationLayout(&cfg, g, lc, blobs, central)
		blobs = append(blobs, lc.islandBlobs...)
	} else if g.Rot {
		blobs, central = makeBlobsRot(&cfg, g)
		elev = buildElevationRot(&cfg, g, blobs, central)
	} else {
		blobs, central = makeBlobs(&cfg, g)
		elev = buildElevation(&cfg, g, blobs, central)
	}
	if cfg.Layout != "seafaring" {
		elev = seaDeepen(g, elev) // shipped-like deep sea for every layout (the Seafaring layout deepens inside its elevation stage)
	}
	water := deriveWater(elev, g)
	coastal := deriveCoastal(water, g)
	pat := buildPatterns(&cfg, g, elev, water, coastal)
	if early && g.Free && terrainProblems(g, pat, water, coastal, elev) {
		return nil
	}
	harbors, harborRep := pickHarbors(&cfg, g, pat, water, coastal, elev)
	ore := pickOre(&cfg, g, pat, blobs, central)
	fish := pickFish(&cfg, g, water)
	stones := pickStones(&cfg, g, pat, elev, coastal, water)
	trees := pickTrees(&cfg, g, pat, coastal, elev, water, stones)
	merged := map[int]uint32{}
	for k, v := range ore {
		merged[k] = v
	}
	for k, v := range fish {
		merged[k] = v
	}
	r := &Result{Cfg: cfg, G: g, Elev: elev, Water: water, Coastal: coastal, Pat: pat}
	r.Res = applyOreVariety(g, g.replicate(merged))
	r.Trees = varySpecies(&cfg, g.replicate(trees), "tree")
	r.Stones = varySpecies(&cfg, g.replicate(stones), "stone")
	if len(harbors) > 0 {
		moreT, moreS := stockIslands(&cfg, g, pat, coastal, elev, water, r.Trees, r.Stones)
		for k, v := range varySpecies(&cfg, moreT, "tree") {
			r.Trees[k] = v
		}
		for k, v := range varySpecies(&cfg, moreS, "stone") {
			r.Stones[k] = v
		}
	}
	r.Deposits = map[int]uint32{}
	for k, v := range r.Trees {
		r.Deposits[k] = v
	}
	for k, v := range r.Stones {
		r.Deposits[k] = v
	}
	r.Doodads = varyDoodads(&cfg, pickDoodads(&cfg, g, pat, water, r.Deposits))
	r.Animals = pickAnimals(&cfg, g, pat, coastal, water, r.Deposits, elev)
	r.Grid = flagsFor(g, pat, water, coastal, r.Deposits)
	if g.Free { // the balancer evens out what the players can reach by moving ore only
		r.dists = make([][]int, len(g.Starts))
		ok := passableNodes(g, water, r.Grid)
		for k, s := range g.Starts {
			r.dists[k] = landBFS(g, ok, s.y*g.W+s.x)
		}
		r.Res, r.acc, _ = balanceFree(&cfg, g, pat, water, coastal, r.Res, r.Stones, r.Trees, r.Animals, r.dists)
	}
	r.IDs, r.Recs = buildContinents(g, water, r.Grid)
	r.Harbors, r.HarborRep = harbors, harborRep
	for _, sp := range harbors {
		rec := &r.Recs[r.IDs[sp.Y*g.W+sp.X]]
		rec.Pos = append(rec.Pos, [2]int{sp.X, sp.Y})
	}
	r.Sites = predictSites(g, r.Grid, elev, 1150)
	r.Report = fairnessReport(r)
	return r
}

func predictSites(g *Geo, grid []uint32, elev []int32, thr int) []int8 {
	W, H := g.W, g.H
	ok := func(x, y int) bool {
		if x < 0 || x >= W || y < 0 || y >= H {
			return false
		}
		v := grid[y*W+x]
		return v>>9&1 == 1 && v>>7&1 == 0 && v>>10&1 == 0
	}
	res := make([]int8, g.N)
	for y := 0; y < H; y++ {
		o := y & 1
		for x := 0; x < W; x++ {
			if !ok(x, y) {
				continue
			}
			nb := [6]pt{{x + 1, y}, {x - 1, y}, {x + o, y - 1}, {x - 1 + o, y - 1}, {x + o, y + 1}, {x - 1 + o, y + 1}}
			if !ok(nb[2].x, nb[2].y) {
				res[y*W+x] = SiteFlag
				continue
			}
			size := int8(SiteMedium)
			if ok(nb[1].x, nb[1].y) && ok(nb[5].x, nb[5].y) && ok(nb[4].x, nb[4].y) {
				size = SiteLarge
			}
			h := nodeZ(elev, g.EW, x, y)
			for _, p := range nb {
				if p.x >= 0 && p.x < W && p.y >= 0 && p.y < H && abs(nodeZ(elev, g.EW, p.x, p.y)-h) > thr {
					size = SiteSmall
					break
				}
			}
			res[y*W+x] = size
		}
	}
	return res
}

// Payload returns the decoded .s2m payload.
func (r *Result) Payload() []byte {
	g := r.G
	js := r.Cfg.sseed("jitter")
	var ids []int
	for i := range r.Deposits {
		ids = append(ids, i)
	}
	sort.Ints(ids)
	deps := make([]format.Deposit, len(ids))
	for k, i := range ids {
		deps[k] = format.Deposit{Type: r.Deposits[i], X: i % g.W, Y: i / g.W, JX: int(hsh(js, i, 0) % 3)}
	}
	dood := make([]format.Doodad, len(r.Doodads))
	for k, d := range r.Doodads {
		dood[k] = format.Doodad{Type: d.Type, X: d.Node % g.W, Y: d.Node / g.W, JX: int(hsh(js+1, d.Node, 0) % 4), JY: int(hsh(js+2, d.Node, 0) % 4)}
	}
	gs := r.Cfg.sseed("guid")
	var guid [16]byte
	binary.LittleEndian.PutUint64(guid[0:], hsh(gs, 1, 0))
	binary.LittleEndian.PutUint64(guid[8:], hsh(gs, 2, 0))
	starts := make([][2]int, len(g.Starts))
	for i, s := range g.Starts {
		starts[i] = [2]int{s.x, s.y}
	}
	return format.BuildPayload(&format.Layers{W: g.W, H: g.H, Starts: starts, Name: r.Cfg.Name, GUID: guid, Elev: r.Elev, Pat: r.Pat, Grid: r.Grid,
		Res: r.Res, IDs: r.IDs, Recs: r.Recs, Deposits: deps, Doodads: dood, Animals: r.Animals})
}

// Files returns the .s2m and .bmp bytes.
func (r *Result) Files() (s2m, bmp []byte) {
	return container.Encode(r.Payload()), format.BuildBMP(r.PreviewPixels())
}

// PatternClassOf returns the editor property class of a pattern id.
func PatternClassOf(p uint32) string { return pclass(p) }

// NodeHeight is the height at a node's point.
func NodeHeight(r *Result, i int) int { return nodeZ(r.Elev, r.G.EW, i%r.G.W, i/r.G.W) }

// GoodCode maps a good id to 1 coal, 2 iron, 3 gold, 4 stone, 5 fish.
func GoodCode(t uint32) byte {
	switch t {
	case GoodCoal:
		return 1
	case GoodIron:
		return 2
	case GoodGold:
		return 3
	case GoodStone:
		return 4
	case GoodFish:
		return 5
	}
	return 0
}

// X and Y expose a start position.
func (p pt) X() int { return p.x }
func (p pt) Y() int { return p.y }

// SymmetryErrors counts node orbits whose members differ in elevation, water, pattern or (presence of) deposits and goods; it must be 0 for every
// layout and player count. With ore_variety the types may differ between players, their presence may not.
func SymmetryErrors(r *Result) int {
	g := r.G
	variety := r.Cfg.Sliders["ore_variety"] > 0
	bad := 0
	for i := 0; i < g.N; i++ {
		for _, o := range g.orbit(i%g.W, i/g.W) {
			j := o.y*g.W + o.x
			if j <= i {
				continue
			}
			di, dj := r.Deposits[i], r.Deposits[j]
			gi, gj := r.Res[i], r.Res[j]
			if variety {
				_, a := r.Deposits[i]
				_, b := r.Deposits[j]
				_, c := r.Res[i]
				_, d := r.Res[j]
				di, dj, gi, gj = 0, 0, 0, 0
				if a != b || c != d {
					bad++
					continue
				}
			}
			if (nodeZ(r.Elev, g.EW, i%g.W, i/g.W) != nodeZ(r.Elev, g.EW, o.x, o.y) && !(r.Water[i] && r.Water[j])) || r.Water[i] != r.Water[j] || r.Pat[i] != r.Pat[j] || di != dj || gi != gj {
				bad++
			}
		}
	}
	return bad
}
