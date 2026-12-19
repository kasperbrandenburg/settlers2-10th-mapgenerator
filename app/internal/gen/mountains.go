package gen

// Mountain sliders (algorithm v12, docs/rules/mountains.md); mirrors the "mountain sliders" block of tools/s2m_gen5.py.

const (
	mtCap   = 2400 // the base terrain never reaches rock height by itself (rock starts at 3600): without a mountain there is no rock
	isleHgt = 5200 // height of the mountain on a neutral island
)

// capBase is the soft cap of the base terrain (land value + detail) below the rock height: only a mountain makes rock.
func capBase(h int) int {
	if h <= mtCap {
		return h
	}
	return mtCap + (h-mtCap)/8
}

// mtChains is the number of mountain chains per start (Mountains slider, 0-10).
// boost (percent) is for the makers whose spacing rules reject many chains.
func mtChains(sl map[string]int, r *rng, boost int) int {
	return (sl["mountains"]*10*boost/100 + r.below(100)) / 100
}

// Calibration against v11: the base terrain used to make rock by itself, so the main land keeps its mountain area by a larger default hump and chain count (percent).
const freeMtBoost = 160

func freeMtRad(sl map[string]int) int { return 140 + 20*sl["mountain_size"]/100 }

// mtRad10 is the hump radius in tenths of a node (Mountain size slider): single-hump rock regions of about 10 nodes (size 0) to 350 nodes (size 100).
func mtRad10(sl map[string]int, r *rng) int {
	return r.rangeInt(30+sl["mountain_size"]*45/100, 50+sl["mountain_size"]*80/100) * (100 + 30*sl["mountain_size"]/100) / 100
}

func mtStep(rad10 int) int { return max(3, rad10/6) }

// mtSep is the smallest distance (nodes) between two mountain chains: their humps do not merge into one region.
func mtSep(r1, r2 int) int { return (r1+r2)/10 + 4 }

// islandMountain is the hump radius (tenths of a node) of the mountain of a neutral island of radius irad: about 15 % of the island, never below a 20-node rock patch.
func islandMountain(irad int) int { return (irad/2 + 5) * 5 }
