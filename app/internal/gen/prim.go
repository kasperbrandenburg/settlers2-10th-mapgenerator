// Package gen is the Go port of the deterministic oracle tools/s2m_gen5.py (decision 0011). Every operation is integer arithmetic and must
// reproduce the Python arrays exactly; Python's floor division is `fdiv` here wherever an operand can be negative.
package gen

import (
	"math"
	"sort"
)

const (
	seaLevel = -100
	// Algo is the algorithm id; golden hashes are per algo.
	Algo = "v12"
)

func fdiv(a, b int) int {
	q := a / b
	if (a%b != 0) && ((a < 0) != (b < 0)) {
		q--
	}
	return q
}

func isqrt(n int) int {
	r := int(math.Sqrt(float64(n)))
	for r*r > n {
		r--
	}
	for (r+1)*(r+1) <= n {
		r++
	}
	return r
}

func abs(a int) int {
	if a < 0 {
		return -a
	}
	return a
}

func mix64(z uint64) uint64 {
	z += 0x9E3779B97F4A7C15
	z = (z ^ (z >> 30)) * 0xBF58476D1CE4E5B9
	z = (z ^ (z >> 27)) * 0x94D049BB133111EB
	return z ^ (z >> 31)
}

func hsh(seed uint64, a, b int) uint64 {
	return mix64(mix64(seed^uint64(int64(a))) ^ (uint64(int64(b)) * 0x2545F4914F6CDD1D))
}

var stageIDs = map[string]uint64{"terrain": 1, "detail": 2, "blobs": 3, "patterns": 4, "ore": 5, "orenoise": 6, "fish": 7, "trees": 8, "treezone": 9,
	"treespecies": 10, "stones": 11, "doodads": 12, "doodadzone": 13, "jitter": 14, "guid": 15, "meadow": 16, "rock": 17, "stonezone": 18, "animals": 19, "isles": 20, "harbors": 21, "isleres": 22, "freeland": 23, "starts": 24, "balance": 25}

func stageSeed(seed uint32, stage string) uint64 {
	return mix64(uint64(seed)*0x100000001B3 + stageIDs[stage]*0x9E3779B1)
}

type rng struct{ s uint64 }

func (r *rng) next() uint64 {
	r.s += 0x9E3779B97F4A7C15
	z := r.s
	z = (z ^ (z >> 30)) * 0xBF58476D1CE4E5B9
	z = (z ^ (z >> 27)) * 0x94D049BB133111EB
	return z ^ (z >> 31)
}

func (r *rng) below(n int) int { return int(((r.next() >> 32) * uint64(n)) >> 32) }

func (r *rng) rangeInt(lo, hi int) int { return lo + r.below(hi-lo+1) }

func vnoise(seed uint64, x, y, cell int) int {
	xi, fx := x/cell, x%cell
	yi, fy := y/cell, y%cell
	tx, ty := fx*1024/cell, fy*1024/cell
	sx, sy := (tx*tx*(3072-2*tx))>>20, (ty*ty*(3072-2*ty))>>20
	a, b := int(hsh(seed, xi, yi)>>48), int(hsh(seed, xi+1, yi)>>48)
	c, d := int(hsh(seed, xi, yi+1)>>48), int(hsh(seed, xi+1, yi+1)>>48)
	top := a + (((b - a) * sx) >> 10)
	bot := c + (((d - c) * sx) >> 10)
	return top + (((bot - top) * sy) >> 10)
}

func fbm(seed uint64, x, y, cell int) int {
	c1, c2 := cell>>1, cell>>2
	if c1 < 1 {
		c1 = 1
	}
	if c2 < 1 {
		c2 = 1
	}
	return (4*vnoise(seed, x, y, cell) + 2*vnoise(seed+101, x, y, c1) + vnoise(seed+202, x, y, c2)) / 7
}

func fineOf(x, y int) (int, int) { return 4*x + 2*(y&1), 4 * y }

type pt struct{ x, y int }

func neighbours(x, y, w, h int) []pt {
	o := y & 1
	cand := [6]pt{{x + 1, y}, {x - 1, y}, {x + o, y - 1}, {x - 1 + o, y - 1}, {x + o, y + 1}, {x - 1 + o, y + 1}}
	out := make([]pt, 0, 6)
	for _, p := range cand {
		if p.x >= 0 && p.x < w && p.y >= 0 && p.y < h {
			out = append(out, p)
		}
	}
	return out
}

func hexDist(ax, ay, bx, by int) int {
	fax, fay := fineOf(ax, ay)
	fbx, fby := fineOf(bx, by)
	dy := abs(fay-fby) / 4
	dx := abs(fax-fbx) - 2*dy
	if dx < 0 {
		dx = 0
	}
	return dy + dx/4
}

func sortPts(p []pt) {
	sort.Slice(p, func(i, j int) bool {
		if p[i].y != p[j].y {
			return p[i].y < p[j].y
		}
		return p[i].x < p[j].x
	})
}

func uniq(p []pt) []pt {
	out := p[:0]
	for i, v := range p {
		if i == 0 || v != p[i-1] {
			out = append(out, v)
		}
	}
	return out
}
