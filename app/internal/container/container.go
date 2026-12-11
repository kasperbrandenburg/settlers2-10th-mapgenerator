// Package container writes the encrypted/compressed .s2m container (magic 0x06091812, tag rc00): LZSS (ring 1024, write position 1008) under an
// XOR keystream. It is a byte-exact port of tools/s2m_container.py (decision 0011).
package container

import (
	"encoding/binary"
	"hash/crc32"
	"math/bits"
)

// Key is the fixed key of .s2m/.sav files.
var Key = []byte{0xc9, 0x59, 0x46, 0xca, 0xd9, 0xf0, 0x4f, 0x0a, 0xa1, 0x00, 0xaa, 0xb8, 0xcb, 0xe8, 0xdb, 0x6b}

const magic = 0x06091812

type minStd struct{ state int64 }

func newMinStd(seed uint32) *minStd {
	s := int64(seed & 0x7FFFFFFF)
	ones := bits.OnesCount64(uint64(s))
	for i := 5; i < 13-ones; i++ {
		s |= 1 << uint(17+i-2*i*(i&1))
	}
	for i := 5; i < ones-19; i++ {
		s &^= 1 << uint(17+i-2*i*(i&1))
	}
	if s == 0 {
		s = 1
	}
	return &minStd{s}
}

func (m *minStd) next() int64 {
	m.state = m.state * 16807 % 2147483647
	return m.state
}

func xorStream(key, data []byte) []byte {
	rng := newMinStd(crc32.ChecksumIEEE(key))
	n1 := int(rng.next()&0x7F) + 0x80
	f1 := make([]byte, n1)
	for i := range f1 {
		f1[i] = byte(rng.next() & 0xFF)
	}
	n2 := int(rng.next()&0xF) + 0x11
	f2 := make([]byte, n2)
	for i := range f2 {
		f2[i] = byte(rng.next() & 0xFF)
	}
	start := int(rng.next() % int64(len(data)))
	step := int(rng.next()&0x1FFF) + 0x2000
	out := make([]byte, len(data))
	for i, b := range data {
		v := b ^ f1[i%n1]
		if i >= start && (i-start)%step == 0 {
			v ^= f2[(int(key[i%16])^i)%n2]
		}
		out[i] = v
	}
	return out
}

func lzssEncode(data []byte) []byte {
	const window, maxChain = 1023, 16
	n := len(data)
	out := make([]byte, 0, n/2)
	head := make(map[uint32]int32)
	prev := make([]int32, n)
	flagsAt, flagBit := 0, 0
	put := func(literal bool, p ...byte) {
		if flagBit == 0 {
			flagsAt = len(out)
			out = append(out, 0)
			flagBit = 1
		}
		if literal {
			out[flagsAt] |= byte(flagBit)
		}
		out = append(out, p...)
		flagBit = (flagBit << 1) & 0xFF
	}
	index := func(pos int) {
		if pos+2 < n {
			k := uint32(data[pos])<<16 | uint32(data[pos+1])<<8 | uint32(data[pos+2])
			if h, ok := head[k]; ok {
				prev[pos] = h
			} else {
				prev[pos] = -1
			}
			head[k] = int32(pos)
		}
	}
	for i := 0; i < n; {
		bestLen, bestJ := 0, 0
		if i+2 < n {
			k := uint32(data[i])<<16 | uint32(data[i+1])<<8 | uint32(data[i+2])
			if h, ok := head[k]; ok {
				j := h
				for c := 0; c < maxChain && j >= 0; c++ {
					if i-int(j) > window {
						break
					}
					ln := 3
					for ln < 18 && i+ln < n && data[int(j)+ln] == data[i+ln] {
						ln++
					}
					if ln > bestLen {
						bestLen, bestJ = ln, int(j)
						if ln == 18 {
							break
						}
					}
					j = prev[j]
				}
			}
		}
		if bestLen >= 3 {
			rp := (1008 + bestJ) & 1023
			put(false, byte(rp&0xFF), byte(((rp>>4)&0x30)|(bestLen-3)))
			for k := 0; k < bestLen; k++ {
				index(i + k)
			}
			i += bestLen
		} else {
			put(true, data[i])
			index(i)
			i++
		}
	}
	return out
}

// Encode returns the container bytes for a payload (zero-padded to a multiple of 128).
func Encode(payload []byte) []byte {
	if r := len(payload) % 128; r != 0 {
		payload = append(append([]byte{}, payload...), make([]byte, 128-r)...)
	}
	body := xorStream(Key, lzssEncode(payload))
	h := make([]byte, 20)
	binary.LittleEndian.PutUint32(h[0:], magic)
	copy(h[4:], "rc00")
	binary.LittleEndian.PutUint32(h[8:], crc32.ChecksumIEEE(payload))
	binary.LittleEndian.PutUint32(h[12:], crc32.ChecksumIEEE(Key))
	binary.LittleEndian.PutUint32(h[16:], uint32(len(payload)))
	return append(h, body...)
}
