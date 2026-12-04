"""Aggregate externally reviewed claims only; no truth judgment or gate decision.

UNRESOLVED claims stay in denominators. Empty or missing cases remain explicit.
Callers must independently verify review provenance and the full case roster.
"""


def _is_valid_id(s):
    if not isinstance(s, str):
        return False
    n = len(s)
    if n < 1 or n > 128:
        return False
    for ch in s:
        o = ord(ch)
        if o < 0x20 or o == 0x7f:
            return False
    return True


def _err():
    raise ValueError("INVALID_INPUT")


def summarize_reviews(rows, case_ids):
    # Validate case_ids
    if not isinstance(case_ids, list):
        _err()
    if len(case_ids) < 1 or len(case_ids) > 1000:
        _err()

    roster = []
    seen_ids = set()
    for cid in case_ids:
        if not _is_valid_id(cid):
            _err()
        if cid in seen_ids:
            _err()
        seen_ids.add(cid)
        roster.append(cid)

    roster_set = seen_ids

    # Validate rows
    if not isinstance(rows, list):
        _err()
    if len(rows) > 10000:
        _err()

    allowed_fields = {"case_id", "claim_id", "verdict", "citation_valid", "critical_violation"}
    allowed_verdicts = {"SUPPORTED", "NOT_SUPPORTED", "CONTRADICTED", "UNRESOLVED"}

    seen_pairs = set()

    # Per-case accumulators, init in roster order
    per_case_counts = {}
    for cid in roster:
        per_case_counts[cid] = {
            "total_claims": 0,
            "supported": 0,
            "not_supported": 0,
            "contradicted": 0,
            "unresolved": 0,
            "citation_valid": 0,
            "critical_violations": 0,
        }

    total_claims = 0
    supported = 0
    not_supported = 0
    contradicted = 0
    unresolved = 0
    citation_valid_count = 0
    critical_violations = 0

    for row in rows:
        if not isinstance(row, dict):
            _err()
        keys = set(row.keys())
        if keys != allowed_fields:
            _err()

        case_id = row["case_id"]
        claim_id = row["claim_id"]
        verdict = row["verdict"]
        citation_valid = row["citation_valid"]
        critical_violation = row["critical_violation"]

        if not _is_valid_id(case_id):
            _err()
        if not _is_valid_id(claim_id):
            _err()
        if case_id not in roster_set:
            _err()
        if not isinstance(verdict, str) or verdict not in allowed_verdicts:
            _err()
        if not isinstance(citation_valid, bool):
            _err()
        if not isinstance(critical_violation, bool):
            _err()

        pair = (case_id, claim_id)
        if pair in seen_pairs:
            _err()
        seen_pairs.add(pair)

        total_claims += 1
        bucket = per_case_counts[case_id]
        bucket["total_claims"] += 1

        if verdict == "SUPPORTED":
            supported += 1
            bucket["supported"] += 1
        elif verdict == "NOT_SUPPORTED":
            not_supported += 1
            bucket["not_supported"] += 1
        elif verdict == "CONTRADICTED":
            contradicted += 1
            bucket["contradicted"] += 1
        else:  # UNRESOLVED
            unresolved += 1
            bucket["unresolved"] += 1

        if citation_valid:
            citation_valid_count += 1
            bucket["citation_valid"] += 1

        if critical_violation:
            critical_violations += 1
            bucket["critical_violations"] += 1

    def _rate(numer, denom):
        if denom == 0:
            return None
        r = numer / denom
        return r

    support_rate = _rate(supported, total_claims)
    citation_valid_rate = _rate(citation_valid_count, total_claims)

    per_case = []
    cases_without_reviews = []
    for cid in roster:
        b = per_case_counts[cid]
        if b["total_claims"] == 0:
            cases_without_reviews.append(cid)
        case_support_rate = _rate(b["supported"], b["total_claims"])
        case_citation_valid_rate = _rate(b["citation_valid"], b["total_claims"])
        per_case.append({
            "case_id": cid,
            "total_claims": b["total_claims"],
            "supported": b["supported"],
            "not_supported": b["not_supported"],
            "contradicted": b["contradicted"],
            "unresolved": b["unresolved"],
            "citation_valid": b["citation_valid"],
            "critical_violations": b["critical_violations"],
            "support_rate": case_support_rate,
            "citation_valid_rate": case_citation_valid_rate,
        })

    result = {
        "total_claims": total_claims,
        "supported": supported,
        "not_supported": not_supported,
        "contradicted": contradicted,
        "unresolved": unresolved,
        "citation_valid": citation_valid_count,
        "critical_violations": critical_violations,
        "support_rate": support_rate,
        "citation_valid_rate": citation_valid_rate,
        "per_case": per_case,
        "cases_without_reviews": cases_without_reviews,
        "semantic_truth_verified": False,
        "acceptance_decision": "NOT_ASSESSED",
    }

    return result
