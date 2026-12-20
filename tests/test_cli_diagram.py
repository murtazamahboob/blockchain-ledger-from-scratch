import json

from ledger import demo_chain
from ledger.cli import main, run_demo
from ledger.diagram import chain_svg


def test_demo_output_mentions_key_results():
    text = run_demo()
    assert "Validation: OK" in text
    assert "Amina: 65" in text
    assert "first invalid block=1" in text
    assert "winner has 4 blocks" in text


def test_cli_validate_exit_code(capsys):
    assert main(["validate"]) == 0
    assert "valid=True" in capsys.readouterr().out


def test_cli_export_writes_json(tmp_path):
    out = tmp_path / "chain.json"
    assert main(["export", "--out", str(out)]) == 0
    data = json.loads(out.read_text(encoding="utf-8"))
    assert data["difficulty"] == 2
    assert len(data["blocks"]) == 4
    assert data["blocks"][0]["previous_hash"] == "0" * 64


def test_cli_diagram_writes_svg(tmp_path):
    out = tmp_path / "chain.svg"
    assert main(["diagram", "--out", str(out)]) == 0
    svg = out.read_text(encoding="utf-8")
    assert svg.startswith("<svg")
    assert "block 3" in svg


def test_svg_is_deterministic():
    chain = demo_chain()
    assert chain_svg(chain.chain) == chain_svg(chain.chain)


def test_export_json_round_trips():
    data = json.loads(demo_chain().export_json())
    assert data["blocks"][1]["transactions"][0] == {
        "amount": 30,
        "recipient": "Bilal",
        "sender": "Amina",
    }
