# -*- coding: utf-8 -*-
"""Bounded Crunchbase probe: measure resolution and Y coverage on a sample.

WHY A SAMPLE FIRST
    The key belongs to the sponsor's seat, so its monthly quota is not ours to
    spend blindly. This runs a DETERMINISTIC sample (sorted company_id, strided)
    so the measured rates extrapolate to the full 240 and so a re-run picks the
    same companies.

MATCHING RULE
    Domain only, via the search endpoint with `website_url` / `domain_eq`.
    Permalink guessing was tested and rejected: it resolved 8 of 10 but only 3
    were the right company (`airfront` returns airfront.co.jp, `dawn` returns
    dawn.com). A guessed permalink silently returns a different company with a
    similar name; a domain search cannot.
    A company matches only when all its domains resolve to ONE permalink.

WHAT THIS DOES NOT DO
    It creates no Y label and writes no funding event. `last_funding_at` is the
    date of the company's MOST RECENT round, so it can only be used to classify
    a company as "has a round that could be in window" or "cannot have one".
    Enumerating the actual in-window rounds needs a second call per company and
    is deliberately not done here.

LICENSING
    Crunchbase data may not be redistributed. The raw API responses are NOT
    written to disk by this script, and the key is read from the synced .env
    and never printed. Only the derived per-company fields needed for the
    coverage measurement are written, into the private development repo.
"""

import argparse
import csv
import io
import json
import os
import sys
import time
import urllib.error
import urllib.parse
import urllib.request

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from entity_resolution.normalize import norm_domain  # noqa: E402

WIN_START, WIN_END = "2024-04-04", "2026-04-04"
SEARCH_URL = "https://api.crunchbase.com/api/v4/searches/organizations"
FIELDS = ["identifier", "name", "legal_name", "website_url",
          "num_funding_rounds", "funding_total", "last_funding_at",
          "last_funding_type", "operating_status", "founded_on"]
OUT_DIR = os.path.join("data", "interim", "crunchbase_probe")

COLS = ["company_id", "name_at_decision", "our_domains", "cb_permalink",
        "cb_name", "cb_legal_name", "cb_website", "cb_operating_status",
        "cb_num_funding_rounds", "cb_funding_total_usd", "cb_last_funding_at",
        "cb_last_funding_type", "window_class", "our_survival", "resolution",
        "calls_used", "note"]


def read_key(env_path):
    for line in io.open(env_path, encoding="utf-8"):
        if line.strip().startswith("CRUNCHBASE_API_KEY="):
            k = line.split("=", 1)[1].strip().strip('"').strip("'")
            if k:
                return k
    raise SystemExit("CRUNCHBASE_API_KEY not found in %s" % env_path)


def prop(p, name):
    v = p.get(name)
    if isinstance(v, dict):
        return v.get("permalink") or v.get("value") or v.get("value_usd")
    return v


def search_domain(key, domain):
    payload = {"field_ids": FIELDS, "limit": 10,
               "query": [{"type": "predicate", "field_id": "website_url",
                          "operator_id": "domain_eq", "values": [domain]}]}
    req = urllib.request.Request(
        SEARCH_URL, data=json.dumps(payload).encode("utf-8"),
        headers={"X-cb-user-key": key, "Content-Type": "application/json",
                 "Accept": "application/json",
                 "User-Agent": "columbia-ieor4511-academic-research"},
        method="POST")
    for attempt in range(3):
        try:
            with urllib.request.urlopen(req, timeout=60) as r:
                return json.loads(r.read().decode("utf-8")), None
        except urllib.error.HTTPError as e:
            body = e.read().decode("utf-8", "replace")[:200]
            if e.code == 429 and attempt < 2:
                time.sleep(5 * (attempt + 1))
                continue
            return None, "HTTP %s %s" % (e.code, body)
        except Exception as e:
            if attempt < 2:
                time.sleep(2 * (attempt + 1))
                continue
            return None, "%s: %s" % (type(e).__name__, e)


def classify(last):
    d = str(last or "")[:10]
    if not d:
        return "NO_DATED_ROUND"
    if WIN_START < d <= WIN_END:
        return "LAST_ROUND_IN_WINDOW"
    if d > WIN_END:
        return "LAST_ROUND_AFTER_WINDOW"
    return "LAST_ROUND_BEFORE_WINDOW"


def main():
    ap = argparse.ArgumentParser(description=__doc__.strip().splitlines()[0])
    ap.add_argument("--repo", default=".")
    ap.add_argument("--env", required=True, help="path to the .env holding the key")
    ap.add_argument("--sample", type=int, default=30)
    ap.add_argument("--only", default="", help="comma-separated company_ids; overrides the sample")
    ap.add_argument("--max-calls", type=int, default=70,
                    help="hard ceiling on API calls; the sponsor's quota is not ours to spend")
    args = ap.parse_args()
    repo = os.path.abspath(args.repo)
    key = read_key(args.env)
    out_dir = os.path.join(repo, OUT_DIR)
    os.makedirs(out_dir, exist_ok=True)

    rep = sorted(csv.DictReader(io.open(os.path.join(
        repo, "data/interim/identifier_repair/company_identifiers_repaired.csv"),
        encoding="utf-8-sig")), key=lambda r: r["company_id"])
    out24 = {r["entity_id"]: r for r in csv.DictReader(io.open(os.path.join(
        repo, "data/processed/w24_raw_outcomes_24m.csv"), encoding="utf-8-sig"))}

    stride = max(1, len(rep) // args.sample)
    if args.only:
        want = {x.strip() for x in args.only.split(",") if x.strip()}
        sample = [r for r in rep if r["company_id"] in want]
    else:
        sample = [rep[i] for i in range(0, len(rep), stride)][:args.sample]
    print("cohort %d, stride %d, sample %d, call ceiling %d"
          % (len(rep), stride, len(sample), args.max_calls))

    rows, calls = [], 0
    for r in sample:
        cid = r["company_id"]
        doms = [norm_domain(x) for x in r["query_domains"].split("|") if x]
        # Newest domain first, and STOP at the first domain that resolves to
        # exactly one organisation. Unioning every domain's results was wrong:
        # a company's retired domain can now belong to someone else, so the
        # union held two permalinks and the company was refused as ambiguous
        # even when its current domain resolved cleanly. Ambiguity that matters
        # is two organisations sharing ONE domain, which is still refused.
        hits, used, err = {}, 0, ""
        for dom in doms:
            if calls >= args.max_calls:
                err = "call ceiling reached before trying %s" % dom
                break
            data, e = search_domain(key, dom)
            calls += 1
            used += 1
            if e:
                err = e
                break
            found = {}
            for ent in (data.get("entities") or []):
                pr = ent.get("properties") or {}
                found[prop(pr, "identifier")] = pr
            time.sleep(0.25)
            if len(found) == 1:
                hits = found
                break
            if len(found) > 1:
                hits = found
                err = "domain %s returns %d organisations" % (dom, len(found))
                break

        row = {"company_id": cid, "name_at_decision": r["name_at_decision"],
               "our_domains": "|".join(doms), "calls_used": used,
               "our_survival": (out24.get(cid) or {}).get(
                   "survival_at_cutoff_2026_04_04", ""), "note": err}
        if err and not hits:
            row["resolution"] = "ERROR"
        elif not hits:
            row["resolution"] = "NOT_IN_CRUNCHBASE"
        elif len(hits) > 1:
            row["resolution"] = "REFUSED_AMBIGUOUS"
            row["note"] = "%d permalinks share our domains: %s" % (
                len(hits), ",".join(sorted(hits)))
        else:
            pl, p = list(hits.items())[0]
            row.update(resolution="MATCHED_DOMAIN", cb_permalink=pl,
                       cb_name=prop(p, "name"), cb_legal_name=prop(p, "legal_name"),
                       cb_website=norm_domain(prop(p, "website_url")),
                       cb_operating_status=prop(p, "operating_status"),
                       cb_num_funding_rounds=prop(p, "num_funding_rounds"),
                       cb_funding_total_usd=prop(p, "funding_total"),
                       cb_last_funding_at=prop(p, "last_funding_at"),
                       cb_last_funding_type=prop(p, "last_funding_type"),
                       window_class=classify(prop(p, "last_funding_at")))
        rows.append(row)
        print("  %-16s %-18s %-22s rounds=%-5s last=%-12s %s"
              % (cid, row["resolution"], row.get("cb_website") or "-",
                 row.get("cb_num_funding_rounds"), row.get("cb_last_funding_at") or "-",
                 row.get("window_class") or ""))

    path = os.path.join(out_dir, "crunchbase_probe_rerun.csv" if args.only
                        else "crunchbase_probe_sample.csv")
    with io.open(path, "w", newline="", encoding="utf-8-sig") as fh:
        w = csv.DictWriter(fh, fieldnames=COLS, extrasaction="ignore")
        w.writeheader()
        w.writerows(rows)

    from collections import Counter
    res = Counter(r["resolution"] for r in rows)
    win = Counter(r.get("window_class") for r in rows if r.get("window_class"))
    matched = res["MATCHED_DOMAIN"]
    manifest = {
        "api_calls_used": calls, "call_ceiling": args.max_calls,
        "sample_size": len(rows), "cohort": len(rep), "stride": stride,
        "sampling": "deterministic: sort by company_id, take every %dth" % stride,
        "resolution_counts": dict(res), "window_class_counts": dict(win),
        "resolution_rate": round(matched / float(len(rows)), 3) if rows else 0,
        "projected_matched_of_240": int(round(matched / float(len(rows)) * 240)) if rows else 0,
        "caveat_last_funding_at":
            "last_funding_at is the MOST RECENT round only. "
            "LAST_ROUND_BEFORE_WINDOW implies no in-window round; "
            "LAST_ROUND_IN_WINDOW or _AFTER_WINDOW does NOT by itself prove how "
            "many rounds fall inside the window - that needs a second call.",
        "caveat_survivorship":
            "Crunchbase coverage is biased toward live companies; a dead company "
            "may be absent or stale. Cross-check NOT_IN_CRUNCHBASE against our "
            "own survival panel before treating absence as evidence.",
        "raw_responses_written": False,
    }
    mp = os.path.join(out_dir, "crunchbase_probe_manifest.json")
    io.open(mp, "w", encoding="utf-8").write(
        json.dumps(manifest, indent=2, sort_keys=True, ensure_ascii=False) + "\n")

    print("\nAPI calls used: %d of ceiling %d" % (calls, args.max_calls))
    for k, v in res.most_common():
        print("   %-20s %3d" % (k, v))
    print("window class among matched:")
    for k, v in win.most_common():
        print("   %-26s %3d" % (k, v))
    print("resolution rate %.1f%%  ->  projected %d of 240"
          % (100.0 * matched / len(rows), manifest["projected_matched_of_240"]))
    print("wrote %s" % os.path.relpath(path, repo).replace("\\", "/"))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
