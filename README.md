# Blockchain Ledger from Scratch — Hash-Chained Blocks, Merkle Proofs & Proof-of-Work in Pure Python

A complete blockchain ledger built from scratch in pure stdlib Python: SHA-256 hash-chained blocks, Merkle trees with inclusion proofs, proof-of-work mining with adjustable difficulty, and full-chain validation that pinpoints the first invalid block. Fully offline and deterministic — no keys, no network, no real funds, no API key.

## Features

- **Hash-chained blocks from scratch** — genesis block with opening balances, previous-hash links, canonical-JSON block headers hashed with SHA-256.
- **Merkle tree with inclusion proofs** — per-block Merkle root over transactions, proof paths (sibling hash + side) that verify for included transactions and fail for excluded ones.
- **Proof-of-work mining** — adjustable difficulty (leading hex zeroes), nonce search from 0, so the winning nonce is reproducible run after run.
- **Full-chain validation** — replays every rule (hash links, Merkle roots, proof of work, balances / double-spend) and reports the first invalid block with a reason.
- **Tamper demo** — mutate a past transaction and watch validation pinpoint exactly the mutated block.
- **Fork choice** — longest *valid* chain wins; a longer invalid chain loses, and equal-length valid chains keep the first-seen one.
- **Deterministic by design** — timestamps are a logical counter, never wall-clock time, so two runs produce byte-identical chains and exports.
- **SVG chain diagram + JSON export** — a dark-mode block diagram and a stable, sorted JSON dump of the whole chain.
- **Fictional data only** — invented accounts (Amina, Bilal, Chen, Dana) and amounts; the `GENESIS` sender mints opening balances in block 0 and can never mint again.

## Example output

```text
=== Blockchain Ledger from Scratch — demo ===

block 0: 4 txs, nonce 59, hash 0083ae415ab9…, prev 000000000000…
block 1: 2 txs, nonce 68, hash 00643d2847be…, prev 0083ae415ab9…
block 2: 2 txs, nonce 550, hash 004bce75cd6b…, prev 00643d2847be…
block 3: 1 txs, nonce 605, hash 0093b8ad0767…, prev 004bce75cd6b…

Balances after replay:
  Amina: 65
  Bilal: 90
  Chen: 75
  Dana: 50

Validation: OK (valid)
Merkle proof for block 1 tx 0: included=True, excluded tx verifies=False
Tamper demo (block 1 amount 30 -> 999): valid=False, first invalid block=1 (merkle root mismatch)
Fork choice: main chain 4 blocks vs fork 3 blocks -> winner has 4 blocks
```

Mining effort for the same block at rising difficulty (benchmark):

```text
difficulty 1: nonce 1, hash 0c1ab92a5159…
difficulty 2: nonce 228, hash 0031f5230867…
difficulty 3: nonce 14741, hash 00001facdde9…
```

## Installation

```bash
python -m venv .venv
.venv/bin/pip install -r requirements.txt   # runtime is stdlib-only; installs pytest for tests
.venv/bin/pip install -e .                  # optional: provides the `ledger` command
```

Requires Python 3.10+. No runtime dependencies.

## Usage

```bash
python examples/demo.py          # build, validate, prove, tamper, fork
python examples/benchmark.py     # mining effort vs difficulty, validation vs length
ledger demo                      # same demo via the installed CLI
ledger validate                  # valid=True first_invalid=None reason=valid
ledger export --out outputs/chain.json
ledger diagram --out outputs/chain.svg
python -m pytest -q              # 33 tests
```

Library use:

```python
from ledger import Blockchain, Transaction

chain = Blockchain(difficulty=2, genesis_allocations={"Amina": 100, "Bilal": 80})
chain.add_block([Transaction("Amina", "Bilal", 30)])
print(chain.balances())          # {'Amina': 70, 'Bilal': 110}
print(chain.validate())          # (True, None, 'valid')
proof = chain.proof_for(1, 0)
print(chain.verify_tx(1, 0, proof))  # True
```

## How it works

1. **Transactions** are validated (positive integer amount, distinct non-empty parties) and replayed in order, so a sender can never spend coins they do not yet have — including two spends inside the same block.
2. Each block stores the **Merkle root** of its transactions. Odd levels duplicate the last node; an empty block hashes the empty string.
3. The block header (`index`, logical `timestamp`, `previous_hash`, `merkle_root`, `nonce`) is hashed as canonical JSON. Mining increments the nonce from 0 until the hash meets the difficulty target.
4. **Validation** walks the chain once, checking index sequence, hash links, strictly increasing logical timestamps, Merkle roots, block hashes, proof of work and balances — and stops at the first failure, naming the block and the rule.
5. **Fork choice** validates both candidates and keeps the longest valid one (first-seen on ties).

## Honest limitations

This is a teaching ledger, not a cryptocurrency: there are no digital signatures or key pairs (anyone can write a transaction naming any sender — balances are the only guard), no peer network, no difficulty retargeting schedule (difficulty is fixed per chain; the benchmark shows how nonce effort grows with it), and proof of work over hex-zero targets is a toy difficulty scale. It proves the ledger mechanics — chaining, Merkle proofs, mining, validation, fork choice — correct and deterministic on small chains; it does not secure real value.

## Project structure

```text
blockchain-ledger-from-scratch/
├── examples/
│   ├── benchmark.py      # mining effort vs difficulty, validation vs length
│   └── demo.py           # the deterministic demo ledger
├── src/ledger/
│   ├── __init__.py       # public API
│   ├── __main__.py       # python -m ledger
│   ├── chain.py          # Transaction, Block, Blockchain, fork choice
│   ├── cli.py            # ledger demo|validate|export|diagram
│   ├── diagram.py        # SVG chain diagram
│   └── merkle.py         # Merkle root, inclusion proofs, verification
├── tests/                # 33 tests (merkle, chain, validation, cli/diagram)
├── LICENSE
├── pyproject.toml
├── README.md
└── requirements.txt
```

## Tech stack

Python 3.10+ standard library only (`hashlib`, `json`, `dataclasses`, `argparse`). Tests use pytest 9.2.0. Fully offline, deterministic, no model or API key.

## License

MIT — see [LICENSE](LICENSE).
