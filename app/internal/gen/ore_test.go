package gen

import "testing"

// Ore comes in coherent patches like in the shipped maps (agreement 0.9+ on neighbours; random mixing of the four ores would give about 0.3), and
// ore_mixing=100 gives the old mixed behaviour.
func TestOrePatchesCoherent(t *testing.T) {
	for _, players := range []int{2, 4, 3, 6} {
		for _, seed := range []uint32{1, 2} {
			pure, _ := Generate(Config{Seed: seed, Players: players, Preset: "highlands", Size: 125})
			mixed, _ := Generate(Config{Seed: seed, Players: players, Preset: "highlands", Size: 125, Sliders: map[string]int{"ore_mixing": 100}})
			a, b := oreAgreement(pure.G, pure.Res), oreAgreement(mixed.G, mixed.Res)
			if a < 0.8 || b > 0.6 || a < b+0.2 {
				t.Errorf("%dp seed %d: agreement pure %.2f mixed %.2f", players, seed, a, b)
			}
		}
	}
}

// The exported thumbnail must not reveal hidden gameplay information: it is identical for maps that differ only in ore (type, amount, arrangement),
// fish, or animals, for every player count and for the Gold Rush preset whose centre mountain holds the gold.
func TestThumbnailRevealsNoResources(t *testing.T) {
	variants := []map[string]int{
		{"ore_mixing": 100}, {"ore": 5}, {"ore": 100, "ore_mixing": 60}, {"fish": 0}, {"fish": 100}, {"animals": 0}, {"animals": 100},
	}
	for _, players := range []int{2, 3, 4, 6} {
		for _, preset := range []string{"highlands", "gold_rush"} {
			base, err := Generate(Config{Seed: 5, Players: players, Preset: preset, Size: 125})
			if err != nil {
				t.Fatal(err)
			}
			want := base.PreviewPixels()
			for _, sl := range variants {
				r, err := Generate(Config{Seed: 5, Players: players, Preset: preset, Size: 125, Sliders: sl})
				if err != nil {
					t.Fatal(err)
				}
				got := r.PreviewPixels()
				for i := range want {
					if got[i] != want[i] {
						t.Fatalf("%dp %s %v: thumbnail pixel %d differs (%v vs %v): it reveals resources", players, preset, sl, i, got[i], want[i])
					}
				}
			}
		}
	}
}
