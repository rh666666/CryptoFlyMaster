"""哈希与数论封装测试。"""

from __future__ import annotations

import pytest

from cfm.algorithms import hashing, number_theory
from cfm.errors import InvalidInputError


def test_sha1_known_vectors() -> None:
    assert hashing.sha1_hex(b"abc") == "a9993e364706816aba3e25717850c26c9cd0d89d"
    assert hashing.sha1_hex(b"") == "da39a3ee5e6b4b0d3255bfef95601890afd80709"


def test_sm3_known_vectors() -> None:
    expected = "66c7f0f462eeedd9d1f2d46bdc10e4e24167c4875cf2f7a2297da02b8f4ba8e0"
    assert hashing.sm3_hex(b"abc") == expected


def test_hash_handles_utf8_bytes() -> None:
    assert len(hashing.sm3_hex("中文".encode())) == 64


def test_primes() -> None:
    assert number_theory.primes(30) == [2, 3, 5, 7, 11, 13, 17, 19, 23, 29]
    assert number_theory.primes(1) == []


def test_primes_rejects_negative_limit() -> None:
    with pytest.raises(InvalidInputError):
        number_theory.primes(-1)
