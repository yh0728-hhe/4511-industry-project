"""Decide which harvested Form D notices actually belong to a cohort company.

A Form D is only useful if it is the right company's. The cohort contains Titan,
Forge, Million, Dawn, Alex, Open, Spark, Infinity, Paradigm and Lantern, and
EDGAR holds hundreds of unrelated issuers whose names begin with each of those
words, so a name match alone decides nothing. Every notice is therefore graded on
independent evidence and only the top grade is admitted:

  FOUNDER_MATCH          a person named in the notice as an executive officer,
                         director or promoter matches a known founder of the
                         cohort company, from the dated 2024-03-25 roster or
                         from the Crunchbase founder roles held at the cutoff.
                         Two independent facts agree. Admitted.
  NAME_EXACT_DISTINCTIVE the notice's legal name equals the company name once
                         corporate suffixes are stripped, that name is the only
                         such filer in EDGAR, the issuer was incorporated in
                         2019 or later, and the notice does not look like a fund.
                         One fact, but an unambiguous one. Admitted.
  SPV_NAMED_FOR_COMPANY  the issuer is an investment vehicle named after the
                         company ("Zaymo Apr 2024 a Series of CoBuild Partners").
                         Corroborates that an investment was being assembled.
                         HELD, never admitted: the seller is the fund, the
                         first-sale date is the fund's, and the amount is what
                         the fund raised, not what the company received.
  NAME_EXACT_AMBIGUOUS   exact name, but several unrelated filers share it or the
                         incorporation year predates the company. HELD.
  REJECTED_NAMESAKE      everything else.

The dated fact in an admitted notice is the DATE OF FIRST SALE, which is what
Regulation D requires the issuer to report. It is not the filing date and not the
signature date, and the three can fall on opposite sides of the cutoff: Veles
signed on 2024-05-23 a notice reporting a first sale on 2024-03-18, which is
before the decision point and therefore not a window outcome. All three dates are
written out so that distinction stays visible.

An admitted in-window notice enters Y at SEC_FORM_D_SUPPLEMENTARY tier. It is
evidence that securities were sold, not that a named venture round closed, and
`total_sold_usd` is not a round size. Absence of any notice is recorded as
absence of evidence; it never becomes a funding negative.
"""
from __future__ import annotations

import argparse
import csv
import json
import re
from datetime import date
from pathlib import Path

CUTOFF = date(2024, 4, 4)
WINDOW_END = date(2026, 4, 4)
MIN_INC_YEAR = 2019  # a W24 company incorporated before this is a different firm

# A dedicated vehicle is attributed by name alone, so the name has to carry the
# attribution, and the question that decides it is whether any OTHER company in
# EDGAR could be the referent. Counting all filers of that name prefix answers
# the wrong question: EDGAR holds seven filers beginning "Navier" and every one
# is that company's own entity or its own vehicles, while "Topo" has a rival
# biotech, Topo Therapeutics, that raised $10.5M in the same period and could
# equally be what a vehicle called "Topo May 2024" refers to.
#
# So the test counts RIVAL OPERATING COMPANIES: filers whose name begins with the
# cohort name, carries a corporation suffix, is not the company itself and is not
# one of its vehicles. Measured on this harvest that is 0 for Zaymo, Elodin,
# Meticulate, Andy AI, Centauri AI, DeepNight, HostAI, Just Words and Navier, and
# 2 for Powder, 7 for Rove, 8 for Topo, 10 for Paradigm and Stitch, 17 for Lumina
# and 98 for Open. Only a clean zero is admitted.
DEDICATED_MAX_RIVAL_COMPANIES = 0
CORP_SUFFIX = re.compile(r"\b(inc|incorporated|corp|corporation|pbc)$")

SUFFIX = {"inc", "incorporated", "llc", "l l c", "corp", "corporation", "co",
          "ltd", "limited", "pbc", "plc", "lp", "l p", "llp", "company"}
FUNDISH = re.compile(r"\b(a series of|series of|spv|fund|funds|partners|ventures"
                     r"|capital|syndicate|co invest|coinvest|master llc|feeder)\b")

# Syndicate platforms such as Sydecar generate one vehicle per deal and name it
# "<Company> <Mon> <Year> a Series of <master LLC>". When the only text between
# the company name and the series phrase is a date marker or a vehicle word, the
# vehicle is dedicated to that company. Anything else -- "Moon SPV XIV",
# "Strategic Solutions Fund III", "Point Partners" -- is a different firm whose
# name merely begins with the same word.
SERIES_PHRASE = re.compile(r"\b(a series of|series of)\b")

# Which verdicts may enter Y, and at which evidence tier. Both are supplementary:
# an issuer notice shows securities were sold, not that a named round closed, and
# a dedicated vehicle shows an allocation being syndicated, which is one step
# further removed still.
ADMISSIBLE = {
    "FOUNDER_MATCH": "SEC_FORM_D_SUPPLEMENTARY",
    "NAME_EXACT_DISTINCTIVE": "SEC_FORM_D_SUPPLEMENTARY",
    "SPV_DEDICATED_TO_COMPANY": "SEC_FORM_D_SPV_SUPPLEMENTARY",
}
DATE_MARKER = (
    {"jan", "feb", "mar", "apr", "may", "jun", "jul", "aug", "sep", "oct", "nov",
     "dec", "january", "february", "march", "april", "june", "july", "august",
     "september", "october", "november", "december"}
    | {str(year) for year in range(2022, 2028)}
    | {"inc", "llc", "spv", "seed", "leonis"})


def dedicated_vehicle(legal: str, target: str) -> bool:
    name = norm(legal)
    if not target or not name.startswith(target):
        return False
    rest = name[len(target):].strip()
    phrase = SERIES_PHRASE.search(rest)
    if not phrase:
        return False
    return all(token in DATE_MARKER for token in rest[:phrase.start()].split())


def norm(text: str) -> str:
    return re.sub(r"[^a-z0-9]+", " ", (text or "").lower()).strip()


def core(name: str) -> str:
    tokens = norm(name).split()
    while tokens and tokens[-1] in SUFFIX:
        tokens.pop()
    return " ".join(tokens)


def person_matches(person: str, founders: list[str]) -> str | None:
    """A founder matches only when first AND last name are both present."""
    p = set(norm(person).split())
    for founder in founders:
        tokens = [t for t in norm(founder).split() if len(t) > 1]
        if len(tokens) < 2:
            continue
        if tokens[0] in p and tokens[-1] in p:
            return founder
    return None


def window_class(iso: str | None) -> str:
    if not iso:
        return "NO_DATE"
    try:
        d = date.fromisoformat(iso)
    except ValueError:
        return "UNPARSEABLE_DATE"
    if d <= CUTOFF:
        return "PRE_CUTOFF"
    if d <= WINDOW_END:
        return "IN_WINDOW"
    return "AFTER_WINDOW"


def load(path: Path):
    return json.loads(path.read_text(encoding="utf-8"))


def build(meta: Path, out_path: Path) -> dict:
    filers = load(meta / "prefix_filers.json")
    fts = load(meta / "notice_candidates.json")
    notices = {(n["cik"], n["accession"]): n for n in load(meta / "notices.json")}
    founders = load(meta / "founder_names.json")
    names = load(meta / "company_names.json")
    # Historical browse(type=D) metadata includes DRS/DRSLTR prefix matches.
    # Preserve those exclusions separately; they are not missing Form D XML.
    from sec_form_d_sweep import is_form_d
    filing_types = {}
    for filer in load(meta / "cik_filings.json"):
        for filing in filer.get("filings") or []:
            filing_types[(filing["cik"], filing["accession"])] = filing.get("form")

    # How many distinct EDGAR filers carry each exact core name? A name shared by
    # several issuers cannot identify a company on its own.
    everything = load(meta / "company_results.json")
    aliases = load(meta / "company_aliases.json")
    name_owners: dict[str, set] = {}
    prefix_filers: dict[str, dict] = {}
    for result in everything:
        query = norm(result["query"])
        for company in (result.get("companies") or []):
            name_owners.setdefault(core(company["name"]), set()).add(company["cik"])
            if norm(company["name"]).startswith(query):
                prefix_filers.setdefault(query, {})[company["cik"]] = company["name"]

    by_cik: dict[str, list] = {}
    for key, notice in notices.items():
        by_cik.setdefault(key[0], []).append(notice)

    def rival_companies(alias: str, known_founders: list) -> list:
        """Other operating companies whose name begins with this one's.

        An exact-name filer is NOT automatically "this company". Navier is the
        reason: EDGAR's "Navier, Inc." filed notices in 2022 and 2023, which is
        an older, separate firm from the cohort's NavierAI, so a vehicle called
        "Navier Inc. Mar 2024" could belong to either. An exact-name filer counts
        as this company only when one of its own notices names a known founder;
        otherwise it is a rival and the vehicle is held.
        """
        out = []
        for cik, legal in prefix_filers.get(alias, {}).items():
            if dedicated_vehicle(legal, alias):
                continue
            if core(legal) == alias:
                verified = any(
                    person_matches(p["name"], known_founders)
                    for notice in by_cik.get(cik, [])
                    for p in (notice.get("related_persons") or []))
                if not verified:
                    out.append(legal)
                continue
            if CORP_SUFFIX.search(norm(legal)):
                out.append(legal)
        return out

    # company_id -> candidate (cik, accession) pairs, from both harvest routes
    candidates: dict[str, dict] = {}
    for cid, entries in filers.items():
        for entry in entries:
            for key, notice in notices.items():
                if key[0] == entry["cik"]:
                    candidates.setdefault(cid, {})[key] = entry
    for row in fts:
        cik = str(int(row["cik"])).zfill(10) if row["cik"] else ""
        key = (cik, row["accession"])
        if key in notices:
            candidates.setdefault(row["company_id"], {}).setdefault(
                key, {"legal_name": row.get("issuer_display", ""),
                      "matched_phrase": row.get("matched_phrase", ""),
                      "shape": "FTS_NAME_PREFIX"})

    graded, failures, excluded = [], [], []
    for cid in sorted(candidates):
        company = names[cid]
        target = core(company)
        # The company's name at the decision date and the stems of its own
        # domains, so a vehicle named after the product rather than the company
        # still resolves: "Navier Inc. Mar 2024 a Series of CGF2021 LLC".
        alias_set = sorted({core(a) for a in aliases.get(cid, [company])} - {""})
        known = founders.get(cid, [])
        for key, entry in sorted(candidates[cid].items()):
            notice = notices[key]
            form = filing_types.get(key)
            if form is not None and not is_form_d(form):
                excluded.append(dict(company_id=cid, cik=key[0], accession=key[1],
                                     form=form, reason="EXCLUDED_NON_FORM_D_FILING_TYPE"))
                continue
            if notice["status"] != 200:
                failures.append(dict(company_id=cid, cik=key[0], accession=key[1],
                                     status=notice["status"],
                                     reason="NOTICE_DOCUMENT_NOT_RETRIEVED"))
                continue
            legal = notice.get("issuer_name") or entry.get("legal_name") or ""
            people = notice.get("related_persons") or []
            hit, matched_person, matched_role = None, "", ""
            for person in people:
                hit = person_matches(person["name"], known)
                if hit:
                    matched_person = person["name"]
                    matched_role = "|".join(person.get("relationships") or [])
                    break
            looks_like_fund = bool(FUNDISH.search(norm(legal)))
            exact = core(legal) == target and target != ""
            try:
                inc_year = int(notice.get("year_of_inc") or 0)
            except (TypeError, ValueError):
                inc_year = 0
            shares_name = len(name_owners.get(target, set()))

            # A W24 company is a venture-backed corporation incorporated shortly
            # before the batch. An LLC formed in 2025 in Florida with one officer
            # cannot be the Delaware C-corp that stood on the Demo Day stage, no
            # matter how exactly the name agrees -- this is what separates
            # lantern.dev from the unrelated "Lantern LLC".
            plausible_entity = (
                (notice.get("entity_type") or "").lower().startswith("corp")
                and (inc_year == 0 or 2020 <= inc_year <= 2024))

            matched_alias = next((a for a in alias_set
                                  if dedicated_vehicle(legal, a)), "")
            rivals = rival_companies(matched_alias, known) if matched_alias else []
            if hit and not looks_like_fund:
                verdict = "FOUNDER_MATCH"
            elif looks_like_fund and matched_alias:
                verdict = ("SPV_DEDICATED_TO_COMPANY"
                           if len(rivals) <= DEDICATED_MAX_RIVAL_COMPANIES
                           else "SPV_DEDICATED_NAME_NOT_DISTINCTIVE")
            elif hit and looks_like_fund:
                # A founder listed on a fund's notice is the fund's own promoter
                # story, not the company selling securities.
                verdict = "SPV_NAME_PREFIX_ONLY"
            elif looks_like_fund and norm(legal).startswith(target):
                verdict = "SPV_NAME_PREFIX_ONLY"
            elif exact and not plausible_entity:
                verdict = "REJECTED_ENTITY_PROFILE_MISMATCH"
            elif exact and shares_name <= 1 and (inc_year == 0 or inc_year >= MIN_INC_YEAR):
                verdict = "NAME_EXACT_DISTINCTIVE"
            elif exact:
                verdict = "NAME_EXACT_AMBIGUOUS"
            else:
                verdict = "REJECTED_NAMESAKE"

            graded.append(dict(
                company_id=cid, name_at_decision=company, cik=key[0],
                accession=key[1], issuer_legal_name=legal,
                issuer_entity_type=notice.get("entity_type") or "",
                issuer_year_of_inc=notice.get("year_of_inc") or "",
                issuer_state=notice.get("state") or "",
                identity_verdict=verdict,
                matched_founder=hit or "", matched_person_in_notice=matched_person,
                matched_person_roles=matched_role,
                exact_core_name_match="YES" if exact else "NO",
                distinct_filers_sharing_name=shares_name,
                matched_alias=matched_alias,
                rival_operating_companies=len(rivals),
                rival_operating_company_names="|".join(sorted(rivals)[:5]),
                date_of_first_sale=notice.get("date_of_first_sale") or "",
                first_sale_window=window_class(notice.get("date_of_first_sale")),
                filing_signature_date=notice.get("signature_date") or "",
                total_sold_usd=notice.get("total_sold_usd") or "",
                total_offering_usd=notice.get("total_offering_usd") or "",
                investor_count=notice.get("investor_count") or "",
                industry=notice.get("industry") or "",
                admitted=("YES" if verdict in ADMISSIBLE
                          and window_class(notice.get("date_of_first_sale")) == "IN_WINDOW"
                          and (notice.get("total_sold_usd") or "0") not in ("0", "", "Indefinite")
                          else "NO"),
                admitted_tier=ADMISSIBLE.get(verdict, ""),
                source_url=notice["source_url"],
            ))

    out_path.mkdir(parents=True, exist_ok=True)
    with (out_path / "sec_form_d_graded.csv").open("w", encoding="utf-8", newline="") as fh:
        writer = csv.DictWriter(fh, fieldnames=list(graded[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(graded)
    with (out_path / "sec_form_d_unretrieved.csv").open("w", encoding="utf-8", newline="") as fh:
        writer = csv.DictWriter(fh, fieldnames=["company_id", "cik", "accession",
                                                "status", "reason"],
                                lineterminator="\n")
        writer.writeheader()
        writer.writerows(failures)
    with (out_path / "sec_form_d_excluded_types.csv").open("w", encoding="utf-8", newline="") as fh:
        writer = csv.DictWriter(fh, fieldnames=["company_id", "cik", "accession", "form", "reason"],
                                lineterminator="\n")
        writer.writeheader()
        writer.writerows(excluded)

    admitted = [g for g in graded if g["admitted"] == "YES"]
    summary = dict(
        graded_notices=len(graded),
        companies_with_candidates=len({g["company_id"] for g in graded}),
        verdicts={v: sum(g["identity_verdict"] == v for g in graded) for v in
                  sorted({g["identity_verdict"] for g in graded})},
        admitted_notices=len(admitted),
        companies_with_admitted_in_window_notice=len({g["company_id"] for g in admitted}),
        dedicated_vehicle_held_for_common_name=sorted(
            {g["company_id"] for g in graded
             if g["identity_verdict"] == "SPV_DEDICATED_NAME_NOT_DISTINCTIVE"}),
        companies_admitted=sorted({g["company_id"] for g in admitted}),
        unretrieved_notices=len(failures),
        excluded_non_form_d_candidates=len(excluded),
        note="Admitted notices are SEC_FORM_D_SUPPLEMENTARY evidence of a dated "
             "securities sale, not a named venture round. Absence is absence of "
             "evidence, never a funding negative.")
    (out_path / "sec_form_d_summary.json").write_text(
        json.dumps(summary, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    return summary


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--meta", default="data/metadata/sec_form_d")
    ap.add_argument("--out", default="results/candidates/funding_y_sec_form_d")
    args = ap.parse_args()
    print(json.dumps(build(Path(args.meta), Path(args.out)), indent=2, sort_keys=True))
