"""哈希函数封装（SHA-1 / SM3）。"""

from __future__ import annotations

from cfm_core import hash as _cfm

from ..errors import map_backend_errors


@map_backend_errors
def sha1_hex(data: bytes) -> str:
    """计算 SHA-1 摘要，返回小写十六进制字符串。"""
    return _cfm.sha1_hex(data)


@map_backend_errors
def sm3_hex(data: bytes) -> str:
    """计算 SM3 摘要，返回小写十六进制字符串。"""
    return _cfm.sm3_hex(data)
