"""Verify the public proof for Knuth's revised RSA puzzle."""

import argparse
from hashlib import sha256
from math import gcd
from pathlib import Path
import re
import sys

MAGIC = b"KGQ\x02"
ROUNDS = 81
INTEGER_BYTES = 132
CHALLENGE_BYTES = 17
CHALLENGE_COUNT = 3**ROUNDS
ACCOUNT_LABEL = re.compile(rb"GitHub:[A-Za-z0-9-]{1,39}")
MAX_ACCOUNT_BYTES = len(b"GitHub:") + 39
HEADER_BYTES = len(MAGIC) + 2
RESPONSE_BYTES = 2 * ROUNDS * INTEGER_BYTES
MAX_PROOF_BYTES = HEADER_BYTES + MAX_ACCOUNT_BYTES + CHALLENGE_BYTES + RESPONSE_BYTES
NEWN_SHA256 = "7d66cd2e21d39b1ea913d2b6ebe357f403191f109989e24f6db0082f04381112"


def load_knuth() -> tuple[int, int, int]:
    data = Path(__file__).with_name("newn.txt").read_bytes()
    if sha256(data).hexdigest() != NEWN_SHA256:
        raise ValueError("newn.txt does not match the pinned Stanford puzzle.")
    modulus, c1, c2 = (int(line.split(b" = ", 1)[1]) for line in data.splitlines())
    return modulus, c1, c2


def verify(proof: bytes) -> str:
    if not proof.startswith(MAGIC):
        raise ValueError("Unrecognized proof format.")
    account_size = int.from_bytes(proof[len(MAGIC):HEADER_BYTES], "big")
    account_end = HEADER_BYTES + account_size
    response_start = account_end + CHALLENGE_BYTES
    if not 1 <= account_size <= MAX_ACCOUNT_BYTES or len(proof) != response_start + RESPONSE_BYTES:
        raise ValueError("Invalid account length or proof size.")
    account = proof[HEADER_BYTES:account_end]
    if not ACCOUNT_LABEL.fullmatch(account):
        raise ValueError("Invalid account label.")
    challenge = int.from_bytes(proof[account_end:response_start], "big")
    if challenge >= CHALLENGE_COUNT:
        raise ValueError("Challenge out of range.")

    # Repeated division yields the ternary digits from right to left.
    digits = [0] * ROUNDS
    remaining = challenge
    for index in reversed(range(ROUNDS)):
        remaining, digits[index] = divmod(remaining, 3)

    modulus, c1, c2 = load_knuth()
    digest = sha256(account)
    for value in (modulus, c1, c2):
        digest.update(value.to_bytes(INTEGER_BYTES, "big"))

    inverses = (pow(c1, -1, modulus), pow(c2, -1, modulus))
    offset = response_start
    for digit in digits:
        for inverse in inverses:
            response = int.from_bytes(proof[offset:offset + INTEGER_BYTES], "big")
            if not 0 < response < modulus or gcd(response, modulus) != 1:
                raise ValueError("A response is outside the group of units.")
            commitment = pow(response, 3, modulus) * pow(inverse, digit, modulus) % modulus
            digest.update(commitment.to_bytes(INTEGER_BYTES, "big"))
            offset += INTEGER_BYTES
    if int.from_bytes(digest.digest(), "big") % CHALLENGE_COUNT != challenge:
        raise ValueError("The reconstructed commitments produce a different challenge.")
    return account.decode("ascii")


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("proof", type=Path)
    parser.add_argument("--expect-account", "--expect-statement", help="Require this exact account label.")
    args = parser.parse_args()
    try:
        with args.proof.open("rb") as source:
            data = source.read(MAX_PROOF_BYTES + 1)
        account = verify(data)
        if args.expect_account is not None and account != args.expect_account:
            raise ValueError("The proof is bound to a different account.")
    except (OSError, ValueError) as error:
        print(f"INVALID: {error}", file=sys.stderr)
        return 1
    print("VALID: proof of knowledge of both modular cube roots for Knuth's newn puzzle.")
    print(f"Bound account: {account}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
