"""Seeded RNGs and string hashes used by the game's daily generation.

Version modules import these. Add new pieces when a game version changes them;
leave the existing ones as they are, because older versions still use them.

  v0.107.1: deterministic_hash + Rng (seed cut to 32 bits)
  v0.115.0: xxh64 + Rng64 (full 64-bit seed)
"""

from __future__ import annotations

M64 = (1 << 64) - 1
M32 = (1 << 32) - 1


def _rotl(x: int, k: int) -> int:
    return ((x << k) | (x >> (64 - k))) & M64


class Xoshiro256:
    """xoshiro256** seeded with splitmix64."""

    def __init__(self, seed: int):
        x = seed & M64
        state = []
        for _ in range(4):
            x = (x + 0x9E3779B97F4A7C15) & M64
            z = x
            z = ((z ^ (z >> 30)) * 0xBF58476D1CE4E5B9) & M64
            z = ((z ^ (z >> 27)) * 0x94D049BB133111EB) & M64
            state.append(z ^ (z >> 31))
        self.s = state

    def next_ulong(self) -> int:
        s0, s1, s2, s3 = self.s
        result = (_rotl((s1 * 5) & M64, 7) * 9) & M64
        t = (s1 << 17) & M64
        s2 ^= s0
        s3 ^= s1
        s1 ^= s2
        s0 ^= s3
        s2 ^= t
        s3 = _rotl(s3, 45)
        self.s = [s0, s1, s2, s3]
        return result

    def next_double(self) -> float:
        return (self.next_ulong() >> 11) * 1.1102230246251565e-16


class Rng:
    """Seeded RNG with the helpers the daily uses."""

    def __init__(self, seed: int):
        self._r = Xoshiro256(seed & M32)

    def next_int(self, lo: int, hi: int | None = None) -> int:
        if hi is None:
            lo, hi = 0, lo
        return int(self._r.next_double() * (hi - lo)) + lo

    def next_uint(self) -> int:
        return int(self._r.next_double() * float(M32)) & M32

    def next_item(self, items: list):
        return items[self.next_int(0, len(items))] if items else None

    def shuffle(self, items: list) -> list:
        n = len(items)
        while n > 1:
            n -= 1
            k = self.next_int(n + 1)
            items[k], items[n] = items[n], items[k]
        return items


def deterministic_hash(s: str) -> int:
    """Deterministic string hash using 32-bit signed arithmetic."""
    def i32(v: int) -> int:
        v &= M32
        return v - (1 << 32) if v & 0x80000000 else v

    a = b = 352654597
    for i in range(0, len(s), 2):
        a = i32(((a << 5) + a) ^ ord(s[i]))
        if i == len(s) - 1:
            break
        b = i32(((b << 5) + b) ^ ord(s[i + 1]))
    return i32(a + b * 1566083941)


class Rng64:
    """The game's Rng from v0.115.0: xoshiro256** with a full 64-bit seed."""

    def __init__(self, seed: int):
        self._r = Xoshiro256(seed & M64)

    def next_int(self, lo: int, hi: int | None = None) -> int:
        if hi is None:
            lo, hi = 0, lo
        return int(self._r.next_double() * (hi - lo)) + lo

    def next_ulong(self) -> int:
        return self._r.next_ulong()

    def next_item(self, items: list):
        return items[self.next_int(0, len(items))] if items else None


_P1 = 11400714785074694791
_P2 = 14029467366897019727
_P3 = 1609587929392839161
_P4 = 9650029242287828579
_P5 = 2870177450012600261


def _xxh_round(acc: int, lane: int) -> int:
    acc = (acc + lane * _P2) & M64
    return (_rotl(acc, 31) * _P1) & M64


def _xxh_merge(acc: int, val: int) -> int:
    acc ^= _xxh_round(0, val)
    return (acc * _P1 + _P4) & M64


def xxh64(data: bytes, seed: int = 0) -> int:
    """XXH64, as System.IO.Hashing.XxHash64 computes it."""
    n = len(data)
    i = 0

    def u64(at: int) -> int:
        return int.from_bytes(data[at:at + 8], "little")

    if n >= 32:
        v1 = (seed + _P1 + _P2) & M64
        v2 = (seed + _P2) & M64
        v3 = seed & M64
        v4 = (seed - _P1) & M64
        while i + 32 <= n:
            v1 = _xxh_round(v1, u64(i))
            v2 = _xxh_round(v2, u64(i + 8))
            v3 = _xxh_round(v3, u64(i + 16))
            v4 = _xxh_round(v4, u64(i + 24))
            i += 32
        h = (_rotl(v1, 1) + _rotl(v2, 7) + _rotl(v3, 12) + _rotl(v4, 18)) & M64
        for v in (v1, v2, v3, v4):
            h = _xxh_merge(h, v)
    else:
        h = (seed + _P5) & M64
    h = (h + n) & M64
    while i + 8 <= n:
        h ^= _xxh_round(0, u64(i))
        h = (_rotl(h, 27) * _P1 + _P4) & M64
        i += 8
    if i + 4 <= n:
        h ^= (int.from_bytes(data[i:i + 4], "little") * _P1) & M64
        h = (_rotl(h, 23) * _P2 + _P3) & M64
        i += 4
    while i < n:
        h ^= (data[i] * _P5) & M64
        h = (_rotl(h, 11) * _P1) & M64
        i += 1
    h ^= h >> 33
    h = (h * _P2) & M64
    h ^= h >> 29
    h = (h * _P3) & M64
    h ^= h >> 32
    return h


def deterministic_hash_xxh(s: str) -> int:
    """StringHelper.GetDeterministicHashCode from v0.115.0: XXH64 of the UTF-8 bytes."""
    return xxh64(s.encode("utf-8"))
