import hashlib
import json
import pytest


def verify_hash_commitment(body_bytes: bytes, committed_hash: str) -> dict:
    actual_hash = hashlib.sha256(body_bytes).hexdigest().lower()
    matched = actual_hash == committed_hash.lower().strip()
    return {
        "matched": matched,
        "actual_hash": actual_hash,
        "body": body_bytes.decode("utf-8", errors="replace")[:4000] if matched else "",
    }


def parse_and_validate_grading(raw: str, num_criteria: int) -> dict:
    cleaned = raw.strip()
    if cleaned.startswith("```"):
        lines = cleaned.splitlines()
        if len(lines) >= 2:
            cleaned = "\n".join(lines[1:-1] if lines[-1].strip().startswith("```") else lines[1:]).strip()

    parsed = json.loads(cleaned)
    crit_list = parsed.get("criteria")
    verdict = parsed.get("verdict")
    refund_pct = parsed.get("refund_percent")
    reason = str(parsed.get("reason", ""))[:200]

    if not isinstance(crit_list, list) or len(crit_list) != num_criteria:
        raise ValueError("Invalid criteria length")
    for item in crit_list:
        if not isinstance(item, dict) or "id" not in item or "met" not in item:
            raise ValueError("Invalid criterion item")
        if not isinstance(item["met"], bool):
            raise ValueError("met must be bool")

    met_count = sum(1 for item in crit_list if item["met"])
    if met_count == num_criteria:
        expected_verdict = "RELEASE"
    elif met_count == 0:
        expected_verdict = "REFUND"
    else:
        expected_verdict = "SPLIT"

    if verdict != expected_verdict:
        raise ValueError(f"Verdict {verdict} contradicts criteria flags ({expected_verdict})")

    if refund_pct not in (0, 25, 50, 75, 100):
        raise ValueError("Invalid refund_percent bucket")

    return {
        "criteria": crit_list,
        "verdict": expected_verdict,
        "refund_percent": refund_pct,
        "reason": reason,
    }


def test_hash_commitment_match():
    body = b"Build unstoppable AI apps on GenLayer!"
    h = hashlib.sha256(body).hexdigest()
    res = verify_hash_commitment(body, h)
    assert res["matched"] is True
    assert res["body"] == body.decode("utf-8")


def test_hash_commitment_mismatch():
    committed = hashlib.sha256(b"Original tweet").hexdigest()
    res = verify_hash_commitment(b"Tampered tweet", committed)
    assert res["matched"] is False
    assert res["body"] == ""


def test_parse_all_met_release():
    raw = json.dumps({
        "criteria": [{"id": 0, "met": True}, {"id": 1, "met": True}, {"id": 2, "met": True}],
        "verdict": "RELEASE",
        "refund_percent": 0,
        "reason": "All criteria satisfied.",
    })
    res = parse_and_validate_grading(raw, 3)
    assert res["verdict"] == "RELEASE"
    assert res["refund_percent"] == 0


def test_parse_none_met_refund():
    raw = json.dumps({
        "criteria": [{"id": 0, "met": False}, {"id": 1, "met": False}, {"id": 2, "met": False}],
        "verdict": "REFUND",
        "refund_percent": 100,
        "reason": "None met.",
    })
    res = parse_and_validate_grading(raw, 3)
    assert res["verdict"] == "REFUND"
    assert res["refund_percent"] == 100


def test_parse_partial_split_with_markdown_fences():
    raw = '```json\n{"criteria":[{"id":0,"met":true},{"id":1,"met":false},{"id":2,"met":true}],"verdict":"SPLIT","refund_percent":25,"reason":"2 of 3 met"}\n```'
    res = parse_and_validate_grading(raw, 3)
    assert res["verdict"] == "SPLIT"
    assert res["refund_percent"] == 25


def test_reject_contradictory_verdict():
    raw = json.dumps({
        "criteria": [{"id": 0, "met": True}, {"id": 1, "met": True}, {"id": 2, "met": True}],
        "verdict": "REFUND",
        "refund_percent": 100,
        "reason": "Contradictory.",
    })
    with pytest.raises(ValueError, match="contradicts criteria flags"):
        parse_and_validate_grading(raw, 3)


def test_reject_malformed_json():
    with pytest.raises(json.JSONDecodeError):
        parse_and_validate_grading("not json", 3)
