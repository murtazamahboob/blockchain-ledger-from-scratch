"""Demo: build, validate, prove, tamper and fork the demo ledger.

Run:  python examples/demo.py
Output is deterministic — logical timestamps and nonce search from 0,
so every run prints identical hashes and balances.
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from ledger.cli import run_demo  # noqa: E402


def main() -> None:
    sys.stdout.write(run_demo())


if __name__ == "__main__":
    main()
