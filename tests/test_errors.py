"""错误映射测试：确保后端异常被归类到稳定的错误码。"""

from __future__ import annotations

from cfm.errors import (
    CfmError,
    ErrorCode,
    InvalidInputError,
    InvalidKeyError,
    translate_backend_error,
)


def test_error_codes() -> None:
    assert InvalidKeyError("x").code is ErrorCode.INVALID_KEY
    assert InvalidInputError("x").code is ErrorCode.INVALID_INPUT
    assert CfmError("x").code is ErrorCode.BACKEND


def test_translate_coprime() -> None:
    error = translate_backend_error(ValueError("invalid key: affine key a must be coprime with 26"))
    assert isinstance(error, InvalidKeyError)


def test_translate_matrix_not_invertible() -> None:
    assert isinstance(
        translate_backend_error(ValueError("matrix is not invertible")), InvalidKeyError
    )


def test_translate_key_length() -> None:
    error = translate_backend_error(ValueError("unsupported key length: 5 bytes"))
    assert isinstance(error, InvalidKeyError)
    assert "16" in error.message


def test_translate_block_length() -> None:
    error = translate_backend_error(ValueError("block must be exactly 16 bytes"))
    assert isinstance(error, InvalidInputError)


def test_translate_overflow() -> None:
    assert isinstance(translate_backend_error(OverflowError("negative")), InvalidInputError)
