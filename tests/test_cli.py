"""命令行契约测试：参数化调用、JSON 输出、退出码与错误码。"""

from __future__ import annotations

import json
from io import StringIO

import pytest

from cfm import cli


def test_affine_encrypt_plain() -> None:
    assert cli.main(["affine", "-e", "hello", "-a", "5", "-b", "8"]) == 0


def test_affine_encrypt_output(capsys: pytest.CaptureFixture[str]) -> None:
    assert cli.main(["affine", "-e", "hello", "-a", "5", "-b", "8"]) == 0
    assert capsys.readouterr().out.strip() == "rclla"


def test_vigenere_json_output(capsys: pytest.CaptureFixture[str]) -> None:
    assert cli.main(["vigenere", "-e", "ATTACKATDAWN", "-k", "LEMON", "--json"]) == 0
    payload = json.loads(capsys.readouterr().out)
    assert payload["ok"] is True
    assert payload["result"] == "LXFOPVEFRNHR"


def test_keyed_sub_alias(capsys: pytest.CaptureFixture[str]) -> None:
    assert cli.main(["keyed_sub", "-e", "hello", "-k", "zebra"]) == 0
    assert capsys.readouterr().out.strip() == "fajjm"


def test_sha1_digest(capsys: pytest.CaptureFixture[str]) -> None:
    assert cli.main(["sha1", "-e", "abc"]) == 0
    assert capsys.readouterr().out.strip() == "a9993e364706816aba3e25717850c26c9cd0d89d"


def test_primes_output(capsys: pytest.CaptureFixture[str]) -> None:
    assert cli.main(["primes", "-n", "10"]) == 0
    assert capsys.readouterr().out.strip() == "2 3 5 7"


def test_aes_roundtrip(capsys: pytest.CaptureFixture[str]) -> None:
    key = "0123456789abcdef"
    assert cli.main(["aes", "-e", "hello world", "-k", key]) == 0
    ciphertext = capsys.readouterr().out.strip()
    assert cli.main(["aes", "-d", ciphertext, "-k", key]) == 0
    assert capsys.readouterr().out.strip() == "hello world"


def test_stdin_input(capsys: pytest.CaptureFixture[str], monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr("sys.stdin", StringIO("hello"))
    assert cli.main(["affine", "-e", "-", "-a", "5", "-b", "8"]) == 0
    assert capsys.readouterr().out.strip() == "rclla"


def test_domain_error_exit_code_and_stderr(capsys: pytest.CaptureFixture[str]) -> None:
    assert cli.main(["affine", "-e", "hello", "-a", "2", "-b", "3"]) == 1
    assert "互素" in capsys.readouterr().err


def test_domain_error_json(capsys: pytest.CaptureFixture[str]) -> None:
    assert cli.main(["affine", "-e", "hello", "-a", "2", "-b", "3", "--json"]) == 1
    payload = json.loads(capsys.readouterr().out)
    assert payload["ok"] is False
    assert payload["error"]["code"] == "invalid_key"


def test_missing_mode_is_domain_error(capsys: pytest.CaptureFixture[str]) -> None:
    assert cli.main(["affine", "-a", "5", "-b", "8"]) == 1
    assert "--encrypt" in capsys.readouterr().err


def test_list_json(capsys: pytest.CaptureFixture[str]) -> None:
    assert cli.main(["list", "--json"]) == 0
    payload = json.loads(capsys.readouterr().out)
    assert payload["ok"] is True
    assert len(payload["algorithms"]) == 13


def test_list_plain_contains_chinese(capsys: pytest.CaptureFixture[str]) -> None:
    assert cli.main(["list"]) == 0
    assert "仿射密码" in capsys.readouterr().out


def test_no_command_prints_help(capsys: pytest.CaptureFixture[str]) -> None:
    assert cli.main([]) == 0
    assert "cfm" in capsys.readouterr().out


def test_unknown_command_usage_error() -> None:
    with pytest.raises(SystemExit) as excinfo:
        cli.main(["does-not-exist"])
    assert excinfo.value.code == 2


def test_version(capsys: pytest.CaptureFixture[str]) -> None:
    with pytest.raises(SystemExit) as excinfo:
        cli.main(["--version"])
    assert excinfo.value.code == 0
    assert "CryptoFlyMaster" in capsys.readouterr().out


def test_playfair_fill_alias(capsys: pytest.CaptureFixture[str]) -> None:
    assert cli.main(["playfair", "-e", "hello world", "-k", "playfair", "--fill", "Q"]) == 0
    assert capsys.readouterr().out.strip()


def test_nogui_alias_starts_console(monkeypatch: pytest.MonkeyPatch) -> None:
    from cfm import console

    monkeypatch.setattr(console, "run", lambda: 0)
    assert cli.main(["--nogui"]) == 0
