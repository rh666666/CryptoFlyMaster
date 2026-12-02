"""CryptoFlyMaster：基于 cfm-core 的密码学工具箱。"""

from __future__ import annotations

from importlib.metadata import PackageNotFoundError, version

try:
    __version__ = version("cfm")
except PackageNotFoundError:  # 源码未安装时（例如直接运行脚本）的兜底。
    __version__ = "0.0.0"

__all__ = ["__version__"]
