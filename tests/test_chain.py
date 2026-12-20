import pytest

from ledger import Blockchain, Transaction, demo_chain


def test_genesis_allocations_mint_balances():
    chain = Blockchain(genesis_allocations={"Amina": 100, "Bilal": 80})
    assert chain.balance_of("Amina") == 100
    assert chain.balance_of("Bilal") == 80
    assert len(chain) == 1


def test_demo_balances():
    assert demo_chain().balances() == {"Amina": 65, "Bilal": 90, "Chen": 75, "Dana": 50}


def test_total_supply_is_conserved():
    chain = demo_chain()
    assert sum(chain.balances().values()) == 280


def test_add_block_links_to_previous_hash():
    chain = demo_chain()
    for prev, block in zip(chain.chain, chain.chain[1:]):
        assert block.previous_hash == prev.hash


def test_mined_blocks_meet_difficulty():
    chain = demo_chain()
    assert all(b.hash.startswith("00") for b in chain.chain)


def test_insufficient_funds_rejected():
    chain = Blockchain(genesis_allocations={"Amina": 10})
    with pytest.raises(ValueError):
        chain.add_block([Transaction("Amina", "Bilal", 11)])


def test_within_block_double_spend_rejected():
    chain = Blockchain(genesis_allocations={"Amina": 10})
    with pytest.raises(ValueError):
        chain.add_block([Transaction("Amina", "Bilal", 7), Transaction("Amina", "Chen", 7)])


def test_genesis_cannot_mint_after_block_zero():
    chain = Blockchain(genesis_allocations={"Amina": 10})
    with pytest.raises(ValueError):
        chain.add_block([Transaction("GENESIS", "Amina", 5)])


def test_transaction_validation():
    with pytest.raises(ValueError):
        Transaction("Amina", "Bilal", 0)
    with pytest.raises(ValueError):
        Transaction("Amina", "Amina", 5)
    with pytest.raises(ValueError):
        Transaction("Amina", "Bilal", -3)


def test_demo_is_deterministic():
    assert demo_chain().export_json() == demo_chain().export_json()


def test_proof_for_demo_transaction():
    chain = demo_chain()
    proof = chain.proof_for(1, 0)
    assert chain.verify_tx(1, 0, proof)
