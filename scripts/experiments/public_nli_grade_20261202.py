"""Offline grading of sealed public binary NLI predictions; no model invocation."""
def grade(inputs, gold, predictions):
    expected = {}
    for batch in inputs:
        sid = batch["source_id"]
        for row in batch["responses"]:
            cid = row["case_id"]
            if cid in expected:
                raise ValueError("Duplicate input case")
            expected[cid] = (sid, row["response"])
    labels = {}
    for row in gold:
        cid, label = row["case_id"], row["expected_supported"]
        if cid in labels or cid not in expected or type(label) is not int or label not in (0, 1):
            raise ValueError("Invalid gold binding")
        if row["source_id"] != expected[cid][0]:
            raise ValueError("Gold source mismatch")
        labels[cid] = label
    if set(labels) != set(expected) or not expected:
        raise ValueError("Incomplete gold")
    seen, correct = set(), 0
    confusion = {"true_supported": 0, "false_supported": 0, "true_not_supported": 0, "false_not_supported": 0}
    source_totals = {}
    for batch in inputs:
        source_totals[batch["source_id"]] = {"expected": len(batch["responses"]), "graded": 0, "correct": 0}
    for row in predictions:
        cid = row.get("case_id")
        if cid not in expected or cid in seen:
            raise ValueError("Unexpected or duplicate prediction")
        if set(row) != {"case_id", "source_id", "statement", "verdict"}:
            raise ValueError("Prediction schema mismatch")
        sid, statement = expected[cid]
        if row["source_id"] != sid or row["statement"] != statement:
            raise ValueError("Prediction source or statement mismatch")
        value = row["verdict"]
        if type(value) is not int or value not in (0, 1):
            raise ValueError("Invalid binary verdict")
        seen.add(cid)
        hit = int(value == labels[cid])
        correct += hit
        source_totals[sid]["graded"] += 1
        source_totals[sid]["correct"] += hit
        key = ("true_" if hit else "false_") + ("supported" if value else "not_supported")
        confusion[key] += 1
    complete = len(seen) == len(expected)
    return {"status": "COMPLETE" if complete else "INCOMPLETE", "expected": len(expected), "graded": len(seen),
            "missing_case_ids": sorted(set(expected) - seen), "correct": correct,
            "accuracy": correct / len(expected) if complete else None,
            "correct_over_all_expected": correct / len(expected), "confusion": confusion,
            "by_source": source_totals, "quality_gate_passed": False,
            "scope": "Balanced public binary whole-response NLI only; not startup analysis accuracy"}
