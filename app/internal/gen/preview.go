package gen

import "s2mapgen/internal/format"

// Preview thumbnail renderer: byte-exact port of tools/s2m_preview.py (palette, depth-shaded water, relief, object tints, bilinear + nearest mix, dots).

var previewPal = map[uint32][3]int{
	0x4545FAC1: {139, 139, 44},
	0x4545FAC2: {177, 145, 80},
	0x4545FAC3: {139, 141, 55},
	0x4545FAC4: {115, 99, 45},
	0x4545FAC5: {116, 113, 37},
	0x4545FAC6: {100, 106, 13},
	0x4545FAC7: {130, 128, 45},
	0xBFE4E8E3: {137, 143, 40},
	0xBADEB00D: {222, 192, 158},
	0xD00FAFFE: {134, 119, 93},
	0xCAFECAFE: {137, 120, 92},
	0xCAFECB02: {143, 124, 96},
	0xCAFECAFF: {151, 129, 96},
	0xDEADBEEF: {141, 124, 94},
	0x0FADE0FF: {205, 213, 229},
}

var previewClass = map[string][3]int{
	"Meadow":      {128, 126, 42},
	"Earth":       {150, 123, 66},
	"Stoneground": {130, 115, 80},
	"Harbor":      {172, 160, 150},
	"Rock":        {150, 131, 100},
	"Snow":        {219, 229, 239},
	"Sand":        {222, 192, 158},
	"Swamp":       {92, 100, 58},
	"Lava":        {112, 52, 32},
	"Seaground":   {110, 150, 170},
}

var previewWater = []struct {
	d int
	c [3]int
}{
	{0, [3]int{95, 118, 114}},
	{1000, [3]int{78, 110, 120}},
	{2000, [3]int{70, 107, 127}},
	{3000, [3]int{60, 102, 126}},
	{4500, [3]int{51, 96, 124}},
	{6000, [3]int{46, 92, 122}},
	{9000, [3]int{44, 88, 118}},
}

var previewTint = map[int][3]int{5: {6, 9, -3}}
var previewTree = map[int][3]int{1: {100, 122, 34}, 2: {112, 120, 38}, 3: {146, 138, 100}}
var previewDot = map[int][3]int{1: {30, 44, 12}, 2: {44, 50, 16}}

// tree species groups: 1 fir, 2 broadleaf (default), 3 birch
var previewTreeGroup = map[uint32]int{0x732D0E73: 1, 0xE6CF0E73: 1, 0x7E99CE73: 3, 0x063287B3: 3, 0x489CCB83: 3}

func waterRGB(d int) [3]int {
	if d <= 0 {
		return previewWater[0].c
	}
	for k := 0; k+1 < len(previewWater); k++ {
		a, b := previewWater[k], previewWater[k+1]
		if d < b.d {
			var c [3]int
			for j := 0; j < 3; j++ {
				c[j] = a.c[j] + fdiv((b.c[j]-a.c[j])*(d-a.d), b.d-a.d)
			}
			return c
		}
	}
	return previewWater[len(previewWater)-1].c
}

func previewNoise(px, py int) int {
	h := uint32(px)*0x9E3779B1 + uint32(py)*0x85EBCA6B + 0xC2B2AE35
	h ^= h >> 15
	h *= 0x2C1B3C6D
	h ^= h >> 12
	return int(h&7) - 3
}

func clampi(v, lo, hi int) int {
	if v < lo {
		return lo
	}
	if v > hi {
		return hi
	}
	return v
}

// previewNodeColours: per node colour (may leave 0..255 before the final clamp) and the tree flags.
func (r *Result) previewNodeColours(withTrees bool) ([][3]int, []int) {
	g := r.G
	W := g.W
	tint := make([]int, g.N)
	for i, t := range r.Trees {
		if grp, ok := previewTreeGroup[t]; ok {
			tint[i] = grp
		} else {
			tint[i] = 2
		}
	}
	for _, d := range r.Doodads {
		if tint[d.Node] == 0 {
			tint[d.Node] = 5
		}
	}
	cols := make([][3]int, g.N)
	trees := make([]int, g.N)
	for y := 0; y < W; y++ {
		for x := 0; x < W; x++ {
			i := y*W + x
			if tint[i] >= 1 && tint[i] <= 3 {
				trees[i] = tint[i]
			}
			if r.Water[i] {
				cols[i] = waterRGB(-nodeZ(r.Elev, g.EW, x, y))
				continue
			}
			c, ok := previewPal[r.Pat[i]]
			if !ok {
				if c, ok = previewClass[pclass(r.Pat[i])]; !ok {
					c = [3]int{128, 126, 42}
				}
			}
			nw := nodeZ(r.Elev, g.EW, max(0, x-1), min(W-1, y+1))
			se := nodeZ(r.Elev, g.EW, min(W-1, x+1), max(0, y-1))
			sh := clampi(fdiv(nw-se, 40), -12, 12)
			for k := 0; k < 3; k++ {
				c[k] += sh
			}
			if t := tint[i]; t != 0 {
				if tc, ok := previewTree[t]; ok {
					if !withTrees {
						cols[i] = c
						continue
					}
					for k := 0; k < 3; k++ {
						c[k] = fdiv(2*tc[k]+c[k]+1, 3)
					}
				} else {
					for k := 0; k < 3; k++ {
						c[k] += previewTint[t][k]
					}
				}
			}
			cols[i] = c
		}
	}
	return cols, trees
}

// PreviewPixels returns the 128x128 thumbnail in (b,g,r) order, row 0 = map row 0 (y up).
func (r *Result) PreviewPixels() [][3]byte {
	W := r.G.W
	cols, trees := r.previewNodeColours(true)
	s := 1
	if W > 160 {
		s = 2
	}
	U := 256 * s
	px := make([][3]byte, 0, 128*128)
	for py := 0; py < 128; py++ {
		for pxl := 0; pxl < 128; pxl++ {
			var acc [3]int
			near := -1
			for sj := 0; sj < s; sj++ {
				FY := (2*s*py+2*sj+1)*W - 128*s
				y0 := fdiv(FY, U)
				ay := FY - y0*U
				for si := 0; si < s; si++ {
					FX := (2*s*pxl+2*si+1)*W - 128*s
					x0 := fdiv(FX, U)
					ax := FX - x0*U
					if near < 0 {
						bx, by := 0, 0
						if 2*ax >= U {
							bx = 1
						}
						if 2*ay >= U {
							by = 1
						}
						near = clampi(y0+by, 0, W-1)*W + clampi(x0+bx, 0, W-1)
					}
					for dy := 0; dy < 2; dy++ {
						wy := U - ay
						if dy == 1 {
							wy = ay
						}
						yy := clampi(y0+dy, 0, W-1)
						for dx := 0; dx < 2; dx++ {
							wx := U - ax
							if dx == 1 {
								wx = ax
							}
							xx := clampi(x0+dx, 0, W-1)
							c := cols[yy*W+xx]
							wt := wx * wy
							acc[0] += c[0] * wt
							acc[1] += c[1] * wt
							acc[2] += c[2] * wt
						}
					}
				}
			}
			den := s * s * U * U
			n := previewNoise(pxl, py)
			nc := cols[near]
			var rgb [3]int
			for k := 0; k < 3; k++ {
				b := fdiv(acc[k]+den/2, den)
				rgb[k] = fdiv(b+nc[k]+1, 2)
			}
			if dc, ok := previewDot[trees[near]]; ok && previewNoise(pxl+7, py+3) >= 3 {
				rgb = dc
			}
			for k := 0; k < 3; k++ {
				rgb[k] = clampi(rgb[k]+n, 0, 255)
			}
			px = append(px, [3]byte{byte(rgb[2]), byte(rgb[1]), byte(rgb[0])})
		}
	}
	return px
}

// PreviewBase returns what the app's large preview draws at any resolution with the thumbnail's own algorithm: the node colours (palette, depth-shaded sea,
// relief, flowers; no trees, never ore, rocks, fish, animals or starts) as RGB bytes and the tree species per node (0 none, 1 fir, 2 broadleaf, 3 birch).
func (r *Result) PreviewBase() (rgb []byte, trees []byte) {
	cols, tr := r.previewNodeColours(false)
	rgb = make([]byte, 0, 3*len(cols))
	trees = make([]byte, len(cols))
	for i, c := range cols {
		rgb = append(rgb, byte(clampi(c[0], 0, 255)), byte(clampi(c[1], 0, 255)), byte(clampi(c[2], 0, 255)))
		trees[i] = byte(tr[i])
	}
	return rgb, trees
}

var _ = format.BuildBMP
