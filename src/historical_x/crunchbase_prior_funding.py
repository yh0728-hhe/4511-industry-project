# -*- coding: utf-8 -*-
"""Historical X from Crunchbase: funding the company had ALREADY raised by the
decision date. ZERO new API calls - built entirely from the cached responses.

THE LEAKAGE RULE THIS OBEYS
    Crunchbase returns TODAY's record. Most of its fields are therefore
    unusable as X: a company's current description, its current category tags,
    its operating status, its total raised and its last funding date all
    incorporate everything that happened after 4 April 2024. Using any of them
    would hand the simulated investor the answer.

    Only two kinds of field survive the cutoff:
      * `founded_on` - a fact about the past that later events do not revise;
      * a funding round whose `announced_on` is on or before 2024-04-04 - an
        event a real investor at Demo Day could have known about.

    Everything else is dropped. The excluded list is written into the manifest
    so the exclusion is auditable rather than implied.

AN EVIDENCE TIER THIS IS NOT
    This is NOT an archived snapshot. A Wayback capture of a YC page from March
    2024 is what that page said in March 2024. A Crunchbase record of a 2023
    round is what Crunchbase says TODAY about 2023. The event is dated
    pre-cutoff; the record is not. A round's date and amount are rarely
    revised, but an investor can be added to an old round years later.

    So these rows are tagged RETROSPECTIVELY_RECORDED, kept distinct from
    ARCHIVED_SNAPSHOT evidence, and must never be merged into one
    "dated source" count without that distinction.

OUTPUT
    data/interim/historical_x/x_prior_funding_company.csv   one row per company
    data/interim/historical_x/x_prior_funding_rounds.csv    one row per round
    data/interim/historical_x/x_prior_funding_manifest.json
"""

import argparse
import csv
import datetime as dt
import glob
import io
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from entity_resolution.normalize import norm_domain  # noqa: E402

CUTOFF = "2024-04-04"           # inclusive: an investor at Demo Day knows this day
CACHE = os.path.join("data", "interim", "crunchbase", "raw_cache")
OUT_DIR = os.path.join("data", "interim", "historical_x")

EXCLUDED_AND_WHY = {
    "short_description": "current description; companies pivot, so it is not what they said in 2024",
    "category_groups": "current tags, revised over time",
    "operating_status": "this is the outcome, not an input",
    "num_funding_rounds": "current total; counts rounds raised after the cutoff",
    "funding_total": "current total; includes post-cutoff money",
    "last_funding_at": "by definition the most recent round, which may be post-cutoff",
    "last_funding_type": "same",
    "website_url": "current site; used only to resolve identity, never as a feature",
}

CO_COLS = ["company_id", "name_at_decision", "cb_permalink", "founded_on",
           "founded_precision", "founded_usable", "age_years_at_decision",
           "days_since_founding_at_decision",
           "prior_rounds_count", "prior_total_usd",
           "prior_rounds_with_amount", "first_prior_round_date",
           "last_prior_round_date", "days_since_last_round_at_decision",
           "last_prior_round_type", "prior_investor_count", "prior_investors",
           "prior_non_yc_investor_count", "prior_non_yc_investors",
           "raised_beyond_yc_deal", "evidence_tier", "note"]
RD_COLS = ["company_id", "cb_permalink", "round_ordinal_prior", "announced_on",
           "days_before_decision", "investment_type", "money_raised_usd",
           "investor_count", "investors", "evidence_tier"]


def rows_of(p):
    return list(csv.DictReader(io.open(p, encoding="utf-8-sig")))


def dval(v):
    """Crunchbase dates arrive as {value, precision} or as a bare string."""
    if isinstance(v, dict):
        return str(v.get("value") or "")[:10], v.get("precision") or ""
    return str(v or "")[:10], ""


def usd(p):
    v = p.get("money_raised")
    return v.get("value_usd") if isinstance(v, dict) else v


def days(a, b):
    try:
        da = dt.date(*map(int, a.split("-")))
        db = dt.date(*map(int, b.split("-")))
        return (db - da).days
    except Exception:
        return ""


def main():
    ap = argparse.ArgumentParser(description=__doc__.strip().splitlines()[0])
    ap.add_argument("--repo", default=".")
    args = ap.parse_args()
    repo = os.path.abspath(args.repo)
    cache = os.path.join(repo, CACHE)
    out_dir = os.path.join(repo, OUT_DIR)
    os.makedirs(out_dir, exist_ok=True)

    co = {r["company_id"]: r for r in rows_of(os.path.join(
        repo, "data/interim/crunchbase/crunchbase_companies.csv"))}
    try:
        rec = {r["company_id"]: r for r in rows_of(os.path.join(
            repo, "data/interim/crunchbase/crunchbase_recovered.csv"))}
    except IOError:
        rec = {}

    # the permalink finally accepted for each company
    pl_of = {}
    for cid, r in co.items():
        pl = r.get("cb_permalink") or ""
        rr = rec.get(cid)
        if rr and rr.get("new_permalink"):
            pl = rr["new_permalink"]
        if pl:
            pl_of[cid] = pl
    owner = {}
    for cid, pl in pl_of.items():
        owner.setdefault(pl, cid)

    # founded_on from the cached organisation searches
    founded = {}
    for f in sorted(glob.glob(os.path.join(cache, "org_*.json"))) + \
            sorted(glob.glob(os.path.join(cache, "name_*.json"))):
        try:
            d = json.load(io.open(f, encoding="utf-8"))
        except ValueError:
            continue
        for e in (d.get("entities") or []):
            p = e.get("properties") or {}
            ident = p.get("identifier") or {}
            pl = ident.get("permalink") if isinstance(ident, dict) else ident
            if pl and pl not in founded and p.get("founded_on") is not None:
                founded[pl] = dval(p.get("founded_on"))

    # every cached round, kept only if dated on or before the cutoff
    rounds = {}
    for f in sorted(glob.glob(os.path.join(cache, "rounds_*.json"))):
        try:
            d = json.load(io.open(f, encoding="utf-8"))
        except ValueError:
            continue
        for e in (d.get("entities") or []):
            p = e.get("properties") or {}
            org = p.get("funded_organization_identifier") or {}
            pl = org.get("permalink") if isinstance(org, dict) else org
            a, _ = dval(p.get("announced_on"))
            if not pl or not a or a > CUTOFF:
                continue
            key = (pl, a, p.get("investment_type"), usd(p))
            rounds.setdefault(pl, {})[key] = p

    co_rows, rd_rows = [], []
    for cid in sorted(co):
        pl = pl_of.get(cid)
        row = {"company_id": cid, "name_at_decision": co[cid]["name_at_decision"],
               "cb_permalink": pl or "", "evidence_tier": "RETROSPECTIVELY_RECORDED",
               "prior_rounds_count": 0, "note": ""}
        if not pl:
            row["note"] = "no Crunchbase record resolved; no prior-funding evidence"
            row["evidence_tier"] = "NONE"
            co_rows.append(row)
            continue
        fo, prec = founded.get(pl, ("", ""))
        row["founded_on"], row["founded_precision"] = fo, prec
        # Two traps in this field, both found in the data rather than assumed.
        # 1. Five companies carry a founding date AFTER the decision date -
        #    2025-01-01 or 2026-01-01 - which is impossible for a W24 company.
        #    A negative age must never reach a model, so it is voided.
        # 2. 68 companies have precision "year", stored as 1 January. A
        #    day-level age computed from that is spurious to +/- 365 days, so
        #    the day figure is withheld and only a year-level age is given.
        if not fo:
            row["founded_usable"] = "NO_DATE"
        elif fo > CUTOFF:
            row["founded_usable"] = "NO_AFTER_CUTOFF"
            row["note"] = ("founding date %s is after the decision date, which "
                           "is impossible for a W24 company; voided" % fo)
        elif prec == "year":
            row["founded_usable"] = "YEAR_ONLY"
            row["age_years_at_decision"] = int(CUTOFF[:4]) - int(fo[:4])
        else:
            row["founded_usable"] = "YES"
            row["days_since_founding_at_decision"] = days(fo, CUTOFF)
            row["age_years_at_decision"] = round(days(fo, CUTOFF) / 365.25, 1)

        rs = sorted(rounds.get(pl, {}).values(),
                    key=lambda x: dval(x.get("announced_on"))[0])
        row["prior_rounds_count"] = len(rs)
        amts = [float(usd(x)) for x in rs if usd(x)]
        row["prior_total_usd"] = ("%.0f" % sum(amts)) if amts else ""
        row["prior_rounds_with_amount"] = len(amts)
        invs = []
        for k, x in enumerate(rs, 1):
            a, _ = dval(x.get("announced_on"))
            names = [(y.get("value") or y.get("permalink") or "")
                     if isinstance(y, dict) else str(y)
                     for y in (x.get("investor_identifiers") or [])]
            invs += names
            rd_rows.append({
                "company_id": cid, "cb_permalink": pl, "round_ordinal_prior": k,
                "announced_on": a, "days_before_decision": days(a, CUTOFF),
                "investment_type": x.get("investment_type") or "",
                "money_raised_usd": usd(x) if usd(x) is not None else "",
                "investor_count": len(names), "investors": "|".join(names),
                "evidence_tier": "RETROSPECTIVELY_RECORDED"})
        if rs:
            row["first_prior_round_date"] = dval(rs[0].get("announced_on"))[0]
            row["last_prior_round_date"] = dval(rs[-1].get("announced_on"))[0]
            row["days_since_last_round_at_decision"] = days(
                row["last_prior_round_date"], CUTOFF)
            row["last_prior_round_type"] = rs[-1].get("investment_type") or ""
        uniq = list(dict.fromkeys([i for i in invs if i]))
        row["prior_investor_count"] = len(uniq)
        row["prior_investors"] = "|".join(uniq)
        # Y Combinator backs every company in the cohort, so its presence
        # carries no information. What a Demo Day investor could actually use
        # is whether anyone ELSE had already backed the team.
        non_yc = [i for i in uniq if i != "Y Combinator"]
        row["prior_non_yc_investor_count"] = len(non_yc)
        row["prior_non_yc_investors"] = "|".join(non_yc)
        row["raised_beyond_yc_deal"] = "YES" if (
            amts and sum(amts) > 500000) else "NO"
        if not rs and not fo:
            row["evidence_tier"] = "NONE"
            row["note"] = "resolved, but no pre-cutoff round and no founding date"
        co_rows.append(row)

    def dump(name, cols, rs):
        p = os.path.join(out_dir, name)
        with io.open(p, "w", newline="", encoding="utf-8-sig") as fh:
            w = csv.DictWriter(fh, fieldnames=cols, extrasaction="ignore")
            w.writeheader()
            w.writerows(rs)
        print("wrote %s (%d rows)" % (os.path.relpath(p, repo).replace("\\", "/"), len(rs)))

    dump("x_prior_funding_company.csv", CO_COLS, co_rows)
    dump("x_prior_funding_rounds.csv", RD_COLS, rd_rows)

    with_rounds = sum(1 for r in co_rows if r["prior_rounds_count"])
    with_founded = sum(1 for r in co_rows if r.get("founded_on"))
    any_x = sum(1 for r in co_rows if r["evidence_tier"] != "NONE")
    manifest = {
        "api_calls_made": 0,
        "built_from": "cached Crunchbase responses only",
        "cutoff_inclusive": CUTOFF,
        "cohort": len(co_rows),
        "companies_with_prior_round": with_rounds,
        "companies_with_founded_date": with_founded,
        "companies_with_any_prior_funding_evidence": any_x,
        "prior_rounds": len(rd_rows),
        "prior_rounds_with_amount": sum(1 for r in rd_rows if r["money_raised_usd"] != ""),
        "evidence_tier": "RETROSPECTIVELY_RECORDED",
        "evidence_tier_meaning":
            "the EVENT is dated on or before the cutoff, but the RECORD was read "
            "today. This is not an archived snapshot and must not be counted "
            "alongside Wayback-captured pages without saying so. A round's date "
            "and amount are rarely revised; an investor can be added to an old "
            "round years later.",
        "excluded_fields_and_why": EXCLUDED_AND_WHY,
        "companies_with_non_yc_prior_investor": sum(
            1 for r in co_rows if r.get("prior_non_yc_investor_count")),
        "companies_raising_beyond_the_yc_deal": sum(
            1 for r in co_rows if r.get("raised_beyond_yc_deal") == "YES"),
        "founded_usable_counts": dict(__import__("collections").Counter(
            r.get("founded_usable") for r in co_rows if r.get("founded_usable"))),
        "low_variance_warning":
            "prior AMOUNT barely discriminates: 179 of 216 priced rounds are "
            "exactly the $500,000 YC batch deal and the 75th percentile of "
            "prior total is also $500,000. The discriminating features are "
            "whether a NON-YC investor had already backed the team and the "
            "company age at the decision date.",
    }
    mp = os.path.join(out_dir, "x_prior_funding_manifest.json")
    io.open(mp, "w", encoding="utf-8").write(
        json.dumps(manifest, indent=2, sort_keys=True, ensure_ascii=False) + "\n")
    print("wrote %s" % os.path.relpath(mp, repo).replace("\\", "/"))

    print("")
    print("companies with at least one pre-cutoff round : %d / %d" % (with_rounds, len(co_rows)))
    print("companies with a founding date               : %d / %d" % (with_founded, len(co_rows)))
    print("companies with ANY prior-funding evidence    : %d / %d" % (any_x, len(co_rows)))
    print("pre-cutoff rounds                            : %d (%d with an amount)"
          % (len(rd_rows), manifest["prior_rounds_with_amount"]))
    print("API calls made                               : 0")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
