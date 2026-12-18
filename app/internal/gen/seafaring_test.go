package gen

import "testing"

// TestSeafaringRules checks the design rules of docs/rules/harbours.md on generated maps: harbour spots are pavement stamps listed as continent positions,
// every player has the same home options (equal opportunity), land masses are at least seaGapMin water nodes apart, every resource island has resources
// and a harbour spot, and the symmetry is intact.
func TestSeafaringRules(t *testing.T) {
	for _, c := range []struct{ players, size int }{{2, 125}, {4, 201}} {
		fair := 0
		for seed := uint32(1); seed <= 4; seed++ {
			r, err := Generate(Config{Seed: seed, Players: c.players, Size: c.size, Layout: "seafaring"})
			if err != nil {
				t.Fatal(err)
			}
			if e := SymmetryErrors(r); e != 0 {
				t.Errorf("%dp seed %d: %d symmetry errors", c.players, seed, e)
			}
			g := r.G
			if len(r.Harbors) == 0 {
				continue
			}
			pos := 0
			for _, rec := range r.Recs {
				pos += len(rec.Pos)
				if rec.Water && len(rec.Pos) > 0 {
					t.Errorf("harbour position in a water continent")
				}
			}
			if pos != len(r.Harbors) {
				t.Errorf("%dp seed %d: %d positions for %d harbour spots", c.players, seed, pos, len(r.Harbors))
			}
			for _, sp := range r.Harbors {
				if r.Grid[sp.Y*g.W+sp.X]>>12&1 == 0 || r.Pat[sp.Y*g.W+sp.X] != pavePattern {
					t.Errorf("harbour spot (%d,%d) is not a pavement stamp", sp.X, sp.Y)
				}
			}
			if !r.Report.Fair {
				continue
			}
			fair++
			sea := r.Report.Sea
			if sea == nil || sea.SeaNodes < harborSeaMin || (sea.Gap >= 0 && sea.Gap < seaGapMin) {
				t.Errorf("%dp seed %d: sea %+v violates the gates", c.players, seed, sea)
			}
			for _, p := range r.Report.Players {
				if p.Harbors != r.Report.Players[0].Harbors || p.HarborNearest != r.Report.Players[0].HarborNearest {
					t.Errorf("home harbour options differ: %+v", r.Report.Players)
				}
			}
			for _, in := range sea.Islands {
				if in.ResourceIsland && (in.Spots < 1 || in.Trees+in.Stones+in.Animals == 0) {
					t.Errorf("resource island without spot or resources: %+v", in)
				}
			}
		}
		if fair == 0 {
			t.Errorf("%dp: no seed of 1..4 gives a fair seafaring map", c.players)
		}
	}
	if _, err := Generate(Config{Seed: 1, Players: 3, Size: 151, Layout: "seafaring"}); err == nil {
		t.Error("seafaring with 3 players must be rejected")
	}
	if _, err := Generate(Config{Seed: 1, Players: 2, Size: 101, Layout: "seafaring"}); err == nil {
		t.Error("seafaring below the minimum size must be rejected")
	}
}

// TestHarborSitesAreRecorded: a seafaring map has harbour spots.
func TestHarborSitesAreRecorded(t *testing.T) {
	r, err := Generate(Config{Seed: 1, Players: 2, Size: 125, Layout: "seafaring"})
	if err != nil {
		t.Fatal(err)
	}
	if len(r.Harbors) == 0 || r.Harbors[0].Kind == "" {
		t.Fatal("no harbour spots")
	}
}

// TestHarborPadsHaveRoomToBuild: whatever the tree, rock and animal sliders say (woods preset, everything at 100), no tree, rock or animal lies within
// harborZone nodes of a harbour pad and every pad of a fair map has building sites in reach (the user's rule: there is always room to build at a harbour).
func TestHarborPadsHaveRoomToBuild(t *testing.T) {
	extreme := map[string]int{"trees": 100, "forest_clumping": 0, "tree_barrier": 100, "stones": 100, "animals": 100, "start_clear": 100}
	for _, c := range []struct {
		players, size int
		sl            map[string]int
		preset        string
	}{{2, 125, nil, "islands"}, {2, 125, extreme, "in_the_woods"}, {4, 201, nil, "islands"}, {4, 201, extreme, "in_the_woods"}} {
		fair := 0
		for seed := uint32(1); seed <= 6; seed++ {
			r, err := Generate(Config{Seed: seed, Players: c.players, Size: c.size, Layout: "seafaring", Preset: c.preset, Sliders: c.sl})
			if err != nil {
				t.Fatal(err)
			}
			g := r.G
			for _, sp := range r.Harbors {
				for dy := -harborZone; dy <= harborZone; dy++ {
					for dx := -harborZone; dx <= harborZone; dx++ {
						a, b := sp.X+dx, sp.Y+dy
						if a < 0 || a >= g.W || b < 0 || b >= g.H || hexDist(sp.X, sp.Y, a, b) > harborZone {
							continue
						}
						i := b*g.W + a
						if _, ok := r.Trees[i]; ok {
							t.Fatalf("%dp seed %d: tree inside the zone of pad (%d,%d)", c.players, seed, sp.X, sp.Y)
						}
						if _, ok := r.Stones[i]; ok {
							t.Fatalf("%dp seed %d: rock inside the zone of pad (%d,%d)", c.players, seed, sp.X, sp.Y)
						}
					}
				}
				for _, an := range r.Animals {
					if hexDist(sp.X, sp.Y, an.X, an.Y) <= harborZone {
						t.Fatalf("%dp seed %d: animal inside the zone of pad (%d,%d)", c.players, seed, sp.X, sp.Y)
					}
				}
			}
			if r.Report.Fair && r.Report.Sea != nil {
				fair++
				if r.Report.Sea.PadSitesMin < harborSites || r.Report.Sea.PadSitesNearMin < harborNear {
					t.Errorf("%dp seed %d: pad room %d/%d", c.players, seed, r.Report.Sea.PadSitesMin, r.Report.Sea.PadSitesNearMin)
				}
			}
		}
		if fair == 0 {
			t.Errorf("%dp %s: no fair seafaring map in seeds 1..6", c.players, c.preset)
		}
	}
}

// TestHarborsInEveryLayout: harbour spots are a general pipeline stage (user, 2026-12-11: "not a specific map type"): every layout and player count gets pads on its
// large seas, symmetric for every player, with the building zone and room guarantees, and the report rows exist.
func TestHarborsInEveryLayout(t *testing.T) {
	type tot struct{ maps, fair, withPads, pads int }
	stats := map[string]*tot{}
	seeds := uint32(3)
	if testing.Short() {
		seeds = 2 // CI on every push; the release workflow and local runs use all three
	}
	for _, layout := range []string{"classic", "ragged", "river", "archipelago", "lakes", "walls", "seafaring"} {
		for _, players := range []int{2, 3, 4, 5, 6} {
			size := 125
			if players >= 5 {
				size = 151
			}
			if layout == "seafaring" {
				if players != 2 && players != 4 {
					continue
				}
				size = map[int]int{2: 125, 4: 201}[players]
			}
			for _, preset := range []string{"continent", "islands"} {
				for seed := uint32(1); seed <= seeds; seed++ {
					r, err := Generate(Config{Seed: seed, Players: players, Size: size, Layout: layout, Preset: preset})
					if err != nil {
						t.Fatalf("%s %dp: %v", layout, players, err)
					}
					st := stats[layout]
					if st == nil {
						st = &tot{}
						stats[layout] = st
					}
					st.maps++
					if r.Report.Fair {
						st.fair++
					}
					if len(r.Harbors) == 0 {
						continue
					}
					st.withPads++
					st.pads += len(r.Harbors)
					if e := SymmetryErrors(r); e != 0 && !r.G.Free {
						t.Errorf("%s %dp %s seed %d: %d symmetry errors", layout, players, preset, seed, e)
					}
					g := r.G
					for _, sp := range r.Harbors {
						if r.Pat[sp.Y*g.W+sp.X] != pavePattern || r.Grid[sp.Y*g.W+sp.X]>>12&1 == 0 {
							t.Errorf("%s: pad (%d,%d) is not a pavement stamp", layout, sp.X, sp.Y)
						}
						for i := range r.Trees {
							if hexDist(sp.X, sp.Y, i%g.W, i/g.W) <= harborZone {
								t.Fatalf("%s %dp seed %d: tree in a pad zone", layout, players, seed)
							}
						}
					}
					pos := 0
					for _, rec := range r.Recs {
						pos += len(rec.Pos)
					}
					if pos != len(r.Harbors) {
						t.Errorf("%s %dp seed %d: %d positions for %d pads", layout, players, seed, pos, len(r.Harbors))
					}
					for i, p1 := range r.Harbors {
						for _, p2 := range r.Harbors[i+1:] {
							if hexDist(p1.X, p1.Y, p2.X, p2.Y) < harborSep {
								t.Errorf("%s %dp seed %d: pads (%d,%d) and (%d,%d) overlap or touch", layout, players, seed, p1.X, p1.Y, p2.X, p2.Y)
							}
						}
					}
					if r.Report.Fair {
						if r.Report.Sea == nil || r.Report.Sea.PadSitesMin < harborSites {
							t.Errorf("%s %dp seed %d: pad room %+v", layout, players, seed, r.Report.Sea)
						}
						for _, p := range r.Report.Players {
							if r.G.Free { // free layout: a harbour option within reach for everyone (gated in the report), not identical ones
								continue
							}
							if p.Harbors != r.Report.Players[0].Harbors || p.HarborNearest != r.Report.Players[0].HarborNearest {
								t.Errorf("%s %dp seed %d: home harbour options differ", layout, players, seed)
							}
						}
					}
				}
			}
		}
	}
	for layout, st := range stats {
		t.Logf("%-12s maps %2d fair %2d with pads %2d, pads per map with pads %.1f", layout, st.maps, st.fair, st.withPads, float64(st.pads)/float64(max(1, st.withPads)))
		if st.withPads*2 < st.maps {
			t.Errorf("%s: fewer than half of the maps have harbour pads (%d of %d)", layout, st.withPads, st.maps)
		}
	}
}
