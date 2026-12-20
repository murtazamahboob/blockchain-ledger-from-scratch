"""Hash-chained ledger with proof-of-work, from scratch.

Design choices that keep the demo deterministic and offline:

- Timestamps are a logical counter (the block index by default), never
  wall-clock time, so two runs produce byte-identical chains.
- Transactions are fictional transfers between invented accounts.
  There are no keys, no signatures, no network and no real funds;
  the "GENESIS" sender mints the opening balances in block 0.
- Mining searches nonces from 0 upward until the block hash starts
  with ``difficulty`` hex zeroes, so the winning nonce is reproducible.
- Validation replays every rule (hash links, Merkle roots, proof of
  work, balances / double-spend) and reports the first invalid block.
"""

from __future__ import annotations

import copy
import hashlib
import json
from dataclasses import asdict, dataclass, field
from typing import Dict, List, Optional, Sequence, Tuple

from .merkle import merkle_proof, merkle_root, verify_proof

GENESIS_SENDER = "GENESIS"
ZERO_HASH = "0" * 64


@dataclass(frozen=True)
class Transaction:
    sender: str
    recipient: str
    amount: int

    def __post_init__(self) -> None:
        if not isinstance(self.amount, int) or isinstance(self.amount, bool):
            raise ValueError("amount must be an integer")
        if self.amount <= 0:
            raise ValueError("amount must be positive")
        if not self.sender or not self.recipient:
            raise ValueError("sender and recipient must be non-empty")
        if self.sender == self.recipient:
            raise ValueError("sender and recipient must differ")

    def to_dict(self) -> dict:
        return asdict(self)


@dataclass
class Block:
    index: int
    timestamp: int
    transactions: Tuple[Transaction, ...]
    previous_hash: str
    merkle_root: str
    nonce: int = 0
    hash: str = ""

    def header_dict(self) -> dict:
        return {
            "index": self.index,
            "timestamp": self.timestamp,
            "previous_hash": self.previous_hash,
            "merkle_root": self.merkle_root,
            "nonce": self.nonce,
        }

    def compute_hash(self) -> str:
        canonical = json.dumps(self.header_dict(), sort_keys=True, separators=(",", ":"))
        return hashlib.sha256(canonical.encode("utf-8")).hexdigest()

    def mine(self, difficulty: int) -> str:
        target = "0" * difficulty
        self.nonce = 0
        self.hash = self.compute_hash()
        while not self.hash.startswith(target):
            self.nonce += 1
            self.hash = self.compute_hash()
        return self.hash

    def to_dict(self) -> dict:
        data = self.header_dict()
        data["transactions"] = [tx.to_dict() for tx in self.transactions]
        data["hash"] = self.hash
        return data


@dataclass
class Blockchain:
    difficulty: int = 2
    chain: List[Block] = field(default_factory=list)

    def __init__(self, difficulty: int = 2, genesis_allocations: Optional[Dict[str, int]] = None):
        if difficulty < 0:
            raise ValueError("difficulty must be >= 0")
        self.difficulty = difficulty
        self.chain = []
        allocations = genesis_allocations or {}
        genesis_txs = tuple(
            Transaction(GENESIS_SENDER, account, amount)
            for account, amount in sorted(allocations.items())
        )
        genesis = Block(
            index=0,
            timestamp=0,
            transactions=genesis_txs,
            previous_hash=ZERO_HASH,
            merkle_root=merkle_root([tx.to_dict() for tx in genesis_txs]),
        )
        genesis.mine(self.difficulty)
        self.chain.append(genesis)

    # -- balances ------------------------------------------------------
    def balances(self, chain: Optional[Sequence[Block]] = None) -> Dict[str, int]:
        """Replay the chain; GENESIS allocations mint, others move funds."""
        result: Dict[str, int] = {}
        for block in (self.chain if chain is None else chain):
            for tx in block.transactions:
                if tx.sender != GENESIS_SENDER:
                    result[tx.sender] = result.get(tx.sender, 0) - tx.amount
                result[tx.recipient] = result.get(tx.recipient, 0) + tx.amount
        return result

    def balance_of(self, account: str) -> int:
        return self.balances().get(account, 0)

    # -- appending -----------------------------------------------------
    def add_block(self, transactions: Sequence[Transaction], timestamp: Optional[int] = None) -> Block:
        """Validate balances (incl. within-block order), mine and append."""
        txs = tuple(transactions)
        running = self.balances()
        for tx in txs:
            if tx.sender == GENESIS_SENDER:
                raise ValueError("GENESIS may only mint in block 0")
            if running.get(tx.sender, 0) < tx.amount:
                raise ValueError(
                    f"insufficient funds: {tx.sender} has {running.get(tx.sender, 0)}, needs {tx.amount}"
                )
            running[tx.sender] -= tx.amount
            running[tx.recipient] = running.get(tx.recipient, 0) + tx.amount
        previous = self.chain[-1]
        block = Block(
            index=len(self.chain),
            timestamp=len(self.chain) if timestamp is None else timestamp,
            transactions=txs,
            previous_hash=previous.hash,
            merkle_root=merkle_root([tx.to_dict() for tx in txs]),
        )
        block.mine(self.difficulty)
        self.chain.append(block)
        return block

    # -- proofs --------------------------------------------------------
    def proof_for(self, block_index: int, tx_index: int) -> list:
        block = self.chain[block_index]
        return merkle_proof([tx.to_dict() for tx in block.transactions], tx_index)

    def verify_tx(self, block_index: int, tx_index: int, proof: list) -> bool:
        block = self.chain[block_index]
        return verify_proof(block.transactions[tx_index].to_dict(), proof, block.merkle_root)

    # -- validation ----------------------------------------------------
    def validate(self, chain: Optional[Sequence[Block]] = None) -> Tuple[bool, Optional[int], str]:
        """Return (ok, first_invalid_block_index, reason)."""
        blocks = list(self.chain if chain is None else chain)
        if not blocks:
            return False, None, "empty chain"
        running: Dict[str, int] = {}
        target = "0" * self.difficulty
        for position, block in enumerate(blocks):
            if block.index != position:
                return False, position, f"block index {block.index} != position {position}"
            expected_prev = ZERO_HASH if position == 0 else blocks[position - 1].hash
            if block.previous_hash != expected_prev:
                return False, position, "previous_hash link broken"
            if position > 0 and block.timestamp <= blocks[position - 1].timestamp:
                return False, position, "timestamps must strictly increase"
            payloads = [tx.to_dict() for tx in block.transactions]
            if merkle_root(payloads) != block.merkle_root:
                return False, position, "merkle root mismatch"
            if block.compute_hash() != block.hash:
                return False, position, "block hash mismatch"
            if not block.hash.startswith(target):
                return False, position, "proof-of-work target not met"
            for tx in block.transactions:
                if tx.sender == GENESIS_SENDER:
                    if position != 0:
                        return False, position, "GENESIS mint outside block 0"
                else:
                    if running.get(tx.sender, 0) < tx.amount:
                        return False, position, f"double-spend / insufficient funds for {tx.sender}"
                    running[tx.sender] -= tx.amount
                running[tx.recipient] = running.get(tx.recipient, 0) + tx.amount
        return True, None, "valid"

    # -- forks, copies, export -----------------------------------------
    def clone(self) -> "Blockchain":
        other = Blockchain.__new__(Blockchain)
        other.difficulty = self.difficulty
        other.chain = copy.deepcopy(self.chain)
        return other

    def to_dict(self) -> dict:
        return {"difficulty": self.difficulty, "blocks": [b.to_dict() for b in self.chain]}

    def export_json(self) -> str:
        return json.dumps(self.to_dict(), indent=2, sort_keys=True) + "\n"

    def __len__(self) -> int:
        return len(self.chain)


def choose_fork(a: Blockchain, b: Blockchain) -> Optional[Blockchain]:
    """Longest valid chain wins; ties keep the first-seen chain (``a``)."""
    ok_a, _, _ = a.validate()
    ok_b, _, _ = b.validate()
    if ok_a and ok_b:
        return a if len(a) >= len(b) else b
    if ok_a:
        return a
    if ok_b:
        return b
    return None


def demo_chain() -> Blockchain:
    """The deterministic demo ledger used by the CLI, demo and tests."""
    chain = Blockchain(
        difficulty=2,
        genesis_allocations={"Amina": 100, "Bilal": 80, "Chen": 60, "Dana": 40},
    )
    chain.add_block([Transaction("Amina", "Bilal", 30), Transaction("Chen", "Dana", 15)])
    chain.add_block([Transaction("Bilal", "Chen", 20), Transaction("Dana", "Amina", 5)])
    chain.add_block([Transaction("Amina", "Chen", 10)])
    return chain
