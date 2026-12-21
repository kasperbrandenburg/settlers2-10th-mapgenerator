package gen

import (
	"fmt"
	"sort"
)

// Config is the complete, serialisable parameter set (docs/app-design.md section 3). Same config + Algo => byte-identical files.
type Config struct {
	Seed    uint32         `json:"seed"`
	Size    int            `json:"size"`
	Players int            `json:"players"`
	Layout  string         `json:"layout"`
	Terrain string         `json:"terrain"`
	Preset  string         `json:"preset"`
	Name    string         `json:"name"`
	Sliders map[string]int `json:"sliders"`
	// Rolls re-roll one group of random streams alone (stable generation, ADR 0018): 0 or absent = the plain seed.
	Rolls map[string]uint32 `json:"rolls,omitempty"`
	// Try is the draw of the land for the free layout (the generator tries again until the gate passes); internal, never serialised.
	Try int `json:"-"`
}

// RollGroups maps a roll group to the pipeline stages whose random streams it re-rolls.
var RollGroups = map[string][]string{"land": {"terrain", "detail", "blobs", "patterns", "meadow", "rock", "freeland", "starts"}, "islands": {"isles", "isleres"}, "harbors": {"harbors"},
	"ore": {"ore", "orenoise", "balance"}, "forest": {"trees", "treezone", "treespecies"}, "stones": {"stones", "stonezone"}, "animals": {"animals"},
	"decor": {"doodads", "doodadzone", "fish", "jitter"}}

var stageGroup = func() map[string]string {
	m := map[string]string{}
	for g, ss := range RollGroups {
		for _, s := range ss {
			m[s] = g
		}
	}
	return m
}()

// sseed is the random stream of a stage: the seed's own stream, or (after a re-roll of the stage's group) a stream mixed with the roll.
func (c *Config) sseed(stage string) uint64 {
	s := stageSeed(c.Seed, stage)
	if c.Try != 0 && stageGroup[stage] == "land" {
		s = mix64(s + uint64(c.Try)*0xD1B54A32D192ED03)
	}
	r := c.Rolls[stageGroup[stage]]
	if r == 0 {
		return s
	}
	return mix64(s + uint64(r)*0xA24BAED4963EE407)
}

// Slider describes one slider for the UI.
type Slider struct {
	Key     string `json:"key"`
	Label   string `json:"label"`
	Group   string `json:"group"`
	Min     string `json:"min"`
	Max     string `json:"max"`
	Default int    `json:"default"`
	Help    string `json:"help"`
}

// Sliders is the ordered slider list (the first value is the default of the "free" preset).
var Sliders = []Slider{
	{"water", "Water", "Land", "Little water", "Archipelago", 45, "Land/water ratio of the map"},
	{"ruggedness", "Ruggedness", "Land", "Smooth", "Rugged", 50, "Height noise on the land (slopes are always capped so building stays possible)"},
	{"land_shape", "Land shape", "Free layout", "Mirrored (exact)", "Free", 100, "2 and 3 players on the Free continent: Free = every player gets his own land, start position, mountains and resources, balanced by what each can reach (see the access table); Mirrored (exact) = every player's land is an exact copy of the others'"},
	{"start_dist", "Start distance", "Free layout", "Close", "Far", 100, "Free land: how far apart the start positions are by land. Far (default) puts them near the opposite ends of the land (60+ nodes on 125x125), close about 30 nodes; the exact spot is still drawn from the best candidates"},
	{"res_variety", "Resource variety between players", "Free layout", "Similar", "Very different", 50, "Free land: how different the players' resource mixes may be. The value of what each player can use may differ by 10 % (similar) to 22 % (very different); every player always reaches every ore type, stone, trees, animals or fish and the coast"},
	{"mountains", "Mountains", "Mountains & ore", "None", "Many", 50, "How many mountains each player has near him (0 = none, up to 10 per player; every player gets the same in the mirrored layouts). They do not merge: more mountains = more separate mountains"},
	{"mountain_size", "Mountain size", "Mountains & ore", "Small", "Huge", 50, "Size of each mountain: small = many little rock patches of 10-60 nodes (one ore each), huge = massifs of 350+ nodes with several ores"},
	{"ore", "Ore", "Mountains & ore", "Sparse", "Rich", 50, "Amount of coal, iron, gold and stone in the mountains"},
	{"ore_central", "Contested centre", "Mountains & ore", "None", "All gold in the middle", 0, "Moves the gold to a central mountain that is equally far from every player (Gold Rush)"},
	{"stones", "Rocks (stone deposits)", "Resources", "None", "Many", 40, "Rocks you can carve into stone, in groups around the map: every player gets the same rocks near the start (at least 10 unless None) plus more groups farther out, mostly beside mountains"},
	{"animals", "Animals (hunting)", "Resources", "None", "Many", 50, "Deer and rabbits to hunt for meat, in small groups beside the forests: every player gets the same animals near the start (at least 6 unless None) plus more farther out"},
	{"fish", "Fish", "Resources", "Little", "A lot", 50, "Fish along the coasts"},
	{"trees", "Trees", "Forests", "Bare", "Dense", 50, "Forest cover"},
	{"forest_clumping", "Forest clumping", "Forests", "Even carpet", "Groves and clearings", 60, "Carpet or separate groves"},
	{"tree_barrier", "Forest barrier", "Forests", "None", "Thick", 0, "Dense forest ring around every start that must be cleared (In the Woods)"},
	{"doodads", "Decoration", "Decoration", "None", "Lots", 50, "Grass, flowers and mushrooms (no effect on gameplay)"},
	{"start_clear", "Start clearing", "Fairness", "Tight", "Roomy", 50, "Tree-free radius around each start (8-14 nodes)"},
	{"ore_mixing", "Ore mixing", "Mountains & ore", "Pure patches", "Mixed", 0, "How the ore lies inside a mountain: coherent patches of one ore (0, like the original maps) or every spot a random ore (100)"},
	{"ore_variety", "Resource variety", "Fairness", "Mirrored", "Shuffled slots", 0, "Every player gets the same land, the same mountains and the same totals of ore, but the ore types of the patches inside each mountain are rotated between players (and the tree/stone species are shuffled)"},
	{"coast", "Coast roughness", "Shape", "Smooth", "Ragged", 50, "How irregular the coastline is (bays, peninsulas); layouts other than the round island"},
	{"channels", "Channel width", "Shape", "Narrow", "Wide", 40, "Width of the rivers between the players (River land)"},
	{"fords", "Fords & causeways", "Shape", "Few, narrow", "Many, wide", 40, "Land bridges across the channels / between the islands (there is always at least one between neighbours)"},
	{"lakes", "Lakes", "Shape", "None", "Big", 50, "Size of the central lake and number of ponds (Lake district)"},
	{"islands", "Islands", "Shape", "Few", "Many", 50, "Size of the home islands and number of islets (Archipelago); number of neutral islands (Seafaring)"},
	{"island_size", "Island size", "Seafaring", "Small", "Large", 50, "Size of the neutral islands (Seafaring)"},
	{"sea_width", "Sea width", "Seafaring", "Narrow", "Wide", 50, "Water between the lands: 6-14 nodes of open sea between any two land masses (Seafaring)"},
	{"harbors", "Harbour spots", "Harbours", "None", "Many", 50, "Harbour spots (anchor pavements) on the coast of every large sea, in every layout: 1-3 near every start, the same for every player, plus a few more along the coast, and on every island that can carry resources. No tree, rock or animal within 8 nodes of a pad"},
	{"harbor_dist", "Harbour distance", "Harbours", "Near the start", "Far", 40, "How far from the start the home harbour spots are sought, 8-24 nodes (a map whose coast is farther gets its nearest coast)"},
}

// LayoutInfo describes a layout for the UI: which shape sliders it uses.
type LayoutInfo struct {
	Key     string   `json:"key"`
	Label   string   `json:"label"`
	Help    string   `json:"help"`
	Sliders []string `json:"sliders"`
}

// Layouts lists the shape generators (docs/layout-design.md). "classic" is the original round island and stays bit-exact.
var Layouts = []LayoutInfo{
	{"ragged", "Ragged continent", "One big landmass with an irregular coast, bays and peninsulas. For 2 and 3 players this is the Free layout (Land shape slider): asymmetric land and free start positions", []string{"coast", "land_shape", "start_dist", "res_variety"}},
	{"river", "River land", "Rivers between the players with fords; players start on separate banks", []string{"coast", "channels", "fords"}},
	{"archipelago", "Archipelago", "A home island for every player, a central island and causeways", []string{"islands", "fords"}},
	{"seafaring", "Seafaring", "One shared land plus neutral islands across a deep sea; harbour spots and ships are the way there (2 players from size 121, 4 players from 201)", []string{"islands", "island_size", "sea_width", "fords"}},
	{"lakes", "Lake district", "A central lake and ponds, players live on the shores", []string{"coast", "lakes"}},
	{"walls", "Mountain borders", "Mountain ranges between the players with passes", []string{"coast", "fords"}},
	{"classic", "Round island", "The original compact island", nil},
}

func validLayout(k string) bool {
	for _, l := range Layouts {
		if l.Key == k {
			return true
		}
	}
	return false
}

// PresetInfo describes a preset: slider overrides only (presets are data).
type PresetInfo struct {
	Key     string         `json:"key"`
	Label   string         `json:"label"`
	Help    string         `json:"help"`
	Sliders map[string]int `json:"sliders"`
}

// Presets is the ordered preset list.
var Presets = []PresetInfo{
	{"free", "Free", "Defaults; adjust everything yourself", map[string]int{}},
	{"islands", "Islands", "Water between land masses, a few mountains", map[string]int{"water": 75, "mountains": 45, "fish": 60}},
	{"continent", "Continent", "One big landmass", map[string]int{"water": 20, "mountains": 60, "fish": 40}},
	{"highlands", "Highlands", "Many large mountains", map[string]int{"water": 35, "mountains": 85, "mountain_size": 70, "ruggedness": 70, "trees": 40}},
	{"gold_rush", "Gold Rush", "All gold sits in a central mountain, equally far from every player", map[string]int{"water": 35, "mountains": 45, "ore": 55, "ore_central": 100, "trees": 45}},
	{"in_the_woods", "In the Woods", "Massive forest: clear your way before you can build", map[string]int{"water": 25, "mountains": 40, "trees": 100, "forest_clumping": 15, "tree_barrier": 100, "start_clear": 15, "doodads": 40, "stones": 30}},
}

// MinSize is the smallest map size per player count (rotational layouts need room for the starts).
var MinSize = map[int]int{2: 81, 3: 101, 4: 81, 5: 125, 6: 125}

// Family is a terrain type (docs/rules/climate-families.md).
type Family struct {
	Key, Label                string
	Experimental              bool
	Sea, Sand                 uint32
	Meadow, RockLow, RockHigh []uint32
	Snow                      uint32
	Trees                     [3][]uint32
	Stones                    []uint32
	Doodads                   bool
}

var medStones = []uint32{0x1DAB7FD0, 0x1DAB7FD1, 0x1DAB7FD2, 0x1DAB7FD3, 0x1DAB7FD4, 0x1DAB7FD5}
var stdStones = []uint32{0x9F1BD60E, 0x5BB1115E, 0x21EF5BEE, 0x1946CD8E, 0x5D936A9E, 0xE42BA2FE}

// Families lists the terrain types; only "standard" is verified in the game.
var Families = []Family{
	{Key: "standard", Label: "Standard (summer)", Sea: 0xBABEB00B, Sand: 0xBADEB00D,
		Meadow:  []uint32{0xBFE4E8E3, 0x4545FAC5, 0x4545FAC4, 0x4545FAC2, 0x4545FAC6, 0x4545FAC1, 0x4545FAC3, 0x4545FAC7},
		RockLow: []uint32{0xCAFECAFF, 0xCAFECB02}, RockHigh: []uint32{0xDEADBEEF, 0xD00FAFFE, 0xCAFECAFE, 0xDEADBEEF}, Snow: 0x0FADE0FF,
		Trees:  [3][]uint32{{0x732D0E73, 0x732D0E73, 0xE6CF0E73}, {0x119F47B3, 0x119F47B3, 0xE6CF21D3, 0xADEF44C3}, {0x7E99CE73, 0x063287B3, 0x489CCB83, 0x119F47B3}},
		Stones: stdStones, Doodads: true},
	{Key: "mediterran", Label: "Mediterranean (experimental)", Experimental: true, Sea: 0xFA1CA590, Sand: 0xBADEB010,
		Meadow:  []uint32{0xFA1CA560, 0xFA1CA561, 0xFA1CA562, 0xFA1CA563},
		RockLow: []uint32{0xFA1CA581, 0xFA1CA582}, RockHigh: []uint32{0xFA1CA583, 0xFA1CA584, 0xFA1CA585, 0xFA1CA586}, Snow: 0xFA1CA589,
		Trees: [3][]uint32{{0xE7CF1E74, 0xE8CF2E75}, {0xE8CF2E76, 0xE8CF2E77}, {0xE8CF2E78, 0xE7CF1E74}}, Stones: medStones},
	{Key: "desert", Label: "Desert (experimental)", Experimental: true, Sea: 0xFA1CA590, Sand: 0xBADEB00F,
		Meadow:  []uint32{0x4545FAC9, 0x4545FAC9, 0xFA1CA560},
		RockLow: []uint32{0xFA1CA581, 0xFA1CA582}, RockHigh: []uint32{0xFA1CA583, 0xFA1CA584, 0xFA1CA585, 0xFA1CA586}, Snow: 0xFA1CA589,
		Trees: [3][]uint32{{0xE8CF2E78}, {0xE7CF1E74}, {0xE8CF2E77}}, Stones: medStones},
	{Key: "lava", Label: "Lava (experimental)", Experimental: true, Sea: 0xBABEB00B, Sand: 0xF1CABB70,
		Meadow:  []uint32{0xF67ADB70, 0xF67ADB70},
		RockLow: []uint32{0xDECADE04, 0xDECADE05}, RockHigh: []uint32{0xDECADE06, 0xDECADE06}, Snow: 0xDECADE03,
		Trees: [3][]uint32{{0xE8CF2E79, 0xE8CF2E7A}, {0xE8CF2E7B}, {0x119F47B3}}, Stones: stdStones},
}

func family(key string) *Family {
	for i := range Families {
		if Families[i].Key == key {
			return &Families[i]
		}
	}
	return nil
}

// Resolve completes a config: defaults < preset < explicit sliders; clamps and validates.
func Resolve(in Config) (Config, error) {
	c := in
	if c.Size == 0 {
		c.Size = 125
	}
	if c.Players == 0 {
		c.Players = 2
	}
	if c.Terrain == "" {
		c.Terrain = "standard"
	}
	if c.Layout == "" {
		c.Layout = "classic"
	}
	if !validLayout(c.Layout) {
		return c, fmt.Errorf("unknown layout %q", c.Layout)
	}
	if c.Preset == "" {
		c.Preset = "islands"
	}
	if family(c.Terrain) == nil {
		return c, fmt.Errorf("unknown terrain %q", c.Terrain)
	}
	if c.Players < 2 || c.Players > 6 {
		return c, fmt.Errorf("players must be 2 to 6")
	}
	if m := MinSize[c.Players]; c.Size < m {
		return c, fmt.Errorf("%d players need a size of at least %d", c.Players, m)
	}
	if c.Size < 81 || c.Size > 255 || c.Size%2 == 0 {
		return c, fmt.Errorf("size must be odd, 81..255")
	}
	if c.Layout == "seafaring" {
		m, ok := SeaMinSize[c.Players]
		if !ok {
			return c, fmt.Errorf("seafaring is available for 2 and 4 players")
		}
		if c.Size < m {
			return c, fmt.Errorf("seafaring with %d players needs a size of at least %d (room for the sea between the lands)", c.Players, m)
		}
	}
	for k := range c.Rolls {
		if _, ok := RollGroups[k]; !ok {
			return c, fmt.Errorf("unknown roll group %q", k)
		}
	}
	if len(c.Rolls) > 0 {
		nr := map[string]uint32{}
		for k, v := range c.Rolls {
			if v != 0 {
				nr[k] = v
			}
		}
		c.Rolls = nr
		if len(nr) == 0 {
			c.Rolls = nil
		}
	}
	var pre *PresetInfo
	for i := range Presets {
		if Presets[i].Key == c.Preset {
			pre = &Presets[i]
		}
	}
	if pre == nil {
		return c, fmt.Errorf("unknown preset %q", c.Preset)
	}
	sl := map[string]int{}
	for _, s := range Sliders {
		sl[s.Key] = s.Default
	}
	for k, v := range pre.Sliders {
		sl[k] = v
	}
	for k, v := range in.Sliders {
		if _, ok := sl[k]; !ok {
			return c, fmt.Errorf("unknown slider %q", k)
		}
		sl[k] = v
	}
	for k, v := range sl {
		sl[k] = max(0, min(100, v))
	}
	c.Sliders = sl
	if c.Name == "" {
		if c.Layout == "classic" {
			c.Name = fmt.Sprintf("s2gen_%s_%d", c.Preset, c.Seed)
		} else {
			c.Name = fmt.Sprintf("s2gen_%s_%s_%d", c.Layout, c.Preset, c.Seed)
		}
	}
	return c, nil
}

// SliderKeys returns the keys in a stable order.
func SliderKeys() []string {
	k := make([]string, 0, len(Sliders))
	for _, s := range Sliders {
		k = append(k, s.Key)
	}
	sort.Strings(k)
	return k
}
