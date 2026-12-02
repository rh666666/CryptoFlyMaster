"""算法目录：CLI、交互界面与文档共用的单一元数据来源。"""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class Algorithm:
    """一个可供调用的算法条目。"""

    slug: str
    title: str
    summary: str
    category: str


ALGORITHMS: tuple[Algorithm, ...] = (
    Algorithm("keyed-sub", "使用密钥的单表代替密码", "按密钥字母表做单表替换。", "classical"),
    Algorithm("affine", "仿射密码", "基于线性变换 y=(a*x+b) mod 26。", "classical"),
    Algorithm("vigenere", "维吉尼亚密码", "基于多表替换的多字母密码。", "classical"),
    Algorithm("playfair", "Playfair 密码", "5×5 矩阵的 digram 替换密码。", "classical"),
    Algorithm("hill", "希尔密码", "基于可逆矩阵的多元替换密码。", "classical"),
    Algorithm("primes", "素数筛", "输出给定上限以内的全部素数。", "number-theory"),
    Algorithm("aes", "AES", "高级加密标准，ECB 模式。", "symmetric"),
    Algorithm("des", "DES", "数据加密标准，ECB 模式。", "symmetric"),
    Algorithm("rc4", "RC4", "基于密钥调度与伪随机的流密码。", "symmetric"),
    Algorithm("sm4", "SM4", "中国国家标准分组密码，ECB 模式。", "symmetric"),
    Algorithm("zuc", "ZUC", "中国国家标准流密码。", "symmetric"),
    Algorithm("sm3", "SM3", "中国国家标准哈希算法。", "hash"),
    Algorithm("sha1", "SHA-1", "广泛使用的哈希算法。", "hash"),
)

ALGORITHM_INDEX: dict[str, Algorithm] = {item.slug: item for item in ALGORITHMS}


def as_dict(item: Algorithm) -> dict[str, str]:
    """把算法条目转换为可 JSON 序列化的字典。"""
    return {
        "slug": item.slug,
        "title": item.title,
        "summary": item.summary,
        "category": item.category,
    }
