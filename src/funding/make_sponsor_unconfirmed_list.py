# -*- coding: utf-8 -*-
"""Build the sponsor-facing list of companies whose funding outcome we cannot
confirm. Plain English, no internal class names, no jargon."""
import csv
import io
import os

REPO = r"D:\哥大学习\4511 industry project\private-repo"
OUT = os.path.join(REPO, "docs", "updates")
os.makedirs(OUT, exist_ok=True)


def R(p):
    return list(csv.DictReader(io.open(os.path.join(REPO, p), encoding="utf-8-sig")))


co = {r["company_id"]: r for r in R("data/interim/crunchbase/crunchbase_companies.csv")}
rec = {r["company_id"]: r for r in R("data/interim/crunchbase/crunchbase_recovered.csv")}
rep = {r["company_id"]: r for r in R(
    "data/interim/identifier_repair/company_identifiers_repaired.csv")}
sheet = {s["Company Name"].strip(): s for s in R(
    "data/processed/w24_spreadsheet_2024-03-25.csv")}
wf = {r["company_id"]: r for r in R("data/interim/website_freshness/website_freshness.csv")}

# final class after the recovery pass
final = {}
for cid, r in co.items():
    final[cid] = rec[cid]["new_y_class"] if cid in rec and rec[cid]["new_y_class"] else r["y_class"]

PLAIN = {
    "UNRESOLVED": "Not found in Crunchbase under any website we hold",
    "RESOLVED_NO_ROUNDS_RECORDED": "Crunchbase profile exists but lists no funding at all",
    "AMBIGUOUS": "Two different Crunchbase entries use this company's website",
}
WHATWENEED = {
    "UNRESOLVED": "Is there a Crunchbase record under a different name or domain?",
    "RESOLVED_NO_ROUNDS_RECORDED": "Did they raise after Demo Day? Crunchbase shows no rounds, "
                                   "not even the standard YC investment, so we cannot tell "
                                   "whether this means no raise or no tracking.",
    "AMBIGUOUS": "Which of the two Crunchbase entries is the real company? "
                 "We will not guess, because picking the wrong one would attach "
                 "another company's funding to this one.",
}
FRESH = {"FRESH": "updated recently", "STALE_6_12M": "site unchanged 6-12 months",
         "STALE_OVER_1Y": "site unchanged over a year",
         "NO_CHANGE_BEFORE_CUTOFF": "no recorded change before Apr 2026",
         "NO_CAPTURES": "no archive captures", "FETCH_FAILED": "archive lookup failed",
         "NO_DOMAIN": ""}

# A company refused for ambiguity was FOUND, not missing. Describing it as
# "not found" would send the sponsor looking for the wrong thing, and the
# ambiguity is the one question he can answer in a sentence.
for cid, rr in rec.items():
    if rr.get("outcome") == "REFUSED_AMBIGUOUS":
        final[cid] = "AMBIGUOUS"

rows = []
for cid, cls in final.items():
    if cls not in PLAIN:
        continue
    r = rep[cid]
    s = sheet.get(r["name_at_decision"].strip(), {})
    c = co[cid]
    rr = rec.get(cid, {})
    note = ""
    if rr.get("outcome") == "REFUSED_AMBIGUOUS":
        note = rr.get("note", "")
    elif rr.get("outcome") == "SAME_RECORD":
        note = "searched again by name and got the same empty record"
    elif rr.get("outcome") == "NO_DOMAIN_MATCH":
        note = "searched by name too; no candidate uses their website"
    rows.append({
        "Company (at Demo Day)": r["name_at_decision"],
        "Current name": r["current_name"] or r["name_at_decision"],
        "Website": (r["current_domain"] or r["domain_at_decision"]),
        "All websites we know": r["query_domains"].replace("|", ", "),
        "YC page": s.get("YC Link", ""),
        "One-liner (Mar 2024)": s.get("Short Description", ""),
        "Still operating? (YC directory)": {"Active": "Yes", "Inactive": "No",
                                            "Acquired": "Acquired"}.get(
            c.get("our_survival", ""), c.get("our_survival", "") or "Unclear"),
        "Website activity": FRESH.get((wf.get(cid) or {}).get("freshness_class", ""), ""),
        "Why we cannot confirm funding": PLAIN[cls],
        "What we checked": note,
        "What would help": WHATWENEED[cls],
    })

rows.sort(key=lambda x: (x["Why we cannot confirm funding"], x["Company (at Demo Day)"].lower()))
cols = list(rows[0].keys())
path = os.path.join(OUT, "W24_funding_unconfirmed_for_sponsor.csv")
with io.open(path, "w", newline="", encoding="utf-8-sig") as fh:
    w = csv.DictWriter(fh, fieldnames=cols)
    w.writeheader()
    w.writerows(rows)

from collections import Counter
print("wrote docs/updates/W24_funding_unconfirmed_for_sponsor.csv (%d companies)" % len(rows))
for k, v in Counter(r["Why we cannot confirm funding"] for r in rows).most_common():
    print("   %-55s %2d" % (k, v))
print()
for r in rows:
    print("  %-22s %-26s %-10s %s" % (
        r["Company (at Demo Day)"][:22], r["Website"][:26],
        r["Still operating? (YC directory)"],
        r["Why we cannot confirm funding"][:46]))
