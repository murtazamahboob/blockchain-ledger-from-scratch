"""Benchmark: mining effort vs difficulty, and validation cost vs length.

Run:  python examples/benchmark.py
Deterministic: nonce search always starts at 0 over fixed headers.
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from ledger import Blockchain, Transaction  # noqa: E402


def main() -> None:
    print("=== mining effort (nonce of block 1, same transactions) ===")
    for difficulty in (1, 2, 3):
        chain = Blockchain(difficulty=difficulty, genesis_allocations={"Amina": 100, "Bilal": 50})
        block = chain.add_block([Transaction("Amina", "Bilal", 10)])
        print(f"difficulty {difficulty}: nonce {block.nonce}, hash {block.hash[:12]}…")

    print()
    print("=== validation (blocks replayed, verdict) ===")
    for n_blocks in (1, 5, 10):
        chain = Blockchain(difficulty=1, genesis_allocations={"Amina": 10_000})
        for _ in range(n_blocks):
            chain.add_block([Transaction("Amina", "Bilal", 1)])
        ok, bad, reason = chain.validate()
        print(f"chain of {len(chain)} blocks: valid={ok} ({reason})")


if __name__ == "__main__":
    main()
