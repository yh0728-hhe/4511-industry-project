"""Fail closed before a failed/partial registry response becomes a zero-round row."""
from uuid import UUID
from decimal import Decimal


def register_organization_owner(owners, permalink, company_id):
    """Reject one registry organization assigned to two fixed cohort companies."""
    if not permalink or not company_id:
        raise ValueError("Organization ownership needs both identifiers")
    if permalink in owners and owners[permalink] != company_id:
        raise ValueError("One registry organization resolves to multiple cohort companies")
    owners[permalink] = company_id


def known_amount_sum(rounds, amount_of):
    """Preserve observed zero and cents; an entirely unknown sum stays blank."""
    amounts = []
    for record in rounds:
        raw = amount_of(record)
        if raw is None or raw == "":
            continue
        amount = Decimal(str(raw))
        if not amount.is_finite() or amount < 0:
            raise ValueError("Invalid observed monetary amount")
        amounts.append(amount)
    return format(sum(amounts, Decimal(0)), "f") if amounts else ""


def require_usable_round_batch(data, error, expected_permalinks):
    """Return validated property records; never infer a company financing NO.

    These legacy collectors have no generic pagination loop. Reject a partial
    page rather than spending additional requests without an approved budget.
    Count agreement is a response consistency check, not proof that a changing
    dataset was exhaustively traversed or that a company had no other financing.
    """
    if error or not isinstance(data, dict) or data.get("error") or data.get("errors"):
        raise RuntimeError("Round request failed; do not write company classifications")
    entities, count = data.get("entities"), data.get("count")
    if not isinstance(entities, list) or type(count) is not int or count < 0:
        raise RuntimeError("Invalid round response/count; do not write company classifications")
    if count != len(entities):
        raise RuntimeError("Partial round page; pagination required before classifications")
    expected = set(expected_permalinks)
    if not expected:
        raise ValueError("A round query needs confirmed organization identifiers")
    records, seen = [], set()
    for entity in entities:
        properties = entity.get("properties") if isinstance(entity, dict) else None
        if not isinstance(properties, dict):
            raise RuntimeError("Round response lacks property records")
        identifier = properties.get("identifier")
        uid = entity.get("uuid") or (identifier.get("uuid") if isinstance(identifier, dict) else None)
        try:
            uid = str(UUID(uid)) if isinstance(uid, str) else None
        except ValueError:
            uid = None
        if uid is None or uid in seen:
            raise RuntimeError("Missing, invalid or duplicate round UUID; response needs review")
        seen.add(uid)
        organization = properties.get("funded_organization_identifier")
        permalink = organization.get("permalink") if isinstance(organization, dict) else organization
        if permalink not in expected:
            raise RuntimeError("Round ownership outside requested organizations; review identity")
        records.append(properties)
    return records
