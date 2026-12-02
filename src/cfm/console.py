"""交互式字符界面：分组菜单、彩色提示、逐项校验与结果高亮。

在保留原产品“菜单选择 + 分步输入”体验的前提下，改进为更易用、更健壮的前端：
- 菜单按算法类别分组，支持输入编号或算法名进入；
- 子菜单支持 ``b`` 返回主菜单、``q`` 直接退出；
- 输入校验、彩色高亮、结果单独成行便于复制；
- 非交互（管道）场景自动关闭清屏与颜色；Ctrl+C / EOF 可优雅退出。
"""

from __future__ import annotations

import os
import sys
from collections.abc import Callable

from . import __version__, catalog, service
from .catalog import Algorithm
from .errors import CfmError
from .service import Mode

_CATEGORY_TITLES: dict[str, str] = {
    "classical": "古典密码",
    "symmetric": "对称密码",
    "hash": "哈希",
    "number-theory": "数论工具",
}
_CATEGORY_ORDER: tuple[str, ...] = ("classical", "symmetric", "hash", "number-theory")
_SEPARATOR = "─" * 64


class _QuitError(Exception):
    """在任意子菜单输入 ``q`` 时，沿调用栈退出整个交互界面。"""


def _detect_tty() -> bool:
    try:
        return sys.stdout.isatty()
    except (AttributeError, ValueError):
        return False


_IS_TTY = _detect_tty()
_USE_COLOR = _IS_TTY and os.environ.get("NO_COLOR") is None


def _style(text: str, code: str) -> str:
    return f"\033[{code}m{text}\033[0m" if _USE_COLOR else text


def _enable_ansi() -> None:
    # 让 Windows 控制台启用 ANSI/VT 转义；非终端场景不处理。
    if os.name == "nt" and _IS_TTY:
        os.system("")


def _clear() -> None:
    if not _IS_TTY:
        return
    os.system("cls" if os.name == "nt" else "clear")


def _banner() -> str:
    try:
        import pyfiglet
    except ImportError:  # 缺少装饰库时退化为纯文本标题。
        return "CryptoFlyMaster"
    return pyfiglet.figlet_format("CryptoFlyMaster", font="standard").rstrip("\n")


def _section(title: str, summary: str) -> None:
    print(_style(_SEPARATOR, "90"))
    print(_style(f" {title}", "96"))
    print(_style(f" {summary}", "90"))
    print(_style(_SEPARATOR, "90"))


def _read(label: str, default: str | None = None) -> str:
    suffix = f" [{default}]" if default is not None else ""
    raw = input(f"{_style('❯', '92')} {label}{_style(suffix, '90')}：").strip()
    if raw == "" and default is not None:
        return default
    return raw


def _pause() -> None:
    input(_style("  按回车继续...", "90"))


def _menu_items() -> tuple[Algorithm, ...]:
    ordered: list[Algorithm] = []
    for category in _CATEGORY_ORDER:
        ordered.extend(item for item in catalog.ALGORITHMS if item.category == category)
    return tuple(ordered)


_MENU_ITEMS = _menu_items()


def _resolve_choice(raw: str) -> str | None:
    if raw.isdigit():
        index = int(raw)
        if 1 <= index <= len(_MENU_ITEMS):
            return _MENU_ITEMS[index - 1].slug
        return None
    lowered = raw.lower()
    for item in _MENU_ITEMS:
        if lowered in (item.slug, item.title.lower()):
            return item.slug
    return None


def _draw_menu() -> None:
    _clear()
    print(_style(_banner(), "96"))
    print(_style(f"古典密码 · 对称密码 · 哈希    v{__version__}", "90"))
    print(_style(_SEPARATOR, "90"))
    last_category = ""
    for index, item in enumerate(_MENU_ITEMS, start=1):
        if item.category != last_category:
            print(_style(f"[{_CATEGORY_TITLES[item.category]}]", "94"))
            last_category = item.category
        print(f"  {_style(f'{index:>2}', '92')}  {item.title}  {_style(item.summary, '90')}")
    print()
    print(f"  {_style('q', '92')}  退出      输入编号或算法名进入")


def _choose_mode(title: str, summary: str) -> Mode | None:
    """询问加密/解密；返回 ``None`` 表示返回主菜单，``q`` 抛 ``_QuitError``。"""
    _clear()
    _section(title, summary)
    print(
        f"  {_style('1', '92')} 加密      "
        f"{_style('2', '92')} 解密      "
        f"{_style('b', '92')} 返回主菜单      "
        f"{_style('q', '92')} 退出"
    )
    while True:
        raw = input(f"{_style('❯', '92')} ").strip().lower()
        if raw == "1":
            return Mode.ENCRYPT
        if raw == "2":
            return Mode.DECRYPT
        if raw == "b":
            return None
        if raw == "q":
            raise _QuitError
        print(_style("✖ 输入有误，请输入 1 / 2 / b / q。", "91"))


def _prompt_data(mode: Mode, *, hex_cipher: bool = False) -> str:
    if mode is Mode.ENCRYPT:
        return _read("明文")
    return _read("密文（十六进制）" if hex_cipher else "密文")


def _prompt_key(label: str = "密钥") -> tuple[str, bool]:
    raw = _read(f"{label}（UTF-8；hex: 前缀表示十六进制）")
    if raw.lower().startswith("hex:"):
        return raw[4:].strip(), True
    return raw, False


def _run_operation(label: str, func: Callable[..., str], *args: object, **kwargs: object) -> None:
    try:
        result = func(*args, **kwargs)
    except CfmError as exc:
        print(_style(f"✖ {exc.message}", "91"))
        return
    print(_style(f"✔ {label}", "92"))
    print(f"  {result}")


def _read_int(label: str) -> int | None:
    raw = _read(label)
    try:
        return int(raw)
    except ValueError:
        print(_style("✖ 请输入整数。", "91"))
        _pause()
        return None


# ---------------------------------------------------------------------------
# 各算法的交互流程
# ---------------------------------------------------------------------------


def _loop_single_key(title: str, summary: str, func: Callable[[Mode, str, str], str]) -> None:
    while True:
        mode = _choose_mode(title, summary)
        if mode is None:
            return
        text = _prompt_data(mode)
        key = _read("密钥")
        _run_operation("密文" if mode is Mode.ENCRYPT else "明文", func, mode, text, key)
        _pause()


def _loop_with_filler(
    title: str, summary: str, key_label: str, func: Callable[[Mode, str, str, str], str]
) -> None:
    while True:
        mode = _choose_mode(title, summary)
        if mode is None:
            return
        text = _prompt_data(mode)
        key = _read(key_label)
        filler = _read("填充字符", "X")
        _run_operation("密文" if mode is Mode.ENCRYPT else "明文", func, mode, text, key, filler)
        _pause()


def _interactive_affine() -> None:
    while True:
        mode = _choose_mode("仿射密码", "基于线性变换 y=(a*x+b) mod 26。")
        if mode is None:
            return
        text = _prompt_data(mode)
        a = _read_int("密钥 a（必须与 26 互素）")
        if a is None:
            continue
        b = _read_int("密钥 b")
        if b is None:
            continue
        _run_operation(
            "密文" if mode is Mode.ENCRYPT else "明文", service.run_affine, mode, text, a, b
        )
        _pause()


def _loop_ecb(cipher: str, title: str, summary: str) -> None:
    while True:
        mode = _choose_mode(title, summary)
        if mode is None:
            return
        text = _prompt_data(mode, hex_cipher=True)
        key, key_hex = _prompt_key()
        _run_operation(
            "密文" if mode is Mode.ENCRYPT else "明文",
            service.run_ecb,
            cipher,
            mode,
            text,
            key,
            key_hex=key_hex,
        )
        _pause()


def _interactive_rc4() -> None:
    while True:
        mode = _choose_mode("RC4", "基于密钥调度与伪随机的流密码。")
        if mode is None:
            return
        text = _prompt_data(mode, hex_cipher=True)
        key, key_hex = _prompt_key()
        _run_operation(
            "密文" if mode is Mode.ENCRYPT else "明文",
            service.run_rc4,
            mode,
            text,
            key,
            key_hex=key_hex,
        )
        _pause()


def _interactive_zuc() -> None:
    while True:
        mode = _choose_mode("ZUC", "中国国家标准流密码，密钥与 IV 均为 16 字节。")
        if mode is None:
            return
        text = _prompt_data(mode, hex_cipher=True)
        key, key_hex = _prompt_key("16 字节密钥")
        iv, iv_hex = _prompt_key("16 字节 IV")
        _run_operation(
            "密文" if mode is Mode.ENCRYPT else "明文",
            service.run_zuc,
            mode,
            text,
            key,
            iv,
            key_hex=key_hex,
            iv_hex=iv_hex,
        )
        _pause()


def _interactive_digest(name: str, title: str, summary: str) -> None:
    while True:
        _clear()
        _section(title, summary)
        print(f"  输入待哈希文本（{_style('b', '92')} 返回，{_style('q', '92')} 退出）：")
        raw = input(f"{_style('❯', '92')} ").strip()
        lowered = raw.lower()
        if lowered == "b":
            return
        if lowered == "q":
            raise _QuitError
        if raw == "":
            continue
        _run_operation("摘要（十六进制）", service.run_digest, name, raw)
        _pause()


def _interactive_primes() -> None:
    while True:
        _clear()
        _section("素数筛", "输出给定上限以内的全部素数。")
        print(f"  输入上限（默认 200；{_style('b', '92')} 返回，{_style('q', '92')} 退出）：")
        raw = input(f"{_style('❯', '92')} ").strip()
        lowered = raw.lower()
        if lowered == "b":
            return
        if lowered == "q":
            raise _QuitError
        if raw == "":
            limit = 200
        elif raw.isdigit():
            limit = int(raw)
        else:
            print(_style("✖ 请输入非负整数。", "91"))
            _pause()
            continue
        values = service.run_primes(limit)
        print(_style(f"✔ 共 {len(values)} 个素数", "92"))
        print("  " + " ".join(str(value) for value in values))
        _pause()


_HANDLERS: dict[str, Callable[[], None]] = {
    "keyed-sub": lambda: _loop_single_key(
        "使用密钥的单表代替密码",
        "按密钥字母表做单表替换，保留大小写与标点。",
        service.run_keyed_sub,
    ),
    "affine": _interactive_affine,
    "vigenere": lambda: _loop_single_key(
        "维吉尼亚密码", "基于多表替换的多字母密码。", service.run_vigenere
    ),
    "playfair": lambda: _loop_with_filler(
        "Playfair 密码",
        "5×5 矩阵的 digram 替换密码；重复字母之间插入填充字母。",
        "密钥",
        service.run_playfair,
    ),
    "hill": lambda: _loop_with_filler(
        "希尔密码",
        "基于可逆矩阵的多元替换密码。",
        '密钥方阵，如 "11 8; 3 7"',
        service.run_hill,
    ),
    "primes": _interactive_primes,
    "aes": lambda: _loop_ecb("aes", "AES（ECB 模式）", "密钥 16/24/32 字节，自动 PKCS#7 填充。"),
    "des": lambda: _loop_ecb("des", "DES（ECB 模式）", "密钥 8 字节，自动 PKCS#7 填充。"),
    "rc4": _interactive_rc4,
    "sm4": lambda: _loop_ecb("sm4", "SM4（ECB 模式）", "密钥 16 字节，自动 PKCS#7 填充。"),
    "zuc": _interactive_zuc,
    "sm3": lambda: _interactive_digest("sm3", "SM3", "中国国家标准哈希算法。"),
    "sha1": lambda: _interactive_digest("sha1", "SHA-1", "广泛使用的哈希算法。"),
}


def run() -> int:
    """运行交互式主循环，返回进程退出码。"""
    _enable_ansi()
    try:
        while True:
            _draw_menu()
            raw = input(f"{_style('❯', '92')} ").strip()
            if raw.lower() in {"q", "quit", "exit", "退出"}:
                _clear()
                return 0
            slug = _resolve_choice(raw)
            if slug is None:
                print(_style("✖ 输入有误，请重新输入编号或算法名。", "91"))
                _pause()
                continue
            handler = _HANDLERS.get(slug)
            if handler is not None:
                handler()
    except _QuitError:
        _clear()
        return 0
    except (EOFError, KeyboardInterrupt):
        print()
        _clear()
        return 0
