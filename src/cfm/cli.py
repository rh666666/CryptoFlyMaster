"""``cfm`` 命令行入口。

设计目标：
- 参数化、无交互即可得到结果，便于脚本与 agent 调用（``-e/-d/-k`` 等参数）；
- 默认只把结果写到标准输出，配合 ``--json`` 输出结构化结果与错误码；
- 通过 ``cfm console`` 保留原有的交互式字符界面。
"""

from __future__ import annotations

import argparse
import json
import sys
from collections.abc import Callable, Sequence
from typing import cast

from . import __version__, catalog, service
from .errors import CfmError
from .service import Mode


def _configure_stdio() -> None:
    """尽量把标准输出/错误切到 UTF-8，保证 JSON 与中文在管道中稳定可读。"""
    for stream in (sys.stdout, sys.stderr):
        reconfigure = getattr(stream, "reconfigure", None)
        if callable(reconfigure):
            try:
                reconfigure(encoding="utf-8")
            except (ValueError, OSError):
                continue


def _str_opt(args: argparse.Namespace, name: str) -> str | None:
    value = getattr(args, name, None)
    return value if isinstance(value, str) else None


def _bool_opt(args: argparse.Namespace, name: str) -> bool:
    return bool(getattr(args, name, False))


def _int_opt(args: argparse.Namespace, name: str) -> int | None:
    value = getattr(args, name, None)
    if isinstance(value, bool):
        return None
    return value if isinstance(value, int) else None


def _read_text(value: str) -> str:
    """``-`` 表示从标准输入读取，其余原样返回。"""
    if value == "-":
        return sys.stdin.read().rstrip("\r\n")
    return value


def _resolve_mode_text(args: argparse.Namespace) -> tuple[Mode, str]:
    encrypt = _str_opt(args, "encrypt")
    decrypt = _str_opt(args, "decrypt")
    if encrypt is not None and decrypt is not None:
        raise CfmError("--encrypt 与 --decrypt 只能二选一。")
    if encrypt is not None:
        return Mode.ENCRYPT, _read_text(encrypt)
    if decrypt is not None:
        return Mode.DECRYPT, _read_text(decrypt)
    raise CfmError("必须提供 --encrypt 或 --decrypt。")


def _require_str(args: argparse.Namespace, name: str, hint: str) -> str:
    value = _str_opt(args, name)
    if value is None:
        raise CfmError(f"缺少参数 {hint}。")
    return value


def _require_int(args: argparse.Namespace, name: str, hint: str) -> int:
    value = _int_opt(args, name)
    if value is None:
        raise CfmError(f"缺少参数 {hint}。")
    return value


def _emit_result(args: argparse.Namespace, result: str, *, command: str, mode: Mode) -> int:
    if _bool_opt(args, "json"):
        payload = {"ok": True, "command": command, "mode": mode.value, "result": result}
        print(json.dumps(payload, ensure_ascii=False))
    else:
        print(result)
    return 0


def _report_error(args: argparse.Namespace, exc: CfmError) -> int:
    if _bool_opt(args, "json"):
        payload = {
            "ok": False,
            "command": getattr(args, "command", None),
            "error": {"code": exc.code.value, "message": exc.message},
        }
        print(json.dumps(payload, ensure_ascii=False))
    else:
        print(f"错误：{exc.message}", file=sys.stderr)
    return 1


# ---------------------------------------------------------------------------
# 命令处理函数
# ---------------------------------------------------------------------------


def _cmd_console(args: argparse.Namespace) -> int:
    from .console import run

    return run()


def _cmd_list(args: argparse.Namespace) -> int:
    items = [catalog.as_dict(item) for item in catalog.ALGORITHMS]
    if _bool_opt(args, "json"):
        print(json.dumps({"ok": True, "algorithms": items}, ensure_ascii=False, indent=2))
    else:
        for item in items:
            print(f"{item['slug']:<10} {item['title']} —— {item['summary']}")
    return 0


def _cmd_keyed_sub(args: argparse.Namespace) -> int:
    mode, text = _resolve_mode_text(args)
    key = _require_str(args, "key", "-k/--key")
    result = service.run_keyed_sub(mode, text, key)
    return _emit_result(args, result, command="keyed-sub", mode=mode)


def _cmd_affine(args: argparse.Namespace) -> int:
    mode, text = _resolve_mode_text(args)
    a = _require_int(args, "a", "-a")
    b = _require_int(args, "b", "-b")
    result = service.run_affine(mode, text, a, b)
    return _emit_result(args, result, command="affine", mode=mode)


def _cmd_vigenere(args: argparse.Namespace) -> int:
    mode, text = _resolve_mode_text(args)
    key = _require_str(args, "key", "-k/--key")
    result = service.run_vigenere(mode, text, key)
    return _emit_result(args, result, command="vigenere", mode=mode)


def _cmd_playfair(args: argparse.Namespace) -> int:
    mode, text = _resolve_mode_text(args)
    key = _require_str(args, "key", "-k/--key")
    filler = _str_opt(args, "filler")
    result = service.run_playfair(mode, text, key, "X" if filler is None else filler)
    return _emit_result(args, result, command="playfair", mode=mode)


def _cmd_hill(args: argparse.Namespace) -> int:
    mode, text = _resolve_mode_text(args)
    key = _require_str(args, "key", "-k/--key")
    filler = _str_opt(args, "filler")
    result = service.run_hill(mode, text, key, "X" if filler is None else filler)
    return _emit_result(args, result, command="hill", mode=mode)


def _make_ecb_handler(cipher: str) -> Callable[[argparse.Namespace], int]:
    def handler(args: argparse.Namespace) -> int:
        mode, text = _resolve_mode_text(args)
        key = _require_str(args, "key", "-k/--key")
        result = service.run_ecb(cipher, mode, text, key, key_hex=_bool_opt(args, "key_hex"))
        return _emit_result(args, result, command=cipher, mode=mode)

    return handler


def _cmd_rc4(args: argparse.Namespace) -> int:
    mode, text = _resolve_mode_text(args)
    key = _require_str(args, "key", "-k/--key")
    result = service.run_rc4(mode, text, key, key_hex=_bool_opt(args, "key_hex"))
    return _emit_result(args, result, command="rc4", mode=mode)


def _cmd_zuc(args: argparse.Namespace) -> int:
    mode, text = _resolve_mode_text(args)
    key = _require_str(args, "key", "-k/--key")
    iv = _require_str(args, "iv", "-i/--iv")
    result = service.run_zuc(
        mode,
        text,
        key,
        iv,
        key_hex=_bool_opt(args, "key_hex"),
        iv_hex=_bool_opt(args, "iv_hex"),
    )
    return _emit_result(args, result, command="zuc", mode=mode)


def _make_digest_handler(name: str) -> Callable[[argparse.Namespace], int]:
    def handler(args: argparse.Namespace) -> int:
        raw = _str_opt(args, "encrypt")
        if raw is None:
            raise CfmError("请用 -e/--encrypt 提供待哈希的文本。")
        result = service.run_digest(name, _read_text(raw))
        if _bool_opt(args, "json"):
            payload = {"ok": True, "command": name, "mode": "digest", "result": result}
            print(json.dumps(payload, ensure_ascii=False))
        else:
            print(result)
        return 0

    return handler


def _cmd_primes(args: argparse.Namespace) -> int:
    limit = _int_opt(args, "limit")
    values = service.run_primes(200 if limit is None else limit)
    if _bool_opt(args, "json"):
        payload = {"ok": True, "command": "primes", "result": values}
        print(json.dumps(payload, ensure_ascii=False))
    else:
        print(" ".join(str(value) for value in values))
    return 0


# ---------------------------------------------------------------------------
# 解析器构建
# ---------------------------------------------------------------------------


def _add_output_flags(parser: argparse.ArgumentParser) -> None:
    parser.add_argument("--json", action="store_true", help="以 JSON 输出，便于程序/agent 解析")


def _add_mode_args(parser: argparse.ArgumentParser) -> None:
    parser.add_argument("-e", "--encrypt", metavar="TEXT", help="加密：明文（用 - 从标准输入读取）")
    parser.add_argument(
        "-d", "--decrypt", metavar="TEXT", help="解密：密文或密文字符串（用 - 从标准输入读取）"
    )


def build_parser() -> argparse.ArgumentParser:
    """构建 ``cfm`` 的 argparse 解析器。"""
    parser = argparse.ArgumentParser(
        prog="cfm",
        description="CryptoFlyMaster：基于 cfm-core 的密码学工具箱。",
        epilog=(
            "示例:\n"
            "  cfm affine -e hello -a 5 -b 8\n"
            "  cfm vigenere -e ATTACKATDAWN -k LEMON\n"
            '  cfm aes -e "hello world" -k 0123456789abcdef\n'
            "  cfm sha1 -e abc\n"
            "  cfm primes -n 50\n\n"
            "交互界面: cfm console   算法清单: cfm list"
        ),
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    parser.add_argument(
        "--version", "-V", action="version", version=f"CryptoFlyMaster {__version__}"
    )
    parser.add_argument(
        "--console",
        "--nogui",
        dest="console_mode",
        action="store_true",
        help="启动交互式字符界面（--nogui 为兼容旧版别名）",
    )
    subparsers = parser.add_subparsers(dest="command", metavar="<命令>")

    console_parser = subparsers.add_parser(
        "console", aliases=["menu", "ui"], help="启动交互式字符界面"
    )
    console_parser.set_defaults(handler=_cmd_console)

    list_parser = subparsers.add_parser("list", help="列出全部算法")
    _add_output_flags(list_parser)
    list_parser.set_defaults(handler=_cmd_list)

    keyed_sub = subparsers.add_parser(
        "keyed-sub", aliases=["keyed_sub"], help="使用密钥的单表代替密码"
    )
    _add_mode_args(keyed_sub)
    keyed_sub.add_argument("-k", "--key", metavar="KEY", help="密钥（英文字母）")
    _add_output_flags(keyed_sub)
    keyed_sub.set_defaults(handler=_cmd_keyed_sub)

    affine = subparsers.add_parser("affine", help="仿射密码")
    _add_mode_args(affine)
    affine.add_argument("-a", metavar="A", type=int, help="密钥 a（必须与 26 互素）")
    affine.add_argument("-b", metavar="B", type=int, help="密钥 b")
    _add_output_flags(affine)
    affine.set_defaults(handler=_cmd_affine)

    vigenere = subparsers.add_parser("vigenere", help="维吉尼亚密码")
    _add_mode_args(vigenere)
    vigenere.add_argument("-k", "--key", metavar="KEY", help="密钥（英文字母）")
    _add_output_flags(vigenere)
    vigenere.set_defaults(handler=_cmd_vigenere)

    playfair = subparsers.add_parser("playfair", help="Playfair 密码")
    _add_mode_args(playfair)
    playfair.add_argument("-k", "--key", metavar="KEY", help="密钥（英文字母）")
    playfair.add_argument(
        "--filler", "--fill", metavar="CHAR", default="X", help="重复字母间的填充字符，默认 X"
    )
    _add_output_flags(playfair)
    playfair.set_defaults(handler=_cmd_playfair)

    hill = subparsers.add_parser("hill", help="希尔密码")
    _add_mode_args(hill)
    hill.add_argument("-k", "--key", metavar="MATRIX", help='方阵，如 "11 8; 3 7"')
    hill.add_argument(
        "--filler", "--fill", metavar="CHAR", default="X", help="补齐分组的字符，默认 X"
    )
    _add_output_flags(hill)
    hill.set_defaults(handler=_cmd_hill)

    for cipher, summary in (
        ("aes", "AES（ECB 模式，密钥 16/24/32 字节）"),
        ("des", "DES（ECB 模式，密钥 8 字节）"),
        ("sm4", "SM4（ECB 模式，密钥 16 字节）"),
    ):
        cipher_parser = subparsers.add_parser(cipher, help=summary)
        _add_mode_args(cipher_parser)
        cipher_parser.add_argument(
            "-k", "--key", metavar="KEY", help="密钥（UTF-8 文本或十六进制）"
        )
        cipher_parser.add_argument("--key-hex", action="store_true", help="把密钥按十六进制解释")
        _add_output_flags(cipher_parser)
        cipher_parser.set_defaults(handler=_make_ecb_handler(cipher))

    rc4 = subparsers.add_parser("rc4", help="RC4 流密码")
    _add_mode_args(rc4)
    rc4.add_argument("-k", "--key", metavar="KEY", help="密钥（UTF-8 文本或十六进制）")
    rc4.add_argument("--key-hex", action="store_true", help="把密钥按十六进制解释")
    _add_output_flags(rc4)
    rc4.set_defaults(handler=_cmd_rc4)

    zuc = subparsers.add_parser("zuc", help="ZUC 流密码")
    _add_mode_args(zuc)
    zuc.add_argument("-k", "--key", metavar="KEY", help="16 字节密钥（UTF-8 文本或十六进制）")
    zuc.add_argument("-i", "--iv", metavar="IV", help="16 字节初始向量（UTF-8 文本或十六进制）")
    zuc.add_argument("--key-hex", action="store_true", help="把密钥按十六进制解释")
    zuc.add_argument("--iv-hex", action="store_true", help="把 IV 按十六进制解释")
    _add_output_flags(zuc)
    zuc.set_defaults(handler=_cmd_zuc)

    for name, summary in (("sm3", "SM3 哈希"), ("sha1", "SHA-1 哈希")):
        digest = subparsers.add_parser(name, help=summary)
        digest.add_argument(
            "-e", "--encrypt", metavar="TEXT", help="待哈希的文本（用 - 从标准输入读取）"
        )
        _add_output_flags(digest)
        digest.set_defaults(handler=_make_digest_handler(name))

    primes = subparsers.add_parser("primes", help="输出不超过给定上限的素数")
    primes.add_argument("-n", "--limit", metavar="N", type=int, default=200, help="上限，默认 200")
    _add_output_flags(primes)
    primes.set_defaults(handler=_cmd_primes)

    return parser


def main(argv: Sequence[str] | None = None) -> int:
    """命令行入口，返回进程退出码。"""
    _configure_stdio()
    parser = build_parser()
    args = parser.parse_args(argv)
    if _bool_opt(args, "console_mode"):
        return _cmd_console(args)
    handler_attr = getattr(args, "handler", None)
    if handler_attr is None:
        parser.print_help()
        return 0
    handler = cast(Callable[[argparse.Namespace], int], handler_attr)
    try:
        return handler(args)
    except CfmError as exc:
        return _report_error(args, exc)


if __name__ == "__main__":  # pragma: no cover
    raise SystemExit(main())
