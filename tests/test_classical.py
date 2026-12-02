"""古典密码封装的行为测试：标准向量、大小写/标点保留、产品化的填充方式。"""

from __future__ import annotations

import pytest

from cfm.algorithms import classical
from cfm.errors import InvalidKeyError


def test_affine_matches_reference_and_roundtrips() -> None:
    assert classical.affine_encrypt("hello", 5, 8) == "rclla"
    assert classical.affine_decrypt("rclla", 5, 8) == "hello"


def test_affine_preserves_case_and_punctuation() -> None:
    cipher = classical.affine_encrypt("HeLLo, World!", 5, 8)
    assert cipher == "RcLLa, Oaplx!"
    assert classical.affine_decrypt(cipher, 5, 8) == "HeLLo, World!"


def test_affine_rejects_non_coprime_key() -> None:
    with pytest.raises(InvalidKeyError):
        classical.affine_encrypt("hello", 2, 3)


def test_vigenere_matches_reference_and_roundtrips() -> None:
    assert classical.vigenere_encrypt("ATTACKATDAWN", "LEMON") == "LXFOPVEFRNHR"
    assert classical.vigenere_decrypt("LXFOPVEFRNHR", "LEMON") == "ATTACKATDAWN"


def test_vigenere_preserves_case() -> None:
    assert classical.vigenere_encrypt("Hello, World!", "LEMON") == "Sixzb, Hsdzq!"


def test_vigenere_rejects_key_without_letters() -> None:
    with pytest.raises(InvalidKeyError):
        classical.vigenere_encrypt("hello", "123")


def test_keyed_sub_matches_reference_and_roundtrips() -> None:
    assert classical.keyed_sub_encrypt("hello", "zebra") == "fajjm"
    assert classical.keyed_sub_decrypt("fajjm", "zebra") == "hello"


def test_keyed_sub_build_alphabet() -> None:
    alphabet = classical.keyed_sub_build_alphabet("zebra")
    assert len(alphabet) == 26
    assert alphabet[:5] == ["z", "e", "b", "r", "a"]


def test_playfair_inserts_filler_between_duplicates() -> None:
    # 产品设计：在重复字母之间插入填充（HE LX LO WO RL DX），而非替换第二个字母。
    cipher = classical.playfair_encrypt("hello world", "playfair")
    assert cipher == "KGYVRVVQGRCZ"
    assert classical.playfair_decrypt(cipher, "playfair") == "HELXLOWORLDX"


def test_playfair_custom_filler() -> None:
    assert classical.playfair_decrypt(classical.playfair_encrypt("aabb", "key", "Q"), "key", "Q")


def test_hill_matches_reference() -> None:
    assert classical.hill_encrypt("hi", [[11, 8], [3, 7]]) == "XI"
    assert classical.hill_decrypt("XI", [[11, 8], [3, 7]]) == "HI"


def test_hill_pads_short_block_with_filler() -> None:
    cipher = classical.hill_encrypt("hello", [[11, 8], [3, 7]])
    assert cipher == "LGYJPN"
    assert classical.hill_decrypt(cipher, [[11, 8], [3, 7]]) == "HELLOX"


def test_hill_custom_filler_roundtrip() -> None:
    cipher = classical.hill_encrypt("hello", [[11, 8], [3, 7]], filler="Q")
    assert classical.hill_decrypt(cipher, [[11, 8], [3, 7]]) == "HELLOQ"


def test_hill_rejects_singular_matrix() -> None:
    with pytest.raises(InvalidKeyError):
        classical.hill_encrypt("hi", [[1, 2], [2, 4]])
