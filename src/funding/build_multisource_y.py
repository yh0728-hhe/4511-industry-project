"""Assemble reviewed public funding evidence; never turn absence into an approved negative."""
import argparse
from collections import Counter, defaultdict
import csv
from datetime import date
from decimal import Decimal
import hashlib
import json
from pathlib import Path

META = "data/metadata/y_recovery_20261107"
BASE = "results/candidates/funding_y_crunchbase_unified"
SEC = "results/candidates/funding_y_sec_form_d"
OUT = "results/candidates/funding_y_multisource_v1"

# Three evidence classes, reported separately and never summed into one number.
#
# PRIMARY_ROUND_LEVEL      a round recorded by the registry or announced by the
#                          company, an investor or the press. Carries an amount
#                          and investors.
# ISSUER_SEC_SUPPLEMENTARY the company's OWN Form D. Shows the company sold
#                          securities on a dated day; shows no round size.
# SPV_INDIRECT_LEAD        a syndicate vehicle dedicated to the company sold LP
#                          interests. The seller is the fund, not the company,
#                          the money is what the fund raised from its own
#                          investors, and the date is the fund's. This is an
#                          INDIRECT LEAD and is NOT a funding outcome: it never
#                          answers either dimension and never counts toward
#                          confirmed funding coverage.
EVIDENCE_CLASS = {
    "CRUNCHBASE_EVENT": "PRIMARY_ROUND_LEVEL",
    "CRUNCHBASE_EVENT_RECOVERED_IDENTITY": "PRIMARY_ROUND_LEVEL",
    "FIRST_PARTY_INVESTOR": "PRIMARY_ROUND_LEVEL",
    "FIRST_PARTY_FOUNDER": "PRIMARY_ROUND_LEVEL",
    "CORROBORATED_PUBLIC_ANNOUNCEMENT": "PRIMARY_ROUND_LEVEL",
    "TRADE_PRESS_EXCLUSIVE_WITH_COMPANY_STATEMENT": "PRIMARY_ROUND_LEVEL",
    "COMPANY_ISSUED_ANNOUNCEMENT": "PRIMARY_ROUND_LEVEL",
    "ARCHIVED_SNAPSHOT_FIRST_PARTY": "PRIMARY_ROUND_LEVEL",
    "SEC_FORM_D_SUPPLEMENTARY": "ISSUER_SEC_SUPPLEMENTARY",
    "SEC_FORM_D_SPV_SUPPLEMENTARY": "SPV_INDIRECT_LEAD",
}
SEC_TIERS = ("SEC_FORM_D_SUPPLEMENTARY", "SEC_FORM_D_SPV_SUPPLEMENTARY")

# Two date rules, which must not be mixed to produce a positive. A registry
# announced_on and a press announcement both say when a financing was DISCLOSED;
# a Form D date of first sale says when securities were actually SOLD. A round
# announced inside the window may have closed before the cutoff, which is why
# Greenboard and Octolane are held rather than counted.
DATE_RULE = {
    "PROVIDER_ANNOUNCED_ON": "SOURCE_ANNOUNCEMENT_OR_DISCLOSURE_DATE",
    "INVESTOR_PUBLIC_ANNOUNCEMENT": "SOURCE_ANNOUNCEMENT_OR_DISCLOSURE_DATE",
    "FOUNDER_PUBLIC_ANNOUNCEMENT": "SOURCE_ANNOUNCEMENT_OR_DISCLOSURE_DATE",
    "CORROBORATED_PUBLIC_ANNOUNCEMENT": "SOURCE_ANNOUNCEMENT_OR_DISCLOSURE_DATE",
    "COMPANY_PRESS_RELEASE": "SOURCE_ANNOUNCEMENT_OR_DISCLOSURE_DATE",
    "ARCHIVED_FIRST_PARTY_ANNOUNCEMENT": "SOURCE_ANNOUNCEMENT_OR_DISCLOSURE_DATE",
    "ARCHIVED_FINANCING_DISCLOSURE_AVAILABLE_BY": "SOURCE_ANNOUNCEMENT_OR_DISCLOSURE_DATE",
    "SEC_FIRST_SALE_DATE": "TRANSACTION_FIRST_SALE_DATE",
    "SEC_SPV_FIRST_SALE_DATE": "TRANSACTION_FIRST_SALE_DATE",
}

# Dates whose SHAPE raises the question of precision. This flag asserts nothing
# about the source: it only says the date falls on the 1st of a month whose month
# or year contains a window boundary, so the answer changes depending on whether
# the value is a day, a month or a year.
#
# The raw cache was checked rather than assumed. Crunchbase returned announced_on
# as a bare date string in all 361 occurrences there, while started_on,
# founded_on and ended_on came back as {value, precision} objects 758, 559 and
# 106 times. The precision was never supplied for this field, so re-querying it
# cannot recover it, and the flagged dates are adjudicated company by company in
# date_precision_review_batch2.json from independent evidence instead.
#
# The interval test: a 2026-01-01 value is wholly inside the window if it is a
# day or a month, and crosses the end only if it is a year. A 2026-04-01 value
# crosses the 2026-04-04 end on a month reading too.
BOUNDARY_RISK_DATES = ("2024-04-01", "2026-01-01", "2026-02-01", "2026-03-01",
                       "2026-04-01")


def read_csv(path):
    with path.open(encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


def valid_window(value):
    d = date.fromisoformat(value)
    if d.isoformat() != value:
        raise ValueError("Noncanonical date")
    return date(2024, 4, 4) < d <= date(2026, 4, 4)


def merge_rounds(target, incoming):
    for uid, item in incoming.items():
        if uid in target and target[uid] != item:
            raise ValueError("Conflicting duplicate round UUID")
        target[uid] = item


def decorate(events):
    """Derive the evidence class, the date rule and the boundary flag.

    Done in one place rather than at each append site, so no event can enter Y
    without declaring which kind of evidence it is and which kind of date it
    carries. An unrecognised tier or date semantics is an error, not a default.
    """
    for event in events:
        tier, semantics = event["evidence_tier"], event["date_semantics"]
        if tier not in EVIDENCE_CLASS:
            raise ValueError("Unclassified evidence tier: %s" % tier)
        if semantics not in DATE_RULE:
            raise ValueError("Unclassified date semantics: %s" % semantics)
        event["evidence_class"] = EVIDENCE_CLASS[tier]
        event["date_rule"] = DATE_RULE[semantics]
        event["date_boundary_risk"] = (
            "YES" if event["event_date"] in BOUNDARY_RISK_DATES else "NO")
    return events


def finalize(companies, events, registry_class, history, families, conflicts,
             date_review=None):
    """Fail closed on duplicate ownership/date errors, preserve missing amounts."""
    decorate(events)
    # Every company whose in-window claim rests only on a shape-flagged date must
    # appear in the date review with a verdict. Silence is not a pass.
    review = {r["company_id"]: r for r in (date_review or [])}
    by_id, unique = defaultdict(list), {}
    for event in events:
        if event["company_id"] not in companies or not valid_window(event["event_date"]):
            raise ValueError("Invalid event cohort/date")
        uid = event["event_id"]
        if uid in unique:
            if unique[uid] != event:
                raise ValueError("Conflicting duplicate financing event")
            continue
        if event["money_raised_usd"] != "":
            money = Decimal(str(event["money_raised_usd"]))
            if not money.is_finite() or money < 0:
                raise ValueError("Invalid money value")
        unique[uid] = event
        by_id[event["company_id"]].append(event)
    rows = []
    for cid, source in sorted(companies.items()):
        observations = by_id[cid]
        primary = [e for e in observations if e["evidence_class"] == "PRIMARY_ROUND_LEVEL"]
        issuer_sec = [e for e in observations if e["evidence_class"] == "ISSUER_SEC_SUPPLEMENTARY"]
        spv = [e for e in observations if e["evidence_class"] == "SPV_INDIRECT_LEAD"]
        # An SPV lead is NOT a funding outcome. The seller is the fund, so this
        # never sets the positive label and never counts toward coverage.
        positive = bool(primary or issuer_sec)
        held = cid in conflicts and not positive
        # Amount completeness is asked only of round-level evidence. A Form D
        # reports no round size, so a blank amount there is not a gap in what we
        # know about the round; it is a question the source cannot answer.
        known = [Decimal(str(e["money_raised_usd"])) for e in primary if e["money_raised_usd"] != ""]
        sec_sold = [Decimal(str(e["sec_amount_sold_usd"])) for e in observations
                    if e.get("sec_amount_sold_usd", "") != ""]
        supporting = primary + issuer_sec
        # A company whose every supporting event sits on a shape-flagged date is
        # only admitted to the strict window when the review says its date
        # interval falls wholly inside the window. Otherwise the funding event
        # stays known and the WINDOW ATTRIBUTION is what is undetermined.
        shape_flagged = bool(supporting) and all(
            e["date_boundary_risk"] == "YES" for e in supporting)
        verdict = review.get(cid, {}).get("date_verdict", "")
        if shape_flagged and verdict not in ("DATE_PASSES",
                                             "WINDOW_ATTRIBUTION_UNDETERMINED"):
            raise ValueError(
                "No date-precision verdict for shape-flagged company %s" % cid)
        undetermined = shape_flagged and verdict == "WINDOW_ATTRIBUTION_UNDETERMINED"
        if undetermined:
            positive = False
        status = ("FUNDING_KNOWN_WINDOW_UNDETERMINED" if undetermined
                  else "IN_WINDOW_PUBLIC_DISCLOSURE" if primary
                  else "IN_WINDOW_ISSUER_SEC_TRANSACTION_ONLY" if issuer_sec
                  else "CONFLICT_REVIEW_REQUIRED" if held
                  else "INDIRECT_LEAD_SPV_ONLY" if spv
                  else "UNKNOWN_NO_PUBLIC_EVENT_RETURNED" if history.get(cid, 0)
                  else "UNKNOWN_EMPTY_FUNDING_PROFILE" if registry_class[cid] != "UNRESOLVED"
                  else "UNKNOWN_IDENTITY_UNRESOLVED")
        # TWO SEPARATE DIMENSIONS, each answered YES or UNKNOWN on its own terms
        # and never merged into a single coverage figure.
        #
        # Dimension 1 asks whether a funding event was publicly DISCLOSED inside
        # the window. It is answered by registry announced_on values and by
        # company, investor or press announcements. It says nothing about when the
        # money moved.
        #
        # Dimension 2 asks whether a funding TRANSACTION can be confirmed to have
        # occurred inside the window. Only a Form D date of first sale filed by
        # the company itself answers it. A fund's own first sale does not, so SPV
        # leads sit outside both dimensions.
        #
        # UNKNOWN on either dimension means not established. Neither is a
        # negative, and absence of evidence is never converted into one.
        disclosure = [] if undetermined else primary
        transaction = [] if undetermined else issuer_sec
        rows.append(dict(company_id=cid, name_at_decision=source["name_at_decision"],
            funding_evidence_status=status,
            disclosure_in_window="YES" if disclosure else "UNKNOWN",
            disclosure_dates="|".join(sorted({e["event_date"] for e in disclosure})),
            disclosure_date_semantics="|".join(sorted({e["date_semantics"] for e in disclosure})),
            disclosure_sources="|".join(sorted({e["source_url"] for e in disclosure})),
            transaction_in_window_confirmed="YES" if transaction else "UNKNOWN",
            transaction_first_sale_dates="|".join(sorted({e["event_date"] for e in transaction})),
            transaction_date_semantics="|".join(sorted({e["date_semantics"] for e in transaction})),
            transaction_sources="|".join(sorted({e["source_url"] for e in transaction})),
            spv_indirect_lead="YES" if spv else "NO",
            spv_lead_dates="|".join(sorted({e["event_date"] for e in spv})),
            spv_lead_sources="|".join(sorted({e["source_url"] for e in spv})),
            funding_event_known="YES" if (supporting or spv) else "NO",
            in_window_date_rules="|".join(sorted({e["date_rule"] for e in supporting})),
            window_attribution=("NOT_ESTABLISHED" if not supporting
                                else "UNDETERMINED_DATE_PRECISION" if undetermined
                                else "ESTABLISHED_ONLY_FOR_THE_DIMENSIONS_MARKED_YES"),
            date_precision_verdict=verdict,
            source_date_precision=("NOT_SUPPLIED_BY_SOURCE" if shape_flagged else ""),
            observed_window_events=len(observations),
            primary_window_events=len(primary),
            issuer_sec_window_events=len(issuer_sec),
            spv_lead_window_events=len(spv),
            first_event_date=min((e["event_date"] for e in observations), default=""),
            last_event_date=max((e["event_date"] for e in observations), default=""),
            known_amount_sum_usd=str(sum(known)) if known else "",
            sec_amount_sold_sum_usd=str(sum(sec_sold)) if sec_sold else "",
            all_observed_amounts_known="YES" if primary and len(known) == len(primary) else "NO",
            known_investors="|".join(sorted({v for e in observations for v in e["investors"].split("|") if v})),
            source_urls="|".join(sorted({e["source_url"] for e in observations})),
            accepted_cb_identity_family="|".join(sorted(families.get(cid, set()))),
            registry_rounds_observed=history.get(cid, ""),
            registry_class=registry_class[cid],
            public_proxy_candidate_member="YES" if (positive or history.get(cid, 0)) and not held else "NO",
            negative_label_approved="NO", outcome_without_observed_positive="UNKNOWN_NOT_ZERO",
            note="Observed public-source evidence. Each event carries its own date rule: a registry or press date says when a financing was DISCLOSED, a Form D date says when securities were SOLD. The two are reported separately and are not combined to produce a positive. No complete financing-history claim."))
    return rows, sorted(unique.values(), key=lambda e: (e["company_id"], e["event_date"], e["event_id"]))


def build(repo, output_dir=None):
    repo = Path(repo)
    inputs = []
    def load(name):
        inputs.append(name)
        return json.loads((repo/name).read_text(encoding="utf-8"))
    old_companies = read_csv(repo/BASE/"company_labels.csv")
    old_events = read_csv(repo/BASE/"funding_events.csv")
    inputs.extend([BASE+"/company_labels.csv", BASE+"/funding_events.csv"])
    companies = {r["company_id"]: r for r in old_companies}
    if len(companies) != 240 or len(old_companies) != 240:
        raise ValueError("Exact 240-company cohort required")
    refs = load(META+"/legacy_round_identifiers.json")
    events = []
    for r in old_events:
        ref = refs[r["event_key"]]
        events.append(dict(company_id=r["company_id"], event_id=ref["round_uuid"],
            event_date=r["announced_on"], date_semantics="PROVIDER_ANNOUNCED_ON",
            round_type=r["investment_type"], money_raised_usd=r["money_raised_usd"],
            amount_semantics="REPORTED_ROUND_AMOUNT", investors=r["investors"], investor_count="",
            sec_amount_sold_usd="",
            source_url="https://www.crunchbase.com/funding_round/"+ref["round_permalink"],
            supporting_urls="", evidence_tier="CRUNCHBASE_EVENT", date_variants=r["announced_on"]))
    proposals = load(META+"/domain_candidates.json") + load(META+"/aliases_domain_candidates.json")
    properties = {p["identifier"]["uuid"]: p for t in proposals for p in t["candidates"]}
    rounds = load(META+"/candidate_rounds.json") + load(META+"/aliases_candidate_rounds.json")
    reviews = load(META+"/identity_reviews.json")
    # A later review of the same company supersedes the earlier one. The first
    # pass refused alai, deep24, MAIHEM and Tatara for having no person-level
    # evidence, without acting on the fact that their candidates publish the
    # cohort's own domains; batch 2 accepts those on domain evidence.
    revised = load(META+"/identity_reviews_batch2.json")
    superseded = {r["company_id"] for r in revised}
    reviews = [r for r in reviews if r["company_id"] not in superseded] + revised
    support = load(META+"/public_round_support.json")
    classes = {cid: r["y_class"] for cid, r in companies.items()}
    history = {cid: int(r["rounds_seen"]) for cid, r in companies.items() if r["rounds_seen"] != ""}
    families = {cid: {r["cb_permalink"]} if r["cb_permalink"] else set() for cid, r in companies.items()}
    round_by_org = defaultdict(dict)
    for r in rounds:
        merge_rounds(round_by_org[r["funded_organization_identifier"]["uuid"]], {r["round_uuid"]: r})
    owner = {}
    for review in reviews:
        cid = review["company_id"]
        accepted = review["accepted_candidates"]
        if not accepted:
            continue
        selected_rounds = {}
        for candidate in accepted:
            uid = candidate["org_uuid"]
            if not candidate["evidence"] or uid not in properties:
                raise ValueError("Unsubstantiated candidate")
            if uid in owner and owner[uid] != cid:
                raise ValueError("Identity assigned to two cohort companies")
            owner[uid] = cid
            merge_rounds(selected_rounds, round_by_org[uid])
        families[cid] = {r["permalink"] for r in accepted}
        history[cid] = len(selected_rounds)
        observed = []
        for r in selected_rounds.values():
            value = r.get("announced_on")
            if not value:
                continue
            if valid_window(value):
                observed.append(r)
        classes[cid] = ("FUNDED_IN_WINDOW" if observed else "RESOLVED_NO_IN_WINDOW_ROUND" if selected_rounds else "RESOLVED_NO_ROUNDS_RECORDED")
        for r in observed:
            money = r.get("money_raised") or {}
            info = support.get(cid, {})
            events.append(dict(company_id=cid, event_id=r["round_uuid"], event_date=r["announced_on"],
                date_semantics="PROVIDER_ANNOUNCED_ON", round_type=r.get("investment_type") or "undisclosed",
                money_raised_usd=money.get("value_usd", ""), amount_semantics="REPORTED_ROUND_AMOUNT",
                investors="|".join(sorted({v.get("permalink") or v.get("value") or "" for v in r.get("investor_identifiers", [])})),
                investor_count="", sec_amount_sold_usd="",
                source_url="https://www.crunchbase.com/funding_round/"+r["identifier"]["permalink"],
                supporting_urls="|".join(info.get("urls", [])), evidence_tier="CRUNCHBASE_EVENT_RECOVERED_IDENTITY",
                date_variants="|".join(sorted(set([r["announced_on"]]+info.get("date_variants", []))))))
    public = (load(META+"/public_primary_events.json")
              + load(META+"/public_primary_events_batch2.json")
              + load(META+"/public_primary_events_batch3.json"))
    for r in public:
        is_sec = r["source_tier"] in SEC_TIERS
        amount = "" if r["usd"] is None else r["usd"]
        events.append(dict(company_id=r["company_id"], event_id=r["event_id"], event_date=r["date"],
            date_semantics=r["date_kind"], round_type=r["type"],
            money_raised_usd="" if is_sec else amount,
            amount_semantics=r["amount_kind"], investors="|".join(r["investors"]), investor_count=r.get("investor_count", ""),
            sec_amount_sold_usd=amount if is_sec else "",
            source_url=r["source_url"], supporting_urls="|".join(r.get("corroborating_urls", [])), evidence_tier=r["source_tier"],
            date_variants="|".join(r.get("date_variants", [r["date"]]))))
    # Issuer-filed and dedicated-vehicle Form D notices, read from the graded
    # sweep rather than retyped, so the numbers in Y are the ones EDGAR returned.
    already = {e["source_url"] for e in events}
    for r in read_csv(repo/SEC/"sec_form_d_graded.csv"):
        if r["admitted"] != "YES" or r["source_url"] in already:
            continue  # Million's notice is already carried by the reviewed file
        spv = r["admitted_tier"] == "SEC_FORM_D_SPV_SUPPLEMENTARY"
        events.append(dict(company_id=r["company_id"],
            event_id="secformd-%s-%s" % (r["cik"], r["accession"]),
            event_date=r["date_of_first_sale"],
            date_semantics="SEC_SPV_FIRST_SALE_DATE" if spv else "SEC_FIRST_SALE_DATE",
            round_type="spv_allocation_to_company" if spv else "equity_offering",
            money_raised_usd="", amount_semantics=(
                "SPV_AMOUNT_RAISED_BY_VEHICLE_NOT_COMPANY_ROUND" if spv
                else "FORM_D_AMOUNT_SOLD_NOT_ROUND_SIZE"),
            investors="", investor_count=r["investor_count"],
            sec_amount_sold_usd=r["total_sold_usd"],
            source_url=r["source_url"],
            supporting_urls="", evidence_tier=r["admitted_tier"],
            # The signature date is a different fact, not a variant reading of
            # the first-sale date, so it stays in the graded sweep rather than
            # being blended in here. Veles is the reason: signed inside the
            # window, first sale before the cutoff.
            date_variants=r["date_of_first_sale"]))
    audit = read_csv(repo/"results/candidates/funding_y_cross_source_audit/source_disagreements.csv")
    inputs.append("results/candidates/funding_y_cross_source_audit/source_disagreements.csv")
    conflicts = {r["company_id"] for r in audit}
    # Greenboard and Octolane were counted as positives on an in-window
    # ANNOUNCEMENT while the registry records the same round before the cutoff.
    # Both are returned to conflict-held and their evidence is preserved in
    # public_time_conflicts_batch2.json rather than discarded.
    time_conflicts = load(META+"/public_time_conflicts_batch2.json")
    conflicts |= {r["company_id"] for r in time_conflicts}
    date_review = load(META+"/date_precision_review_batch2.json")
    rows, events = finalize(companies, events, classes, history, families, conflicts,
                            date_review)
    by_cid_review = {r["company_id"]: r for r in date_review}
    leads = {r["company_id"]: r for r in load(META+"/unresolved_public_leads.json")}
    leads.update({r["company_id"]: r for r in load(META+"/unresolved_public_leads_batch2.json")})
    leads.update({r["company_id"]: r for r in load(META+"/unresolved_public_leads_batch3.json")})
    known_unknown = []
    for row in rows:
        cid = row["company_id"]
        lead = leads.get(cid, {})
        missing = []
        if row["disclosure_in_window"] == "UNKNOWN" and row["transaction_in_window_confirmed"] == "UNKNOWN":
            missing.append("Whether additional actual financing occurred inside the window")
        if row["all_observed_amounts_known"] != "YES":
            missing.append("Complete amounts for all observed window events")
        if not row["known_investors"]:
            missing.append("Named investors for window financing")
        missing.append("Complete private/unreported financing history")
        # A shape-flagged date gets its own line, so the reason a company sits
        # outside the strict window is readable without opening the review file.
        dr = by_cid_review.get(cid)
        if dr and row["funding_evidence_status"] == "FUNDING_KNOWN_WINDOW_UNDETERMINED":
            inside = [name for name, ok in (
                ("day", dr["interval_wholly_inside_window_if_day"]),
                ("month", dr["interval_wholly_inside_window_if_month"]),
                ("year", dr["interval_wholly_inside_window_if_year"])) if ok]
            outside = [name for name, ok in (
                ("day", dr["interval_wholly_inside_window_if_day"]),
                ("month", dr["interval_wholly_inside_window_if_month"]),
                ("year", dr["interval_wholly_inside_window_if_year"])) if not ok]
            missing.append(
                "Whether the recorded event falls inside the window: the source gives "
                "announced_on as %s with NO precision, so the event is wholly inside "
                "the window on a %s reading and crosses the boundary on a %s reading. "
                "%s" % (dr["raw_announced_on"], " or ".join(inside),
                        " or ".join(outside), dr["note"]))
        known_unknown.append(dict(company_id=cid, name_at_decision=row["name_at_decision"],
            funding_evidence_status=row["funding_evidence_status"],
            known_company_domains=companies[cid].get("our_domains", ""),
            accepted_registry_profiles=row["accepted_cb_identity_family"],
            known_registry_round_count=row["registry_rounds_observed"],
            known_window_event_count=row["observed_window_events"],
            known_reported_amount_sum_usd=row["known_amount_sum_usd"],
            known_investors=row["known_investors"], known_window_sources=row["source_urls"],
            additional_known_evidence=lead.get("known", ""),
            unresolved_questions="; ".join(missing + ([lead["unknown"]] if lead.get("unknown") else [])),
            additional_source_urls="|".join(lead.get("urls", [])),
            next_action="Review historical company/investor announcements and contemporaneous news; distinguish closing from publication; never infer zero from absence"))
    out = Path(output_dir) if output_dir is not None else repo/OUT
    out.mkdir(parents=True, exist_ok=True)
    # Pin the upstream identity evidence as well as its reviewed decision file.
    inputs.extend([META+"/candidate_identity_jobs.json", META+"/aliases_candidate_identity_jobs.json",
        "data/processed/w24_spreadsheet_2024-03-25.csv", "src/funding/review_recovery_identities.py",
        "src/funding/build_multisource_y.py", "src/funding/recollect_y_targets.py",
        META+"/legacy_round_cache_provenance.json", "src/funding/recover_legacy_round_ids.py",
        META+"/public_primary_events_batch2.json", META+"/identity_reviews_batch2.json",
        META+"/unresolved_public_leads_batch2.json",
        META+"/public_time_conflicts_batch2.json",
        META+"/date_precision_review_batch2.json",
        SEC+"/sec_form_d_graded.csv", SEC+"/sec_form_d_unretrieved.csv",
        SEC+"/sec_form_d_excluded_types.csv",
        "data/metadata/sec_form_d/cik_filings.json",
        "data/metadata/sec_form_d/company_aliases.json",
        "src/funding/sec_form_d_sweep.py", "src/funding/classify_sec_form_d.py"])
    for name, values in (("company_labels.csv", rows), ("funding_events.csv", events), ("known_unknown.csv", known_unknown)):
        with (out/name).open("w", encoding="utf-8", newline="") as f:
            w = csv.DictWriter(f, fieldnames=list(values[0]), lineterminator="\n")
            w.writeheader()
            w.writerows(values)
    manifest = dict(status="CANDIDATE_MULTISOURCE_NO_NEGATIVE_POLICY_APPROVAL", cohort=240,
        class_counts=dict(Counter(r["funding_evidence_status"] for r in rows)),
        total_events=len(events),
        events_by_evidence_class=dict(Counter(e["evidence_class"] for e in events)),
        events_by_date_rule=dict(Counter(e["date_rule"] for e in events)),
        # The three classes are counted separately and are not added together.
        companies_with_in_window_public_disclosure=sum(
            r["disclosure_in_window"] == "YES" for r in rows),
        companies_with_confirmed_in_window_transaction=sum(
            r["transaction_in_window_confirmed"] == "YES" for r in rows),
        companies_with_disclosure_but_no_confirmed_transaction=sum(
            r["disclosure_in_window"] == "YES"
            and r["transaction_in_window_confirmed"] == "UNKNOWN" for r in rows),
        companies_with_confirmed_transaction_but_no_disclosure=sum(
            r["disclosure_in_window"] == "UNKNOWN"
            and r["transaction_in_window_confirmed"] == "YES" for r in rows),
        companies_with_both_dimensions_yes=sum(
            r["disclosure_in_window"] == "YES"
            and r["transaction_in_window_confirmed"] == "YES" for r in rows),
        companies_with_neither_dimension_yes=sum(
            r["disclosure_in_window"] == "UNKNOWN"
            and r["transaction_in_window_confirmed"] == "UNKNOWN" for r in rows),
        companies_with_issuer_sec_transaction_only=sum(
            r["funding_evidence_status"] == "IN_WINDOW_ISSUER_SEC_TRANSACTION_ONLY" for r in rows),
        companies_with_spv_indirect_lead_only=sum(
            r["funding_evidence_status"] == "INDIRECT_LEAD_SPV_ONLY" for r in rows),
        companies_funding_known_window_undetermined=sum(
            r["funding_evidence_status"] == "FUNDING_KNOWN_WINDOW_UNDETERMINED" for r in rows),
        companies_conflict_held=sum(
            r["funding_evidence_status"] == "CONFLICT_REVIEW_REQUIRED" for r in rows),
        companies_unknown=sum(
            r["funding_evidence_status"].startswith("UNKNOWN_") for r in rows),

        # Deliberately NOT called a strict-window positive count: for 93 of these
        # companies the only in-window date is a DISCLOSURE date, and no
        # transaction date is confirmed.
        companies_with_any_in_window_evidence_either_dimension=sum(
            r["disclosure_in_window"] == "YES"
            or r["transaction_in_window_confirmed"] == "YES" for r in rows),
        provisional_public_proxy_candidate_companies=sum(r["public_proxy_candidate_member"] == "YES" for r in rows),
        verified_negative_companies=0, target_confirmed_outcome_coverage_90_percent="NOT_CLAIMED",
        API_requests_reserved=len(list((repo/META).glob("call-*.json"))), API_request_cap=12,
        input_sha256={name: hashlib.sha256((repo/name).read_bytes()).hexdigest() for name in inputs},
        output_sha256={name: hashlib.sha256((out/name).read_bytes()).hexdigest() for name in ("company_labels.csv", "funding_events.csv", "known_unknown.csv")},
        limitations=["A query that returned no round does not establish that no financing occurred. Negative policy remains pending and verified negatives are 0.",
            "Provisional proxy membership is not confirmed actual-outcome coverage or model-evaluation approval.",
            "AN SPV INDIRECT LEAD IS NOT A FUNDING OUTCOME. The seller is the fund, the money is what the fund raised from its own investors, and the date is the fund's first sale. It answers NEITHER dimension and is excluded from both.",
            "Issuer SEC evidence shows the company sold securities on a dated day. amount_sold is not a round size and is held in sec_amount_sold_usd, never added to reported round amounts.",
            "TWO DATE RULES, NOT COMBINED. A registry announced_on and a press announcement date a DISCLOSURE; a Form D dates a SALE. in_window_date_rules names which rule supports each company, and no positive is produced by mixing them.",
            "A round announced inside the window may have closed before the cutoff. Greenboard and Octolane are held on exactly this ground, with amounts, investors and both dates preserved.",
            "65 registry rounds collected for this cohort carry announced_on 2024-04-03 and17 carry2024-03-01. Concentration raises a review question but does NOT prove batch-entry conventions, placeholders, or that an individual date is false. A provider announced_on is not independently established transaction timing; neither a pre-cutoff provider date nor a later completed-by press statement settles the closing boundary.",
            "DATE PRECISION WAS NEVER SUPPLIED FOR announced_on, and this was checked rather than assumed: the local raw cache holds announced_on as a bare date string in all 361 occurrences, while started_on, founded_on and ended_on arrive as {value, precision} objects 758, 559 and 106 times. Re-querying the same field cannot recover it, so no API request is justified on this ground.",
            "A 2026-01-01 value is wholly inside the window on a day or month reading and crosses the end only on a year reading; a 2026-04-01 value crosses the 2026-04-04 end on a month reading too. date_boundary_risk flags the SHAPE of such a date and asserts nothing about the source's precision.",
            "The 14 shape-flagged companies were adjudicated individually in date_precision_review_batch2.json. One, Buster/keystroke, is resolved by the 2025-04-21 Wayback capture of its own post, whose raw replay was read and whose Memento-Datetime header confirms the capture timestamp. The other 13 are FUNDING_KNOWN_WINDOW_UNDETERMINED: the funding event stays recorded, the window attribution does not, and they answer UNKNOWN on both dimensions rather than being assigned to either side. Not finding an announcement does not prove the registry date wrong, and a date shape does not prove its precision; both stay undetermined.",
            "Aggregator sites that render the same registry record as 'Jan 2026' are not independent evidence of its precision, and GoldenBasis is held on that ground rather than admitted on a third party's rendering.",
            "Amounts and investors remain missing when undisclosed. Round UUIDs avoid counting duplicate registry observations twice.",
            "TWO DIMENSIONS, REPORTED SEPARATELY AND NEVER MERGED. disclosure_in_window asks whether a funding event was publicly DISCLOSED inside the window; transaction_in_window_confirmed asks whether a transaction can be confirmed to have OCCURRED inside it. The manifest reports current counts for each dimension and their overlap. There is no single adopted coverage number here, and companies with any in-window evidence must NOT be described as having confirmed in-window funding.",
            "UNKNOWN on a dimension means not established, never zero and never a negative. No funding negative is assigned anywhere in this candidate.",
            "All in-window evidence is a financing proxy, not investment return or intrinsic quality."])
    (out/"manifest.json").write_text(json.dumps(manifest, indent=2, sort_keys=True)+"\n", encoding="utf-8")
    return manifest


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output-dir", type=Path,
                        help="Write candidate outputs here, e.g. a temporary verification directory")
    args = parser.parse_args()
    print(json.dumps(build(Path(__file__).resolve().parents[2], args.output_dir)))
