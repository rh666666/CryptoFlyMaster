"""数论工具封装（目前产品只用到素数筛）。"""

from __future__ import annotations

from cfm_core import math as _cfm

from ..errors import InvalidInputError, map_backend_errors


@map_backend_errors
def primes(limit: int = 200) -> list[int]:
    """返回所有 ``<= limit`` 的素数（升序）。"""
    if limit < 0:
        raise InvalidInputError("素数上限必须为非负整数。")
    return _cfm.sieve(limit)
