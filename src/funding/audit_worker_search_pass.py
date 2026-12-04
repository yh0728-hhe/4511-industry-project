"""Reconcile a bounded public-source worker pass with its actual tool trace.

Does not infer research completeness or funding labels. Raw traces stay private.
"""
import argparse
from collections import Counter
import csv
import hashlib
import json
from pathlib import Path
import re


def audit(run_folder):
    folder = Path(run_folder)
    assigned = list(csv.DictReader((folder / "assigned_companies.csv").open(encoding="utf-8-sig")))
    raw = (folder / "stdout.jsonl").read_bytes()
    messages = [json.loads(line) for line in raw.decode("utf-8").splitlines() if line.strip()]
    calls = {}
    for message in messages:
        for block in message.get("message", {}).get("content", []):
            if isinstance(block, dict) and block.get("type") == "tool_use":
                calls.setdefault(block["id"], block)
    research = [call for call in calls.values() if call.get("name") in ("WebSearch", "WebFetch")]
    rows = []
    for company in assigned:
        anchors = [company["name_at_decision"]] + company.get("our_domains", "").split("|")
        anchors = [a for a in anchors if len(a) >= 4]
        queries = [c["input"].get("query", "") for c in research if c["name"] == "WebSearch"
            and any(re.search(r"(?<![a-z0-9])" + re.escape(a) + r"(?![a-z0-9])",
                c["input"].get("query", ""), re.I) for a in anchors)]
        rows.append(dict(company_id=company["company_id"], query_strings_matched_to_supplied_anchors=queries,
            query_match_status="MATCHED" if queries else "REQUIRES_MANUAL_TRACE_REVIEW"))
    return dict(assigned_companies=len(assigned), trace_sha256=hashlib.sha256(raw).hexdigest(),
        actual_unique_tool_calls=dict(Counter(c.get("name") for c in calls.values())),
        companies_with_anchor_matched_query=sum(bool(r["query_strings_matched_to_supplied_anchors"]) for r in rows),
        research_tool_receipts=[dict(tool=c["name"], tool_use_id=c["id"], query=c["input"].get("query"),
            url=c["input"].get("url")) for c in research], company_query_matches=rows,
        scope="Actual tool invocation audit only; query matches do not certify full bodies or exhaustive histories.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--run-folder", required=True)
    parser.add_argument("--output", required=True)
    args = parser.parse_args()
    result = audit(args.run_folder)
    Path(args.output).write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({k: result[k] for k in ("assigned_companies", "actual_unique_tool_calls", "companies_with_anchor_matched_query")}))
