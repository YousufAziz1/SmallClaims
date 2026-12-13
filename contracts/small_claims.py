# { "Depends": "py-genlayer:kzybg95x1gn21dw72m7hyg0maaap04n4nx55j9yt6fkdqxtz6bz0" }
import genlayer as gl
import hashlib
import json


MAX_DELIVERY_BYTES = 4000


class SmallClaims(gl.contract.Contract):
    agreements: gl.storage.TreeMap[str, str]
    agreement_ids: gl.storage.DynArray[str]

    def __init__(self):
        pass

    @gl.public.write
    def create_agreement(
        self,
        agreement_id: str,
        buyer: str,
        provider: str,
        spec: str,
        criteria_json: str,
        price: str,
        deadline: str,
    ) -> str:
        if agreement_id in self.agreements:
            raise Exception(f"Agreement {agreement_id} already exists")

        sender = str(gl.message.sender_address).lower()
        if buyer.lower().strip() != sender:
            raise Exception("Authenticated caller must match buyer address")

        criteria = json.loads(criteria_json)
        if not isinstance(criteria, list) or len(criteria) < 3 or len(criteria) > 5:
            raise Exception("Criteria must be a JSON array of 3 to 5 checkable sentences")

        terms_payload = json.dumps(
            {
                "buyer": buyer.lower().strip(),
                "provider": provider.lower().strip(),
                "spec": spec,
                "criteria": criteria,
                "price": price,
                "deadline": deadline,
            },
            sort_keys=True,
        )
        terms_hash = hashlib.sha256(terms_payload.encode("utf-8")).hexdigest()

        record = {
            "id": agreement_id,
            "buyer": buyer,
            "provider": provider,
            "spec": spec,
            "criteria": criteria,
            "price": price,
            "deadline": deadline,
            "terms_hash": terms_hash,
            "provider_accepted": False,
            "delivery_url": "",
            "delivery_sha256": "",
            "delivery_bytes_len": 0,
            "zg_root_hash": "",
            "status": "OPEN",
            "claim_text": "",
            "ruling": None,
        }
        self.agreements[agreement_id] = json.dumps(record)
        self.agreement_ids.append(agreement_id)
        return json.dumps(record)

    @gl.public.write
    def accept_agreement(self, agreement_id: str, terms_hash: str) -> str:
        if agreement_id not in self.agreements:
            raise Exception(f"Agreement {agreement_id} not found")

        record = json.loads(self.agreements[agreement_id])
        if str(gl.message.sender_address).lower() != record["provider"].lower():
            raise Exception("Only the authorized provider can accept agreement terms")
        if record["status"] != "OPEN":
            raise Exception(f"Cannot accept agreement in status {record['status']}")
        if terms_hash.lower().strip() != record["terms_hash"]:
            raise Exception("terms_hash mismatch: accepted terms do not match agreement")

        record["provider_accepted"] = True
        self.agreements[agreement_id] = json.dumps(record)
        return json.dumps(record)

    @gl.public.write
    def submit_delivery(
        self,
        agreement_id: str,
        delivery_url: str,
        delivery_sha256: str = "",
        zg_root_hash: str = "",
    ) -> str:
        if agreement_id not in self.agreements:
            raise Exception(f"Agreement {agreement_id} not found")

        record = json.loads(self.agreements[agreement_id])
        if str(gl.message.sender_address).lower() != record["provider"].lower():
            raise Exception("Only the authorized provider can submit delivery")
        if not record.get("provider_accepted"):
            raise Exception("Provider must accept agreement terms before submitting delivery")
        if record["status"] != "OPEN":
            raise Exception(f"Cannot submit delivery in status {record['status']}")

        def fetch_exact_bytes() -> str:
            res = gl.nondet.web.get(delivery_url)
            body_bytes = res.body if isinstance(res.body, (bytes, bytearray)) else str(res.body).encode("utf-8")
            if len(body_bytes) == 0:
                return json.dumps({"ok": False, "error": "EMPTY_DELIVERY"})
            if len(body_bytes) > MAX_DELIVERY_BYTES:
                return json.dumps({"ok": False, "error": "OVERSIZED_DELIVERY"})
            actual_hash = hashlib.sha256(body_bytes).hexdigest().lower()
            return json.dumps({
                "ok": True,
                "sha256": actual_hash,
                "bytes_len": len(body_bytes),
            })

        committed = json.loads(gl.eq_principle.strict_eq(fetch_exact_bytes))
        if not committed.get("ok"):
            raise Exception(f"Delivery rejected before commitment: {committed.get('error')}")

        record["delivery_url"] = delivery_url
        record["delivery_sha256"] = committed["sha256"]
        record["delivery_bytes_len"] = committed["bytes_len"]
        record["zg_root_hash"] = ""
        record["status"] = "DELIVERED"
        self.agreements[agreement_id] = json.dumps(record)
        return json.dumps(record)

    @gl.public.write
    def open_dispute(self, agreement_id: str, claim_text: str) -> str:
        if agreement_id not in self.agreements:
            raise Exception(f"Agreement {agreement_id} not found")

        record = json.loads(self.agreements[agreement_id])
        if str(gl.message.sender_address).lower() != record["buyer"].lower():
            raise Exception("Only the authorized buyer can open a dispute")
        if record["status"] != "DELIVERED":
            raise Exception(f"Cannot open dispute in status {record['status']}")

        if not claim_text.strip():
            raise Exception("Claim text cannot be empty")

        record["claim_text"] = claim_text.strip()
        record["status"] = "DISPUTED"
        self.agreements[agreement_id] = json.dumps(record)
        return json.dumps(record)

    @gl.public.write
    def adjudicate(self, agreement_id: str) -> str:
        if agreement_id not in self.agreements:
            raise Exception(f"Agreement {agreement_id} not found")

        record = json.loads(self.agreements[agreement_id])
        if record["status"] != "DISPUTED":
            raise Exception(f"Cannot adjudicate in status {record['status']}")

        delivery_url = record["delivery_url"]
        committed_hash = record["delivery_sha256"].lower().strip()
        spec = record["spec"]
        criteria = record["criteria"]
        claim_text = record["claim_text"]

        def fetch_and_verify() -> str:
            res = gl.nondet.web.get(delivery_url)
            body_bytes = res.body if isinstance(res.body, (bytes, bytearray)) else str(res.body).encode("utf-8")
            if len(body_bytes) > MAX_DELIVERY_BYTES:
                return json.dumps({
                    "matched": False,
                    "oversized": True,
                    "actual_hash": "",
                    "body": "",
                })
            actual_hash = hashlib.sha256(body_bytes).hexdigest().lower()
            matched = actual_hash == committed_hash
            text_body = body_bytes.decode("utf-8", errors="replace") if matched else ""
            return json.dumps({
                "matched": matched,
                "oversized": False,
                "actual_hash": actual_hash,
                "body": text_body,
            })

        fetch_result = json.loads(gl.eq_principle.strict_eq(fetch_and_verify))

        if fetch_result.get("oversized"):
            raise Exception(f"Delivered artifact exceeds maximum supported size of {MAX_DELIVERY_BYTES} bytes")

        if not fetch_result["matched"]:
            ruling = {
                "verdict": "REFUND",
                "refund_percent": 100,
                "reason_code": "EVIDENCE_MISMATCH",
                "reason": "Delivered content sha256 does not match committed hash.",
                "criteria": [],
                "hash_matched": False,
            }
            record["ruling"] = ruling
            record["status"] = "RULED"
            self.agreements[agreement_id] = json.dumps(record)
            return json.dumps(ruling)

        delivery_text = fetch_result["body"]

        def grade_delivery() -> str:
            criteria_lines = "\n".join(
                f"{idx}: {c}" for idx, c in enumerate(criteria)
            )
            prompt = (
                "You are an impartial SmallClaims arbitrator.\n"
                f"Service Spec: {spec}\n\n"
                f"Acceptance Criteria:\n{criteria_lines}\n\n"
                f"Buyer Claim: {claim_text}\n\n"
                f"Delivered Output:\n{delivery_text}\n\n"
                "Grade each criterion strictly against the delivered output. "
                "Return ONLY valid JSON with no markdown fences, matching this exact schema:\n"
                '{"criteria":[{"id":0,"met":true}],"verdict":"RELEASE|REFUND|SPLIT","refund_percent":0,"reason":"<=200 chars"}\n'
                "Rules:\n"
                "- refund_percent must be one of 0, 25, 50, 75, 100.\n"
                "- If all criteria are met, verdict MUST be RELEASE and refund_percent 0.\n"
                "- If no criteria are met, verdict MUST be REFUND and refund_percent 100.\n"
                "- If some criteria are met, verdict MUST be SPLIT and refund_percent 25, 50, or 75.\n"
                "- reason must be <= 200 characters."
            )

            last_err = None
            for attempt in range(2):
                raw = gl.nondet.exec_prompt(prompt)
                cleaned = raw.strip()
                if cleaned.startswith("```"):
                    lines = cleaned.splitlines()
                    if len(lines) >= 2:
                        cleaned = "\n".join(lines[1:-1] if lines[-1].strip().startswith("```") else lines[1:]).strip()
                try:
                    parsed = json.loads(cleaned)
                    crit_list = parsed.get("criteria")
                    verdict = parsed.get("verdict")
                    refund_pct = parsed.get("refund_percent")
                    reason = str(parsed.get("reason", ""))[:200]

                    if not isinstance(crit_list, list) or len(crit_list) != len(criteria):
                        raise ValueError("Invalid criteria length")
                    seen_ids = set()
                    for item in crit_list:
                        if not isinstance(item, dict) or "id" not in item or "met" not in item:
                            raise ValueError("Invalid criterion item")
                        if not isinstance(item["id"], int) or isinstance(item["id"], bool):
                            raise ValueError("criterion id must be int")
                        if not isinstance(item["met"], bool):
                            raise ValueError("met must be bool")
                        seen_ids.add(item["id"])
                    if seen_ids != set(range(len(criteria))):
                        raise ValueError("Criteria IDs must be complete and unique (0..N-1)")

                    met_count = sum(1 for item in crit_list if item["met"])
                    if met_count == len(criteria):
                        expected_verdict = "RELEASE"
                        valid_refunds = (0,)
                    elif met_count == 0:
                        expected_verdict = "REFUND"
                        valid_refunds = (100,)
                    else:
                        expected_verdict = "SPLIT"
                        valid_refunds = (25, 50, 75)

                    if verdict != expected_verdict:
                        raise ValueError(f"Verdict {verdict} contradicts criteria flags ({expected_verdict})")

                    if refund_pct not in valid_refunds:
                        raise ValueError(f"refund_percent {refund_pct} inconsistent with verdict {expected_verdict}")

                    return json.dumps({
                        "criteria": crit_list,
                        "verdict": expected_verdict,
                        "refund_percent": refund_pct,
                        "reason": reason,
                    })
                except Exception as e:
                    last_err = e
                    continue

            raise Exception(f"LLM grading failed after retry: {last_err}")

        graded = json.loads(
            gl.eq_principle.prompt_comparative(
                grade_delivery,
                (
                    "Equivalent if per-criterion met flags, verdict, and refund_percent "
                    "are identical; ignore wording of reason."
                ),
            )
        )

        ruling = {
            "verdict": graded["verdict"],
            "refund_percent": graded["refund_percent"],
            "reason_code": "ADJUDICATED",
            "reason": graded["reason"],
            "criteria": graded["criteria"],
            "hash_matched": True,
        }
        record["ruling"] = ruling
        record["status"] = "RULED"
        self.agreements[agreement_id] = json.dumps(record)
        return json.dumps(ruling)

    @gl.public.view
    def get_agreement(self, agreement_id: str) -> str:
        if agreement_id not in self.agreements:
            raise Exception(f"Agreement {agreement_id} not found")
        return self.agreements[agreement_id]

    @gl.public.view
    def list_agreements(self) -> str:
        items = []
        for aid in self.agreement_ids:
            if aid in self.agreements:
                items.append(json.loads(self.agreements[aid]))
        return json.dumps(items)

    @gl.public.view
    def get_ruling(self, agreement_id: str) -> str:
        if agreement_id not in self.agreements:
            raise Exception(f"Agreement {agreement_id} not found")
        record = json.loads(self.agreements[agreement_id])
        return json.dumps(record.get("ruling"))
