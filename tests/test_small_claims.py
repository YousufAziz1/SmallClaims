import hashlib
import json
import pytest
from gltest.direct import deploy_contract


def _make_agreement(contract, aid="agr-1"):
    criteria = [
        "Tweet is under 280 characters",
        "Tweet mentions GenLayer",
        "Tweet includes a call to action",
    ]
    res = contract.create_agreement(
        agreement_id=aid,
        buyer="0xBuyer111111111111111111111111111111111111",
        provider="0xProvider22222222222222222222222222222222",
        spec="Generate a promotional tweet for GenLayer",
        criteria_json=json.dumps(criteria),
        price="0.50 USDC",
        deadline="2026-12-31T23:59:59Z",
    )
    return json.loads(res)


def test_hash_mismatch(direct_vm):
    contract = deploy_contract("contracts/small_claims.py", direct_vm)
    _make_agreement(contract, "agr-mismatch")

    expected_body = "Original tweet content"
    committed_hash = hashlib.sha256(expected_body.encode("utf-8")).hexdigest()

    contract.submit_delivery(
        agreement_id="agr-mismatch",
        delivery_url="https://example.com/tweet.txt",
        delivery_sha256=committed_hash,
        zg_root_hash="0x0groot123",
    )
    contract.open_dispute(
        agreement_id="agr-mismatch",
        claim_text="Delivered content was tampered with.",
    )

    direct_vm.mock_web(
        "https://example.com/tweet.txt",
        {"status": 200, "body": b"Tampered tweet content"},
    )

    ruling = json.loads(contract.adjudicate(agreement_id="agr-mismatch"))
    assert ruling["verdict"] == "REFUND"
    assert ruling["refund_percent"] == 100
    assert ruling["reason_code"] == "EVIDENCE_MISMATCH"
    assert ruling["hash_matched"] is False


def test_all_met_release(direct_vm):
    contract = deploy_contract("contracts/small_claims.py", direct_vm)
    _make_agreement(contract, "agr-release")

    body = b"Build unstoppable AI apps on GenLayer! Try it today."
    committed_hash = hashlib.sha256(body).hexdigest()

    contract.submit_delivery(
        agreement_id="agr-release",
        delivery_url="https://example.com/release.txt",
        delivery_sha256=committed_hash,
        zg_root_hash="0x0groot_rel",
    )
    contract.open_dispute(
        agreement_id="agr-release",
        claim_text="Checking if all criteria are met.",
    )

    direct_vm.mock_web(
        "https://example.com/release.txt",
        {"status": 200, "body": body},
    )
    direct_vm.mock_llm(
        json.dumps({
            "criteria": [
                {"id": 0, "met": True},
                {"id": 1, "met": True},
                {"id": 2, "met": True},
            ],
            "verdict": "RELEASE",
            "refund_percent": 0,
            "reason": "All three criteria are satisfied.",
        })
    )

    ruling = json.loads(contract.adjudicate(agreement_id="agr-release"))
    assert ruling["verdict"] == "RELEASE"
    assert ruling["refund_percent"] == 0
    assert ruling["hash_matched"] is True
    assert all(c["met"] for c in ruling["criteria"])


def test_none_met_refund(direct_vm):
    contract = deploy_contract("contracts/small_claims.py", direct_vm)
    _make_agreement(contract, "agr-refund")

    body = b"Unrelated spam text."
    committed_hash = hashlib.sha256(body).hexdigest()

    contract.submit_delivery(
        agreement_id="agr-refund",
        delivery_url="https://example.com/refund.txt",
        delivery_sha256=committed_hash,
        zg_root_hash="0x0groot_ref",
    )
    contract.open_dispute(
        agreement_id="agr-refund",
        claim_text="Output is completely off-topic.",
    )

    direct_vm.mock_web(
        "https://example.com/refund.txt",
        {"status": 200, "body": body},
    )
    direct_vm.mock_llm(
        json.dumps({
            "criteria": [
                {"id": 0, "met": False},
                {"id": 1, "met": False},
                {"id": 2, "met": False},
            ],
            "verdict": "REFUND",
            "refund_percent": 100,
            "reason": "None of the acceptance criteria were met.",
        })
    )

    ruling = json.loads(contract.adjudicate(agreement_id="agr-refund"))
    assert ruling["verdict"] == "REFUND"
    assert ruling["refund_percent"] == 100
    assert ruling["hash_matched"] is True
    assert not any(c["met"] for c in ruling["criteria"])


def test_partial_split(direct_vm):
    contract = deploy_contract("contracts/small_claims.py", direct_vm)
    _make_agreement(contract, "agr-split")

    body = b"GenLayer is cool."
    committed_hash = hashlib.sha256(body).hexdigest()

    contract.submit_delivery(
        agreement_id="agr-split",
        delivery_url="https://example.com/split.txt",
        delivery_sha256=committed_hash,
        zg_root_hash="0x0groot_spl",
    )
    contract.open_dispute(
        agreement_id="agr-split",
        claim_text="Missing call to action.",
    )

    direct_vm.mock_web(
        "https://example.com/split.txt",
        {"status": 200, "body": body},
    )
    direct_vm.mock_llm(
        json.dumps({
            "criteria": [
                {"id": 0, "met": True},
                {"id": 1, "met": True},
                {"id": 2, "met": False},
            ],
            "verdict": "SPLIT",
            "refund_percent": 25,
            "reason": "Two of three criteria met; missing CTA.",
        })
    )

    ruling = json.loads(contract.adjudicate(agreement_id="agr-split"))
    assert ruling["verdict"] == "SPLIT"
    assert ruling["refund_percent"] == 25
    assert ruling["hash_matched"] is True


def test_malformed_json_fails_cleanly(direct_vm):
    contract = deploy_contract("contracts/small_claims.py", direct_vm)
    _make_agreement(contract, "agr-badjson")

    body = b"Some tweet."
    committed_hash = hashlib.sha256(body).hexdigest()

    contract.submit_delivery(
        agreement_id="agr-badjson",
        delivery_url="https://example.com/bad.txt",
        delivery_sha256=committed_hash,
        zg_root_hash="0x0groot_bad",
    )
    contract.open_dispute(
        agreement_id="agr-badjson",
        claim_text="Testing malformed JSON handling.",
    )

    direct_vm.mock_web(
        "https://example.com/bad.txt",
        {"status": 200, "body": body},
    )
    direct_vm.mock_llm("not valid json at all")

    with pytest.raises(Exception, match="LLM grading failed after retry"):
        contract.adjudicate(agreement_id="agr-badjson")
