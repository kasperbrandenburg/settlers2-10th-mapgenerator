package gen

import "sort"

// Good ids.
const (
	GoodCoal  = 0x7068DCD3
	GoodIron  = 0xEC5020BE
	GoodGold  = 0x4F41C633
	GoodStone = 0x55E952D3
	GoodFish  = 0x4012E5A3
)

var goodByName = map[string]uint32{"coal": GoodCoal, "iron": GoodIron, "gold": GoodGold, "stone": GoodStone, "fish": GoodFish}

type doodadType struct {
	id uint32
	w  int
}

var doodadTypes = []doodadType{{0x0FA1AFEA, 367}, {0x0FA1AFF0, 253}, {0x0FA1AFEB, 228}, {0x0FA1AFF1, 167}, {0xACADEFF1, 115}, {0x0FA1AFE7, 61}, {0x89F5AE33, 60}}

func (g *Geo) replicate(items map[int]uint32) map[int]uint32 {
	out := make(map[int]uint32, len(items)*2)
	for i, v := range items {
		for _, p := range g.orbit(i%g.W, i/g.W) {
			out[p.y*g.W+p.x] = v
		}
	}
	return out
}

// varySpecies re-picks tree / stone species per node from the same pool (decorative).
func varySpecies(cfg *Config, items map[int]uint32, kind string) map[int]uint32 {
	v := cfg.Sliders["ore_variety"]
	if v == 0 {
		return items
	}
	fam := family(cfg.Terrain)
	salt := "treespecies"
	groups := [][]uint32{fam.Trees[0], fam.Trees[1], fam.Trees[2]}
	if kind == "stone" {
		salt = "stones"
		groups = [][]uint32{fam.Stones}
	}
	ss := cfg.sseed(salt)
	out := make(map[int]uint32, len(items))
	for i, t := range items {
		grp := groups[0]
	find:
		for _, q := range groups {
			for _, e := range q {
				if e == t {
					grp = q
					break find
				}
			}
		}
		if int(hsh(ss+13, i, 0)%100) < v {
			out[i] = grp[int(hsh(ss+11, i, 0)%uint64(len(grp)))]
		} else {
			out[i] = t
		}
	}
	return out
}

func varyDoodads(cfg *Config, d []DoodadPos) []DoodadPos {
	v := cfg.Sliders["ore_variety"]
	if v == 0 || len(d) == 0 {
		return d
	}
	ds := cfg.sseed("doodads")
	total := 0
	for _, t := range doodadTypes {
		total += t.w
	}
	out := make([]DoodadPos, len(d))
	for k, p := range d {
		typ := p.Type
		if int(hsh(ds+17, p.Node, 0)%100) < v {
			t := int(hsh(ds+19, p.Node, 0) % uint64(total))
			for _, dt := range doodadTypes {
				if t < dt.w {
					typ = dt.id
					break
				}
				t -= dt.w
			}
		}
		out[k] = DoodadPos{p.Node, typ}
	}
	return out
}

func pickFish(cfg *Config, g *Geo, water []bool) map[int]uint32 {
	fs := cfg.sseed("fish")
	p := 30 + 5*cfg.Sliders["fish"]
	res := map[int]uint32{}
	for i := 0; i < g.N; i++ {
		if !water[i] || !g.isCanon(i) {
			continue
		}
		x, y := i%g.W, i/g.W
		near := false
	outer:
		for _, a := range neighbours(x, y, g.W, g.H) {
			if !water[a.y*g.W+a.x] {
				near = true
				break
			}
			for _, c := range neighbours(a.x, a.y, g.W, g.H) {
				if !water[c.y*g.W+c.x] {
					near = true
					break outer
				}
			}
		}
		if near && hsh(fs, i, 0)%1000 < uint64(p) {
			res[i] = GoodFish
		}
	}
	return res
}

func isDry(g *Geo, elev []int32, water []bool, x, y int) bool {
	if g.Rot || g.Eis {
		return dryRot(g, water, x, y)
	}
	return dry(g, elev, x, y)
}

func clearRadius(sl map[string]int) int { return 8 + sl["start_clear"]*6/100 }

func dry(g *Geo, elev []int32, x, y int) bool {
	fx, fy := fineOf(x, y)
	EW := g.EW
	for Y := max(0, fy-6); Y < min(EW, fy+7); Y++ {
		for X := max(0, fx-6); X < min(EW, fx+7); X++ {
			if int(elev[Y*EW+X]) < seaLevel {
				return false
			}
		}
	}
	return true
}

func pickTrees(cfg *Config, g *Geo, pat []uint32, coastal []bool, elev []int32, water []bool, stones map[int]uint32) map[int]uint32 {
	sl, fam := cfg.Sliders, family(cfg.Terrain)
	ts, zs, ss := cfg.sseed("trees"), cfg.sseed("treezone"), cfg.sseed("treespecies")
	cov := sl["trees"]
	thr := (52000 - cov*280) * sl["forest_clumping"] / 100
	pIn := min(950, 300+5*cov)
	clear := clearRadius(sl)
	ring := sl["tree_barrier"] * 25 / 100
	cellSize := 28 + (100-sl["forest_clumping"])/4
	out := map[int]uint32{}
	for i := 0; i < g.N; i++ {
		x, y := i%g.W, i/g.W
		if _, st := stones[i]; !g.isCanon(i) || st || g.inZone(i) || pclass(pat[i]) != "Meadow" || coastal[i] || !isDry(g, elev, water, x, y) {
			continue
		}
		d := g.startDist(x, y)
		if d < clear {
			continue
		}
		X, Y := fineOf(x, y)
		var ok bool
		if ring > 0 && d < clear+ring {
			ok = hsh(ts, i, 0)%1000 < 950
		} else {
			ok = fbm(zs, X, Y, cellSize) > thr && hsh(ts, i, 0)%1000 < uint64(pIn)
		}
		if ok {
			z := fbm(ss, X, Y, 104)
			pool := fam.Trees[2]
			if z < 27500 {
				pool = fam.Trees[0]
			} else if z < 44500 {
				pool = fam.Trees[1]
			}
			out[i] = pool[int(hsh(ss+7, i, 0)%uint64(len(pool)))]
		}
	}
	return out
}

// Doodad is a decoration placement.
type DoodadPos struct {
	Node int
	Type uint32
}

func pickDoodads(cfg *Config, g *Geo, pat []uint32, water []bool, deposits map[int]uint32) []DoodadPos {
	sl := cfg.Sliders
	if !family(cfg.Terrain).Doodads {
		return nil
	}
	ds, zs := cfg.sseed("doodads"), cfg.sseed("doodadzone")
	p := sl["doodads"] * 6
	total := 0
	for _, d := range doodadTypes {
		total += d.w
	}
	var out []DoodadPos
	for i := 0; i < g.N; i++ {
		x, y := i%g.W, i/g.W
		if !g.isCanon(i) || pclass(pat[i]) != "Meadow" || water[i] {
			continue
		}
		X, Y := fineOf(x, y)
		if fbm(zs, X, Y, 24) <= 29491 || hsh(ds, i, 0)%1000 >= uint64(p) {
			continue
		}
		t := int(hsh(ds+5, i, 0) % uint64(total))
		var typ uint32
		for _, d := range doodadTypes {
			if t < d.w {
				typ = d.id
				break
			}
			t -= d.w
		}
		for _, q := range g.orbit(x, y) {
			j := q.y*g.W + q.x
			if _, ok := deposits[j]; !ok {
				out = append(out, DoodadPos{j, typ})
			}
		}
	}
	sort.Slice(out, func(a, b int) bool {
		if out[a].Node != out[b].Node {
			return out[a].Node < out[b].Node
		}
		return out[a].Type < out[b].Type
	})
	return out
}
