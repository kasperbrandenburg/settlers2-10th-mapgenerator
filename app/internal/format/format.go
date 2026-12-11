// Package format builds the 10th Anniversary .s2m payload and the preview .bmp from constants and layers (no game file needed).
// Byte-exact port of tools/s2m_format.py.
package format

import (
	"encoding/binary"
	"math"
)

var emptyAnimals = func() []byte {
	b := []byte{0, 0, 0, 0, 0, 0, 0, 0, 0x85, 0xbf, 0xbf, 0x79, 0x17, 0, 0, 0, 0, 0, 0, 0, 0x10, 0, 0, 0}
	return append(b, make([]byte, 20)...)
}()

const uid0 = 1000

// Animal is a standard 244-byte animal record (verified on 3157 shipped records, docs/rules/animals.md).
type Animal struct {
	Type   uint32
	X, Y   int
	Random int
}

var animalTrailer = func() []byte { // respawn data as in shipped maps with animals
	b := []byte{0, 0, 0, 0, 0x85, 0xbf, 0xbf, 0x79, 0x17, 0, 0, 0, 1, 0, 0, 0, 0, 0, 0, 0, 0x10, 0, 0, 0}
	return append(b, make([]byte, 16)...)
}()

func animalRecord(o *buf, a Animal, uid uint64) {
	w := [61]uint32{a.Type, 2, 0x6A528AE4, 0x10, 0, 0xC5FD2DDD, 0xE, uint32(uid), uint32(uid >> 32), 0, 0, 0x5449FEA2, 0xD, uint32(a.X), uint32(a.Y), 1, 0x0D5B6777, 0xD, 0, 0x1B70E493, 0xE, 1,
		0x9CBA071B, 0x12, 0, 0, 0x5449FEA2, 0xD, uint32(a.X), uint32(a.Y), 0, 0x705402AE, 0xD, 0, 0x5449FEA2, 0xD, uint32(a.X), uint32(a.Y), 0, 0x5449FEA2, 0xD, uint32(a.X), uint32(a.Y), 0,
		0x5449FEA2, 0xD, 0xFFFFFFFF, 0xFFFFFFFF, 0, 0x08708CF6, 0x15, 0xBF800000, 0, 0, 0, uint32(a.Random), 0, 0xC5FD2DDD, 0xE, 0xFFFFFFFF, 0xFFFFFFFF}
	for _, v := range w {
		o.u32(v)
	}
}

// Continent is one continent record.
type Continent struct {
	ID     int
	Water  bool
	Tiles  int
	Region [4]int
	Adj    []int
	Pos    [][2]int // harbour positions (the nodes of the harbour spots on this land continent)
}

// Deposit is a tree/stone record: type id, node and fine jitter.
type Deposit struct {
	Type uint32
	X, Y int
	JX   int
}

// Doodad is a non-blocking ground doodad.
type Doodad struct {
	Type   uint32
	X, Y   int
	JX, JY int
}

type buf struct{ b []byte }

func (o *buf) u32(v uint32)    { o.b = binary.LittleEndian.AppendUint32(o.b, v) }
func (o *buf) u64(v uint64)    { o.b = binary.LittleEndian.AppendUint64(o.b, v) }
func (o *buf) raw(v []byte)    { o.b = append(o.b, v...) }
func (o *buf) i32(v int32)     { o.b = binary.LittleEndian.AppendUint32(o.b, uint32(v)) }
func fine(x, y int) (int, int) { return 4*x + 2*(y&1), 4 * y }

// Layers is everything BuildPayload needs.
type Layers struct {
	W, H     int
	Starts   [][2]int
	Name     string
	GUID     [16]byte
	Elev     []int32
	Pat      []uint32
	Grid     []uint32
	Res      map[int]uint32
	IDs      []uint32
	Recs     []Continent
	Deposits []Deposit
	Doodads  []Doodad
	Animals  []Animal
}

// BuildPayload returns the decoded payload (the container encoder pads it).
func BuildPayload(l *Layers) []byte {
	w, h := l.W, l.H
	n, ew := w*h, 4*w+1
	o := &buf{b: make([]byte, 0, 4*ew*ew+64*n)}
	o.raw(consts["head"])
	o.u32(uint32(len(l.Starts)))
	for _, s := range l.Starts {
		o.raw(consts["rec_hdr"])
		o.u32(uint32(s[0]))
		o.u32(uint32(s[1]))
	}
	o.u32(uint32(len(l.Name)))
	o.raw([]byte(l.Name))
	o.u32(uint32(w))
	o.u32(uint32(h))
	o.raw(consts["mid"])
	o.raw(l.GUID[:])
	logic := append([]byte{}, consts["logic"]...)
	binary.LittleEndian.PutUint64(logic[12:], uint64(uid0+len(l.Deposits)+1+len(l.Doodads)+1+len(l.Animals)))
	o.raw(logic)
	eh := append([]byte{}, consts["elev_head"]...)
	binary.LittleEndian.PutUint32(eh[16:], uint32(w))
	binary.LittleEndian.PutUint32(eh[20:], uint32(h))
	o.raw(eh)
	o.u32(uint32(ew))
	o.u32(uint32(ew))
	for _, v := range l.Elev {
		o.i32(v)
	}
	o.raw(consts["patterns_head"])
	o.u32(uint32(n))
	for _, v := range l.Pat {
		o.u32(v)
	}
	o.raw(consts["gridstates_head"])
	o.u32(uint32(n))
	for _, v := range l.Grid {
		o.u32(v)
	}
	o.raw(consts["resources_head"])
	o.u32(uint32(w))
	o.u32(uint32(h))
	for i := 0; i < n; i++ {
		if g, ok := l.Res[i]; ok {
			o.u32(7)
			o.u32(g)
		} else {
			o.u32(0)
			o.u32(0xFFFFFFFF)
		}
	}
	o.raw(consts["territory_head"])
	o.u32(uint32(w))
	o.u32(uint32(h))
	for i := 0; i < 4*n; i++ {
		o.b = append(o.b, 0xff)
	}
	xh := append([]byte{}, consts["exploration_head"]...)
	xh[0] = 1
	o.raw(xh)
	o.u32(uint32(w))
	o.u32(uint32(h))
	o.raw(make([]byte, 32*n))
	o.raw(consts["cont_head"])
	o.u32(uint32(w))
	o.u32(uint32(h))
	for _, v := range l.IDs {
		o.u32(v)
	}
	o.u32(uint32(len(l.Recs)))
	totalLand := 0
	for _, r := range l.Recs {
		o.raw(consts["cont_rec_hdr"])
		o.u32(uint32(r.Tiles))
		if r.Water {
			o.u32(1)
		} else {
			o.u32(0)
		}
		o.u32(uint32(r.ID))
		for _, v := range r.Region {
			o.u32(uint32(v))
		}
		o.u32(uint32(len(r.Pos)))
		for _, p := range r.Pos {
			o.u32(0)
			o.u32(1414135458)
			o.u32(13)
			o.u32(uint32(p[0]))
			o.u32(uint32(p[1]))
		}
		o.u32(uint32(len(r.Adj)))
		for _, a := range r.Adj {
			o.u32(uint32(a))
		}
		if !r.Water {
			totalLand += r.Tiles
		}
	}
	o.u32(uint32(totalLand))
	o.raw(consts["dep_head"])
	o.u32(uint32(len(l.Deposits)))
	for k, d := range l.Deposits {
		fx, fy := fine(d.X, d.Y)
		o.u32(d.Type)
		o.raw(consts["dep_deposit"])
		o.raw(consts["dep_uid"])
		o.u64(uint64(uid0 + k))
		o.raw(consts["dep_pcur"])
		o.u32(uint32(d.X))
		o.u32(uint32(d.Y))
		o.raw(consts["dep_uid"])
		o.u64(0xFFFFFFFFFFFFFFFF)
		o.raw(consts["dep_ecur"])
		o.u32(uint32(fx + d.JX))
		o.u32(uint32(fy))
		o.u32(math.Float32bits(1.0))
		o.u32(0)
		o.u32(0xFFFFFFFF)
	}
	if len(l.Animals) == 0 {
		o.raw(emptyAnimals)
	} else {
		o.u32(uint32(len(l.Animals)))
		ab := uid0 + len(l.Deposits) + 1 + len(l.Doodads) + 1
		for k, a := range l.Animals {
			animalRecord(o, a, uint64(ab+k))
		}
		o.raw(animalTrailer)
	}
	o.raw(consts["doodad_head"])
	o.u32(uint32(len(l.Doodads)))
	base := uid0 + len(l.Deposits) + 1
	for k, d := range l.Doodads {
		r := append([]byte{}, consts["doodad_rec"]...)
		binary.LittleEndian.PutUint32(r[0:], d.Type)
		binary.LittleEndian.PutUint64(r[28:], uint64(base+k))
		fx, fy := fine(d.X, d.Y)
		binary.LittleEndian.PutUint32(r[48:], uint32(fx+d.JX))
		binary.LittleEndian.PutUint32(r[52:], uint32(fy+d.JY))
		o.raw(r)
	}
	o.raw(make([]byte, 8))
	o.raw(consts["ambient_head"])
	o.raw(make([]byte, 4))
	return o.b
}

// BuildBMP writes the 128x128 preview; pixels are (b,g,r) in row order (row 0 = map row 0, y up), alpha 0xFF.
func BuildBMP(px [][3]byte) []byte {
	o := append([]byte{}, consts["bmp_header"]...)
	for _, p := range px {
		o = append(o, p[0], p[1], p[2], 0xFF)
	}
	return append(o, consts["bmp_tail"]...)
}
