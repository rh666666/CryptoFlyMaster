"""对称密码封装（AES / DES / SM4 的 ECB 多分组、RC4、ZUC）。

cfm-core 只提供单分组 ECB 与密钥流原语，分组循环与 PKCS#7 填充由这一层完成，
以维持工具“输入文本、输出十六进制密文”的产品行为。
"""

from __future__ import annotations

from collections.abc import Callable

from cfm_core import symmetric as _cfm

from ..errors import CfmError, InvalidInputError, PaddingError, map_backend_errors

BlockCipher = Callable[[bytes, bytes], bytes]

_ECB_BLOCK_SIZES: dict[str, int] = {"aes": 16, "des": 8, "sm4": 16}


def pkcs7_pad(data: bytes, block_size: int) -> bytes:
    """按 PKCS#7 规则填充到 ``block_size`` 的整数倍。"""
    padding = block_size - len(data) % block_size
    return data + bytes([padding]) * padding


def pkcs7_unpad(data: bytes, block_size: int) -> bytes:
    """校验并去除 PKCS#7 填充；非法填充抛 ``PaddingError``。"""
    if len(data) == 0 or len(data) % block_size != 0:
        raise PaddingError("解密数据长度不是分组大小的整数倍，无法去除 PKCS#7 填充。")
    padding = data[-1]
    if padding < 1 or padding > block_size:
        raise PaddingError("PKCS#7 填充值非法。")
    if data[-padding:] != bytes([padding]) * padding:
        raise PaddingError("PKCS#7 填充内容不一致。")
    return data[:-padding]


def _encrypt_ecb(
    encrypt_block: BlockCipher, plaintext: bytes, key: bytes, block_size: int
) -> bytes:
    padded = pkcs7_pad(plaintext, block_size)
    return b"".join(
        encrypt_block(padded[offset : offset + block_size], key)
        for offset in range(0, len(padded), block_size)
    )


def _decrypt_ecb(
    decrypt_block: BlockCipher, ciphertext: bytes, key: bytes, block_size: int
) -> bytes:
    if len(ciphertext) == 0 or len(ciphertext) % block_size != 0:
        raise InvalidInputError(f"密文长度必须是 {block_size} 字节的整数倍。")
    plaintext = b"".join(
        decrypt_block(ciphertext[offset : offset + block_size], key)
        for offset in range(0, len(ciphertext), block_size)
    )
    return pkcs7_unpad(plaintext, block_size)


def _ecb_pair(name: str) -> tuple[BlockCipher, BlockCipher, int]:
    block_size = _ECB_BLOCK_SIZES[name]
    if name == "aes":
        return _cfm.aes_encrypt_ecb, _cfm.aes_decrypt_ecb, block_size
    if name == "des":
        return _cfm.des_encrypt_ecb, _cfm.des_decrypt_ecb, block_size
    if name == "sm4":
        return _cfm.sm4_encrypt_ecb, _cfm.sm4_decrypt_ecb, block_size
    raise CfmError(f"未知的分组密码：{name}")


@map_backend_errors
def aes_encrypt_ecb(plaintext: bytes, key: bytes) -> bytes:
    """AES-ECB 加密，自动 PKCS#7 填充；密钥可为 16/24/32 字节。"""
    encrypt_block, _, block_size = _ecb_pair("aes")
    return _encrypt_ecb(encrypt_block, plaintext, key, block_size)


@map_backend_errors
def aes_decrypt_ecb(ciphertext: bytes, key: bytes) -> bytes:
    """AES-ECB 解密并去除 PKCS#7 填充。"""
    _, decrypt_block, block_size = _ecb_pair("aes")
    return _decrypt_ecb(decrypt_block, ciphertext, key, block_size)


@map_backend_errors
def des_encrypt_ecb(plaintext: bytes, key: bytes) -> bytes:
    """DES-ECB 加密，自动 PKCS#7 填充；密钥必须为 8 字节。"""
    encrypt_block, _, block_size = _ecb_pair("des")
    return _encrypt_ecb(encrypt_block, plaintext, key, block_size)


@map_backend_errors
def des_decrypt_ecb(ciphertext: bytes, key: bytes) -> bytes:
    """DES-ECB 解密并去除 PKCS#7 填充。"""
    _, decrypt_block, block_size = _ecb_pair("des")
    return _decrypt_ecb(decrypt_block, ciphertext, key, block_size)


@map_backend_errors
def sm4_encrypt_ecb(plaintext: bytes, key: bytes) -> bytes:
    """SM4-ECB 加密，自动 PKCS#7 填充；密钥必须为 16 字节。"""
    encrypt_block, _, block_size = _ecb_pair("sm4")
    return _encrypt_ecb(encrypt_block, plaintext, key, block_size)


@map_backend_errors
def sm4_decrypt_ecb(ciphertext: bytes, key: bytes) -> bytes:
    """SM4-ECB 解密并去除 PKCS#7 填充。"""
    _, decrypt_block, block_size = _ecb_pair("sm4")
    return _decrypt_ecb(decrypt_block, ciphertext, key, block_size)


@map_backend_errors
def rc4_crypt(data: bytes, key: bytes) -> bytes:
    """RC4 加解密（对称）。"""
    return _cfm.rc4_crypt(data, key)


@map_backend_errors
def rc4_keystream(length: int, key: bytes) -> bytes:
    """由密钥生成 ``length`` 字节 RC4 密钥流。"""
    return _cfm.rc4_keystream(length, key)


@map_backend_errors
def zuc_keystream(length: int, key: bytes, iv: bytes) -> bytes:
    """由 16 字节密钥与 16 字节 IV 生成 ``length`` 字节 ZUC 密钥流。"""
    return _cfm.zuc_keystream(length, key, iv)


@map_backend_errors
def zuc_crypt(data: bytes, key: bytes, iv: bytes) -> bytes:
    """ZUC 加解密：数据与密钥流逐字节异或（对称）。"""
    stream = _cfm.zuc_keystream(len(data), key, iv)
    return bytes(value ^ mask for value, mask in zip(data, stream, strict=True))
