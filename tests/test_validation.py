from ledger import Blockchain, Transaction, choose_fork, demo_chain


def test_demo_chain_validates():
    ok, bad, reason = demo_chain().validate()
    assert ok and bad is None and reason == "valid"


def test_tampered_transaction_pinpoints_block():
    chain = demo_chain()
    victim = chain.chain[1].transactions[0]
    chain.chain[1].transactions = (
        Transaction(victim.sender, victim.recipient, 999),
    ) + chain.chain[1].transactions[1:]
    ok, bad, _ = chain.validate()
    assert not ok and bad == 1


def test_broken_hash_link_pinpoints_block():
    chain = demo_chain()
    chain.chain[2].previous_hash = "f" * 64
    ok, bad, reason = chain.validate()
    assert not ok and bad == 2 and "previous_hash" in reason


def test_unmined_block_fails_proof_of_work():
    chain = Blockchain(difficulty=3, genesis_allocations={"Amina": 10})
    block = chain.add_block([Transaction("Amina", "Bilal", 5)])
    block.nonce = 0
    block.hash = block.compute_hash()
    while block.hash.startswith("000"):
        block.nonce += 1
        block.hash = block.compute_hash()
    ok, bad, reason = chain.validate()
    assert not ok and bad == 1 and "proof-of-work" in reason


def test_forged_double_spend_fails_validation():
    chain = Blockchain(genesis_allocations={"Amina": 10})
    block = chain.add_block([Transaction("Amina", "Bilal", 10)])
    # Forge a second spend of the same coins, re-mined so hashes pass.
    forged = chain.clone()
    forged.chain[1].transactions = block.transactions + (Transaction("Amina", "Chen", 10),)
    from ledger.merkle import merkle_root

    forged.chain[1].merkle_root = merkle_root([tx.to_dict() for tx in forged.chain[1].transactions])
    forged.chain[1].mine(forged.difficulty)
    ok, bad, reason = forged.validate()
    assert not ok and bad == 1 and "double-spend" in reason


def test_fork_choice_picks_longest_valid():
    main = demo_chain()
    fork = main.clone()
    fork.chain = fork.chain[:2]
    fork.add_block([Transaction("Bilal", "Dana", 7)])
    assert choose_fork(main, fork) is main
    assert choose_fork(fork, main) is main


def test_fork_choice_prefers_valid_over_longer_invalid():
    main = demo_chain()
    invalid = main.clone()
    invalid.add_block([Transaction("Amina", "Bilal", 1)])
    invalid.chain[1].previous_hash = "f" * 64
    assert choose_fork(main, invalid) is main


def test_fork_choice_both_invalid_returns_none():
    a = demo_chain()
    b = demo_chain()
    a.chain[1].previous_hash = "f" * 64
    b.chain[1].previous_hash = "e" * 64
    assert choose_fork(a, b) is None


def test_clone_is_independent():
    chain = demo_chain()
    clone = chain.clone()
    clone.chain[1].nonce = 12345
    assert chain.chain[1].nonce != 12345
