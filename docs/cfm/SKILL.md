---
name: cfm
description: CryptoFlyMaster（cfm）命令行与 cfm-core 的使用指南：如何用参数化命令加解密、哈希、求素数，如何读取 JSON 输出与错误码，以及如何直接调用 cfm-core 的 Python API。
---

# cfm 使用指南

CryptoFlyMaster 是一个基于 **cfm-core**（Rust 实现）的密码学工具箱。核心算法全部由
cfm-core 提供，Python 侧只负责参数编排、ECB 分组与 PKCS#7 填充、以及错误映射。

本技能面向需要“调用”而非“修改”该工具的 agent 与脚本。

## 何时使用

- 需要做古典密码（仿射、维吉尼亚、单表代替、Playfair、希尔）的加解密；
- 需要 AES / DES / SM4（ECB）或 RC4 / ZUC 流密码运算；
- 需要 SHA-1 / SM3 摘要或素数表；
- 需要在脚本里稳定地拿结构化结果（`--json`）与退出码。

## 运行方式

在项目根目录（已 `uv sync`）下任选其一：

```bash
uv run cfm --help                 # 经 uv 运行
uv run python -m cfm --help
cfm --help                        # 若已把该包安装进当前环境
```

非交互场景一律使用“算法子命令 + `-e/-d`”的写法，不要用 `cfm console`（那会进入交互菜单）。

## 通用约定

- `-e/--encrypt TEXT` 加密；`-d/--decrypt TEXT` 解密；只有古典与对称密码同时支持两者。
- `-e -` 或 `-d -` 表示从标准输入读取文本。
- `-k/--key KEY` 指定密钥；`--key-hex` 表示把密钥按十六进制解释。
- 对称密码：明文按 UTF-8 编码，输出为**十六进制密文**；解密时输入十六进制密文，输出文本。
- `--json` 输出机器可读结构；不加则只把结果打印到标准输出，便于管道。
- 退出码：`0` 成功；`1` 领域错误（密钥/输入/填充等）；`2` 命令行用法错误。
- 哈希与对称解密要求结果能按 UTF-8 解码，否则会报 `invalid_input`。

各算法的命令与关键参数：

| 命令 | 说明 | 关键参数 |
| --- | --- | --- |
| `cfm keyed-sub` | 使用密钥的单表代替 | `-k` |
| `cfm affine` | 仿射密码 | `-a`（与 26 互素）、`-b` |
| `cfm vigenere` | 维吉尼亚密码 | `-k` |
| `cfm playfair` | Playfair 密码 | `-k`、`--filler`（默认 X） |
| `cfm hill` | 希尔密码 | `-k "11 8; 3 7"`、`--filler` |
| `cfm aes` | AES-ECB | `-k`（16/24/32 字节）、`--key-hex` |
| `cfm des` | DES-ECB | `-k`（8 字节）、`--key-hex` |
| `cfm sm4` | SM4-ECB | `-k`（16 字节）、`--key-hex` |
| `cfm rc4` | RC4 流密码 | `-k`、`--key-hex` |
| `cfm zuc` | ZUC 流密码 | `-k`、`-i/--iv`（均 16 字节）、`--key-hex`、`--iv-hex` |
| `cfm sm3` | SM3 摘要 | `-e` 待哈希文本 |
| `cfm sha1` | SHA-1 摘要 | `-e` 待哈希文本 |
| `cfm primes` | 素数表 | `-n/--limit`（默认 200） |
| `cfm list` | 列出全部算法 | `--json` |

## 示例

```bash
# 古典密码
cfm affine -e "hello" -a 5 -b 8                 # rclla
cfm affine -d "rclla" -a 5 -b 8                 # hello
cfm vigenere -e "ATTACKATDAWN" -k LEMON         # LXFOPVEFRNHR
cfm playfair -e "hello world" -k playfair       # KGYVRVVQGRCZ
cfm hill -e "hi" -k "11 8; 3 7"                 # XI

# 对称密码（明文 -> 十六进制密文）
cfm aes -e "hello world" -k 0123456789abcdef
cfm aes -d "<十六进制密文>" -k 0123456789abcdef
cfm zuc -e "hello" -k 0123456789abcdef -i fedcba9876543210

# 哈希与素数
cfm sha1 -e abc
cfm sm3 -e abc
cfm primes -n 30

# 机器可读输出
cfm vigenere -e "ATTACKATDAWN" -k LEMON --json
# {"ok": true, "command": "vigenere", "mode": "encrypt", "result": "LXFOPVEFRNHR"}
```

## JSON 输出格式

成功：

```json
{"ok": true, "command": "aes", "mode": "encrypt", "result": "<hex>"}
```

失败（`--json` 时也写到标准输出，退出码为 1）：

```json
{"ok": false, "command": "affine", "error": {"code": "invalid_key", "message": "..."}}
```

错误码：`invalid_input`、`invalid_key`、`padding_error`、`backend_error`。

`cfm list --json` 返回 `{"ok": true, "algorithms": [{slug,title,summary,category}, ...]}`。

## 行为要点

- **Playfair**：沿用本项目产品设计——在重复字母之间“插入”填充字母（如 `hello world` 分组为
  `HE LX LO WO RL DX`），而不是替换第二个字母。解密结果会保留补入的填充字母。
- **Hill**：密钥为模 26 方阵，如 `"11 8; 3 7"`；明文不足一个分组时用 `--filler` 补齐（默认 X）。
- **AES/DES/SM4**：ECB 模式 + PKCS#7 填充；ECB 仅用于教学/工具场景，不要用于保护真实敏感数据。
- **ZUC**：密钥与 IV 都必须 16 字节；明文按 UTF-8 编码后与密钥流异或。
- 古典密码保留大小写与标点，只变换字母。

## 直接使用 cfm-core（更底层）

如需在 Python 中绕过产品包装，可直接调用 cfm-core：

```python
import cfm_core

cfm_core.classical.affine_encrypt("hello", 5, 8)       # -> 'rclla'
cfm_core.symmetric.aes_encrypt_ecb(block16, key16)     # -> bytes（单分组，无填充）
cfm_core.symmetric.rc4_crypt(b"data", b"key")          # -> bytes
cfm_core.hash.sm3_hex(b"abc")                          # -> 十六进制 str
cfm_core.math.sieve(30)                                # -> [2, 3, 5, 7, ...]
```

注意 cfm-core 的 `*_encrypt_ecb` 只处理**单个分组**、不做填充；多分组与 PKCS#7 由
`cfm.algorithms.symmetric` 完成。

## 常见问题

- `invalid_key` + “AES 密钥长度必须为 16、24 或 32 字节”：密钥字节数不对，或未加 `--key-hex`。
- `invalid_input` + “密文必须是合法的十六进制字符串”：解密输入的密文格式不对。
- `invalid_key` + “密钥矩阵在模 26 下不可逆”：换一个行列式与 26 互素的 Hill 密钥矩阵。
