#!/usr/bin/env python3
"""Read-only decoder for the container of Settlers II 10th Anniversary (`rc00`) .s2m / .sav files.

Container layout, key derivation and LZSS variant follow the MIT-licensed Rust crate
https://github.com/S2-modders/S2-10th-Anniversary-decrypter (Copyright its authors). This is an independent
Python re-implementation; the one detail that differs from a textbook LZSS (initial ring write position 1008) was found
by brute force against the file CRC and is therefore verified on real game maps.

Usage: python3 tools/s2m_container.py map.s2m [decoded.bin]
       python3 tools/s2m_container.py --selftest map.s2m      (decode -> encode -> decode must reproduce the payload)
Never modifies the input. Do not commit decoded game data.

`encode()` writes the same container from a payload. Its compressor is our own (the game's exact compressor is unknown), so the
produced file is a *valid* container but not byte-identical to what the editor writes; the payload inside is identical.
Editor-written payloads are zero-padded to a multiple of 128 bytes; `encode()` does the same by default.
"""
import struct
import sys
import uuid
import zlib

KEY = uuid.UUID("c95946ca-d9f0-4f0a-a100-aab8cbe8db6b").bytes  # fixed key for .s2m/.sav of game tag "rc00"
MAGIC = 0x06091812


class _MinStd:
    """Lehmer generator, multiplier 16807, modulus 2^31-1, with the seed massaging of the reference code."""

    def __init__(self, seed):
        seed &= 0x7FFFFFFF
        ones = bin(seed).count("1")
        for i in range(5, 13 - ones):
            seed |= 1 << (17 + i - 2 * i * (i & 1))
        for i in range(5, ones - 19):
            seed &= ~(1 << (17 + i - 2 * i * (i & 1)))
        self.state = seed or 1

    def next(self):
        self.state = self.state * 16807 % 2147483647
        return self.state


def _unxor(key, data):
    rng = _MinStd(zlib.crc32(key))
    n1 = (rng.next() & 0x7F) + 0x80
    f1 = [rng.next() & 0xFF for _ in range(n1)]
    n2 = (rng.next() & 0xF) + 0x11
    f2 = [rng.next() & 0xFF for _ in range(n2)]
    start = rng.next() % len(data)
    step = (rng.next() & 0x1FFF) + 0x2000
    out = bytearray(len(data))
    for i, b in enumerate(data):
        v = b ^ f1[i % n1]
        if i >= start and (i - start) % step == 0:
            v ^= f2[(key[i % 16] ^ i) % n2]
        out[i] = v
    return bytes(out)


def _lzss(src, ring_start=1008):
    ring = bytearray(b" " * 1024)
    r, out, i, n, mode = ring_start, bytearray(), 0, len(src), 0
    while i < n:
        if not mode & 0x100:
            mode = src[i] | 0xFF00
            i += 1
            if i >= n:
                break
        if mode & 1:
            c = src[i]
            i += 1
            out.append(c)
            ring[r] = c
            r = (r + 1) & 1023
        else:
            if i + 1 >= n:
                break
            a, b = src[i], src[i + 1]
            i += 2
            p = a | ((b & 0x30) << 4)
            for k in range(3 + (b & 0xF)):
                c = ring[(p + k) & 1023]
                out.append(c)
                ring[r] = c
                r = (r + 1) & 1023
        mode >>= 1
    return bytes(out)


def _lzss_encode(data, window=1023, max_chain=16, compress=True):
    """Greedy LZSS matching the decoder's ring semantics (ring starts at write position 1008, 3..18 byte matches)."""
    out = bytearray()
    n = len(data)
    chains = {}
    i = 0
    flags_at, flag_bit = None, 0

    def put_token(is_literal, payload):
        nonlocal flags_at, flag_bit
        if flag_bit == 0:
            flags_at = len(out)
            out.append(0)
            flag_bit = 1
        if is_literal:
            out[flags_at] |= flag_bit
        out.extend(payload)
        flag_bit = (flag_bit << 1) & 0xFF

    def index(pos):
        if pos + 2 < n:
            chains.setdefault(data[pos:pos + 3], []).append(pos)

    while i < n:
        best_len, best_j = 0, 0
        if compress and i + 2 < n:
            cand = chains.get(data[i:i + 3])
            if cand:
                for j in reversed(cand[-max_chain:]):
                    if i - j > window:
                        break
                    ln = 3
                    while ln < 18 and i + ln < n and data[j + ln] == data[i + ln]:
                        ln += 1
                    if ln > best_len:
                        best_len, best_j = ln, j
                        if ln == 18:
                            break
        if best_len >= 3:
            ring_pos = (1008 + best_j) & 1023
            put_token(False, bytes((ring_pos & 0xFF, ((ring_pos >> 4) & 0x30) | (best_len - 3))))
            for k in range(best_len):
                index(i + k)
            i += best_len
        else:
            put_token(True, bytes((data[i],)))
            index(i)
            i += 1
    return bytes(out)


def encode(payload, pad_to=128, compress=True, key=KEY):
    """Return the bytes of a container (game tag rc00) holding `payload` (zero-padded to a multiple of pad_to).
    `key` is KEY for .s2m/.sav, or key_for("name.lua") for other game assets (e.g. a map script)."""
    payload = bytes(payload)
    if pad_to and len(payload) % pad_to:
        payload += b"\0" * (pad_to - len(payload) % pad_to)
    body = _unxor(key, _lzss_encode(payload, compress=compress))
    return struct.pack("<I4sIII", MAGIC, b"rc00", zlib.crc32(payload), zlib.crc32(key), len(payload)) + body


def key_for(path):
    """Key of a game file: `.s2m`/`.sav` use the fixed key; every other asset (lua, cfg, ...) uses it XORed with a stream seeded by the
    lower-cased file name (as in the MIT decrypter's make_key). The file name must be the game's own (e.g. `campaign01.lua`)."""
    import os
    name = os.path.basename(path).lower()
    if name.endswith((".s2m", ".sav")):
        return KEY
    rng = _MinStd(zlib.crc32(name.encode("cp1252")))
    return bytes(b ^ (rng.next() & 0xFF) for b in KEY)


def decode(path):
    """Return (header dict, decoded payload bytes)."""
    raw = open(path, "rb").read()
    magic, game, file_crc, name_crc, size = struct.unpack_from("<I4sIII", raw, 0)
    if magic != MAGIC:
        raise ValueError("not an rc00/sadk container (magic mismatch)")
    key = key_for(path)
    payload = _lzss(_unxor(key, raw[20:]))
    header = {
        "game": game.decode("ascii", "replace"),
        "declared_size": size,
        "decoded_size": len(payload),
        "key_crc_ok": zlib.crc32(key) == name_crc,
        "payload_crc_ok": zlib.crc32(payload) == file_crc,
    }
    return header, payload


def _selftest(path):
    import time
    _, payload = decode(path)
    for compress in (False, True):
        t = time.time()
        blob = encode(payload, pad_to=0, compress=compress)
        import os
        import tempfile
        fd, tmp = tempfile.mkstemp(suffix=".s2m")  # never write next to the input
        try:
            with os.fdopen(fd, "wb") as f:
                f.write(blob)
            hdr, back = decode(tmp)
        finally:
            os.remove(tmp)
        ok = back == payload and hdr["payload_crc_ok"] and hdr["key_crc_ok"]
        print(f"compress={compress}: {'OK' if ok else 'MISMATCH'} {len(payload)} -> {len(blob)} bytes in {time.time() - t:.1f}s")
        if not ok:
            sys.exit(1)


if __name__ == "__main__":
    if len(sys.argv) < 2:
        sys.exit(__doc__)
    if sys.argv[1] == "--selftest":
        _selftest(sys.argv[2])
        sys.exit(0)
    hdr, data = decode(sys.argv[1])
    print(hdr)
    if len(sys.argv) > 2:
        with open(sys.argv[2], "wb") as f:
            f.write(data)
