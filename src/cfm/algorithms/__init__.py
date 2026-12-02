"""基于 cfm-core 的算法封装层。

算法本身由 Rust 实现的 ``cfm-core`` 提供；这一层只负责类型化的参数校验、
分组/填充等产品级编排，并把后端异常映射为项目领域错误。
"""

from __future__ import annotations

from . import classical, hashing, number_theory, symmetric

__all__ = ["classical", "hashing", "number_theory", "symmetric"]
