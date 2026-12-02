"""产品级编排层：把文本/十六进制的输入约定与算法封装连接起来。

CLI 与交互界面都只依赖这里，从而保证两套前端行为一致、便于测试。
"""

from __future__ import annotations

from collections.abc import Callable
from enum import Enum

from . import algorithms
from .errors import InvalidInputError, InvalidKeyError

_ECB_ENCRYPT: dict[str, Callable[[bytes, bytes], bytes]] = {
    "aes": algorithms.symmetric.aes_encrypt_ecb,
    "des": algorithms.symmetric.des_encrypt_ecb,
    "sm4": algorithms.symmetric.sm4_encrypt_ecb,
}

_ECB_DECRYPT: dict[str, Callable[[bytes, bytes], bytes]] = {
    "aes": algorithms.symmetric.aes_decrypt_ecb,
    "des": algorithms.symmetric.des_decrypt_ecb,
    "sm4": algorithms.symmetric.sm4_decrypt_ecb,
}

_HASH: dict[str, Callable[[bytes], str]] = {
    "sha1": algorithms.hashing.sha1_hex,
    "sm3": algorithms.hashing.sm3_hex,
}


class Mode(str, Enum):
    """操作模式。"""

    ENCRYPT = "encrypt"
    DECRYPT = "decrypt"


def _decode_hex(value: str, what: str) -> bytes:
    try:
        return bytes.fromhex(value)
    except ValueError as exc:
        raise InvalidInputError(f"{what}必须是合法的十六进制字符串。") from exc


def _decode_utf8(data: bytes) -> str:
    try:
        return data.decode("utf-8")
    except UnicodeDecodeError as exc:
        raise InvalidInputError("解密结果不是有效的 UTF-8 文本，无法作为字符串输出。") from exc


def _key_bytes(key: str, key_hex: bool) -> bytes:
    return _decode_hex(key, "密钥") if key_hex else key.encode("utf-8")


def _select(mode: Mode, encrypt: Callable[[], str], decrypt: Callable[[], str]) -> str:
    return encrypt() if mode is Mode.ENCRYPT else decrypt()


def run_keyed_sub(mode: Mode, text: str, key: str) -> str:
    """执行单表代替的加密或解密。"""
    return _select(
        mode,
        lambda: algorithms.classical.keyed_sub_encrypt(text, key),
        lambda: algorithms.classical.keyed_sub_decrypt(text, key),
    )


def run_affine(mode: Mode, text: str, a: int, b: int) -> str:
    """执行仿射密码的加密或解密。"""
    return _select(
        mode,
        lambda: algorithms.classical.affine_encrypt(text, a, b),
        lambda: algorithms.classical.affine_decrypt(text, a, b),
    )


def run_vigenere(mode: Mode, text: str, key: str) -> str:
    """执行维吉尼亚密码的加密或解密。"""
    return _select(
        mode,
        lambda: algorithms.classical.vigenere_encrypt(text, key),
        lambda: algorithms.classical.vigenere_decrypt(text, key),
    )


def run_playfair(mode: Mode, text: str, key: str, filler: str = "X") -> str:
    """执行 Playfair 密码的加密或解密。"""
    return _select(
        mode,
        lambda: algorithms.classical.playfair_encrypt(text, key, filler),
        lambda: algorithms.classical.playfair_decrypt(text, key, filler),
    )


def parse_hill_key(raw: str) -> list[list[int]]:
    """把 ``"11 8; 3 7"`` 形式的字符串解析为方阵。"""
    rows: list[list[int]] = []
    for raw_row in raw.replace(";", ",").split(","):
        row = raw_row.strip()
        if not row:
            continue
        try:
            rows.append([int(token) for token in row.split()])
        except ValueError as exc:
            raise InvalidKeyError('希尔密码密钥必须是由整数组成的方阵，例如 "11 8; 3 7"。') from exc
    if len(rows) == 0 or any(len(row) != len(rows) for row in rows):
        raise InvalidKeyError("希尔密码密钥必须是方阵。")
    return rows


def run_hill(mode: Mode, text: str, key: str, filler: str = "X") -> str:
    """执行希尔密码的加密或解密（``key`` 为方阵字符串）。"""
    matrix = parse_hill_key(key)
    return _select(
        mode,
        lambda: algorithms.classical.hill_encrypt(text, matrix, filler),
        lambda: algorithms.classical.hill_decrypt(text, matrix),
    )


def run_ecb(cipher: str, mode: Mode, text: str, key: str, *, key_hex: bool = False) -> str:
    """执行 AES/DES/SM4 的 ECB 加解密，返回十六进制密文或文本明文。"""
    if cipher not in _ECB_ENCRYPT:
        raise InvalidInputError(f"不支持的分组密码：{cipher}")
    key_bytes = _key_bytes(key, key_hex)
    if mode is Mode.ENCRYPT:
        return _ECB_ENCRYPT[cipher](text.encode("utf-8"), key_bytes).hex()
    ciphertext = _decode_hex(text, "密文")
    return _decode_utf8(_ECB_DECRYPT[cipher](ciphertext, key_bytes))


def run_rc4(mode: Mode, text: str, key: str, *, key_hex: bool = False) -> str:
    """执行 RC4 加解密，返回十六进制密文或文本明文。"""
    key_bytes = _key_bytes(key, key_hex)
    if mode is Mode.ENCRYPT:
        return algorithms.symmetric.rc4_crypt(text.encode("utf-8"), key_bytes).hex()
    ciphertext = _decode_hex(text, "密文")
    return _decode_utf8(algorithms.symmetric.rc4_crypt(ciphertext, key_bytes))


def run_zuc(
    mode: Mode,
    text: str,
    key: str,
    iv: str,
    *,
    key_hex: bool = False,
    iv_hex: bool = False,
) -> str:
    """执行 ZUC 加解密，返回十六进制密文或文本明文。"""
    key_bytes = _key_bytes(key, key_hex)
    iv_bytes = _key_bytes(iv, iv_hex)
    if mode is Mode.ENCRYPT:
        return algorithms.symmetric.zuc_crypt(text.encode("utf-8"), key_bytes, iv_bytes).hex()
    ciphertext = _decode_hex(text, "密文")
    return _decode_utf8(algorithms.symmetric.zuc_crypt(ciphertext, key_bytes, iv_bytes))


def run_digest(name: str, text: str) -> str:
    """计算 SHA-1 或 SM3 摘要（十六进制）。"""
    if name not in _HASH:
        raise InvalidInputError(f"不支持的哈希算法：{name}")
    return _HASH[name](text.encode("utf-8"))


def run_primes(limit: int) -> list[int]:
    """返回 ``<= limit`` 的素数。"""
    return algorithms.number_theory.primes(limit)
