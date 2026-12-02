"""cfm-core 后端契约测试：用公开标准向量锁定底层算法正确性。

这些用例验证所固定的 cfm-core 版本确实给出标准结果（NIST / GB/T），
一旦升级后端导致向量变化，这里会最先失败。
"""

from __future__ import annotations

import cfm_core


def hexb(value: str) -> bytes:
    return bytes.fromhex(value)


def test_aes_128_ecb_kat() -> None:
    key = hexb("000102030405060708090a0b0c0d0e0f")
    plaintext = hexb("00112233445566778899aabbccddeeff")
    expected = "69c4e0d86a7b0430d8cdb78070b4c55a"
    assert cfm_core.symmetric.aes_encrypt_ecb(plaintext, key).hex() == expected
    assert cfm_core.symmetric.aes_decrypt_ecb(hexb(expected), key) == plaintext


def test_aes_192_ecb_kat() -> None:
    key = hexb("000102030405060708090a0b0c0d0e0f1011121314151617")
    plaintext = hexb("00112233445566778899aabbccddeeff")
    expected = "dda97ca4864cdfe06eaf70a0ec0d7191"
    assert cfm_core.symmetric.aes_encrypt_ecb(plaintext, key).hex() == expected


def test_aes_256_ecb_kat() -> None:
    key = hexb("000102030405060708090a0b0c0d0e0f101112131415161718191a1b1c1d1e1f")
    plaintext = hexb("00112233445566778899aabbccddeeff")
    expected = "8ea2b7ca516745bfeafc49904b496089"
    assert cfm_core.symmetric.aes_encrypt_ecb(plaintext, key).hex() == expected


def test_des_ecb_kat() -> None:
    key = hexb("133457799bbcdff1")
    plaintext = hexb("0123456789abcdef")
    expected = "85e813540f0ab405"
    assert cfm_core.symmetric.des_encrypt_ecb(plaintext, key).hex() == expected
    assert cfm_core.symmetric.des_decrypt_ecb(hexb(expected), key) == plaintext


def test_sm4_ecb_kat() -> None:
    key = hexb("0123456789abcdeffedcba9876543210")
    plaintext = hexb("0123456789abcdeffedcba9876543210")
    expected = "681edf34d206965e86b3e94f536e4246"
    assert cfm_core.symmetric.sm4_encrypt_ecb(plaintext, key).hex() == expected
    assert cfm_core.symmetric.sm4_decrypt_ecb(hexb(expected), key) == plaintext


def test_sha1_kat() -> None:
    assert cfm_core.hash.sha1_hex(b"abc") == "a9993e364706816aba3e25717850c26c9cd0d89d"


def test_sm3_kat() -> None:
    expected = "66c7f0f462eeedd9d1f2d46bdc10e4e24167c4875cf2f7a2297da02b8f4ba8e0"
    assert cfm_core.hash.sm3_hex(b"abc") == expected


def test_rc4_kat() -> None:
    assert cfm_core.symmetric.rc4_crypt(b"Plaintext", b"Key").hex() == "bbf316e8d940af0ad3"


def test_zuc_keystream_contract() -> None:
    # 用于锁定后端行为的基线值（全零密钥与 IV）。
    stream = cfm_core.symmetric.zuc_keystream(8, bytes(16), bytes(16))
    assert stream.hex() == "27bede74018082da"
