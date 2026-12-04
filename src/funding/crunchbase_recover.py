# -*- coding: utf-8 -*-
"""Recover the companies the domain search missed, WITHOUT lowering the bar.

WHY THIS IS NEEDED
    `domain_eq` has false negatives. Searching Crunchbase for `getalai.com`
    returns nothing, yet a name search for "Alai" returns a record whose
    website IS getalai.com. Same for upsolve.ai, toma.com and pointone.com.
    So "not in Crunchbase" was sometimes "my query missed it".

    Separately, 22 companies resolved to a record holding ZERO funding rounds -
    not even the YC batch deal that every W24 company received. That is a
    tracking gap, not a company that never raised, so those records cannot
    support a negative. A name search may reveal a second, better-populated
    Crunchbase record for the same company.

THE BAR IS NOT LOWERED
    A candidate is accepted ONLY when its website domain is one of OUR domains.
    That is the same domain evidence as before, reached through a name query
    instead of a domain query. A candidate whose domain differs is NOT accepted
    no matter how well the name matches - that is the rule that has protected
    this project since Pax Labs / JUUL and Lantern / lanternhq.com.

    Two candidates both publishing one of our domains is real ambiguity and is
    refused: two different organisations both publish pointone.com, one in New
    York and one in Austin.

OUTPUT
    data/interim/crunchbase/crunchbase_recovered.csv       per company
    data/interim/crunchbase/crunchbase_recovered_events.csv in-window rounds
    data/interim/crunchbase/crunchbase_recover_manifest.json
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
from entity_resolution.normalize import norm_domain, norm_name  # noqa: E402

WIN_START, WIN_END = "2024-04-04", "2026-04-04"
BASE = "https://api.crunchbase.com/api/v4"
OUT_DIR = os.path.join("data", "interim", "crunchbase")
CACHE_DIR = os.path.join(OUT_DIR, "raw_cache")

ORG_FIELDS = ["identifier", "name", "legal_name", "website_url", "founded_on",
              "location_identifiers", "operating_status", "num_funding_rounds",
              "last_funding_at", "short_description"]
ROUND_FIELDS = ["identifier", "announced_on", "investment_type", "money_raised",
                "funded_organization_identifier", "investor_identifiers"]

COLS = ["company_id", "name_at_decision", "prior_y_class", "our_domains",
        "names_tried", "candidates_seen", "domain_matching_candidates",
        "outcome", "new_permalink", "new_cb_website", "prior_permalink",
        "rounds_seen", "rounds_in_window", "cumulative_usd_in_window",
        "new_y_class", "note"]
EV_COLS = ["company_id", "cb_permalink", "round_ordinal_in_window",
           "round_ordinal_overall", "rounds_overall", "announced_on",
           "investment_type", "money_raised_usd", "investors"]


def read_key(p):
    for line in io.open(p, encoding="utf-8"):
        if line.strip().startswith("CRUNCHBASE_API_KEY="):
            k = line.split("=", 1)[1].strip().strip('"').strip("'")
            if k:
                return k
    raise SystemExit("CRUNCHBASE_API_KEY not found in %s" % p)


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


def pid(p, f="identifier"):
    v = p.get(f)
    return v.get("permalink") if isinstance(v, dict) else v


def usd(p):
    v = p.get("money_raised")
    return v.get("value_usd") if isinstance(v, dict) else v


def in_window(d):
    d = str(d or "")[:10]
    return bool(d) and len(d) == 10 and WIN_START < d <= WIN_END


def rows_of(p):
    return list(csv.DictReader(io.open(p, encoding="utf-8-sig")))


def main():
    ap = argparse.ArgumentParser(description=__doc__.strip().splitlines()[0])
    ap.add_argument("--repo", default=".")
    ap.add_argument("--env", required=True)
    ap.add_argument("--max-calls", type=int, default=60)
    args = ap.parse_args()
    repo = os.path.abspath(args.repo)
    key = read_key(args.env)
    out_dir, cache_dir = os.path.join(repo, OUT_DIR), os.path.join(repo, CACHE_DIR)
    os.makedirs(cache_dir, exist_ok=True)

    co = {r["company_id"]: r for r in rows_of(
        os.path.join(out_dir, "crunchbase_companies.csv"))}
    rep = {r["company_id"]: r for r in rows_of(os.path.join(
        repo, "data/interim/identifier_repair/company_identifiers_repaired.csv"))}

    targets = [c for c, r in co.items()
               if r["y_class"] in ("UNRESOLVED", "RESOLVED_NO_ROUNDS_RECORDED")]
    targets.sort()
    print("targets: %d (%d unresolved, %d resolved-but-no-rounds)"
          % (len(targets),
             sum(1 for c in targets if co[c]["y_class"] == "UNRESOLVED"),
             sum(1 for c in targets if co[c]["y_class"] == "RESOLVED_NO_ROUNDS_RECORDED")))

    calls = [0]

    def spend(path, payload, tag):
        if calls[0] >= args.max_calls:
            return None, "call ceiling reached"
        d, e, s = post(key, path, payload, cache_dir, tag)
        if s:
            calls[0] += 1
            time.sleep(0.25)
        return d, e

    rows, accept = [], {}
    for cid in targets:
        r, prior = rep[cid], co[cid]
        ours = {norm_domain(x) for x in r["query_domains"].split("|") if x}
        names = [n for n in [r["current_name"], r["name_at_decision"]] if n]
        seen, matching, tried = 0, {}, []
        err = ""
        for nm in dict.fromkeys(names):
            tried.append(nm)
            d, e = spend("/searches/organizations",
                         {"field_ids": ORG_FIELDS, "limit": 25,
                          "query": [{"type": "predicate", "field_id": "identifier",
                                     "operator_id": "contains", "values": [nm]}]},
                         "name_" + hashlib.sha1(nm.encode("utf-8")).hexdigest()[:16])
            if e:
                err = e
                break
            ents = d.get("entities") or []
            seen += len(ents)
            for ent in ents:
                p = ent.get("properties") or {}
                if norm_domain(p.get("website_url")) in ours:
                    matching[pid(p)] = p
            if matching:
                break

        row = {"company_id": cid, "name_at_decision": r["name_at_decision"],
               "prior_y_class": prior["y_class"], "our_domains": "|".join(sorted(ours)),
               "names_tried": "|".join(tried), "candidates_seen": seen,
               "domain_matching_candidates": len(matching),
               "prior_permalink": prior.get("cb_permalink", ""), "note": err}
        if err and not matching:
            row.update(outcome="ERROR", new_y_class=prior["y_class"])
        elif not matching:
            row.update(outcome="NO_DOMAIN_MATCH", new_y_class=prior["y_class"],
                       note=row["note"] or "no candidate publishes any of our domains")
        elif len(matching) > 1:
            row.update(outcome="REFUSED_AMBIGUOUS", new_y_class=prior["y_class"],
                       note="%d organisations publish our domain: %s"
                            % (len(matching), ",".join(sorted(matching))))
        else:
            pl, p = list(matching.items())[0]
            same = (pl == prior.get("cb_permalink"))
            row.update(outcome="SAME_RECORD" if same else "RECOVERED",
                       new_permalink=pl,
                       new_cb_website=norm_domain(p.get("website_url")))
            register_organization_owner(accept, pl, cid)
        rows.append(row)
        print("  %-16s %-28s %-18s cand=%-3d match=%d %s"
              % (cid, prior["y_class"], row["outcome"], seen,
                 len(matching), row.get("new_permalink") or ""))

    # rounds for every accepted permalink, batched
    ev_rows, rounds = [], {}
    pls = sorted(accept)
    print("\nfetching rounds for %d accepted records" % len(pls))
    for i in range(0, len(pls), 25):
        chunk = pls[i:i + 25]
        d, e = spend("/searches/funding_rounds",
                     {"field_ids": ROUND_FIELDS, "limit": 1000,
                      "order": [{"field_id": "announced_on", "sort": "asc"}],
                      "query": [{"type": "predicate",
                                 "field_id": "funded_organization_identifier",
                                 "operator_id": "includes", "values": chunk}]},
                     "rounds_" + hashlib.sha1("|".join(chunk).encode()).hexdigest()[:16])
        for p in require_usable_round_batch(d, e, chunk):
            pl = pid(p, "funded_organization_identifier")
            if pl in accept:
                rounds.setdefault(pl, []).append(p)

    for row in rows:
        pl = row.get("new_permalink")
        if not pl:
            continue
        rs = sorted(rounds.get(pl, []), key=lambda x: str(x.get("announced_on") or ""))
        inw = [x for x in rs if in_window(x.get("announced_on"))]
        row.update(rounds_seen=len(rs), rounds_in_window=len(inw),
                   cumulative_usd_in_window=known_amount_sum(inw, usd))
        row["new_y_class"] = ("FUNDED_IN_WINDOW" if inw else
                              "RESOLVED_NO_IN_WINDOW_ROUND" if rs else
                              "RESOLVED_NO_ROUNDS_RECORDED")
        for k, x in enumerate(rs, 1):
            if not in_window(x.get("announced_on")):
                continue
            ev_rows.append({
                "company_id": row["company_id"], "cb_permalink": pl,
                "round_ordinal_in_window": inw.index(x) + 1,
                "round_ordinal_overall": k, "rounds_overall": len(rs),
                "announced_on": str(x.get("announced_on"))[:10],
                "investment_type": x.get("investment_type") or "",
                "money_raised_usd": usd(x) if usd(x) is not None else "",
                "investors": "|".join(
                    (y.get("permalink") or y.get("value") or "") if isinstance(y, dict) else str(y)
                    for y in (x.get("investor_identifiers") or []))})

    def dump(name, cols, rs):
        p = os.path.join(out_dir, name)
        with io.open(p, "w", newline="", encoding="utf-8-sig") as fh:
            w = csv.DictWriter(fh, fieldnames=cols, extrasaction="ignore")
            w.writeheader()
            w.writerows(rs)
        print("wrote %s (%d rows)" % (os.path.relpath(p, repo).replace("\\", "/"), len(rs)))

    dump("crunchbase_recovered.csv", COLS, rows)
    dump("crunchbase_recovered_events.csv", EV_COLS, ev_rows)

    from collections import Counter
    oc, nc = Counter(r["outcome"] for r in rows), Counter(r["new_y_class"] for r in rows)
    # cohort-level recount
    final = Counter()
    for cid, r in co.items():
        upd = next((x for x in rows if x["company_id"] == cid), None)
        final[(upd["new_y_class"] if upd else r["y_class"])] += 1
    strong = final["FUNDED_IN_WINDOW"] + final["RESOLVED_NO_IN_WINDOW_ROUND"]
    manifest = {
        "api_calls_spent_this_run": calls[0],
        "targets": len(targets), "outcomes": dict(oc),
        "new_y_class_for_targets": dict(nc),
        "cohort_after_recovery": dict(final),
        "strong_labels": strong,
        "strong_label_rate": round(strong / 240.0, 3),
        "coverage_including_weak": round(
            (240 - final["UNRESOLVED"]) / 240.0, 3),
        "acceptance_rule":
            "a name-search candidate is accepted ONLY if its website domain is "
            "one of ours; a differing domain is refused however well the name "
            "matches, and two organisations publishing our domain is refused.",
    }
    io.open(os.path.join(out_dir, "crunchbase_recover_manifest.json"), "w",
            encoding="utf-8").write(json.dumps(manifest, indent=2, sort_keys=True,
                                               ensure_ascii=False) + "\n")
    print("\noutcomes:")
    for k, v in oc.most_common():
        print("   %-20s %3d" % (k, v))
    print("cohort after recovery:")
    for k, v in final.most_common():
        print("   %-32s %3d" % (k, v))
    print("\nstrong labels %d/240 = %.1f%%   coverage incl. weak = %.1f%%"
          % (strong, 100.0 * strong / 240, 100.0 * manifest["coverage_including_weak"]))
    print("API calls spent: %d" % calls[0])
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
