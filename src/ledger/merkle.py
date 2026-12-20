"""Merkle tree over block transactions, built from scratch.

Leaves are SHA-256 hashes of each transaction's canonical JSON form.
Internal nodes hash the concatenation of their two children; an odd
node at any level is paired with itself (the classic Bitcoin-style
rule). Inclusion proofs are lists of ``(sibling_hash, side)`` pairs,
where ``side`` says where the sibling sits relative to the node on
the proof path.
"""

from __future__ import annotations

import hashlib
import json
from typing import Iterable, List, Sequence, Tuple

ProofStep = Tuple[str, str]  # (sibling_hash, "left" | "right")

EMPTY_ROOT = hashlib.sha256(b"").hexdigest()


def _hash_pair(left: str, right: str) -> str:
    return hashlib.sha256((left + right).encode("utf-8")).hexdigest()


def leaf_hash(payload: dict) -> str:
    canonical = json.dumps(payload, sort_keys=True, separators=(",", ":"))
    return hashlib.sha256(canonical.encode("utf-8")).hexdigest()


def merkle_root(payloads: Sequence[dict]) -> str:
    """Root hash over ``payloads``; the empty tree hashes the empty string."""
    if not payloads:
        return EMPTY_ROOT
    level = [leaf_hash(p) for p in payloads]
    while len(level) > 1:
        if len(level) % 2 == 1:
            level.append(level[-1])
        level = [_hash_pair(level[i], level[i + 1]) for i in range(0, len(level), 2)]
    return level[0]


def merkle_proof(payloads: Sequence[dict], index: int) -> List[ProofStep]:
    """Inclusion proof for ``payloads[index]`` (sibling hash + side per level)."""
    if not 0 <= index < len(payloads):
        raise IndexError(f"proof index {index} out of range for {len(payloads)} leaves")
    level = [leaf_hash(p) for p in payloads]
    proof: List[ProofStep] = []
    idx = index
    while len(level) > 1:
        if len(level) % 2 == 1:
            level.append(level[-1])
        if idx % 2 == 0:
            proof.append((level[idx + 1], "right"))
        else:
            proof.append((level[idx - 1], "left"))
        level = [_hash_pair(level[i], level[i + 1]) for i in range(0, len(level), 2)]
        idx //= 2
    return proof


def verify_proof(payload: dict, proof: Iterable[ProofStep], root: str) -> bool:
    """Recompute the root from ``payload`` + ``proof`` and compare."""
    current = leaf_hash(payload)
    for sibling, side in proof:
        if side == "right":
            current = _hash_pair(current, sibling)
        elif side == "left":
            current = _hash_pair(sibling, current)
        else:
            return False
    return current == root
