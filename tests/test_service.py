"""服务编排层测试：文本/十六进制约定、参数解析与错误映射。"""

from __future__ import annotations

import pytest

from cfm import service
from cfm.errors import InvalidInputError, InvalidKeyError
from cfm.service import Mode


def test_parse_hill_key_accepts_semicolon_and_comma() -> None:
    assert service.parse_hill_key("11 8; 3 7") == [[11, 8], [3, 7]]
    assert service.parse_hill_key("11 8, 3 7") == [[11, 8], [3, 7]]


def test_parse_hill_key_rejects_invalid() -> None:
    with pytest.raises(InvalidKeyError):
        service.parse_hill_key("a b")
    with pytest.raises(InvalidKeyError):
        service.parse_hill_key("1 2, 3")


def test_run_ecb_text_roundtrip() -> None:
    key = "0123456789abcdef"
    ciphertext = service.run_ecb("aes", Mode.ENCRYPT, "hello 世界", key)
    assert service.run_ecb("aes", Mode.DECRYPT, ciphertext, key) == "hello 世界"


def test_run_ecb_key_hex_roundtrip() -> None:
    key_hex = "000102030405060708090a0b0c0d0e0f"
    ciphertext = service.run_ecb("aes", Mode.ENCRYPT, "payload", key_hex, key_hex=True)
    assert service.run_ecb("aes", Mode.DECRYPT, ciphertext, key_hex, key_hex=True) == "payload"


def test_run_ecb_rejects_bad_hex_ciphertext() -> None:
    with pytest.raises(InvalidInputError):
        service.run_ecb("aes", Mode.DECRYPT, "nothex", "0123456789abcdef")


def test_run_zuc_roundtrip_and_key_error() -> None:
    key = "0123456789abcdef"
    iv = "fedcba9876543210"
    ciphertext = service.run_zuc(Mode.ENCRYPT, "hello", key, iv)
    assert service.run_zuc(Mode.DECRYPT, ciphertext, key, iv) == "hello"
    with pytest.raises(InvalidKeyError):
        service.run_zuc(Mode.ENCRYPT, "hello", "short", iv)


def test_run_digest() -> None:
    assert service.run_digest("sha1", "abc") == "a9993e364706816aba3e25717850c26c9cd0d89d"
    with pytest.raises(InvalidInputError):
        service.run_digest("md5", "abc")


def test_run_hill_with_custom_filler() -> None:
    ciphertext = service.run_hill(Mode.ENCRYPT, "hello", "11 8; 3 7", filler="Q")
    assert service.run_hill(Mode.DECRYPT, ciphertext, "11 8; 3 7") == "HELLOQ"


def test_run_primes() -> None:
    assert service.run_primes(10) == [2, 3, 5, 7]
