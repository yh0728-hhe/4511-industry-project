"""Opt-in verifier for archived repositories linked from a verified official WARC page.

This module does NOT perform ownership or independent-adoption verification.
Facts produced are not business truth certifications. The RepositoryAssociation
instances must be computed by a trusted caller from the SAME strictly verified
official WARC bytes; this module never authenticates arbitrary caller provenance.
"""
from __future__ import annotations

import re
from dataclasses import dataclass
from datetime import datetime, timezone
from email.utils import parsedate_to_datetime
import json

from .archive_transport import serialized
from .archived_publisher import (
    ArchivedPublisherVerifier,
    _BindingParser,
    _contains_whole_phrase,
)
from .guards import SourceCandidate, VerifiedRecord
from .contracts import digest, Fact

TOPIC = "ARCHIVED_LINKED_REPOSITORY_CONTEXT_V1"
POLICY = "EXACT_VERIFIED_OFFICIAL_WARC_OUTLINK_V1"
CONTEXT_PREFIX = (
    "Historically linked repository context; published claims only, "
    "not ownership or independent adoption proof: "
)

_HEX64 = re.compile(r"^[0-9a-f]{64}$")
_REPO_URL_RE = re.compile(
    r"^https://github\.com/([A-Za-z0-9_.-]+)/([A-Za-z0-9_.-]+)$"
)
_BAD_PART = {"", ".", ".."}


def _validate_repository_url(url):
    if type(url) is not str or len(url)>250 or url.lower().endswith('.git'):
        raise ValueError('INVALID_REPOSITORY_URL')
    match=_REPO_URL_RE.fullmatch(url)
    if match is None or any(part in _BAD_PART or len(part)>100 for part in match.groups()):
        raise ValueError('INVALID_REPOSITORY_URL')


@dataclass(frozen=True)
class RepositoryAssociation:
    source_candidate: SourceCandidate
    repository_url: str
    observed_at: datetime
    html_sha256: str


class ArchivedLinkedRepositoryVerifier(ArchivedPublisherVerifier):
    def __init__(self, request, gateway, budget, associations, *args, **kwargs):
        super().__init__(request, gateway, budget, *args, **kwargs)
        if type(associations) is not tuple or not (1 <= len(associations) <= 4):
            raise ValueError("associations must be a nonempty tuple of length <=4")

        target_map = {}
        for assoc in associations:
            if type(assoc) is not RepositoryAssociation:
                raise ValueError("exact RepositoryAssociation type required")
            sc = assoc.source_candidate
            if type(sc) is not SourceCandidate:
                raise ValueError("exact SourceCandidate type required")
            if sc.company_id != request.company.company_id:
                raise ValueError("company_id mismatch")
            if type(sc.source_id) is not str or not sc.source_id.startswith("commoncrawl-warc:"):
                raise ValueError("source_id must start with commoncrawl-warc:")
            _validate_repository_url(assoc.repository_url)
            if type(assoc.html_sha256) is not str or not _HEX64.fullmatch(assoc.html_sha256):
                raise ValueError("invalid html_sha256")
            if (type(assoc.observed_at) is not datetime or assoc.observed_at.tzinfo is None
                    or assoc.observed_at.utcoffset() is None):
                raise ValueError("observed_at must be aware")
            if assoc.observed_at > request.as_of:
                raise ValueError("observed_at must be <= request.as_of")
            if assoc.repository_url in target_map:
                raise ValueError("duplicate target repository_url")

            fact, rejection = gateway.admit(sc)
            if rejection is not None or fact is None:
                raise ValueError("gateway refused bridge candidate admission")
            if type(fact) is not Fact:
                raise ValueError("exact Fact type required")
            if fact.proof_kind != "READABLE_ARCHIVE":
                raise ValueError("bridge fact proof_kind must be READABLE_ARCHIVE")
            if fact.availability_upper_bound != assoc.observed_at:
                raise ValueError("bridge fact availability_upper_bound mismatch")

            target_map[assoc.repository_url] = (assoc, fact.fact_id)

        self._associations = target_map
        self._active_target = None
        self.association_fingerprint=digest(json.dumps([
            dict(repository_url=url,bridge_fact_id=fid,html_sha256=assoc.html_sha256,
                 observed_at=assoc.observed_at.isoformat())
            for url,(assoc,fid) in sorted(target_map.items())],sort_keys=True))

    @serialized
    def link_hints(self):
        """Exact observed repository selectors, never verified target content."""
        self.call_budget.check()
        from urllib.parse import urlsplit
        return tuple(dict(subject_id=assoc.source_candidate.company_id,url=url,
            path=urlsplit(url).path,label='Historically linked repository; published context only',
            observed_at=assoc.observed_at.isoformat(),
            found_in_source_id=assoc.source_candidate.source_id,target_content_verified=False)
            for url,(assoc,_fid) in sorted(self._associations.items()))

    def accepts_url(self, url):
        return type(url) is str and url in self._associations

    @serialized
    def verify_discovered_url(self, task, url):
        self.call_budget.check()
        if not self.accepts_url(url):
            return None
        self._active_target = url
        try:
            return super().verify_discovered_url(task, url)
        finally:
            self._active_target = None

    def _binding_established(self, response, company_name, official_domain):
        target = self._active_target
        if not target:
            return False
        assoc, _bridge_fact_id = self._associations.get(target, (None, None))
        if assoc is None:
            return False

        try:
            values=[value for key,value in response.headers.items()
                    if type(key) is str and key.lower()=='memento-datetime']
            if len(values)!=1 or type(values[0]) is not str:return False
            served_capture=parsedate_to_datetime(values[0])
            if served_capture.tzinfo is None or served_capture.utcoffset() is None:return False
            served_capture=served_capture.astimezone(timezone.utc)
        except (AttributeError,ValueError,TypeError,OverflowError):
            return False

        if getattr(response, "status", None) != 200:
            return False

        try:
            expected_ts = served_capture.strftime("%Y%m%d%H%M%S")
        except Exception:
            return False
        expected_url = f"https://web.archive.org/web/{expected_ts}id_/{target}"
        if getattr(response, "url", None) != expected_url:
            return False

        if not (assoc.observed_at <= served_capture <= self.request.as_of):
            return False

        try:
            parser=_BindingParser();parser.feed(response.body.decode('utf-8',errors='strict'))
        except (UnicodeError,ValueError,TypeError,AttributeError):
            return False
        if parser.invalid_headline_nesting or not any(
                _contains_whole_phrase(' '.join(' '.join(block).split()),company_name)
                for block in parser.headline_blocks):
            return False

        return True

    def _register_publisher_context(self, company_id, base_candidate, capture, context):
        assoc, bridge_fact_id = None, None
        for a, fid in self._associations.values():
            if a.repository_url == self._active_target:
                assoc, bridge_fact_id = a, fid
                break
        if assoc is None:
            raise ValueError("no active association during registration")

        capture_time, timestamp, original_url = capture
        if original_url != assoc.repository_url or assoc.observed_at > capture_time or capture_time>self.request.as_of:
            raise ValueError("bridge observed_at must be <= capture datetime")

        room_floor = 80
        max_total = self.max_text_chars
        prefix = CONTEXT_PREFIX
        available = max_total - len(prefix)
        if available < room_floor:
            self.attempts.append(dict(status="REPOSITORY_CONTEXT_TEXT_CAP_TOO_SMALL"))
            return None
        truncated_context = context[:available]
        final_text = prefix + truncated_context
        if len(final_text) > max_total:
            final_text = final_text[:max_total]

        new_source_id = digest(
            base_candidate.source_id + "|linked-repository-v1|" + bridge_fact_id
        )

        content_sha256 = digest(final_text)

        record = VerifiedRecord(
            source_id=new_source_id,
            url=base_candidate.url,
            company_id=company_id,
            topic=TOPIC,
            content_sha256=content_sha256,
            availability_upper_bound=capture_time,
            proof_kind="READABLE_ARCHIVE",
            body_read=True,
            expected_capture=capture_time,
            served_capture=capture_time,
        )
        self.gateway.register_verified_record(record)

        for receipt in self.receipts:
            if receipt.get("source_id") == base_candidate.source_id:
                receipt["context_source_id"] = new_source_id
                receipt["context_text_sha256"] = content_sha256
                receipt["association_bridge_fact_id"] = bridge_fact_id
                receipt["association_observed_at"] = assoc.observed_at.isoformat()
                receipt["association_html_sha256"] = assoc.html_sha256
                receipt["identity_binding_policy"] = POLICY
                receipt["source_scope"] = "ASSOCIATED_REPOSITORY_CONTEXT_ONLY"
                receipt["ownership"] = "UNKNOWN"
                receipt["independent_adoption"] = "UNKNOWN"
                break

        return SourceCandidate(
            source_id=new_source_id,
            url=base_candidate.url,
            company_id=company_id,
            topic=TOPIC,
            text=final_text,
        )
