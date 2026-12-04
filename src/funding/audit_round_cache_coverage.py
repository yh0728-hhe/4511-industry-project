"""Offline audit of the exact batches expected by the existing 25-org collectors."""
import argparse
import csv
import hashlib
import json
from pathlib import Path


def read(path):
    with path.open(encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


def audit(repo, cache):
    repo, cache = Path(repo), Path(cache)
    base = read(repo/"data/interim/crunchbase/crunchbase_companies.csv")
    recovered = read(repo/"data/interim/crunchbase/crunchbase_recovered.csv")
    groups = [sorted({r["cb_permalink"] for r in base if r["resolution"] == "MATCHED_DOMAIN"}),
              sorted({r["new_permalink"] for r in recovered if r["outcome"] in {"SAME_RECORD", "RECOVERED"}})]
    expected = set()
    for group in groups:
        for i in range(0, len(group), 25):
            expected.add("rounds_" + hashlib.sha1("|".join(group[i:i+25]).encode()).hexdigest()[:16] + ".json")
    batches = []
    for name in sorted(expected):
        path = cache/name
        if not path.exists():
            batches.append(dict(file=name, status="MISSING_CACHE_NOT_NO_ROUNDS"))
            continue
        raw = path.read_bytes()
        obj = json.loads(raw)
        rows = obj.get("entities")
        if not isinstance(rows, list):
            batches.append(dict(file=name, status="INVALID_OR_ERROR_RESPONSE"))
            continue
        batches.append(dict(file=name, status="COUNT_MATCH" if obj.get("count") == len(rows) else "COUNT_MISMATCH",
                            declared_count=obj.get("count"), returned_count=len(rows),
                            source_sha256=hashlib.sha256(raw).hexdigest()))
    mismatches = [dict(company_id=r["company_id"], declared=r["cb_num_funding_rounds"], seen=r["rounds_seen"])
                  for r in base if r["cb_num_funding_rounds"] and r["cb_num_funding_rounds"] != r["rounds_seen"]]
    result = dict(status="AUDIT_NOT_PROVIDER_COMPLETENESS_PROOF", batch_size_assumed_from_collectors=25,
        expected_batches=len(expected), batches=batches, missing_or_mismatched_batches=sum(r["status"] != "COUNT_MATCH" for r in batches),
        base_declared_round_count_disagreements=mismatches, api_calls=0,
        limitations=["Checks existing queries/caches, not whether Crunchbase knows every real financing event.",
            "No pagination truncation observed if all declared counts match; collector still lacks a generic page loop.",
            "Collector's failed batch handling can turn request failure into an empty list; fix before future recollection.",
            "Base rows without a declared count cannot be checked by count comparison. Recovery changed identities need separate checks."])
    out = repo/"data/metadata/y_followup_octolane_20261107"
    out.mkdir(parents=True, exist_ok=True)
    (out/"round_cache_audit.json").write_text(json.dumps(result, indent=2)+"\n", encoding="utf-8")
    return result


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--repo", default=".")
    p.add_argument("--cache-dir", required=True)
    args = p.parse_args()
    result = audit(args.repo, args.cache_dir)
    print(json.dumps({k: result[k] for k in ("expected_batches", "missing_or_mismatched_batches", "base_declared_round_count_disagreements")}))
