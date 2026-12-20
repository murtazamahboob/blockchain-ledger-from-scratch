"""Command-line interface: ``ledger demo|validate|export|diagram``."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

from .chain import Transaction, choose_fork, demo_chain
from .diagram import chain_svg


def run_demo() -> str:
    chain = demo_chain()
    lines = ["=== Blockchain Ledger from Scratch — demo ===", ""]
    for block in chain.chain:
        lines.append(
            f"block {block.index}: {len(block.transactions)} txs, nonce {block.nonce}, "
            f"hash {block.hash[:12]}…, prev {block.previous_hash[:12]}…"
        )
    lines.append("")
    lines.append("Balances after replay:")
    for account, amount in sorted(chain.balances().items()):
        lines.append(f"  {account}: {amount}")
    ok, bad, reason = chain.validate()
    lines.append("")
    lines.append(f"Validation: {'OK' if ok else f'FAIL at block {bad}'} ({reason})")

    proof = chain.proof_for(1, 0)
    included = chain.verify_tx(1, 0, proof)
    outsider = Transaction("Amina", "Bilal", 999)
    from .merkle import verify_proof

    excluded = verify_proof(outsider.to_dict(), proof, chain.chain[1].merkle_root)
    lines.append(f"Merkle proof for block 1 tx 0: included={included}, excluded tx verifies={excluded}")

    tampered = chain.clone()
    victim = tampered.chain[1].transactions[0]
    tampered.chain[1].transactions = (
        Transaction(victim.sender, victim.recipient, 999),
    ) + tampered.chain[1].transactions[1:]
    ok_t, bad_t, reason_t = tampered.validate()
    lines.append(f"Tamper demo (block 1 amount 30 -> 999): valid={ok_t}, first invalid block={bad_t} ({reason_t})")

    fork = chain.clone()
    fork.chain = fork.chain[:2]
    fork.add_block([Transaction("Bilal", "Dana", 7)])
    winner = choose_fork(chain, fork)
    lines.append(
        f"Fork choice: main chain {len(chain)} blocks vs fork {len(fork)} blocks "
        f"-> winner has {len(winner) if winner else 0} blocks"
    )
    return "\n".join(lines) + "\n"


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(prog="ledger", description="Blockchain ledger from scratch (offline demo).")
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("demo", help="run the deterministic demo ledger")
    sub.add_parser("validate", help="validate the demo ledger and print the verdict")
    export = sub.add_parser("export", help="write the demo chain as JSON")
    export.add_argument("--out", default="outputs/chain.json")
    diagram = sub.add_parser("diagram", help="write the SVG chain diagram")
    diagram.add_argument("--out", default="outputs/chain.svg")
    args = parser.parse_args(argv)

    if args.command == "demo":
        sys.stdout.write(run_demo())
        return 0
    if args.command == "validate":
        chain = demo_chain()
        ok, bad, reason = chain.validate()
        print(f"valid={ok} first_invalid={bad} reason={reason}")
        return 0 if ok else 1
    if args.command == "export":
        out = Path(args.out)
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(demo_chain().export_json(), encoding="utf-8")
        print(f"wrote {out}")
        return 0
    if args.command == "diagram":
        out = Path(args.out)
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(chain_svg(demo_chain().chain), encoding="utf-8")
        print(f"wrote {out}")
        return 0
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
