# -*- coding: utf-8 -*-
"""Measure how long each company's website has gone without changing. FREE.

WHY, AND WHAT IT IS FOR
    Suggested by the sponsor: a dead company often has no Crunchbase record, so
    absence of funding data can be confounded with death. This gives an
    INDEPENDENT death/abandonment signal, so that confound can be measured
    rather than assumed.

    It is a death signal, NOT a funding signal. Its two uses are:
      1. a second source for the survival dimension, independent of the YC
         directory, which is currently our only one;
      2. a guard on the funding NEGATIVE - if companies with no in-window round
         are disproportionately stale-websited, then "no funding" is partly
         "died and stopped being tracked", and the negative cannot be used as
         a clean label.

WHY DIGESTS, NOT CAPTURES
    A site can be archived hundreds of times without a single byte changing, so
    "last archived" says nothing. The CDX API returns a content `digest` per
    capture, and `collapse=digest` keeps only captures where the content
    actually changed. The last such capture is the last real update.

HONEST LIMITS
    A static marketing page that never changes is not a dead company, and a
    page with a rotating banner changes daily while the company is dead. This
    is a weak signal to be used in aggregate, never to label one company.
    Absence of captures is not absence of a website.

Free, keyless, no quota. Responses are cached so re-runs cost nothing.
"""

import argparse
import csv
import hashlib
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

CUTOFF = "2026-04-04"
OUT_DIR = os.path.join("data", "interim", "website_freshness")
CACHE_DIR = os.path.join(OUT_DIR, "raw_cdx")
CDX = "https://web.archive.org/cdx/search/cdx"

COLS = ["company_id", "name_at_decision", "domain_measured", "captures_seen",
        "distinct_content_versions", "first_change", "last_change_any",
        "last_change_before_cutoff", "days_stale_at_cutoff",
        "changes_in_window", "freshness_class", "our_survival", "note"]


def ts_to_date(ts):
    s = str(ts or "")
    return "%s-%s-%s" % (s[0:4], s[4:6], s[6:8]) if len(s) >= 8 else ""


def days_between(a, b):
    import datetime as dt
    try:
        da = dt.date(*map(int, a.split("-")))
        db = dt.date(*map(int, b.split("-")))
        return (db - da).days
    except Exception:
        return ""


def fetch(domain, cache_dir, pause):
    tag = hashlib.sha1(domain.encode()).hexdigest()[:16]
    cpath = os.path.join(cache_dir, tag + ".json")
    if os.path.exists(cpath):
        try:
            return json.load(io.open(cpath, encoding="utf-8")), None, False
        except ValueError:
            os.remove(cpath)
    url = CDX + "?" + urllib.parse.urlencode({
        "url": domain, "output": "json", "fl": "timestamp,digest,statuscode",
        "filter": "statuscode:200", "collapse": "digest",
        "from": "20230101", "limit": "500"})
    req = urllib.request.Request(url, headers={
        "User-Agent": "columbia-ieor4511-academic-research",
        "Accept": "application/json"})
    for attempt in range(3):
        try:
            with urllib.request.urlopen(req, timeout=90) as r:
                body = r.read().decode("utf-8", "replace")
            data = json.loads(body) if body.strip() else []
            io.open(cpath, "w", encoding="utf-8").write(json.dumps(data))
            time.sleep(pause)
            return data, None, True
        except urllib.error.HTTPError as e:
            if e.code in (429, 503) and attempt < 2:
                time.sleep(10 * (attempt + 1))
                continue
            return None, "HTTP %s" % e.code, True
        except Exception as e:
            if attempt < 2:
                time.sleep(5 * (attempt + 1))
                continue
            return None, "%s: %s" % (type(e).__name__, e), True


def main():
    ap = argparse.ArgumentParser(description=__doc__.strip().splitlines()[0])
    ap.add_argument("--repo", default=".")
    ap.add_argument("--pause", type=float, default=0.7)
    ap.add_argument("--limit", type=int, default=0)
    args = ap.parse_args()
    repo = os.path.abspath(args.repo)
    out_dir = os.path.join(repo, OUT_DIR)
    cache_dir = os.path.join(repo, CACHE_DIR)
    os.makedirs(cache_dir, exist_ok=True)

    rep = sorted(csv.DictReader(io.open(os.path.join(
        repo, "data/interim/identifier_repair/company_identifiers_repaired.csv"),
        encoding="utf-8-sig")), key=lambda r: r["company_id"])
    out24 = {r["entity_id"]: r for r in csv.DictReader(io.open(os.path.join(
        repo, "data/processed/w24_raw_outcomes_24m.csv"), encoding="utf-8-sig"))}
    if args.limit:
        rep = rep[:args.limit]

    rows, fetched = [], 0
    print("measuring %d companies (cached responses are free)" % len(rep))
    for i, r in enumerate(rep, 1):
        cid = r["company_id"]
        dom = norm_domain(r["current_domain"] or r["domain_at_decision"])
        rec = {"company_id": cid, "name_at_decision": r["name_at_decision"],
               "domain_measured": dom, "note": "",
               "our_survival": (out24.get(cid) or {}).get(
                   "survival_at_cutoff_2026_04_04", "")}
        if not dom:
            rec["freshness_class"] = "NO_DOMAIN"
            rows.append(rec)
            continue
        data, err, spent = fetch(dom, cache_dir, args.pause)
        fetched += 1 if spent else 0
        if err:
            rec.update(freshness_class="FETCH_FAILED", note=err)
            rows.append(rec)
            continue
        recs = data[1:] if data and isinstance(data[0], list) and \
            data[0] and data[0][0] == "timestamp" else (data or [])
        dates = sorted({ts_to_date(x[0]) for x in recs if x and x[0]})
        dates = [d for d in dates if d]
        rec["captures_seen"] = len(recs)
        rec["distinct_content_versions"] = len(dates)
        if not dates:
            rec["freshness_class"] = "NO_CAPTURES"
            rows.append(rec)
            continue
        before = [d for d in dates if d <= CUTOFF]
        rec["first_change"] = dates[0]
        rec["last_change_any"] = dates[-1]
        rec["last_change_before_cutoff"] = before[-1] if before else ""
        rec["changes_in_window"] = sum(1 for d in dates if "2024-04-04" < d <= CUTOFF)
        if before:
            stale = days_between(before[-1], CUTOFF)
            rec["days_stale_at_cutoff"] = stale
            rec["freshness_class"] = ("STALE_OVER_1Y" if isinstance(stale, int) and stale >= 365
                                      else "STALE_6_12M" if isinstance(stale, int) and stale >= 182
                                      else "FRESH")
        else:
            rec["freshness_class"] = "NO_CHANGE_BEFORE_CUTOFF"
        rows.append(rec)
        if i % 40 == 0:
            print("   %3d/%d  fetched=%d" % (i, len(rep), fetched))

    path = os.path.join(out_dir, "website_freshness.csv")
    with io.open(path, "w", newline="", encoding="utf-8-sig") as fh:
        w = csv.DictWriter(fh, fieldnames=COLS, extrasaction="ignore")
        w.writeheader()
        w.writerows(rows)
    print("wrote %s (%d rows)" % (os.path.relpath(path, repo).replace("\\", "/"), len(rows)))

    from collections import Counter
    fc = Counter(r.get("freshness_class") for r in rows)
    for k, v in fc.most_common():
        print("   %-26s %3d" % (k, v))
    print("network fetches this run: %d (rest served from cache)" % fetched)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
