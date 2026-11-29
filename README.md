**English** | [简体中文](readme_zh.md)

# Knuth’s revised RSA puzzle

I found a modular cube root for each of the two ciphertexts in Knuth’s revised Exercise 4.5.4–47 of *The Art of Computer Programming*. This repository publishes a GQ + Fiat–Shamir zero-knowledge proof of that knowledge. Anyone can verify it using [Knuth’s public data](https://www-cs-faculty.stanford.edu/~knuth/newn).

## Verify the published proof

Use Python 3.10 or later. The verifier runs offline and uses the standard library.

```sh
python3 verify.py knuth-proof.gq --expect-account 'GitHub:Hayashi-NakaHana'
```

A `VALID` result verifies that the proof is bound to `GitHub:Hayashi-NakaHana` and demonstrates knowledge of a modular cube root for each ciphertext. The two roots stay private.

[Download the proof](knuth-proof.gq). The SHA-256 checksum of the file is `6f846102b17d2cca1b1d37c35df534752cd5e5c0558224b5dc4b306f05596e19`.

## How verification works

Let $N$ be Knuth’s modulus and let $c_1,c_2$ be his published ciphertexts. The private integers $x_1,x_2$ satisfy $x_i^3\equiv c_i\pmod N$. The verification uses 81 rounds, with one challenge shared by the two ciphertexts in each round.

### 1. Read the challenge and responses

The file `knuth-proof.gq` contains these fields in order.

| Field | Size | Contents |
| --- | ---: | --- |
| Format marker | 4 bytes | Hexadecimal `4b 47 51 02` |
| Account length | 2 bytes | Unsigned integer `23` |
| Account | 23 bytes | ASCII text `GitHub:Hayashi-NakaHana` |
| Challenge integer $C$ | 17 bytes | Unsigned integer with $0\le C<3^{81}$ |
| Responses | 162 × 132 bytes | Unsigned integers, first ciphertext then second in each round |

File integers are stored most significant byte first. Write $C$ as a fixed-width 81-digit base-three number and read its digits from left to right as the challenges $b_1,\ldots,b_{81}$.

### 2. Recover the commitments

In round $j$, the GQ relation for ciphertext $i$ is $z_{i,j}^3\equiv A_{i,j}c_i^{b_j}\pmod N$. This follows because the response is $u_{i,j}x_i^{b_j}\bmod N$ and the commitment is $u_{i,j}^3\bmod N$, where $u_{i,j}$ is a random value for that round and ciphertext.

The verifier checks that each response is between 1 and $N-1$ and coprime to $N$, then recovers the commitment from $z_{i,j}$, $c_i$ and $b_j$.

$$
A_{i,j}=z_{i,j}^3\,(c_i^{b_j})^{-1}\bmod N.
$$

### 3. Hash the recovered transcript and compare

Concatenate the bytes in the following order.

```text
GitHub:Hayashi-NakaHana || N || c1 || c2 || A(1,1) || A(2,1) || … || A(1,81) || A(2,81)
```

`||` denotes byte concatenation. The hash input contains the 23 literal ASCII bytes of the account, followed by unsigned integers of exactly 132 bytes each, most significant byte first. The total is 21,803 bytes.

The verifier uses the SHA-256 algorithm specified in `6.2 of NIST **FIPS PUB 180-4, *Secure Hash Standard*, August 2015**, through Python’s `hashlib.sha256`. [NIST standard](https://nvlpubs.nist.gov/nistpubs/FIPS/NIST.FIPS.180-4.pdf)

SHA-256 returns a 32-byte digest. Read those bytes as one unsigned big-endian integer $H$. The first byte contributes its value times $256^{31}$, and the last byte contributes its value times $256^0$. Divide $H$ by $3^{81}$ and take the remainder. Verification succeeds when that remainder equals the $C$ read from the proof file.

```python
digest = sha256(transcript).digest()
H = int.from_bytes(digest, "big", signed=False)
accept = (H % 3**81 == C)
```

## References

- [Knuth’s announcement and revised puzzle data](https://cs.stanford.edu/~knuth/news12.html)
- [Bellare and Palacio, *GQ and Schnorr Identification Schemes*, Fig. 2](https://www.iacr.org/archive/crypto2002/24420162/24420162.pdf)
- [Fiat and Shamir, *How to Prove Yourself*](https://mit6875.github.io/PAPERS/Fiat-Shamir.pdf)
