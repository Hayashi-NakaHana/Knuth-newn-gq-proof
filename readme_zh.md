[English](README.md) | **简体中文**

# Knuth 的新版 RSA 习题

我找到了 Knuth《计算机程序设计艺术》新版习题 4.5.4–47 中两段密文各自的模立方根。这里公布一份 GQ + Fiat–Shamir 零知识证明，任何人都可以用 [Knuth 公布的数据](https://www-cs-faculty.stanford.edu/~knuth/newn) 独立验证。

## 验证公开证明

使用 Python 3.10 或更新版本。验证器只使用标准库，可以离线运行。

```sh
python3 verify.py knuth-proof.gq --expect-account 'GitHub:Hayashi-NakaHana'
```

显示 `VALID` 表示证明绑定到 `GitHub:Hayashi-NakaHana`，并证明了对两段密文各自一个模立方根的掌握。两个立方根仍然保密。

[下载证明](knuth-proof.gq)。证明文件的 SHA-256 校验值为 `6f846102b17d2cca1b1d37c35df534752cd5e5c0558224b5dc4b306f05596e19`。

## 验证过程

设 $N$ 为 Knuth 公布的模数，$c_1,c_2$ 为他公布的两个密文。秘密整数 $x_1,x_2$ 满足 $x_i^3\equiv c_i\pmod N$。整个证明共 81 轮，每轮的两个密文共用一个挑战。

### 1. 从文件里读出挑战和应答

`knuth-proof.gq` 按顺序存放以下字段。

| 字段 | 大小 | 内容 |
| --- | ---: | --- |
| 文件格式标记 | 4 字节 | 十六进制 `4b 47 51 02` |
| 账号长度 | 2 字节 | 无符号整数 `23` |
| 账号 | 23 字节 | ASCII 文字 `GitHub:Hayashi-NakaHana` |
| 挑战整数 $C$ | 17 字节 | 无符号大整数，满足 $0\le C<3^{81}$ |
| 应答 | 162 × 132 字节 | 无符号大整数，每轮先存第一段密文的应答，再存第二段的应答 |

文件中的整数均把最高位的字节放在最前面。将 $C$ 写成固定 81 位的三进制数，从左到右依次作为各轮的挑战 $b_1,\ldots,b_{81}$。

### 2. 用应答恢复承诺

第 $j$ 轮中，第 $i$ 段密文的 GQ 等式是 $z_{i,j}^3\equiv A_{i,j}c_i^{b_j}\pmod N$。这是因为应答是 $u_{i,j}x_i^{b_j}\bmod N$，承诺是 $u_{i,j}^3\bmod N$，其中 $u_{i,j}$ 是这一轮为这段密文选的随机数。

验证者检查每个应答都在 1 到 $N-1$ 之间且与 $N$ 互素，再用应答 $z_{i,j}$、密文 $c_i$ 和挑战 $b_j$ 恢复承诺。

$$
A_{i,j}=z_{i,j}^3\,(c_i^{b_j})^{-1}\bmod N.
$$

### 3. 重新哈希并核对

把恢复出的承诺和公开数据按下面的顺序拼接成一个字节串。

```text
GitHub:Hayashi-NakaHana || N || c1 || c2 || A(1,1) || A(2,1) || … || A(1,81) || A(2,81)
```

`||` 表示字节直接相连。开头是 `GitHub:Hayashi-NakaHana` 的 23 个 ASCII 字节。每个整数固定用 132 字节无符号编码，最高位的字节放在最前面。整串哈希输入共 21,803 字节。

验证器用 Python 的 `hashlib.sha256`，调用的是 NIST **FIPS PUB 180-4《安全哈希标准》2015 年 8 月版第 6.2 节**规定的 SHA-256 算法。 [NIST 标准原文](https://nvlpubs.nist.gov/nistpubs/FIPS/NIST.FIPS.180-4.pdf)

SHA-256 输出 32 字节。把它们按无符号字符顺序读成一个整数 $H$，也就是第一个字节的数值乘以 $256^{31}$，最后一个字节的数值乘以 $256^0$，所有项加起来。再用 $H$ 除以 $3^{81}$ 取余。这个余数等于文件里读出的 $C$，验证就通过。

```python
digest = sha256(transcript).digest()
H = int.from_bytes(digest, "big", signed=False)
accept = (H % 3**81 == C)
```

## 参考资料

- [Knuth 的说明和新版题目数据](https://cs.stanford.edu/~knuth/news12.html)
- [Bellare 与 Palacio 的 GQ 识别协议，图 2](https://www.iacr.org/archive/crypto2002/24420162/24420162.pdf)
- [Fiat 与 Shamir 的原论文](https://mit6875.github.io/PAPERS/Fiat-Shamir.pdf)
