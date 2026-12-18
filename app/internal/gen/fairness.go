package gen

import (
	"fmt"
	"math"
	"sort"
)

// Fairness metrics and gate (port of tools/s2m_fairness.py + fairness_report in tools/s2m_gen5.py). Fairness is the primary acceptance gate
// (decision 0013): exact by construction for everything but the building-site split, which is gated at siteTol.
const (
	siteTol           = 4.0
	exactTol          = 0.5
	nearestTolVariety = 6
	minBottleneck     = 3
	bottleneckCap     = 6
)

// PlayerMetrics are the measured per-player numbers of the fairness report.
type PlayerMetrics struct {
	Player        int            `json:"player"`
	Start         [2]int         `json:"start"`
	Continent     int            `json:"continent"`
	StartSite     int            `json:"start_site"`
	Large         int            `json:"large"`
	Buildable     int            `json:"buildable"`
	Trees         int            `json:"trees"`
	Stones        int            `json:"stones"`
	StoneNearest  int            `json:"stone_nearest"`
	Animals       int            `json:"animals"`
	AnimalNearest int            `json:"animal_nearest"`
	Goods         map[string]int `json:"goods"`
	GoodNearest   map[string]int `json:"good_nearest"`
	Home          int            `json:"home"`
	Coast         int            `json:"coast"`
	Centre        int            `json:"centre"`
	Path          int            `json:"path"`
	Paths         []int          `json:"paths"`
	Bottleneck    int            `json:"bottleneck"`
	Harbors       int            `json:"harbors"`        // seafaring: home harbour spots within 25 nodes
	HarborNearest int            `json:"harbor_nearest"` // seafaring: distance to the nearest home harbour spot
}

// Fairness is the report shown in the app and written next to the map.
type Fairness struct {
	Radius            int                `json:"radius"`
	Players           []PlayerMetrics    `json:"players"`
	Dev               map[string]float64 `json:"dev"`
	Imbalance         float64            `json:"imbalance"`
	ResourceImbalance float64            `json:"resource_imbalance"`
	SiteImbalance     float64            `json:"site_imbalance"`
	OreCoherence      int                `json:"ore_coherence"` // per cent of adjacent ore nodes with the same ore (shipped maps 91-98, random mixing about 30)
	Score             int                `json:"score"`
	Problems          []string           `json:"problems"`
	Fair              bool               `json:"fair"`
	Sea               *SeaReport         `json:"sea,omitempty"` // seafaring: sea body, gap, islands (outcomes are reported, never gated)
	Free              bool               `json:"free"`          // free layout: the players' access is balanced instead of copied
	Mirror            *Mirror            `json:"mirror,omitempty"`
	Attempt           int                `json:"attempt"` // free layout: which draw of the land passed the gate (0 = the first)
	Tolerance         int                `json:"tolerance"`
	BalanceScore      int                `json:"balance_score"`
	Access            []AccessPlayer     `json:"access,omitempty"`
}

// Mirror is how much of the map is a copy of itself under the symmetry of its player count: land / mountains chance-corrected (Cohen's kappa, per cent:
// 100 = a perfect copy, about 0 = unrelated), trees = per cent of the trees whose image carries a tree.
type Mirror struct {
	Land  float64 `json:"land"`
	Rock  float64 `json:"rock"`
	Trees float64 `json:"trees"`
}

// Tolerances are the gate limits shown in the UI (percent imbalance; shipped = measured on the original maps with the same metrics).
var Tolerances = map[string]float64{"site": siteTol, "exact": exactTol, "nearest_variety": nearestTolVariety, "min_bottleneck": minBottleneck,
	"shipped_best": 4, "shipped_median": 60, "shipped_worst": 100}

var goodKeys = []string{"coal", "iron", "gold", "stone", "fish"}
var mainKeys = []string{"large", "buildable", "trees", "stones", "coal", "iron", "gold", "stone", "fish", "home"}
var goodNameByID = map[uint32]string{GoodCoal: "coal", GoodIron: "iron", GoodGold: "gold", GoodStone: "stone", GoodFish: "fish"}

func radiusFor(size int, starts []pt) int {
	sep := 1 << 30
	for i, a := range starts {
		for _, b := range starts[i+1:] {
			sep = min(sep, hexDist(a.x, a.y, b.x, b.y))
		}
	}
	return max(10, min(20*size/125, sep*55/100))
}

func bfsAll(sources []int, w, h int, ok func(int) bool) []int {
	dist := make([]int, w*h)
	for i := range dist {
		dist[i] = -1
	}
	q := make([]int, 0, w*h)
	for _, s := range sources {
		dist[s] = 0
		q = append(q, s)
	}
	for head := 0; head < len(q); head++ {
		i := q[head]
		for _, p := range neighbours(i%w, i/w, w, h) {
			j := p.y*w + p.x
			if dist[j] < 0 && ok(j) {
				dist[j] = dist[i] + 1
				q = append(q, j)
			}
		}
	}
	return dist
}

func widest(a, b, w, h int, passable []bool, clearance []int, cap int) int {
	ca, cb := max(clearance[a], 0), max(clearance[b], 0)
	for t := min(cap, min(ca, cb)); t >= 1; t-- {
		seen := map[int]bool{a: true}
		st := []int{a}
		for len(st) > 0 {
			i := st[len(st)-1]
			st = st[:len(st)-1]
			if i == b {
				return t
			}
			for _, p := range neighbours(i%w, i/w, w, h) {
				j := p.y*w + p.x
				if !seen[j] && passable[j] && clearance[j] >= t {
					seen[j] = true
					st = append(st, j)
				}
			}
		}
	}
	return 0
}

func devPct(vals []int) float64 {
	hi, lo := vals[0], vals[0]
	for _, v := range vals {
		hi, lo = max(hi, v), min(lo, v)
	}
	return float64(hi-lo) * 100.0 / float64(max(hi, 20))
}

func absDev(vals []int) float64 {
	hi, lo := vals[0], vals[0]
	for _, v := range vals {
		hi, lo = max(hi, v), min(lo, v)
	}
	return float64(hi - lo)
}

func fairnessReport(r *Result) Fairness {
	g, cfg := r.G, &r.Cfg
	W, H := g.W, g.H
	n := g.N
	cells := g.Starts
	var centre []pt
	if g.Rot {
		cells = g.SymStarts
		centre = []pt{{g.cx, g.cy}}
	} else {
		centre = g.blobImages((W-1)/2, (W-1)/2)
		if g.Free {
			centre = []pt{{W / 2, W / 2}}
		}
	}
	R := radiusFor(W, g.Starts)
	passable := make([]bool, n)
	buildable := make([]bool, n)
	var imp []int
	var wat []int
	for i := 0; i < n; i++ {
		v := r.Grid[i]
		passable[i] = !r.Water[i] && v&1 == 0
		buildable[i] = v>>9&1 == 1 && v>>7&1 == 0 && v>>10&1 == 0
		if !passable[i] {
			imp = append(imp, i)
		}
		if r.Water[i] {
			wat = append(wat, i)
		}
	}
	clearance := bfsAll(imp, W, H, func(int) bool { return true })
	coast := bfsAll(wat, W, H, func(int) bool { return true })
	cell := map[pt]int{}
	for i := 0; i < n; i++ {
		if !buildable[i] {
			continue
		}
		bd, b2 := 1<<30, 1<<30
		var bs pt
		for _, s := range cells {
			d := hexDist(i%W, i/W, s.x, s.y)
			if d < bd {
				b2, bd, bs = bd, d, s
			} else if d < b2 {
				b2 = d
			}
		}
		if len(cells) == 1 || bd < b2 {
			cell[bs]++
		}
	}
	sep := 1 << 30
	for i, a := range g.Starts {
		for _, b := range g.Starts[i+1:] {
			sep = min(sep, hexDist(a.x, a.y, b.x, b.y))
		}
	}
	rep := Fairness{Radius: R, Problems: []string{}, Dev: map[string]float64{}}
	for k, s := range g.Starts {
		si := s.y*W + s.x
		m := PlayerMetrics{Player: k + 1, Start: [2]int{s.x, s.y}, Continent: int(r.IDs[si]), StartSite: int(r.Sites[si]), Goods: map[string]int{}, GoodNearest: map[string]int{}}
		for i, v := range r.Sites {
			if v == 0 {
				continue
			}
			if hexDist(s.x, s.y, i%W, i/W) <= R {
				if v == SiteLarge {
					m.Large++
					m.Buildable++
				} else if v == SiteMedium {
					m.Buildable++
				}
			}
		}
		for i := range r.Trees {
			if hexDist(s.x, s.y, i%W, i/W) <= R {
				m.Trees++
			}
		}
		m.AnimalNearest = -1
		for _, a := range r.Animals {
			d := hexDist(s.x, s.y, a.X, a.Y)
			if d <= R {
				m.Animals++
			}
			if m.AnimalNearest < 0 || d < m.AnimalNearest {
				m.AnimalNearest = d
			}
		}
		m.StoneNearest = -1
		for i := range r.Stones {
			d := hexDist(s.x, s.y, i%W, i/W)
			if d <= R {
				m.Stones++
			}
			if m.StoneNearest < 0 || d < m.StoneNearest {
				m.StoneNearest = d
			}
		}
		for _, gk := range goodKeys {
			m.GoodNearest[gk] = -1
		}
		for i, t := range r.Res {
			gk := goodNameByID[t]
			d := hexDist(s.x, s.y, i%W, i/W)
			if d <= 2*R {
				m.Goods[gk]++
			}
			if cur := m.GoodNearest[gk]; cur < 0 || d < cur {
				m.GoodNearest[gk] = d
			}
		}
		m.Home = cell[s]
		m.Coast = max(coast[si], 0)
		m.Centre = 1 << 30
		for _, c := range centre {
			m.Centre = min(m.Centre, hexDist(s.x, s.y, c.x, c.y))
		}
		dist := bfsAll([]int{si}, W, H, func(j int) bool { return passable[j] })
		var opps []pt
		for _, o := range g.Starts {
			if o != s {
				opps = append(opps, o)
			}
		}
		sort.Slice(opps, func(i, j int) bool {
			a, b := hexDist(s.x, s.y, opps[i].x, opps[i].y), hexDist(s.x, s.y, opps[j].x, opps[j].y)
			if a != b {
				return a < b
			}
			if opps[i].x != opps[j].x {
				return opps[i].x < opps[j].x
			}
			return opps[i].y < opps[j].y
		})
		var widths []int
		for _, o := range opps {
			if hexDist(s.x, s.y, o.x, o.y)*2 > sep*3 && len(m.Paths) > 0 {
				continue
			}
			oi := o.y*W + o.x
			pl := dist[oi]
			m.Paths = append(m.Paths, pl)
			if pl >= 0 {
				widths = append(widths, 2*widest(si, oi, W, H, passable, clearance, bottleneckCap)-1)
			} else {
				widths = append(widths, 0)
			}
		}
		sort.Ints(m.Paths)
		m.Path, m.Bottleneck = 0, 11
		if len(m.Paths) > 0 {
			m.Path = m.Paths[0]
			m.Bottleneck = widths[0]
			for _, w := range widths {
				m.Bottleneck = min(m.Bottleneck, w)
			}
		}
		rep.Players = append(rep.Players, m)
	}
	get := func(p PlayerMetrics, key string) int {
		switch key {
		case "large":
			return p.Large
		case "buildable":
			return p.Buildable
		case "trees":
			return p.Trees
		case "stones":
			return p.Stones
		case "animals":
			return p.Animals
		case "home":
			return p.Home
		}
		return p.Goods[key]
	}
	col := func(f func(p PlayerMetrics) int) []int {
		v := make([]int, len(rep.Players))
		for i, p := range rep.Players {
			v[i] = f(p)
		}
		return v
	}
	for _, key := range mainKeys {
		key := key
		rep.Dev[key] = devPct(col(func(p PlayerMetrics) int { return get(p, key) }))
	}
	rep.Dev["animals"] = devPct(col(func(p PlayerMetrics) int { return p.Animals }))
	rep.Dev["path"] = 0
	maxRank := 0
	for _, p := range rep.Players {
		maxRank = max(maxRank, len(p.Paths))
	}
	for rank := 0; rank < maxRank; rank++ {
		var vals []int
		for _, p := range rep.Players {
			if len(p.Paths) > rank {
				vals = append(vals, p.Paths[rank])
			}
		}
		lo := vals[0]
		for _, v := range vals {
			lo = min(lo, v)
		}
		if lo < 0 {
			rep.Dev["path"] = 100
		} else if len(vals) > 1 {
			rep.Dev["path"] = math.Max(rep.Dev["path"], devPct(vals))
		}
	}
	rep.Dev["coast"] = absDev(col(func(p PlayerMetrics) int { return p.Coast }))
	rep.Dev["centre"] = absDev(col(func(p PlayerMetrics) int { return p.Centre }))
	rep.Dev["bottleneck"] = absDev(col(func(p PlayerMetrics) int { return p.Bottleneck }))
	rep.Dev["animal_nearest"] = absDev(col(func(p PlayerMetrics) int { return p.AnimalNearest }))
	rep.Dev["stone_nearest"] = absDev(col(func(p PlayerMetrics) int { return p.StoneNearest }))
	for _, k := range append(append([]string{}, mainKeys...), "path", "animals") {
		rep.Imbalance = math.Max(rep.Imbalance, rep.Dev[k])
	}
	for _, k := range []string{"trees", "stones", "coal", "iron", "gold", "stone", "fish", "home"} {
		rep.ResourceImbalance = math.Max(rep.ResourceImbalance, rep.Dev[k])
	}
	rep.OreCoherence = int(math.Round(100 * oreAgreement(r.G, r.Res)))
	rep.SiteImbalance = math.Max(rep.Dev["large"], rep.Dev["buildable"])
	rep.Score = max(0, int(math.Round(100-5*rep.Imbalance)))
	if g.Free {
		return freeReport(r, rep)
	}
	variety := cfg.Sliders["ore_variety"] > 0
	add := func(f string, a ...interface{}) { rep.Problems = append(rep.Problems, fmt.Sprintf(f, a...)) }
	for _, key := range append(append([]string{}, mainKeys...), "path", "animals") {
		tol := exactTol
		if key == "large" || key == "buildable" {
			tol = siteTol
		}
		if rep.Dev[key] > tol+1e-9 {
			add("%s differs between players (%.1f %%)", key, rep.Dev[key])
		}
	}
	if rep.Dev["coast"] > 0 {
		add("coast distance differs between players")
	}
	if rep.Dev["centre"] > 0 {
		add("centre distance differs between players")
	}
	if rep.Dev["stone_nearest"] > 0 {
		add("nearest rock differs between players")
	}
	if rep.Dev["animal_nearest"] > 0 {
		add("nearest animal differs between players")
	}
	if cfg.Sliders["animals"] > 0 {
		for _, p := range rep.Players {
			if p.Animals < animalMinGate {
				add("a start has fewer than %d animals within %d nodes", animalMinGate, rep.Radius)
				break
			}
		}
	}
	for _, p := range rep.Players {
		if p.Buildable < homeSitesMin {
			add("a start has fewer than %d large/medium building sites within %d nodes", homeSitesMin, rep.Radius)
			break
		}
	}
	if cfg.Sliders["stones"] > 0 {
		for _, p := range rep.Players {
			if p.Stones < stoneMinGate {
				add("a start has fewer than %d rocks (stone deposits) within %d nodes", stoneMinGate, rep.Radius)
				break
			}
		}
	}
	for _, gk := range []string{"coal", "iron", "gold", "stone"} {
		lo, hi := 1<<30, -1<<30
		for _, p := range rep.Players {
			v := p.GoodNearest[gk]
			lo, hi = min(lo, v), max(hi, v)
		}
		tol := 2
		if variety {
			tol = nearestTolVariety
		}
		if lo < 0 && hi >= 0 {
			add("%s missing for some players", gk)
		} else if lo >= 0 && hi-lo > tol {
			add("nearest %s differs", gk)
		}
	}
	anyUnreachable, minB := false, 1<<30
	for _, p := range rep.Players {
		for _, pl := range p.Paths {
			if pl < 0 {
				anyUnreachable = true
			}
		}
		minB = min(minB, p.Bottleneck)
	}
	if anyUnreachable {
		add("a start cannot reach its nearest opponent by land")
	} else if minB < minBottleneck {
		add("passage to the nearest opponent narrower than %d nodes", minBottleneck)
	}
	same := true
	for _, p := range rep.Players {
		if p.StartSite != SiteLarge {
			add("P%d start is not a large site", p.Player)
		}
		if p.Continent != rep.Players[0].Continent {
			same = false
		}
	}
	if !same {
		add("starts are not on one continent")
	}
	if cfg.Layout == "seafaring" || len(r.Harbors) > 0 {
		// equal opportunity, not equal outcome: the home harbour options are gated, the islands are only reported
		for k := range rep.Players {
			p := &rep.Players[k]
			p.HarborNearest = -1
			for _, sp := range r.Harbors {
				if sp.Kind != "home" {
					continue
				}
				d := hexDist(p.Start[0], p.Start[1], sp.X, sp.Y)
				if d <= 25 {
					p.Harbors++
				}
				if p.HarborNearest < 0 || d < p.HarborNearest {
					p.HarborNearest = d
				}
			}
		}
		for _, p := range rep.Players {
			if p.Harbors != rep.Players[0].Harbors {
				add("home harbour options differ between players (spots within 25 nodes)")
				break
			}
		}
		for _, p := range rep.Players {
			if p.HarborNearest != rep.Players[0].HarborNearest {
				add("home harbour options differ between players (nearest spot)")
				break
			}
		}
		probs, sea := seaReport(r)
		for _, s := range probs {
			add("%s", s)
		}
		rep.Sea = &sea
	}
	rep.Fair = len(rep.Problems) == 0
	rep.Mirror = mirrorSimilarity(r)
	return rep
}
