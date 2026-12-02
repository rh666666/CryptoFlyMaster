"""古典密码封装（affine / vigenere / keyed_sub / playfair / hill）。

cfm-core 的古典密码实现保留大小写与标点，只变换字母；Playfair 采用
本项目一贯的“在重复字母之间插入填充字母”的处理方式。
"""

from __future__ import annotations

from collections.abc import Sequence

from cfm_core import classical as _cfm

from ..errors import InvalidKeyError, map_backend_errors


def _pad_with_filler(text: str, block: int, filler: str) -> str:
    """按字母个数把明文补齐到 ``block`` 的整数倍，供 cfm-core 的 Hill 使用。

    cfm-core 的 Hill 默认用 ``X`` 填充；为支持自定义填充字母，这里在调用前
    先补足分组，cfm-core 见分组已对齐便不会再追加填充。
    """
    letters = sum(1 for char in text if char.isalpha())
    remainder = letters % block
    if remainder == 0:
        return text
    return text + filler.upper() * (block - remainder)


@map_backend_errors
def affine_encrypt(text: str, a: int, b: int) -> str:
    """用仿射密码 ``y = (a * x + b) mod 26`` 加密。"""
    return _cfm.affine_encrypt(text, a, b)


@map_backend_errors
def affine_decrypt(text: str, a: int, b: int) -> str:
    """用仿射密码解密。"""
    return _cfm.affine_decrypt(text, a, b)


@map_backend_errors
def vigenere_encrypt(text: str, key: str) -> str:
    """用维吉尼亚密码加密。"""
    return _cfm.vigenere_encrypt(text, key)


@map_backend_errors
def vigenere_decrypt(text: str, key: str) -> str:
    """用维吉尼亚密码解密。"""
    return _cfm.vigenere_decrypt(text, key)


@map_backend_errors
def keyed_sub_encrypt(text: str, key: str) -> str:
    """用带密钥的单表代替密码加密。"""
    return _cfm.keyed_sub_encrypt(text, key)


@map_backend_errors
def keyed_sub_decrypt(text: str, key: str) -> str:
    """用带密钥的单表代替密码解密。"""
    return _cfm.keyed_sub_decrypt(text, key)


@map_backend_errors
def keyed_sub_build_alphabet(key: str) -> list[str]:
    """由密钥推导带密钥单表代替的 26 字母密文字母表。"""
    return _cfm.keyed_sub_build_alphabet(key)


@map_backend_errors
def playfair_encrypt(text: str, key: str, filler: str = "X") -> str:
    """用 Playfair 密码加密（重复字母之间插入 ``filler``）。"""
    return _cfm.playfair_encrypt(text, key, filler)


@map_backend_errors
def playfair_decrypt(text: str, key: str, filler: str = "X") -> str:
    """用 Playfair 密码解密。"""
    return _cfm.playfair_decrypt(text, key, filler)


def _validate_hill_key(key: Sequence[Sequence[int]]) -> None:
    if len(key) == 0:
        raise InvalidKeyError("希尔密码密钥矩阵不能为空。")
    size = len(key)
    if any(len(row) != size for row in key):
        raise InvalidKeyError("希尔密码密钥必须是方阵。")


@map_backend_errors
def hill_encrypt(text: str, key: Sequence[Sequence[int]], filler: str = "X") -> str:
    """用希尔密码加密；明文不足一个分组时用 ``filler`` 补齐。"""
    _validate_hill_key(key)
    padded = _pad_with_filler(text, len(key), filler)
    return _cfm.hill_encrypt(padded, key)


@map_backend_errors
def hill_decrypt(text: str, key: Sequence[Sequence[int]]) -> str:
    """用希尔密码解密（结果可能带有加密时补入的填充字母）。"""
    _validate_hill_key(key)
    return _cfm.hill_decrypt(text, key)
