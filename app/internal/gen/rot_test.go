package gen

import "testing"

// Regression gate (decision 0013): for every layout x player count x preset x several seeds the generated map must be exactly symmetric
// (no asymmetric orbit), and it must either pass the fairness gate or be rejected by it (never exported). Exact-by-construction metrics may not exceed
// the exact tolerance in an accepted map, the site residual may not exceed siteTol.
func TestLayoutsSymmetryAndFairnessGate(t *testing.T) {
	layouts := []string{"classic", "ragged", "river", "archipelago", "lakes", "walls"}
	seeds := []uint32{1, 2, 3}
	if testing.Short() {
		seeds = seeds[:1]
	}
	total, fair := 0, 0
	for _, layout := range layouts {
		for _, players := range []int{2, 3, 4, 5, 6} {
			for _, preset := range []string{"islands", "gold_rush", "in_the_woods"} {
				for _, seed := range seeds {
					for _, variety := range []int{0, 70} {
						cfg := Config{Seed: seed, Players: players, Preset: preset, Layout: layout, Size: 125, Sliders: map[string]int{"ore_variety": variety, "land_shape": 0}}
						r, err := Generate(cfg)
						if err != nil {
							t.Fatal(err)
						}
						total++
						if n := SymmetryErrors(r); n != 0 {
							t.Errorf("%s %dp %s seed %d variety %d: %d asymmetric orbits", layout, players, preset, seed, variety, n)
						}
						if len(r.Report.Players) != players {
							t.Errorf("%s %dp: %d players in the report", layout, players, len(r.Report.Players))
						}
						if r.Report.Fair {
							fair++
							for _, k := range []string{"trees", "stones", "fish", "home", "path", "coal", "iron", "gold", "stone"} {
								if r.Report.Dev[k] > exactTol+1e-9 {
									t.Errorf("%s %dp %s seed %d: accepted map with %s imbalance %.2f", layout, players, preset, seed, k, r.Report.Dev[k])
								}
							}
							if r.Report.SiteImbalance > siteTol+1e-9 {
								t.Errorf("%s %dp %s seed %d: accepted map with site imbalance %.2f", layout, players, preset, seed, r.Report.SiteImbalance)
							}
						} else if len(r.Report.Problems) == 0 {
							t.Errorf("unfair map without a reason")
						}
					}
				}
			}
		}
	}
	t.Logf("%d configurations, %d accepted by the gate (%.0f %%)", total, fair, 100*float64(fair)/float64(total))
	if float64(fair) < 0.6*float64(total) {
		t.Errorf("gate accepts only %d of %d configurations", fair, total)
	}
}
