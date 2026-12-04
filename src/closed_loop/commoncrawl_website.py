"""Subordinate Common Crawl website verifier: re-verify one discovered URL only.

This module performs no search, no navigation and no model dispatch. It is a
single-use adjunct consulted by an existing DiscoveredResearchProvider to
confirm that one already-discovered homepage URL can be matched against a
strict-subset archived capture. It never fabricates billing/availability
proof, never persists a ledger and never follows links or aliases.
"""
import math
import threading

from .archive_transport import RetrievalFailed, serialized
from .commoncrawl_index import parse_commoncrawl_index, _homepage
from .commoncrawl_record import verify_commoncrawl_record
from .commoncrawl_request import build_index_request
from .contracts import Fact, ResearchRequest
from .guards import BudgetStopped


class CommonCrawlWebsiteVerifier:
    """Verify one Common Crawl capture for one already-discovered homepage URL."""

    def __init__(self, request, gateway, budget, client, *, collection,
                 max_requests=2, per_request_timeout=10):
        if gateway.request is not request:
            raise ValueError('GATEWAY_REQUEST_MISMATCH')
        if budget.bound_request is not request:
            raise ValueError('BUDGET_REQUEST_MISMATCH')
        if not callable(getattr(client, 'fetch_index', None)) or not callable(
                getattr(client, 'fetch_record', None)):
            raise ValueError('CLIENT_MUST_EXPOSE_FETCH_INDEX_AND_FETCH_RECORD')
        if type(max_requests) is not int or not 1 <= max_requests <= 12:
            raise ValueError('MAX_REQUESTS_OUT_OF_RANGE')
        if (type(per_request_timeout) not in (int, float) or
                isinstance(per_request_timeout, bool) or
                not 0 < per_request_timeout <= 60 or
                not math.isfinite(per_request_timeout)):
            raise ValueError('INVALID_PER_REQUEST_TIMEOUT')
        homepage = 'https://' + request.company.domain + '/'
        build_index_request(homepage, collection)
        self.request = request
        self.gateway = gateway
        self.call_budget = budget
        self.domain_anchors = {request.company.company_id: request.company.domain}
        self.collection = collection
        self._client = client
        self._max_requests = max_requests
        self._per_request_timeout = per_request_timeout
        self.attempts = []
        self.receipts = []
        self.holds = []
        self._links = {}
        self._cache = {}
        self._lock = threading.RLock()
        self._source_requests = 0

    @serialized
    def link_hints(self):
        """Observed paths from admitted WARC only; no target content verified."""
        self._check()
        return tuple(dict(item) for _,item in sorted(self._links.items()))[:16]

    def accepts_url(self, url):
        """Pure syntactic check: exact root homepage of the bound domain only."""
        try:
            canonical = _homepage(url)
        except ValueError:
            return False
        try:
            from urllib.parse import urlsplit
            host = urlsplit(canonical).hostname
        except ValueError:
            return False
        return host == self.request.company.domain

    @serialized
    def verify_discovered_url(self, task, url):
        """Re-verify one already-discovered URL for the matching research task."""
        with self._lock:
            if type(task) is not ResearchRequest:
                raise ValueError('TASK_TYPE_MISMATCH')
            if task.company_id != self.request.company.company_id:
                raise ValueError('TASK_COMPANY_MISMATCH')
            subject = task.subject_id or task.company_id
            if subject != self.request.company.company_id:
                raise ValueError('TASK_SUBJECT_MISMATCH')
            if not self.accepts_url(url):
                return None
            canonical = _homepage(url)
            self._check()
            if canonical in self._cache:
                return self._cache[canonical]
            try:
                candidate = self._do_verify(canonical)
            except BudgetStopped:
                raise
            self._cache[canonical] = candidate
            return candidate

    def _clamped_timeout(self):
        timeout = self._per_request_timeout
        remaining = self.call_budget.remaining_seconds()
        if remaining < timeout:
            timeout = remaining
        return timeout

    def _check(self):
        try:
            self.call_budget.check()
        except BudgetStopped as exc:
            self.call_budget.stop(str(exc))
            raise

    def _fetch(self, kind, *args):
        self._check()
        if self._source_requests >= self._max_requests:
            self.call_budget.stop('COMMONCRAWL_REQUEST_CAP')
            raise BudgetStopped('COMMONCRAWL_REQUEST_CAP')
        try:
            with self.call_budget.reserve('search'):
                self._source_requests += 1
                attempt = dict(kind=kind, event='dispatched')
                self.attempts.append(attempt)
                timeout = self._clamped_timeout()
                try:
                    method = (self._client.fetch_index if kind == 'index'
                              else self._client.fetch_record)
                    response = method(args[0], self.collection, timeout=timeout,
                                      check_deadline=self._check)
                    self._check()
                except BudgetStopped:
                    attempt['event'] = 'stopped'
                    raise
                except RetrievalFailed:
                    attempt['event'] = 'retrieval_failed'
                    raise
                attempt['event'] = 'completed'
                attempt['status'] = response.status
                return response
        except BudgetStopped as exc:
            self.call_budget.stop(str(exc))
            raise

    def _hold(self, stage, reason):
        # Fixed codes only: no exception messages, raw content or absence claims.
        self.holds.append(dict(stage=stage,reason=reason,availability='UNKNOWN',
                               archive_absence_proven=False))
        return None

    def _do_verify(self, canonical):
        try:
            index_response = self._fetch('index', canonical)
        except RetrievalFailed:
            return self._hold('index','RETRIEVAL_FAILED')
        if index_response.status in (403, 429):
            self.call_budget.stop('COMMONCRAWL_INDEX_BLOCKED')
            raise BudgetStopped('COMMONCRAWL_INDEX_BLOCKED')
        if index_response.status != 200:
            return self._hold('index','HTTP_STATUS_NOT_200')
        try:
            scan = parse_commoncrawl_index(
                index_response.body, requested_url=canonical,
                as_of=self.request.as_of, collection=self.collection)
        except ValueError:
            return self._hold('index','INVALID_INDEX')
        if not scan.pointers:
            return self._hold('index','NO_ELIGIBLE_RETURNED_POINTER')
        pointer = scan.pointers[0]
        try:
            record_response = self._fetch('record', pointer)
        except RetrievalFailed:
            return self._hold('record','RETRIEVAL_FAILED')
        if record_response.status in (403, 429):
            self.call_budget.stop('COMMONCRAWL_RECORD_BLOCKED')
            raise BudgetStopped('COMMONCRAWL_RECORD_BLOCKED')
        if record_response.status != 206:
            return self._hold('record','HTTP_STATUS_NOT_206')
        try:
            candidate, record, receipt = verify_commoncrawl_record(
                pointer, record_response, request=self.request, collection=self.collection)
        except ValueError:
            return self._hold('record','INVALID_RECORD')
        self._check()
        self.gateway.register_verified_record(record)
        admitted = self.gateway.admit(candidate)
        if (type(admitted) is not tuple or len(admitted) != 2 or
                not isinstance(admitted[0], Fact) or admitted[1] is not None):
            return self._hold('gateway','NOT_ADMITTED')
        for hint in receipt['observed_link_hints']:
            self._links[(hint['subject_id'],hint['path'],hint['found_in_source_id'])] = dict(hint)
        self.receipts.append(receipt)
        return candidate
