"""Seeded RNG and string hash used by the game's daily generation (v0.107.1).

A version module imports these. If a game version changes the RNG, give that
version its own copy instead of editing this file.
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
