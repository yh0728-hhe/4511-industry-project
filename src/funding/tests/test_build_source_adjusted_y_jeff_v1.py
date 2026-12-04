from datetime import date

from src.funding.build_source_adjusted_y_jeff_v1 import (
    build_event_row, classify_source, is_low_precision,
    subtract_three_calendar_months, window_membership,
)


def ev(**kw):
    base = {"company_id": "x", "event_id": "e1", "event_date": "2024-07-23",
            "date_semantics": "PROVIDER_ANNOUNCED_ON", "source_url": "",
            "evidence_class": "PRIMARY_ROUND_LEVEL"}
    base.update(kw)
    return base


def test_subtract_three_months_plain():
    assert subtract_three_calendar_months(date(2024, 7, 23)) == date(2024, 4, 23)


def test_subtract_three_months_month_end_clamp():
    # May 31 -> Feb has no 31st -> clamp to Feb 29 (2024 is a leap year)
    assert subtract_three_calendar_months(date(2024, 5, 31)) == date(2024, 2, 29)


def test_subtract_three_months_non_leap_year_clamp():
    assert subtract_three_calendar_months(date(2025, 5, 31)) == date(2025, 2, 28)


def test_subtract_three_months_year_rollover():
    assert subtract_three_calendar_months(date(2026, 1, 15)) == date(2025, 10, 15)


def test_sec_date_unchanged():
    row = build_event_row(ev(source_url="https://www.sec.gov/x", evidence_class="ISSUER_SEC_SUPPLEMENTARY",
                              date_semantics="TRANSACTION_FIRST_SALE_DATE"))
    assert row["source_class"] == "SEC_ISSUER_FIRST_SALE"
    assert row["adjusted_date"] == "2024-07-23"
    assert row["adjusted_date_type"] == "OBSERVED"


def test_crunchbase_shifted_as_project_rule_estimate():
    row = build_event_row(ev(source_url="https://www.crunchbase.com/funding_round/x"))
    assert row["source_class"] == "CRUNCHBASE"
    assert row["adjusted_date"] == "2024-04-23"
    assert row["adjusted_date_type"] == "PROJECT_RULE_ESTIMATE"


def test_explicit_closing_override_wins_over_project_rule():
    row = build_event_row(ev(company_id="RM-hona-2", event_date="2024-05-03",
                              source_url="https://www.crunchbase.com/x"))
    assert row["adjusted_date_type"] == "OBSERVED"
    assert row["window_membership"] == "OUTSIDE"
    assert "before" in row["membership_reason"].lower() or row["explicit_closing_evidence"]


def test_spv_not_promoted_to_estimate():
    row = build_event_row(ev(evidence_class="SPV_INDIRECT_LEAD", source_url="https://www.crunchbase.com/x"))
    assert row["source_class"] == "SPV"
    assert row["adjusted_date_type"] == "HELD"
    assert row["adjusted_date"] == ""


def test_unknown_source_held_not_zero():
    row = build_event_row(ev(source_url=""))
    assert row["source_class"] == "UNKNOWN"
    assert row["adjusted_date_type"] == "HELD"


def test_low_precision_year_only_held_not_shifted():
    row = build_event_row(ev(date_boundary_risk="YES", event_date="2026-01-01", source_url="https://www.crunchbase.com/x"))
    assert row["date_boundary_held"] == "YES"
    assert row["adjusted_date_type"] == "HELD"
    assert row["adjusted_date"] == ""


def test_direct_issuer_investor_no_specified_lag():
    row = build_event_row(ev(evidence_tier="FIRST_PARTY_INVESTOR", source_url="https://www.linkedin.com/posts/x"))
    assert row["source_class"] == "DIRECT_ISSUER_INVESTOR"
    assert row["adjusted_date_type"] == "HELD"
    assert row["project_rule"] == "NO_SPECIFIED_LAG"


def test_early_tail_case_media_shift_crosses_cutoff_to_outside():
    # Disclosure just after window start minus 3 months lands before the window
    row = build_event_row(ev(event_date="2024-04-10", source_url="https://www.crunchbase.com/x"))
    assert row["adjusted_date"] == "2024-01-10"
    assert row["window_membership"] == "OUTSIDE"


def test_late_tail_case_media_shift_crosses_window_end_into_window():
    # Disclosure in the extended late-discovery range shifts back inside the window
    row = build_event_row(ev(event_date="2026-06-08", source_url="https://www.crunchbase.com/x"))
    assert row["adjusted_date"] == "2026-03-08"
    assert row["window_membership"] == "INSIDE"


def test_classify_source_wire_service_is_direct_issuer_not_media():
    assert classify_source(ev(evidence_tier="COMPANY_ISSUED_ANNOUNCEMENT", source_url="https://www.prnewswire.com/news/x")) == "DIRECT_ISSUER_INVESTOR"


def test_classify_source_media_outlet():
    assert classify_source(ev(source_url="https://www.techinside.com/story/x")) == "MEDIA"


def test_artos_april_boundary_hold_preserved():
    row = build_event_row(ev(event_date="2026-04-01", date_boundary_risk="YES", source_url="https://crunchbase.com/x"))
    assert row["window_membership"] == "HELD"


def test_january_shape_does_not_establish_precision():
    row = build_event_row(ev(event_date="2025-01-01", source_url="https://crunchbase.com/x"))
    assert row["window_membership"] == "INSIDE"


def test_archive_underlying_first_party_tier_preserved():
    assert classify_source(ev(evidence_tier="ARCHIVED_SNAPSHOT_FIRST_PARTY", source_url="https://web.archive.org/web/x")) == "DIRECT_ISSUER_INVESTOR"


def test_unknown_host_not_assumed_media():
    assert classify_source(ev(source_url="https://example.org/x")) == "UNKNOWN"


def test_sec_signature_is_not_transaction_first_sale():
    row = build_event_row(ev(evidence_class="ISSUER_SEC_SUPPLEMENTARY", date_semantics="SIGNATURE_DATE", source_url="https://sec.gov/x"))
    assert row["adjusted_date_type"] == "HELD"


def test_source_month_interval_does_not_invent_day():
    review = {"occurrence_interval_lower": "2024-05-01", "occurrence_interval_upper": "2024-05-31", "occurrence_date_semantics": "source reported May"}
    row = build_event_row(ev(), review)
    assert row["window_membership"] == "INSIDE" and row["adjusted_date"] == ""


def test_source_interval_straddling_cutoff_remains_held():
    review = {"occurrence_interval_lower": "2024-04-01", "occurrence_interval_upper": "2024-04-30", "occurrence_date_semantics": "source reported April"}
    assert build_event_row(ev(), review)["window_membership"] == "HELD"
