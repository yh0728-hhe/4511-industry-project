# -*- coding: utf-8 -*-
"""Build the funding-Y candidate set for all 240 companies from Crunchbase.

REGISTRY OBSERVATIONS, NOT VERIFIED COMPANY FINANCING NEGATIVES
    A resolved profile and enumerated rounds describe this registry query.
    No returned in-window round does not establish no actual financing. Legacy
    RESOLVED_NO_* classes must not be promoted to company outcome zeroes.
    Failed, malformed and partial round batches abort before output tables are
    written; an HTTP failure must not quietly become an empty round history.

MATCHING RULE - domain only
    Each company's domains are tried NEWEST FIRST, and the first domain that
    resolves to exactly one organisation wins. Permalink guessing was tested
    and rejected: it resolved 8 of 10 but only 3 were the right company
    (`airfront` returns airfront.co.jp, `dawn` returns dawn.com). A retired
    domain can belong to someone else, so unioning all of a company's domains
    produced false ambiguity; one domain resolving to two organisations is real
    ambiguity and is still refused.

ROUND ENUMERATION
    `domain_eq` rejects multiple values, so resolution costs one call per
    domain tried. Rounds, however, batch: `funded_organization_identifier` with
    `includes` accepts a list of permalinks, so all 240 companies' rounds come
    back in roughly ten calls.

    For every in-window round we record the amount, the investment type, and
    BOTH ordinals: its position among that company's in-window rounds, and its
    position among all rounds the registry holds. Round sequence matters for
    interpreting an outcome - a second seed is not a Series B.

WINDOW
    2024-04-04 exclusive .. 2026-04-04 inclusive, identical to every other
    source in this project. The YC batch deal is dated 2024-02-27 here and
    therefore falls outside as prior funding, which is correct.

QUOTA AND LICENSING
    The key is the sponsor's, so every response is cached on disk and a cached
    response spends nothing; a re-run is free. Raw responses live in a
    gitignored directory and are NOT redistributed. The key is read from a .env
    and never printed.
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
import urllib.request
import warnings
from round_batch_validation import require_usable_round_batch, register_organization_owner, known_amount_sum

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from entity_resolution.normalize import norm_domain  # noqa: E402

WIN_START, WIN_END = "2024-04-04", "2026-04-04"
BASE = "https://api.crunchbase.com/api/v4"
OUT_DIR = os.path.join("data", "interim", "crunchbase")
CACHE_DIR = os.path.join(OUT_DIR, "raw_cache")

ORG_FIELDS = ["identifier", "name", "legal_name", "website_url",
              "num_funding_rounds", "funding_total", "last_funding_at",
              "last_funding_type", "operating_status", "founded_on"]
ROUND_FIELDS = ["identifier", "announced_on", "investment_type", "money_raised",
                "funded_organization_identifier", "investor_identifiers"]

CO_COLS = ["company_id", "name_at_decision", "our_domains", "resolution",
           "cb_permalink", "cb_name", "cb_legal_name", "cb_website",
           "cb_operating_status", "cb_num_funding_rounds", "cb_last_funding_at",
           "rounds_seen", "rounds_in_window", "cumulative_usd_in_window",
           "first_in_window_date", "last_in_window_date", "y_class",
           "our_survival", "note"]
EV_COLS = ["company_id", "cb_permalink", "round_ordinal_in_window",
           "round_ordinal_overall", "rounds_overall", "announced_on",
           "investment_type", "money_raised_usd", "investors", "window_class"]


def read_key(env_path):
    for line in io.open(env_path, encoding="utf-8"):
        if line.strip().startswith("CRUNCHBASE_API_KEY="):
            k = line.split("=", 1)[1].strip().strip('"').strip("'")
            if k:
                return k
    raise SystemExit("CRUNCHBASE_API_KEY not found in %s" % env_path)


def post(key, path, payload, cache_dir, tag):
    """One HTTP attempt per reservation; a cached response spends no call.

    Retries must be separately reserved by a caller. Never hide three requests
    behind one boolean spent value, and never echo response bodies/credentials.
    """
    cpath = os.path.join(cache_dir, tag + ".json")
    if os.path.exists(cpath):
        try:
            with io.open(cpath, encoding="utf-8") as stream:
                return json.load(stream), None, False
        except ValueError:
            os.remove(cpath)
    req = urllib.request.Request(
        BASE + path, data=json.dumps(payload).encode("utf-8"),
        headers={"X-cb-user-key": key, "Content-Type": "application/json",
                 "Accept": "application/json",
                 "User-Agent": "columbia-ieor4511-academic-research"},
        method="POST")
    try:
        with urllib.request.urlopen(req, timeout=90) as response:
            data = json.loads(response.read().decode("utf-8"))
    except urllib.error.HTTPError as error:
        return None, "HTTP %s" % error.code, True
    except Exception as error:
        return None, type(error).__name__, True
    try:
        with io.open(cpath, "w", encoding="utf-8") as stream:
            json.dump(data, stream, ensure_ascii=False)
    except Exception:
        warnings.warn("Valid response retained; cache write failed; no automatic refetch", RuntimeWarning)
    return data, None, True


def ident(p, field):
    v = p.get(field)
    if isinstance(v, dict):
        return v.get("permalink") or v.get("value")
    return v


def usd(p):
    v = p.get("money_raised")
    if isinstance(v, dict):
        return v.get("value_usd")
    return v


def in_window(d):
    d = str(d or "")[:10]
    return bool(d) and len(d) == 10 and WIN_START < d <= WIN_END


def window_class(d):
    d = str(d or "")[:10]
    if not d:
        return "NO_DATE"
    if in_window(d):
        return "IN_WINDOW"
    if d > WIN_END:
        return "POST_CUTOFF"
    return "PRE_DECISION"


def rows_of(path):
    return list(csv.DictReader(io.open(path, encoding="utf-8-sig")))


def main():
    ap = argparse.ArgumentParser(description=__doc__.strip().splitlines()[0])
    ap.add_argument("--repo", default=".")
    ap.add_argument("--env", required=True)
    ap.add_argument("--max-calls", type=int, default=400,
                    help="hard ceiling; the sponsor's quota is not ours to spend")
    ap.add_argument("--batch", type=int, default=25,
                    help="permalinks per funding_rounds call")
    args = ap.parse_args()
    repo = os.path.abspath(args.repo)
    key = read_key(args.env)
    out_dir = os.path.join(repo, OUT_DIR)
    cache_dir = os.path.join(repo, CACHE_DIR)
    os.makedirs(cache_dir, exist_ok=True)

    rep = sorted(rows_of(os.path.join(
        repo, "data/interim/identifier_repair/company_identifiers_repaired.csv")),
        key=lambda r: r["company_id"])
    out24 = {r["entity_id"]: r for r in rows_of(os.path.join(
        repo, "data/processed/w24_raw_outcomes_24m.csv"))}

    calls = [0]

    def spend(path, payload, tag):
        if calls[0] >= args.max_calls:
            return None, "call ceiling %d reached" % args.max_calls
        d, e, s = post(key, path, payload, cache_dir, tag)
        if s:
            calls[0] += 1
            time.sleep(0.25)
        return d, e

    # ---------- phase 1: resolve each company by domain, newest first --------
    print("phase 1: resolving %d companies by domain" % len(rep))
    co = {}
    for i, r in enumerate(rep, 1):
        cid = r["company_id"]
        doms = [norm_domain(x) for x in r["query_domains"].split("|") if x]
        rec = {"company_id": cid, "name_at_decision": r["name_at_decision"],
               "our_domains": "|".join(doms), "resolution": "NOT_IN_CRUNCHBASE",
               "note": "", "our_survival": (out24.get(cid) or {}).get(
                   "survival_at_cutoff_2026_04_04", "")}
        for dom in doms:
            d, e = spend("/searches/organizations",
                         {"field_ids": ORG_FIELDS, "limit": 10,
                          "query": [{"type": "predicate", "field_id": "website_url",
                                     "operator_id": "domain_eq", "values": [dom]}]},
                         "org_" + hashlib.sha1(dom.encode()).hexdigest()[:16])
            if e:
                rec["resolution"], rec["note"] = "ERROR", e
                break
            found = {}
            for ent in (d.get("entities") or []):
                p = ent.get("properties") or {}
                found[ident(p, "identifier")] = p
            if len(found) == 1:
                pl, p = list(found.items())[0]
                rec.update(resolution="MATCHED_DOMAIN", cb_permalink=pl,
                           cb_name=p.get("name"), cb_legal_name=p.get("legal_name"),
                           cb_website=norm_domain(p.get("website_url")),
                           cb_operating_status=p.get("operating_status"),
                           cb_num_funding_rounds=p.get("num_funding_rounds"),
                           cb_last_funding_at=ident(p, "last_funding_at"))
                break
            if len(found) > 1:
                rec.update(resolution="REFUSED_AMBIGUOUS",
                           note="domain %s returns %d organisations: %s"
                                % (dom, len(found), ",".join(sorted(found))))
                break
        co[cid] = rec
        if i % 40 == 0:
            print("   %3d/%d  calls=%d" % (i, len(rep), calls[0]))

    matched = [r for r in co.values() if r["resolution"] == "MATCHED_DOMAIN"]
    print("   resolved %d of %d, calls so far %d" % (len(matched), len(rep), calls[0]))

    # ---------- phase 2: all rounds, batched by permalink --------------------
    print("phase 2: fetching rounds for %d companies in batches of %d"
          % (len(matched), args.batch))
    by_pl = {}
    for row in matched:
        register_organization_owner(by_pl, row["cb_permalink"], row["company_id"])
    pls = sorted(by_pl)
    rounds = {}
    for i in range(0, len(pls), args.batch):
        chunk = pls[i:i + args.batch]
        d, e = spend("/searches/funding_rounds",
                     {"field_ids": ROUND_FIELDS, "limit": 1000,
                      "order": [{"field_id": "announced_on", "sort": "asc"}],
                      "query": [{"type": "predicate",
                                 "field_id": "funded_organization_identifier",
                                 "operator_id": "includes", "values": chunk}]},
                     "rounds_" + hashlib.sha1("|".join(chunk).encode()).hexdigest()[:16])
        for p in require_usable_round_batch(d, e, chunk):
            pl = ident(p, "funded_organization_identifier")
            if pl in by_pl:
                rounds.setdefault(pl, []).append(p)
        print("   batch %2d  %3d orgs  calls=%d" % (i // args.batch, len(chunk), calls[0]))

    # ---------- phase 3: classify ------------------------------------------
    ev_rows = []
    for r in matched:
        pl = r["cb_permalink"]
        rs = sorted(rounds.get(pl, []), key=lambda x: str(x.get("announced_on") or ""))
        r["rounds_seen"] = len(rs)
        inw = [x for x in rs if in_window(x.get("announced_on"))]
        r["rounds_in_window"] = len(inw)
        r["cumulative_usd_in_window"] = known_amount_sum(inw, usd)
        if inw:
            r["first_in_window_date"] = str(inw[0].get("announced_on"))[:10]
            r["last_in_window_date"] = str(inw[-1].get("announced_on"))[:10]
        for k, x in enumerate(rs, 1):
            cls = window_class(x.get("announced_on"))
            if cls != "IN_WINDOW":
                continue
            ev_rows.append({
                "company_id": r["company_id"], "cb_permalink": pl,
                "round_ordinal_in_window": inw.index(x) + 1,
                "round_ordinal_overall": k, "rounds_overall": len(rs),
                "announced_on": str(x.get("announced_on"))[:10],
                "investment_type": x.get("investment_type") or "",
                "money_raised_usd": usd(x) if usd(x) is not None else "",
                "investors": "|".join(
                    (y.get("permalink") or y.get("value") or "")
                    if isinstance(y, dict) else str(y)
                    for y in (x.get("investor_identifiers") or [])),
                "window_class": cls})
        if not rs:
            r["y_class"] = "RESOLVED_NO_ROUNDS_RECORDED"
        elif inw:
            r["y_class"] = "FUNDED_IN_WINDOW"
        else:
            r["y_class"] = "RESOLVED_NO_IN_WINDOW_ROUND"
    for r in co.values():
        r.setdefault("y_class", "UNRESOLVED")

    def dump(name, cols, rs):
        p = os.path.join(out_dir, name)
        with io.open(p, "w", newline="", encoding="utf-8-sig") as fh:
            w = csv.DictWriter(fh, fieldnames=cols, extrasaction="ignore")
            w.writeheader()
            w.writerows(rs)
        print("wrote %s (%d rows)" % (os.path.relpath(p, repo).replace("\\", "/"), len(rs)))

    co_rows = [co[r["company_id"]] for r in rep]
    dump("crunchbase_companies.csv", CO_COLS, co_rows)
    dump("crunchbase_events_in_window.csv", EV_COLS, ev_rows)

    from collections import Counter
    yc = Counter(r["y_class"] for r in co_rows)
    classified = sum(v for k, v in yc.items() if k != "UNRESOLVED")
    manifest = {
        "api_calls_spent_this_run": calls[0], "call_ceiling": args.max_calls,
        "cohort": len(co_rows),
        "window": {"start_exclusive": WIN_START, "end_inclusive": WIN_END},
        "y_class_counts": dict(yc),
        "companies_classified": classified,
        "y_coverage": round(classified / float(len(co_rows)), 3),
        "funded_in_window": yc.get("FUNDED_IN_WINDOW", 0),
        "in_window_events": len(ev_rows),
        "events_with_amount": sum(1 for e in ev_rows if e["money_raised_usd"] != ""),
        "raw_responses_committed": False,
        "caveat_negative":
            "RESOLVED_NO_IN_WINDOW_ROUND is a statement about Crunchbase, not "
            "proof the company raised nothing. Cross-check against the survival "
            "panel and the website-freshness measure before using it as a label.",
    }
    mp = os.path.join(out_dir, "crunchbase_manifest.json")
    io.open(mp, "w", encoding="utf-8").write(
        json.dumps(manifest, indent=2, sort_keys=True, ensure_ascii=False) + "\n")
    print("wrote %s" % os.path.relpath(mp, repo).replace("\\", "/"))

    print("")
    for k, v in yc.most_common():
        print("   %-32s %3d" % (k, v))
    print("")
    print("Y coverage: %d/%d = %.1f%%" % (classified, len(co_rows),
                                          100.0 * classified / len(co_rows)))
    print("funded in window: %d | in-window events: %d (%d with an amount)"
          % (manifest["funded_in_window"], len(ev_rows),
             manifest["events_with_amount"]))
    print("API calls spent this run: %d" % calls[0])
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
