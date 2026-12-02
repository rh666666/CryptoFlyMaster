"""交互式界面的冒烟与导航测试。"""

from __future__ import annotations

import builtins
from collections.abc import Iterable

import pytest

from cfm import console


def _feed(monkeypatch: pytest.MonkeyPatch, values: Iterable[str]) -> None:
    iterator = iter(values)
    monkeypatch.setattr(builtins, "input", lambda *_: next(iterator))


def test_console_exits_on_q(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(builtins, "input", lambda *_: "q")
    assert console.run() == 0


def test_console_runs_algorithm_then_back_and_quit(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    # 进入 keyed-sub -> 加密 -> hello/zebra -> 回车 -> 返回 -> 退出
    _feed(monkeypatch, ["1", "1", "hello", "zebra", "", "b", "q"])
    assert console.run() == 0
    assert "fajjm" in capsys.readouterr().out


def test_console_invalid_choice_then_quit(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    _feed(monkeypatch, ["zzz", "", "q"])
    assert console.run() == 0
    assert "输入有误" in capsys.readouterr().out


def test_console_quit_inside_submenu(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    # 进入 affine 后直接 q，应退出整个界面而不是只返回上层菜单。
    _feed(monkeypatch, ["2", "q"])
    assert console.run() == 0
