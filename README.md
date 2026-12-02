# CryptoFlyMaster

一个基于 [cfm-core](https://github.com/rh666666/cfm-rs)（Rust 实现）的密码学工具箱：
覆盖古典密码、对称密码与哈希。核心算法全部由 cfm-core 提供，Python 侧只负责参数编排、
ECB 分组、PKCS#7 填充与错误映射。

- **参数化命令行 `cfm`**：`cfm <算法> -e/-d ...`，支持 `--json`，便于脚本与 agent 调用。
- **交互式字符界面**：`cfm console`，保留原产品“菜单选择 + 分步输入”的体验。
- **产品行为保持一致**：例如 Playfair 仍在重复字母之间插入填充字母。

## 环境与安装

需要 [uv](https://docs.astral.sh/uv/)。克隆后同步依赖：

```shell
git clone https://github.com/rh666666/CryptoFlyMaster.git
cd CryptoFlyMaster
uv sync
```

`cfm-core` 由仓库内的 `vendor/` 轮子供本地安装（见 `pyproject.toml` 的 `[tool.uv.sources]`）。
该轮子为 Windows x64（cp310-abi3）；其他平台请从
[cfm-rs](https://github.com/rh666666/cfm-rs) 构建对应轮子并替换 `vendor/` 中的文件。

## 快速开始

```shell
uv run cfm --help                      # 查看全部命令
uv run cfm list                        # 列出算法

uv run cfm affine -e hello -a 5 -b 8   # rclla
uv run cfm vigenere -e ATTACKATDAWN -k LEMON
uv run cfm playfair -e "hello world" -k playfair
uv run cfm hill -e hi -k "11 8; 3 7"

uv run cfm aes -e "hello world" -k 0123456789abcdef
uv run cfm sha1 -e abc
uv run cfm primes -n 50

uv run cfm console                     # 进入交互式字符界面
```

也可以 `uv run python -m cfm <命令>`。

## 算法与命令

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

### 通用规则

- `-e/--encrypt` 加密、`-d/--decrypt` 解密；`-e -` / `-d -` 表示从标准输入读取。
- 对称密码：明文按 UTF-8 编码，输出**十六进制密文**；解密输入十六进制密文，输出文本。
- `--json` 输出结构化结果；未加时只把结果写到标准输出，方便管道。
- 退出码：`0` 成功、`1` 领域错误、`2` 命令行用法错误。
- `cfm --console`（或兼容旧版的 `cfm --nogui`）等价于 `cfm console`，进入交互式界面。
- 错误码（`--json` 的 `error.code`）：`invalid_input`、`invalid_key`、`padding_error`、`backend_error`。

成功示例：

```json
{"ok": true, "command": "vigenere", "mode": "encrypt", "result": "LXFOPVEFRNHR"}
```

失败示例：

```json
{"ok": false, "command": "affine", "error": {"code": "invalid_key", "message": "仿射密码密钥 a 必须与 26 互素，否则不可逆。"}}
```

## 关于 Playfair

与市面上的 Playfair 在线工具不同，本项目直接采用**插入填充字母**的方式处理明文中的重复字母。

如明文 `hello world!`，对明文进行分组。

替换填充处理方式（将分组中重复的第二个字母替换为预先设定的填充）：

```
HE LX OW OR LD
```

本项目处理方式（在分组中重复字母之间插入填充）：

```
HE LX LO WO RL DX
```

## 项目结构

```
CryptoFlyMaster/
├── pyproject.toml            # 项目与工具链配置（uv / ruff / mypy / pytest）
├── uv.lock                   # 锁定依赖
├── src/cfm/
│   ├── cli.py                # 参数化 CLI（argparse）
│   ├── console.py            # 交互式字符界面
│   ├── service.py            # 文本/十六进制约定与编排
│   ├── catalog.py            # 算法元数据（CLI/界面/文档共用）
│   ├── errors.py             # 领域错误与后端错误映射
│   └── algorithms/           # 对 cfm-core 的类型化封装
│       ├── classical.py
│       ├── symmetric.py
│       ├── hashing.py
│       └── number_theory.py
├── stubs/                    # cfm-core / pyfiglet 的类型桩
├── tests/                    # 标准向量、契约与 CLI 测试
├── docs/cfm/SKILL.md         # cfm 使用指南（产品级 skill）
└── vendor/                   # 离线依赖轮子（cfm-core）
```

## 开发

```shell
uv run ruff check .            # 静态检查
uv run ruff format --check .   # 格式检查
uv run mypy                    # 严格类型检查
uv run pytest                  # 测试
```

核心算法由 cfm-core 的 Rust 实现保证；本仓库的测试重点在 Python 侧的调用参数、分组/填充
编排与错误映射，并用 NIST / GB/T 标准向量做回归。

## 说明

AES / DES / SM4 采用 ECB 模式并自动做 PKCS#7 填充，仅用于教学与工具场景，
**不要**用于保护真实敏感数据。请优先使用带认证的现代加密方案。

## 鸣谢

<a href='https://github.com/yanghe90'>@yanghe90</a>

<a href='https://github.com/chen22222222'>@chen22222222</a>

[@Onepear1](https://github.com/Onepear1)

核心算法重写：[cfm-rs](https://github.com/rh666666/cfm-rs)（cfm-core）。
