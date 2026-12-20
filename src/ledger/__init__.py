"""Blockchain Ledger from Scratch — hash-chained blocks, Merkle proofs,
proof-of-work mining and full-chain validation in pure stdlib Python.

Fictional accounts and amounts only: no keys, no network, no real funds.
"""

from .chain import Block, Blockchain, Transaction, choose_fork, demo_chain
from .merkle import merkle_proof, merkle_root, verify_proof

__all__ = [
    "Block",
    "Blockchain",
    "Transaction",
    "choose_fork",
    "demo_chain",
    "merkle_proof",
    "merkle_root",
    "verify_proof",
]

__version__ = "1.0.0"
