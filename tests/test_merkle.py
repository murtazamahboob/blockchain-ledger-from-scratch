import pytest

from ledger.merkle import EMPTY_ROOT, leaf_hash, merkle_proof, merkle_root, verify_proof


def tx(sender, recipient, amount):
    return {"sender": sender, "recipient": recipient, "amount": amount}


def test_empty_root_is_sha256_of_empty_string():
    assert merkle_root([]) == EMPTY_ROOT


def test_single_leaf_root_is_leaf_hash():
    payload = tx("Amina", "Bilal", 10)
    assert merkle_root([payload]) == leaf_hash(payload)


def test_root_changes_when_a_leaf_changes():
    a = [tx("Amina", "Bilal", 10), tx("Chen", "Dana", 5)]
    b = [tx("Amina", "Bilal", 11), tx("Chen", "Dana", 5)]
    assert merkle_root(a) != merkle_root(b)


def test_proof_verifies_for_every_leaf():
    payloads = [tx(f"S{i}", f"R{i}", i + 1) for i in range(5)]
    root = merkle_root(payloads)
    for i, payload in enumerate(payloads):
        assert verify_proof(payload, merkle_proof(payloads, i), root)


def test_proof_fails_for_excluded_transaction():
    payloads = [tx("Amina", "Bilal", 10), tx("Chen", "Dana", 5)]
    root = merkle_root(payloads)
    proof = merkle_proof(payloads, 0)
    assert not verify_proof(tx("Amina", "Bilal", 999), proof, root)


def test_proof_index_out_of_range():
    with pytest.raises(IndexError):
        merkle_proof([tx("A", "B", 1)], 3)


def test_verify_rejects_bad_side():
    payload = tx("A", "B", 1)
    assert not verify_proof(payload, [("00" * 32, "sideways")], merkle_root([payload]))
