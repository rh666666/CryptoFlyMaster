"""对称密码封装测试：首分组标准向量、ECB 多分组、PKCS#7 与错误映射。"""

from __future__ import annotations

from collections.abc import Callable

import pytest

from cfm.algorithms import symmetric
from cfm.errors import InvalidInputError, InvalidKeyError, PaddingError

EncryptFn = Callable[[bytes, bytes], bytes]
DecryptFn = Callable[[bytes, bytes], bytes]


def test_aes_first_block_matches_fips197() -> None:
    # 16 字节明文经 PKCS#7 会追加一个完整填充块，故首块应等于 FIPS-197 单块结果。
    key = bytes.fromhex("000102030405060708090a0b0c0d0e0f")
    plaintext = bytes.fromhex("00112233445566778899aabbccddeeff")
    ciphertext = symmetric.aes_encrypt_ecb(plaintext, key)
    assert len(ciphertext) == 32
    assert ciphertext[:16].hex() == "69c4e0d86a7b0430d8cdb78070b4c55a"
    assert symmetric.aes_decrypt_ecb(ciphertext, key) == plaintext


def test_des_first_block_matches_standard() -> None:
    key = bytes.fromhex("133457799bbcdff1")
    plaintext = bytes.fromhex("0123456789abcdef")
    ciphertext = symmetric.des_encrypt_ecb(plaintext, key)
    assert len(ciphertext) == 16
    assert ciphertext[:8].hex() == "85e813540f0ab405"
    assert symmetric.des_decrypt_ecb(ciphertext, key) == plaintext


def test_sm4_first_block_matches_standard() -> None:
    key = bytes.fromhex("0123456789abcdeffedcba9876543210")
    plaintext = bytes.fromhex("0123456789abcdeffedcba9876543210")
    ciphertext = symmetric.sm4_encrypt_ecb(plaintext, key)
    assert len(ciphertext) == 32
    assert ciphertext[:16].hex() == "681edf34d206965e86b3e94f536e4246"
    assert symmetric.sm4_decrypt_ecb(ciphertext, key) == plaintext


@pytest.mark.parametrize(
    ("encrypt", "decrypt", "key", "block_size"),
    [
        (symmetric.aes_encrypt_ecb, symmetric.aes_decrypt_ecb, bytes(16), 16),
        (symmetric.des_encrypt_ecb, symmetric.des_decrypt_ecb, bytes(8), 8),
        (symmetric.sm4_encrypt_ecb, symmetric.sm4_decrypt_ecb, bytes(16), 16),
    ],
)
def test_ecb_multiblock_roundtrip(
    encrypt: EncryptFn, decrypt: DecryptFn, key: bytes, block_size: int
) -> None:
    data = "The quick brown fox 跳过了懒狗。".encode()
    ciphertext = encrypt(data, key)
    assert len(ciphertext) % block_size == 0
    assert decrypt(ciphertext, key) == data


def test_aes_accepts_192_and_256_bit_keys() -> None:
    data = b"hello world"
    for key in (bytes(24), bytes(32)):
        assert symmetric.aes_decrypt_ecb(symmetric.aes_encrypt_ecb(data, key), key) == data


def test_empty_plaintext_roundtrip() -> None:
    key = bytes(16)
    ciphertext = symmetric.aes_encrypt_ecb(b"", key)
    assert len(ciphertext) == 16
    assert symmetric.aes_decrypt_ecb(ciphertext, key) == b""


def test_pkcs7_pad_and_unpad() -> None:
    padded = symmetric.pkcs7_pad(b"abc", 8)
    assert padded == b"abc" + bytes([5]) * 5
    assert symmetric.pkcs7_unpad(padded, 8) == b"abc"


def test_pkcs7_unpad_rejects_bad_padding() -> None:
    with pytest.raises(PaddingError):
        symmetric.pkcs7_unpad(b"abc", 8)
    with pytest.raises(PaddingError):
        symmetric.pkcs7_unpad(bytes(16), 16)


def test_bad_key_length_maps_to_invalid_key() -> None:
    with pytest.raises(InvalidKeyError):
        symmetric.aes_encrypt_ecb(bytes(16), b"short")
    with pytest.raises(InvalidKeyError):
        symmetric.des_encrypt_ecb(bytes(8), b"short")


def test_bad_ciphertext_length_maps_to_invalid_input() -> None:
    with pytest.raises(InvalidInputError):
        symmetric.des_decrypt_ecb(b"short", bytes(8))


def test_rc4_kat_and_roundtrip() -> None:
    assert symmetric.rc4_crypt(b"Plaintext", b"Key").hex() == "bbf316e8d940af0ad3"
    data = "RC4 对称流密码".encode()
    assert symmetric.rc4_crypt(symmetric.rc4_crypt(data, b"Key"), b"Key") == data


def test_zuc_keystream_and_roundtrip() -> None:
    assert symmetric.zuc_keystream(8, bytes(16), bytes(16)).hex() == "27bede74018082da"
    data = b"hello zuc"
    assert (
        symmetric.zuc_crypt(symmetric.zuc_crypt(data, bytes(16), bytes(16)), bytes(16), bytes(16))
        == data
    )


def test_zuc_rejects_wrong_key_length() -> None:
    with pytest.raises(InvalidKeyError):
        symmetric.zuc_keystream(8, bytes(8), bytes(16))
