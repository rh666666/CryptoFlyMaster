"""领域错误类型、错误码，以及 cfm-core 后端错误的统一映射。"""

from __future__ import annotations

import functools
import re
from collections.abc import Callable
from enum import Enum
from typing import ParamSpec, TypeVar


class ErrorCode(str, Enum):
    """对外的稳定错误码，便于脚本与 agent 判定失败原因。"""

    INVALID_INPUT = "invalid_input"
    INVALID_KEY = "invalid_key"
    PADDING = "padding_error"
    BACKEND = "backend_error"


class CfmError(Exception):
    """CryptoFlyMaster 所有领域错误的基类。"""

    code: ErrorCode = ErrorCode.BACKEND

    def __init__(self, message: str) -> None:
        super().__init__(message)
        self.message = message


class InvalidInputError(CfmError):
    """输入（明文、密文、参数格式）不合法。"""

    code = ErrorCode.INVALID_INPUT


class InvalidKeyError(CfmError):
    """密钥不合法（长度、互素、不可逆等）。"""

    code = ErrorCode.INVALID_KEY


class PaddingError(CfmError):
    """PKCS#7 填充错误。"""

    code = ErrorCode.PADDING


_UNSUPPORTED_KEY_LEN = re.compile(r"unsupported key length:\s*(\d+)")
_KEY_EXACT_LEN = re.compile(r"key must be exactly (\d+) bytes")
_BLOCK_EXACT_LEN = re.compile(r"block must be exactly (\d+) bytes")
_ZUC_FIELD_LEN = re.compile(r"zuc (key|iv) must be (\d+) bytes")


def translate_backend_error(exc: ValueError | OverflowError) -> CfmError:
    """把 cfm-core（PyO3）抛出的异常翻译成带中文说明的领域错误。

    cfm-core 统一抛 ``ValueError``，少数数值接口在负数输入时抛 ``OverflowError``；
    这里按消息特征归类为 ``InvalidKeyError`` / ``InvalidInputError``，并保留错误码语义。
    """
    if isinstance(exc, OverflowError):
        return InvalidInputError("数值必须为非负整数。")

    raw = str(exc)
    lowered = raw.lower()

    if "coprime" in lowered:
        return InvalidKeyError("仿射密码密钥 a 必须与 26 互素，否则不可逆。")
    if "matrix is not invertible" in lowered:
        return InvalidKeyError("密钥矩阵在模 26 下不可逆。")
    if "at least one letter" in lowered:
        return InvalidKeyError("密钥中至少需要包含一个字母。")
    if "expected a string of length 1" in lowered:
        return InvalidInputError("填充字符必须是单个字符。")

    match = _UNSUPPORTED_KEY_LEN.search(lowered)
    if match:
        actual = match.group(1)
        return InvalidKeyError(f"AES 密钥长度必须为 16、24 或 32 字节（当前 {actual} 字节）。")

    match = _ZUC_FIELD_LEN.search(lowered)
    if match:
        return InvalidKeyError(f"ZUC {match.group(1).upper()} 必须为 {match.group(2)} 字节。")

    match = _KEY_EXACT_LEN.search(lowered)
    if match:
        return InvalidKeyError(f"密钥必须为 {match.group(1)} 字节。")

    match = _BLOCK_EXACT_LEN.search(lowered)
    if match:
        return InvalidInputError(f"分组长度必须为 {match.group(1)} 字节。")

    if "invalid input" in lowered:
        return InvalidInputError(raw)
    if "invalid key" in lowered:
        return InvalidKeyError(raw)
    return CfmError(raw)


_P = ParamSpec("_P")
_R = TypeVar("_R")


def map_backend_errors(func: Callable[_P, _R]) -> Callable[_P, _R]:
    """把后端抛出的 ``ValueError`` / ``OverflowError`` 统一转换成领域错误。"""

    @functools.wraps(func)
    def wrapper(*args: _P.args, **kwargs: _P.kwargs) -> _R:
        try:
            return func(*args, **kwargs)
        except CfmError:
            raise
        except (ValueError, OverflowError) as exc:
            raise translate_backend_error(exc) from exc

    return wrapper
