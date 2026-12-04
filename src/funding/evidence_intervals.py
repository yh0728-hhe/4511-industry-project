"""Review financing claims without conflating disclosure and occurrence dates.

This module produces review dispositions, not production Y labels. Precision
must be supplied by evidence or a reviewer; a provider's bare date string is
not silently treated as a precise closing day.
"""
from calendar import monthrange
from dataclasses import dataclass
from datetime import date
from enum import Enum


class WindowRelation(str, Enum):
    INSIDE = "WHOLLY_IN_WINDOW"
    OUTSIDE = "EVENT_OUTSIDE_WINDOW"
    UNDETERMINED = "WINDOW_UNDETERMINED"


@dataclass(frozen=True)
class DateInterval:
    lower: date | None
    upper: date | None

    def __post_init__(self):
        if any(value is not None and type(value) is not date for value in (self.lower, self.upper)):
            raise ValueError("Interval bounds must be calendar dates or unknown")
        if self.lower is not None and self.upper is not None and self.lower > self.upper:
            raise ValueError("Reversed date interval")


def explicit_interval(value: str, precision: str) -> DateInterval:
    """Expand explicitly evidenced day/month/year precision; never infer it."""
    if precision == "NOT_SUPPLIED":
        return DateInterval(None, None)
    if precision == "DAY":
        parsed = date.fromisoformat(value)
        if parsed.isoformat() != value:
            raise ValueError("Expected canonical YYYY-MM-DD")
        return DateInterval(parsed, parsed)
    if precision == "MONTH":
        year, month = map(int, value.split("-"))
        if value != f"{year:04d}-{month:02d}":
            raise ValueError("Expected canonical YYYY-MM")
        return DateInterval(date(year, month, 1), date(year, month, monthrange(year, month)[1]))
    if precision == "YEAR":
        year = int(value)
        if value != f"{year:04d}":
            raise ValueError("Expected canonical YYYY")
        return DateInterval(date(year, 1, 1), date(year, 12, 31))
    raise ValueError("Unrecognized source date precision")


def relation(interval: DateInterval, start_exclusive=date(2024, 4, 4),
             end_inclusive=date(2026, 4, 4)) -> WindowRelation:
    """Outside refers only to this event; it never means company funding NO."""
    if start_exclusive >= end_inclusive:
        raise ValueError("Invalid outcome window")
    lo, hi = interval.lower, interval.upper
    if hi is not None and hi <= start_exclusive:
        return WindowRelation.OUTSIDE
    if lo is not None and lo > end_inclusive:
        return WindowRelation.OUTSIDE
    if lo is not None and hi is not None and start_exclusive < lo <= hi <= end_inclusive:
        return WindowRelation.INSIDE
    return WindowRelation.UNDETERMINED


@dataclass(frozen=True)
class FinancingClaim:
    company_id: str
    source_url: str
    identity_basis: str
    claim_kind: str
    capital_recipient: str
    occurrence: DateInterval
    disclosure: DateInterval


def review_disposition(claim: FinancingClaim) -> str:
    """Keep what is known, without turning review candidates into Y approvals."""
    if not claim.company_id or not claim.identity_basis or not claim.source_url.startswith("https://"):
        raise ValueError("Claim needs company identity evidence and an HTTPS source")
    if claim.capital_recipient not in {"ISSUER_COMPANY", "SPV_OR_FUND", "UNRESOLVED"}:
        raise ValueError("Unknown capital recipient")
    if claim.claim_kind not in {"EXECUTED_FINANCING", "INVESTMENT_DECISION",
                                "CONDITIONAL_AWARD", "CUMULATIVE_TOTAL"}:
        raise ValueError("Unknown financing assertion")
    if claim.capital_recipient != "ISSUER_COMPANY":
        return "INDIRECT_OR_IDENTITY_LEAD_ONLY"
    if claim.claim_kind != "EXECUTED_FINANCING":
        return "EXECUTION_NOT_ESTABLISHED"
    if (claim.occurrence.lower is not None and claim.disclosure.upper is not None
            and claim.occurrence.lower > claim.disclosure.upper):
        return "INCONSISTENT_EXECUTION_AND_DISCLOSURE_TIMING"
    timing = relation(claim.occurrence)
    if timing == WindowRelation.INSIDE:
        return "REVIEWABLE_IN_WINDOW_OCCURRENCE"
    if timing == WindowRelation.OUTSIDE:
        return "KNOWN_OCCURRENCE_OUTSIDE_WINDOW"
    if relation(claim.disclosure) == WindowRelation.INSIDE:
        return "REVIEWABLE_DISCLOSURE_ONLY"
    return "EXECUTION_KNOWN_WINDOW_UNDETERMINED"
