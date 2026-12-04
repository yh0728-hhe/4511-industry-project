"""Offline Y-01 candidate assembly. No credential, network or model access."""
import argparse
from collections import Counter, defaultdict
import csv
from datetime import date
from decimal import Decimal
import hashlib
import io
import json
from pathlib import Path
import subprocess
from urllib.parse import urlsplit

INPUT_COMMIT = "6fb5b180af6282446abe41b77d2a0ef616074c77"
START, END = date(2024, 4, 4), date(2026, 4, 4)
DATA = "data/interim/crunchbase/"
INPUTS = [DATA + name for name in (
    "crunchbase_companies.csv", "crunchbase_recovered.csv",
    "crunchbase_events_in_window.csv", "crunchbase_recovered_events.csv")]
COHORT = "data/processed/w24_raw_outcomes_24m.csv"
OUTPUT = "results/candidates/funding_y_crunchbase_unified"
CLASSES = {"FUNDED_IN_WINDOW", "RESOLVED_NO_IN_WINDOW_ROUND",
           "RESOLVED_NO_ROUNDS_RECORDED", "UNRESOLVED"}


def read_csv(path):
    with path.open(encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def domain(value):
    host = urlsplit(value if "://" in value else "https://" + value).hostname or ""
    return host.lower().removeprefix("www.").rstrip(".")


def unique(rows, field):
    result = {}
    for r in rows:
        key = r[field]
        if not key or key in result:
            raise ValueError("Missing/duplicate " + field + ": " + key)
        result[key] = r
    return result


def assemble(base, recovery, events, recovered_events, cohort_ids):
    companies = {cid: dict(r) for cid, r in unique(base, "company_id").items()}
    if len(cohort_ids) != 240 or set(companies) != set(cohort_ids):
        raise ValueError("Expected exact locked 240-company cohort")
    updates = unique(recovery, "company_id")
    if not set(updates) <= set(companies):
        raise ValueError("Recovery contains non-cohort ID")
    accepted = set()
    for cid, row in companies.items():
        update = updates.get(cid)
        row["base_y_class"] = row["y_class"]
        row["recovery_outcome"] = update["outcome"] if update else "NOT_TARGETED"
        row["recovery_note"] = update["note"] if update else ""
        row["identity_review_required"] = "YES" if update and update["outcome"] == "REFUSED_AMBIGUOUS" else "NO"
        row["identity_source"] = "BASE_DOMAIN_MATCH"
        if update:
            if update["prior_y_class"] != row["y_class"]:
                raise ValueError("Recovery prior class mismatch: " + cid)
            if update["prior_permalink"] != row["cb_permalink"]:
                raise ValueError("Recovery prior identity mismatch: " + cid)
            if update["outcome"] in {"SAME_RECORD", "RECOVERED"}:
                pl, site = update["new_permalink"], update["new_cb_website"]
                if not pl or not site or domain(site) not in {
                        domain(d) for d in row["our_domains"].split("|") if d}:
                    raise ValueError("Unverified recovery domain: " + cid)
                if update["outcome"] == "SAME_RECORD" and pl != row["cb_permalink"]:
                    raise ValueError("SAME_RECORD changed identity: " + cid)
                if pl != row["cb_permalink"]:
                    # Recovery exports do not contain these new entity fields.
                    # Clear old identity metadata instead of carrying it over.
                    for field in ("cb_name", "cb_legal_name", "cb_operating_status",
                                  "cb_num_funding_rounds", "cb_last_funding_at"):
                        row[field] = ""
                row.update(cb_permalink=pl, cb_website=site,
                           resolution="MATCHED_DOMAIN_RECOVERY",
                           identity_source="RECOVERY_VERIFIED_DOMAIN")
                for field in ("rounds_seen", "rounds_in_window",
                              "cumulative_usd_in_window"):
                    row[field] = update[field]
                row["y_class"] = update["new_y_class"]
                accepted.add(cid)
            elif update["new_y_class"] != row["y_class"]:
                raise ValueError("Unaccepted recovery changed class: " + cid)
        if row["y_class"] not in CLASSES:
            raise ValueError("Unknown class: " + cid)

    owners = {}
    for cid, row in companies.items():
        pl = row["cb_permalink"]
        if pl and pl in owners:
            raise ValueError("Same registry entity assigned to two cohort companies: " + pl)
        if pl:
            owners[pl] = cid

    # Accepted re-enumerations supersede the base event slice for that company.
    selected = [(r, "BASE") for r in events if r["company_id"] not in accepted]
    selected += [(r, "RECOVERY") for r in recovered_events]
    if any(r["company_id"] not in accepted for r in recovered_events):
        raise ValueError("Event attached to unaccepted recovery")
    seen, ordinal_signatures, out = {}, {}, []
    for original, source in selected:
        r = dict(original)
        cid = r["company_id"]
        if cid not in companies or r["cb_permalink"] != companies[cid]["cb_permalink"]:
            raise ValueError("Event identity mismatch: " + cid)
        when = date.fromisoformat(r["announced_on"])
        if when.isoformat() != r["announced_on"] or not START < when <= END:
            raise ValueError("Event outside outcome window: " + cid)
        amount = r["money_raised_usd"]
        if amount and (not Decimal(amount).is_finite() or Decimal(amount) < 0):
            raise ValueError("Invalid amount: " + cid)
        r["investors"] = "|".join(sorted(set(filter(None, r["investors"].split("|")))))
        # Exports lack UUIDs. Retain overall ordinal to avoid collapsing two
        # real rounds with otherwise identical date/type/amount/investors.
        signature = tuple(r.get(k, "") for k in (
            "company_id", "cb_permalink", "round_ordinal_overall", "announced_on",
            "investment_type", "money_raised_usd", "investors"))
        ordinal = (cid, r["cb_permalink"], r["round_ordinal_overall"])
        if not r["round_ordinal_overall"].isdigit() or int(r["round_ordinal_overall"]) < 1:
            raise ValueError("Invalid overall ordinal")
        if ordinal in ordinal_signatures and ordinal_signatures[ordinal] != signature:
            raise ValueError("Conflicting same-ordinal round: " + cid)
        ordinal_signatures[ordinal] = signature
        if signature in seen:
            continue
        r.update(event_key=hashlib.sha256(json.dumps(signature).encode()).hexdigest(),
                 source_slice=source, window_class="IN_WINDOW")
        seen[signature] = r
        out.append(r)
    out.sort(key=lambda r: (r["company_id"], r["announced_on"], int(r["round_ordinal_overall"])))
    grouped = defaultdict(list)
    for r in out:
        grouped[r["company_id"]].append(r)
    for cid, row in companies.items():
        rs = grouped[cid]
        if int(row["rounds_in_window"] or "0") != len(rs):
            raise ValueError("Company/event count mismatch: " + cid)
        if (row["y_class"] == "FUNDED_IN_WINDOW") != bool(rs):
            raise ValueError("Positive/event membership mismatch: " + cid)
        if row["y_class"] != "UNRESOLVED":
            if not row["cb_permalink"] or not row["cb_website"]:
                raise ValueError("Resolved company without identity: " + cid)
            if domain(row["cb_website"]) not in {domain(d) for d in row["our_domains"].split("|") if d}:
                raise ValueError("Base domain attribution mismatch: " + cid)
            total_rounds = int(row["rounds_seen"])
            if total_rounds < len(rs):
                raise ValueError("Overall round count below window count")
            if (row["y_class"] == "RESOLVED_NO_ROUNDS_RECORDED") != (total_rounds == 0):
                raise ValueError("Empty registry classification mismatch")
        dates = [r["announced_on"] for r in rs]
        row["first_in_window_date"] = min(dates, default="")
        row["last_in_window_date"] = max(dates, default="")
        amounts = [Decimal(r["money_raised_usd"]) for r in rs if r["money_raised_usd"]]
        row["known_amount_sum_usd"] = str(sum(amounts)) if amounts else ""
        row["events_with_amount"] = str(len(amounts)) if rs else ""
        row["amounts_complete"] = "YES" if rs and len(amounts) == len(rs) else "NO"
        row["cumulative_usd_in_window"] = row["known_amount_sum_usd"]
        row["binary_y_confirmed_positive_only"] = "1" if rs else ""
        row["candidate_evaluation_member"] = "YES" if row["y_class"] in {
            "FUNDED_IN_WINDOW", "RESOLVED_NO_IN_WINDOW_ROUND"} else "NO"
        row["negative_definition"] = ("SOURCE_REGISTRY_ABSENCE_ONLY_NOT_VERIFIED_NO_FUNDING"
            if row["y_class"] == "RESOLVED_NO_IN_WINDOW_ROUND" else "NOT_ASSIGNED")
        for i, event in enumerate(rs, 1):
            if int(event["rounds_overall"]) != int(row["rounds_seen"]):
                raise ValueError("Event overall count mismatch: " + cid)
            event["round_ordinal_in_window"] = str(i)
    return [companies[cid] for cid in sorted(companies)], out, {
        "input_event_rows": len(events) + len(recovered_events),
        "superseded_base_event_rows": len(events) - sum(s == "BASE" for _, s in selected),
        "duplicate_rows_removed": len(selected) - len(out)}


def build(repo, output=None):
    repo = Path(repo)
    output = Path(output) if output else repo / OUTPUT
    rows = [read_csv(repo / p) for p in INPUTS]
    cohort = unique(read_csv(repo / COHORT), "entity_id")
    companies, events, audit = assemble(*rows, cohort_ids=set(cohort))
    counts = dict(sorted(Counter(r["y_class"] for r in companies).items()))
    frozen = sorted((repo / "results/verified").rglob("*"))
    frozen = {p.relative_to(repo).as_posix(): digest(p) for p in frozen if p.is_file()}
    # Fail if inputs or frozen files differ from the reviewed source commit.
    for name in INPUTS + [COHORT] + list(frozen):
        original = subprocess.check_output(["git", "show", INPUT_COMMIT + ":" + name], cwd=repo)
        if original.replace(b"\r\n", b"\n") != (repo / name).read_bytes().replace(b"\r\n", b"\n"):
            raise ValueError("Input/frozen content changed from reviewed commit: " + name)
    manifest = {
        "status": "CANDIDATE_NOT_FROZEN_NO_NEGATIVE_APPROVAL",
        "input_commit": INPUT_COMMIT, "cohort": len(companies),
        "window": {"start_exclusive": START.isoformat(), "end_inclusive": END.isoformat()},
        "class_counts": counts, "funding_events": len(events),
        "metrics": {
            "profile_associated_inherited_classification": {"n": 240-counts["UNRESOLVED"], "denominator": 240},
            "identity_matched_without_recovery_ambiguity": {"n": sum(r["y_class"] != "UNRESOLVED" and r["identity_review_required"] == "NO" for r in companies), "denominator": 240},
            "confirmed_positive": {"n": counts["FUNDED_IN_WINDOW"], "denominator": 240},
            "candidate_evaluation_set_source_proxy": {"n": sum(r["candidate_evaluation_member"] == "YES" for r in companies), "denominator": 240}},
        "dedup_audit": audit,
        "dedup_key": "company_id, permalink, overall ordinal, date, type, amount, sorted investors; UUID absent",
        "input_sha256": {name: digest(repo/name) for name in INPUTS + [COHORT]},
        "frozen_sha256_unchanged": frozen, "api_calls": 0, "model_calls": 0,
        "limitations": [
            "Registry absence is not verified no funding; no negative label approved or assigned.",
            "No-round and unresolved companies remain unknown; 95.4% is identity coverage, not known outcomes.",
            "Three associated no-round profiles were challenged by ambiguous recovery: retained input classes but flagged identity_review_required, excluded from candidate evaluation.",
            "No raw responses available here: pagination, failed fetches and unrecorded rounds cannot be independently audited.",
            "Exported events lack round UUID, announcement date precision and per-round source URL.",
            "Fallback dedup cannot distinguish changed ordinals/revised records without raw UUIDs.",
            "Recovery identity metadata not exported is blank, not copied from superseded entity.",
            "Known-amount sums are partial unless amounts_complete=YES; blanks are not zeros.",
            "Original inputs and frozen Y remain unchanged; this is not a full-source union or frozen v2."]}
    output.mkdir(parents=True, exist_ok=True)
    for name, data in (("company_labels.csv", companies), ("funding_events.csv", events)):
        with (output / name).open("w", encoding="utf-8", newline="") as f:
            writer = csv.DictWriter(f, fieldnames=list(data[0]), lineterminator="\n")
            writer.writeheader()
            writer.writerows(data)
    manifest["output_sha256"] = {name: digest(output/name) for name in ("company_labels.csv", "funding_events.csv")}
    (output / "manifest.json").write_text(json.dumps(manifest, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    return manifest


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repo", default=".")
    parser.add_argument("--output")
    args = parser.parse_args()
    result = build(args.repo, args.output)
    print(json.dumps({k: result[k] for k in ("class_counts", "funding_events", "dedup_audit", "metrics")}))
