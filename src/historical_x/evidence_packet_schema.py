"""Versioned schema and hand-rolled validator for the Historical X Evidence Packet.

PURPOSE
    Define the structure every point-in-time evidence record must have
    before any agent (baseline or improved IC) may read it, and enforce the
    anti-leakage rule: no evidence item may carry a publication, capture, or
    availability date after the 2024-04-04 decision cutoff.

WHY A HAND-ROLLED VALIDATOR
    No packages may be installed in this environment, so this is a plain
    stdlib structural check, not a `jsonschema`-conformant engine. A
    draft-07-shaped JSON Schema document is still emitted (via
    build_json_schema) for human/tooling reference and versioning, but the
    authoritative check in this pilot is validate_packet()/validate_item().

VERSIONING
    SCHEMA_VERSION is embedded in every packet. Bumping the schema requires
    bumping this string; old packets keep their original version tag rather
    than being silently reinterpreted.
"""

import datetime
import re
from urllib.parse import urlparse

SCHEMA_VERSION = "historical_x_evidence_packet_v2"
CUTOFF_DATE = "2024-04-04"  # locked decision point; do not move for convenience

EVIDENCE_SOURCE_TYPES = [
    "YC_COMPANY_PAGE",
    "WAYBACK_CAPTURE",
    "COMPANY_WEBSITE",
    "NEWS_ARTICLE",
    "FOUNDER_LINKEDIN",
    "OTHER",
]

# Only PENDING is valid in this pilot skeleton. The other values are reserved
# for later stages (actual evidence collection) and must not appear yet.
PACKET_STATUSES = ["PENDING", "COLLECTED", "REJECTED_LEAKAGE", "REJECTED_INSUFFICIENT"]
PILOT_ALLOWED_STATUSES = ["PENDING"]

EVIDENCE_ITEM_REQUIRED_FIELDS = [
    "source_type", "source_url", "publication_date", "capture_date",
    "availability_date", "content_summary", "notes",
]

PACKET_REQUIRED_FIELDS = [
    "schema_version", "company_id", "company_name", "company_website",
    "tags", "primary_tag_stratum", "cutoff_date", "packet_status",
    "evidence_items", "unknowns", "provenance",
]


def _is_iso_date(s):
    if not isinstance(s, str) or not re.fullmatch(r"[0-9]{4}-[0-9]{2}-[0-9]{2}", s):
        return False
    try:
        datetime.date.fromisoformat(s)
        return True
    except (TypeError, ValueError):
        return False


def validate_evidence_item(item, cutoff_date=CUTOFF_DATE):
    """Return a list of error strings; empty list means valid.

    The leakage rule: publication_date, capture_date and availability_date
    are each either null (unknown, allowed) or an ISO date <= cutoff_date.
    A date strictly after cutoff_date is rejected outright.
    """
    errors = []
    if not isinstance(item, dict):
        return ["evidence item is not an object"]
    if cutoff_date != CUTOFF_DATE:
        errors.append("cutoff override differs from locked cutoff")
    for field in EVIDENCE_ITEM_REQUIRED_FIELDS:
        if field not in item:
            errors.append("evidence item missing required field: %s" % field)
    if item.get("source_type") not in EVIDENCE_SOURCE_TYPES:
        errors.append("evidence item has invalid source_type: %r" % item.get("source_type"))
    url = item.get("source_url")
    try:
        valid_url = isinstance(url, str) and not any(ch.isspace() or ord(ch) < 32 or ord(ch) == 127 for ch in url)
        parsed = urlparse(url) if valid_url else None
        valid_url = bool(parsed and parsed.scheme in ("http", "https") and parsed.hostname)
        if valid_url:
            # Accessing .port validates numeric form and the 0..65535 range.
            parsed.port
    except ValueError:
        valid_url = False
    if not valid_url:
        errors.append("source_url needs an HTTP(S) hostname, valid port and no whitespace/control characters")
    if not isinstance(item.get("content_summary"), str) or not item["content_summary"].strip():
        errors.append("content_summary must be a nonempty string")
    if not isinstance(item.get("notes"), str):
        errors.append("notes must be a string")
    for date_field in ("publication_date", "capture_date", "availability_date"):
        value = item.get(date_field)
        if value is None:
            continue
        if not _is_iso_date(value):
            errors.append("evidence item %s is not a valid ISO date: %r" % (date_field, value))
            continue
        if value > cutoff_date:
            errors.append(
                "LEAKAGE REJECTED: evidence item %s=%s is after cutoff %s"
                % (date_field, value, cutoff_date)
            )
    return errors


def validate_packet(packet, allowed_statuses=PILOT_ALLOWED_STATUSES, cutoff_date=CUTOFF_DATE):
    """Return a list of error strings; empty list means valid."""
    errors = []
    if not isinstance(packet, dict):
        return ["packet is not an object"]
    if cutoff_date != CUTOFF_DATE:
        errors.append("cutoff override differs from locked cutoff")
    for field in PACKET_REQUIRED_FIELDS:
        if field not in packet:
            errors.append("packet missing required field: %s" % field)
    if packet.get("schema_version") != SCHEMA_VERSION:
        errors.append("packet schema_version mismatch: %r" % packet.get("schema_version"))
    if not packet.get("company_id"):
        errors.append("packet company_id is empty")
    for name in ("company_id", "company_name", "company_website", "tags", "primary_tag_stratum"):
        if not isinstance(packet.get(name), str):
            errors.append("%s must be a string" % name)
    if packet.get("packet_status") not in allowed_statuses:
        errors.append(
            "packet_status %r not in allowed set %r for this pilot stage"
            % (packet.get("packet_status"), allowed_statuses)
        )
    if packet.get("cutoff_date") != cutoff_date:
        errors.append("packet cutoff_date %r != locked cutoff %r" % (packet.get("cutoff_date"), cutoff_date))
    items = packet.get("evidence_items")
    if not isinstance(items, list):
        errors.append("evidence_items is not a list")
    else:
        for i, item in enumerate(items):
            for err in validate_evidence_item(item, cutoff_date):
                errors.append("evidence_items[%d]: %s" % (i, err))
        if packet.get("packet_status") == "COLLECTED":
            if not items:
                errors.append("COLLECTED requires nonempty evidence")
            for i, item in enumerate(items):
                if not isinstance(item, dict):
                    continue
                if item.get("availability_date") is None:
                    errors.append("COLLECTED item[%d] needs known availability_date" % i)
                if item.get("publication_date") is None and item.get("capture_date") is None:
                    errors.append("COLLECTED item[%d] needs dated publication or capture" % i)
    if not isinstance(packet.get("unknowns"), list):
        errors.append("unknowns is not a list")
    elif any(not isinstance(value, str) for value in packet["unknowns"]):
        errors.append("unknowns must contain strings")
    provenance = packet.get("provenance")
    if not isinstance(provenance, dict):
        errors.append("provenance is not an object")
    else:
        for name in ("source_spreadsheet", "source_spreadsheet_sha256_lf", "generated_from_commit"):
            if not isinstance(provenance.get(name), str) or not provenance[name].strip():
                errors.append("provenance.%s must be a nonempty string" % name)
        sha = provenance.get("source_spreadsheet_sha256_lf", "")
        if not isinstance(sha, str) or not re.fullmatch(r"[0-9a-f]{64}", sha):
            errors.append("invalid source_spreadsheet_sha256_lf")
    return errors


def build_json_schema():
    """A draft-07-shaped JSON Schema document, for reference/tooling only.
    Not used as the enforcement path in this pilot (see module docstring)."""
    return {
        "$schema": "http://json-schema.org/draft-07/schema#",
        "$id": "historical_x_evidence_packet.schema.v2.json",
        "title": SCHEMA_VERSION,
        "description": "Reference structure only. Python validate_packet additionally enforces cutoff and COLLECTED eligibility.",
        "type": "object",
        "required": PACKET_REQUIRED_FIELDS,
        "properties": {
            "schema_version": {"type": "string", "const": SCHEMA_VERSION},
            "company_id": {"type": "string", "description": "canonical ID: the YC company-page URL"},
            "company_name": {"type": "string"},
            "company_website": {"type": "string"},
            "tags": {"type": "string"},
            "primary_tag_stratum": {"type": "string"},
            "cutoff_date": {"type": "string", "const": CUTOFF_DATE},
            "packet_status": {"type": "string", "enum": PACKET_STATUSES},
            "evidence_items": {
                "type": "array",
                "items": {
                    "type": "object",
                    "required": EVIDENCE_ITEM_REQUIRED_FIELDS,
                    "properties": {
                        "source_type": {"type": "string", "enum": EVIDENCE_SOURCE_TYPES},
                        "source_url": {"type": "string"},
                        "publication_date": {"type": ["string", "null"], "format": "date"},
                        "capture_date": {"type": ["string", "null"], "format": "date"},
                        "availability_date": {"type": ["string", "null"], "format": "date"},
                        "content_summary": {"type": "string"},
                        "notes": {"type": "string"},
                    },
                },
            },
            "unknowns": {"type": "array", "items": {"type": "string"}},
            "provenance": {
                "type": "object",
                "required": ["source_spreadsheet", "source_spreadsheet_sha256_lf", "generated_from_commit"],
                "properties": {
                    "source_spreadsheet": {"type": "string"},
                    "source_spreadsheet_sha256_lf": {"type": "string"},
                    "generated_from_commit": {"type": "string"},
                },
            },
        },
    }
