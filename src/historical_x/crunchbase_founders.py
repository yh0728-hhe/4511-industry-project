# -*- coding: utf-8 -*-
"""Historical X: who the founders were at the decision date, and what they had
done before it.

THE POINT-IN-TIME RULE, APPLIED TO PEOPLE
    `is_current` on a Crunchbase job means "current TODAY", not "current at
    Demo Day". Using it would import two years of hindsight: a VP who joined in
    2025 would be counted as part of the team an investor saw in April 2024.

    So a role counts as held at the decision date only when
        started_on <= 2024-04-04  AND  (ended_on is empty OR ended_on > cutoff)
    and a role with no start date is EXCLUDED, because it cannot be placed in
    time at all.

    A founder's PRIOR experience is legitimate X on the same test: a job at
    another company that started before the cutoff was knowable at Demo Day.
    This is the signal a real investor uses - is this a repeat founder, and
    where did they work before.

THE PRECISION TRAP, AGAIN
    Dates arrive as {value, precision}. A `year` precision is stored as
    1 January, so a role dated 2024-01-01 with year precision could have begun
    any time in 2024, possibly after the cutoff. Those are admitted but FLAGGED
    `date_precision`, and a count excluding them is reported alongside, so a
    reader can see how much of the figure rests on imprecise dates.

WHAT THIS IS NOT
    Crunchbase people coverage is partial - it holds founders and executives
    far better than junior staff. The headcount derived here is therefore a
    FLOOR on team size, never a measurement of it, and the project's YC panel
    remains the team-size source. Tagged RETROSPECTIVELY_RECORDED for the same
    reason as the prior-funding features: the event is dated pre-cutoff, the
    record was read today.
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

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

CUTOFF = "2024-04-04"
BASE = "https://api.crunchbase.com/api/v4"
CACHE = os.path.join("data", "interim", "crunchbase", "raw_cache")
OUT_DIR = os.path.join("data", "interim", "historical_x")

JOB_FIELDS = ["identifier", "person_identifier", "organization_identifier",
              "started_on", "ended_on", "job_type", "title"]

CO_COLS = ["company_id", "cb_permalink", "name_at_decision",
           "people_at_decision", "founders_at_decision", "founder_names",
           "founders_with_exact_dates", "any_repeat_founder",
           "repeat_founder_count", "prior_org_count", "prior_orgs",
           "prior_roles_total", "evidence_tier", "note"]
PE_COLS = ["company_id", "cb_permalink", "person_permalink", "person_name",
           "role_title", "job_type", "started_on", "date_precision",
           "cutoff_boundary_risk", "is_founder_role", "prior_org_count",
           "prior_orgs", "prior_founder_roles", "evidence_tier"]


def read_key(p):
    for line in io.open(p, encoding="utf-8"):
        if line.strip().startswith("CRUNCHBASE_API_KEY="):
            k = line.split("=", 1)[1].strip().strip('"').strip("'")
            if k:
                return k
    raise SystemExit("CRUNCHBASE_API_KEY not found in %s" % p)


def post(key, path, payload, cache_dir, tag):
    cpath = os.path.join(cache_dir, tag + ".json")
    if os.path.exists(cpath):
        try:
            return json.load(io.open(cpath, encoding="utf-8")), None, False
        except ValueError:
            os.remove(cpath)
    req = urllib.request.Request(
        BASE + path, data=json.dumps(payload).encode("utf-8"),
        headers={"X-cb-user-key": key, "Content-Type": "application/json",
                 "Accept": "application/json",
                 "User-Agent": "columbia-ieor4511-academic-research"},
        method="POST")
    for attempt in range(3):
        try:
            with urllib.request.urlopen(req, timeout=90) as r:
                d = json.loads(r.read().decode("utf-8"))
            io.open(cpath, "w", encoding="utf-8").write(json.dumps(d, ensure_ascii=False))
            return d, None, True
        except urllib.error.HTTPError as e:
            body = e.read().decode("utf-8", "replace")[:160]
            if e.code == 429 and attempt < 2:
                time.sleep(8 * (attempt + 1))
                continue
            return None, "HTTP %s %s" % (e.code, body), True
        except Exception as e:
            if attempt < 2:
                time.sleep(3 * (attempt + 1))
                continue
            return None, "%s: %s" % (type(e).__name__, e), True


def dval(v):
    if isinstance(v, dict):
        return str(v.get("value") or "")[:10], v.get("precision") or ""
    return str(v or "")[:10], ""


def ident(p, f):
    v = p.get(f) or {}
    if isinstance(v, dict):
        return v.get("permalink") or "", v.get("value") or ""
    return str(v), str(v)


def held_at_cutoff(p):
    """True when the role had begun by the cutoff and had not yet ended."""
    s, _ = dval(p.get("started_on"))
    if not s or s > CUTOFF:
        return False
    e, _ = dval(p.get("ended_on"))
    return (not e) or e > CUTOFF


def is_founder(p):
    t = (p.get("title") or "").lower()
    return "founder" in t or "co-founder" in t


def rows_of(p):
    return list(csv.DictReader(io.open(p, encoding="utf-8-sig")))


def main():
    ap = argparse.ArgumentParser(description=__doc__.strip().splitlines()[0])
    ap.add_argument("--repo", default=".")
    ap.add_argument("--env", required=True)
    ap.add_argument("--max-calls", type=int, default=80)
    ap.add_argument("--batch", type=int, default=25)
    args = ap.parse_args()
    repo = os.path.abspath(args.repo)
    key = read_key(args.env)
    cache_dir, out_dir = os.path.join(repo, CACHE), os.path.join(repo, OUT_DIR)
    os.makedirs(cache_dir, exist_ok=True)
    os.makedirs(out_dir, exist_ok=True)

    co = {r["company_id"]: r for r in rows_of(os.path.join(
        repo, "data/interim/crunchbase/crunchbase_companies.csv"))}
    try:
        rec = {r["company_id"]: r for r in rows_of(os.path.join(
            repo, "data/interim/crunchbase/crunchbase_recovered.csv"))}
    except IOError:
        rec = {}
    pl_of = {}
    for cid, r in co.items():
        pl = (rec.get(cid) or {}).get("new_permalink") or r.get("cb_permalink") or ""
        if pl:
            pl_of[cid] = pl
    owner = {}
    for cid, pl in pl_of.items():
        owner.setdefault(pl, cid)

    calls = [0]

    def spend(path, payload, tag):
        if calls[0] >= args.max_calls:
            return None, "call ceiling %d reached" % args.max_calls
        d, e, s = post(key, path, payload, cache_dir, tag)
        if s:
            calls[0] += 1
            time.sleep(0.25)
        return d, e

    # ---- phase 1: every job at our companies -------------------------------
    pls = sorted(owner)
    print("phase 1: jobs at %d organisations" % len(pls))
    jobs_at = {}
    for i in range(0, len(pls), args.batch):
        chunk = pls[i:i + args.batch]
        d, e = spend("/searches/jobs",
                     {"field_ids": JOB_FIELDS, "limit": 1000,
                      "query": [{"type": "predicate",
                                 "field_id": "organization_identifier",
                                 "operator_id": "includes", "values": chunk}]},
                     "jobsorg_" + hashlib.sha1("|".join(chunk).encode()).hexdigest()[:16])
        if e:
            print("   batch %d error: %s" % (i // args.batch, e))
            continue
        for ent in (d.get("entities") or []):
            p = ent.get("properties") or {}
            opl, _ = ident(p, "organization_identifier")
            if opl in owner:
                jobs_at.setdefault(opl, []).append(p)
    n_jobs = sum(len(v) for v in jobs_at.values())
    print("   %d jobs, calls=%d" % (n_jobs, calls[0]))

    # keep only roles demonstrably held at the decision date
    at_cut = {}
    for pl, js in jobs_at.items():
        keep = [p for p in js if held_at_cutoff(p)]
        if keep:
            at_cut[pl] = keep
    people = sorted({ident(p, "person_identifier")[0]
                     for js in at_cut.values() for p in js
                     if ident(p, "person_identifier")[0]})
    print("   roles held at the cutoff: %d, distinct people: %d"
          % (sum(len(v) for v in at_cut.values()), len(people)))

    # ---- phase 2: those people's OTHER roles, for prior experience ---------
    print("phase 2: prior roles for %d people" % len(people))
    person_jobs = {}
    for i in range(0, len(people), args.batch):
        chunk = people[i:i + args.batch]
        d, e = spend("/searches/jobs",
                     {"field_ids": JOB_FIELDS, "limit": 1000,
                      "query": [{"type": "predicate",
                                 "field_id": "person_identifier",
                                 "operator_id": "includes", "values": chunk}]},
                     "jobsper_" + hashlib.sha1("|".join(chunk).encode()).hexdigest()[:16])
        if e:
            print("   batch %d error: %s" % (i // args.batch, e))
            continue
        for ent in (d.get("entities") or []):
            p = ent.get("properties") or {}
            ppl, _ = ident(p, "person_identifier")
            if ppl:
                person_jobs.setdefault(ppl, []).append(p)
        if (i // args.batch) % 5 == 0:
            print("   %3d/%d people, calls=%d" % (min(i + args.batch, len(people)),
                                                  len(people), calls[0]))

    # ---- phase 3: assemble -------------------------------------------------
    co_rows, pe_rows = [], []
    for cid in sorted(co):
        pl = pl_of.get(cid)
        row = {"company_id": cid, "cb_permalink": pl or "",
               "name_at_decision": co[cid]["name_at_decision"],
               "evidence_tier": "RETROSPECTIVELY_RECORDED",
               "people_at_decision": 0, "founders_at_decision": 0, "note": ""}
        if not pl or pl not in at_cut:
            row["evidence_tier"] = "NONE"
            row["note"] = ("no Crunchbase record resolved" if not pl
                           else "no role with a start date on or before the cutoff")
            co_rows.append(row)
            continue
        roles = at_cut[pl]
        founders, names, exact = [], [], 0
        prior_orgs, repeat = set(), 0
        for p in roles:
            ppl, pname = ident(p, "person_identifier")
            s, prec = dval(p.get("started_on"))
            f = is_founder(p)
            if f:
                founders.append(ppl)
                names.append(pname)
                if prec == "day":
                    exact += 1
            # prior experience: roles at OTHER orgs begun before the cutoff
            po, pf = [], []
            for q in person_jobs.get(ppl, []):
                qpl, qname = ident(q, "organization_identifier")
                qs, _ = dval(q.get("started_on"))
                if not qpl or qpl == pl or not qs or qs > CUTOFF:
                    continue
                po.append(qname or qpl)
                if is_founder(q):
                    pf.append(qname or qpl)
            po, pf = list(dict.fromkeys(po)), list(dict.fromkeys(pf))
            prior_orgs.update(po)
            if f and pf:
                repeat += 1
            pe_rows.append({
                "company_id": cid, "cb_permalink": pl, "person_permalink": ppl,
                "person_name": pname, "role_title": p.get("title") or "",
                "job_type": p.get("job_type") or "", "started_on": s,
                "date_precision": prec,
                # A month-precision date of 2024-04 could be any day in April,
                # and a year-precision 2024 any day in 2024 - either may in
                # fact fall AFTER the cutoff. Admitted, but marked, so a reader
                # can see exactly how much of the count rests on them.
                "cutoff_boundary_risk": "YES" if (
                    (prec == "month" and s[:7] == CUTOFF[:7]) or
                    (prec == "year" and s[:4] == CUTOFF[:4])) else "NO",
                "is_founder_role": "YES" if f else "NO",
                "prior_org_count": len(po), "prior_orgs": "|".join(po),
                "prior_founder_roles": "|".join(pf),
                "evidence_tier": "RETROSPECTIVELY_RECORDED"})
        row.update(people_at_decision=len(roles),
                   founders_at_decision=len(founders),
                   founder_names="|".join(dict.fromkeys(names)),
                   founders_with_exact_dates=exact,
                   any_repeat_founder="YES" if repeat else "NO",
                   repeat_founder_count=repeat,
                   prior_org_count=len(prior_orgs),
                   prior_orgs="|".join(sorted(prior_orgs)[:12]),
                   prior_roles_total=sum(int(r["prior_org_count"]) for r in pe_rows
                                         if r["company_id"] == cid))
        co_rows.append(row)

    def dump(name, cols, rs):
        p = os.path.join(out_dir, name)
        with io.open(p, "w", newline="", encoding="utf-8-sig") as fh:
            w = csv.DictWriter(fh, fieldnames=cols, extrasaction="ignore")
            w.writeheader()
            w.writerows(rs)
        print("wrote %s (%d rows)" % (os.path.relpath(p, repo).replace("\\", "/"), len(rs)))

    dump("x_founders_company.csv", CO_COLS, co_rows)
    dump("x_founders_people.csv", PE_COLS, pe_rows)

    from collections import Counter
    with_people = sum(1 for r in co_rows if r["people_at_decision"])
    with_founder = sum(1 for r in co_rows if r["founders_at_decision"])
    repeat_co = sum(1 for r in co_rows if r.get("any_repeat_founder") == "YES")
    prec = Counter(r["date_precision"] for r in pe_rows)
    manifest = {
        "api_calls_spent_this_run": calls[0],
        "cutoff_inclusive": CUTOFF,
        "cohort": len(co_rows),
        "jobs_seen_at_our_companies": n_jobs,
        "roles_held_at_the_cutoff": len(pe_rows),
        "distinct_people": len(people),
        "companies_with_any_person_at_cutoff": with_people,
        "companies_with_a_named_founder": with_founder,
        "companies_with_a_repeat_founder": repeat_co,
        "role_start_date_precision": dict(prec),
        "roles_with_cutoff_boundary_risk": sum(
            1 for r in pe_rows if r.get("cutoff_boundary_risk") == "YES"),
        "what_this_adds_over_our_own_data":
            "the 2024-03-25 cohort spreadsheet already names founders for 238 "
            "of 240 companies, from a genuinely dated snapshot, and Crunchbase "
            "places a person at the cutoff for only 156. So this does NOT "
            "improve founder identity. What it adds is PRIOR EXPERIENCE, which "
            "the spreadsheet lacks - and that is thin: only about 29 companies "
            "gain any prior-organisation information.",
        "evidence_tier": "RETROSPECTIVELY_RECORDED",
        "is_current_not_used":
            "Crunchbase is_current means current TODAY. A role counts here only "
            "if started_on <= cutoff and it had not ended by then; a role with "
            "no start date is excluded because it cannot be placed in time.",
        "headcount_is_a_floor":
            "Crunchbase covers founders and executives far better than junior "
            "staff, so people_at_decision is a FLOOR on team size, never a "
            "measurement. The YC panel remains the team-size source.",
    }
    io.open(os.path.join(out_dir, "x_founders_manifest.json"), "w",
            encoding="utf-8").write(json.dumps(manifest, indent=2, sort_keys=True,
                                               ensure_ascii=False) + "\n")
    print("")
    print("companies with a person placed at the cutoff : %d / %d" % (with_people, len(co_rows)))
    print("companies with a named founder               : %d / %d" % (with_founder, len(co_rows)))
    print("companies with a REPEAT founder              : %d / %d" % (repeat_co, len(co_rows)))
    print("roles held at the cutoff                     : %d" % len(pe_rows))
    print("role start-date precision                    : %s" % dict(prec))
    print("API calls spent                              : %d" % calls[0])
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
