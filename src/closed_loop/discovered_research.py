"""Research provider over independently re-verified managed-discovery leads.

A managed web-discovery agent only returns *unverified leads* (URLs it saw
in a search result). Nothing from that agent -- its summary text, any date
hint, its own status string -- is ever treated as evidence. Primary website
leads use exact-domain/CDX/Memento replay verification. Optional same-budget
publisher verification establishes a historical headline/link association,
not editorial independence or claim truth. Optional package verification
uses authenticated registry metadata and digest-bound artifact documentation,
not the lead page or current registry summary. Every returned candidate is
independently admitted again by the same historical gateway before runtime use.
"""
import json
from pathlib import Path
from urllib.parse import urlsplit

from .contracts import digest, ResearchRequest, Fact
from .source_hints import validate_source_hints
from .guards import BudgetStopped
from .web_discovery import DiscoveryResult
from .commoncrawl_index import _COLLECTION

_ACCEPTED_STATUSES = ('HELD_FOR_VERIFICATION', 'NO_LEADS')


class DiscoveredResearchProvider:
    """Discover unverified leads, then independently re-verify each one.

    ``discovery_factory(task)`` must return a ``ManagedWebDiscoveryAgent``
    sharing this provider's ``request``/``budget`` with its own exclusive
    output directory; it may be a test double. ``archive_provider`` must
    share this provider's ``request``/``gateway``/``budget``.
    """
    controls_historical_navigation = True

    def __init__(self, request, gateway, budget, discovery_factory, archive_provider, *, max_sources=3, publisher_verifier=None, package_verifier=None, commoncrawl_verifier=None, initial_hint_source=None, repository_verifier=None, seed_official_root=False):
        if gateway.request != request or budget.bound_request != request:
            raise ValueError('request/gateway/budget contexts must match')
        if (archive_provider.request != request or archive_provider.gateway is not gateway
                or archive_provider.call_budget is not budget):
            raise ValueError('archive provider must share request/gateway/budget')
        if publisher_verifier is not None and (publisher_verifier.request != request or
                publisher_verifier.gateway is not gateway or publisher_verifier.call_budget is not budget or
                publisher_verifier.domain_anchors.get(request.company.company_id) !=
                    archive_provider.domain_anchors.get(request.company.company_id)):
            raise ValueError('publisher verifier must share request/gateway/budget/company anchor')
        self.publisher_verifier=publisher_verifier
        if package_verifier is not None and (package_verifier.request is not request or
                package_verifier.gateway is not gateway or package_verifier.call_budget is not budget or
                package_verifier.domain_anchors.get(request.company.company_id) != request.company.domain or
                not callable(getattr(package_verifier,'accepts_url',None))):
            raise ValueError('package verifier must share request/gateway/budget/company anchor')
        self.package_verifier=package_verifier
        if commoncrawl_verifier is not None and (
                commoncrawl_verifier.request is not request or commoncrawl_verifier.gateway is not gateway or
                commoncrawl_verifier.call_budget is not budget or
                commoncrawl_verifier.domain_anchors.get(request.company.company_id)!=request.company.domain or
                not callable(getattr(commoncrawl_verifier,'accepts_url',None)) or
                not callable(getattr(commoncrawl_verifier,'verify_discovered_url',None)) or
                type(getattr(commoncrawl_verifier,'collection',None)) is not str or
                _COLLECTION.fullmatch(commoncrawl_verifier.collection) is None):
            raise ValueError('Common Crawl verifier must share request/gateway/budget/company anchor and explicit collection')
        if repository_verifier is not None and (
                repository_verifier.request is not request or repository_verifier.gateway is not gateway or
                repository_verifier.call_budget is not budget or
                repository_verifier.domain_anchors.get(request.company.company_id)!=request.company.domain or
                not callable(getattr(repository_verifier,'accepts_url',None)) or
                type(getattr(repository_verifier,'association_fingerprint',None)) is not str):
            raise ValueError('repository verifier must share contexts and explicit association')
        self.repository_verifier=repository_verifier
        # Internal trusted-loader handoff only, never a model/config supplied hint list.
        # Validation binds schema to the admitted source; it does not authenticate callers.
        self._initial_link_hints=()
        if initial_hint_source is not None:
            if type(initial_hint_source) is not tuple or len(initial_hint_source)!=2:
                raise ValueError('initial hint source must contain candidate and computed hints')
            source,hints=initial_hint_source
            fact,rejection=gateway.admit(source)
            if not isinstance(fact,Fact) or rejection is not None:
                raise ValueError('initial hint source must already be admitted')
            self._initial_link_hints=validate_source_hints(hints,company_id=request.company.company_id,
                domain=request.company.domain,source_id=fact.source_id,
                observed_at=fact.availability_upper_bound)
        self.commoncrawl_verifier=commoncrawl_verifier
        if discovery_factory is None or not callable(discovery_factory):
            raise ValueError('explicit discovery agent factory required')
        if type(max_sources) is not int or not 1 <= max_sources <= 5:
            raise ValueError('max_sources must be an integer from 1 to 5')
        self.request = request
        self.gateway = gateway
        self.call_budget = budget
        self.discovery_factory = discovery_factory
        self.archive_provider = archive_provider
        self.max_sources = max_sources
        if type(seed_official_root) is not bool:
            raise ValueError('seed_official_root must be a bool')
        # Opt-in (default False keeps the frozen behaviour byte-for-byte in effect):
        # try the declared official homepage through the first-party exact-anchor
        # verifier once per run, and do not spend verification slots re-checking a
        # URL already attempted in an earlier discovery pass.
        self.seed_official_root = seed_official_root
        self._official_root_tried = set()
        self._attempted_urls = set()
        self.trace = []

    @property
    def cache_namespace(self):
        # Deterministic fingerprint: component code + domain anchors + config.
        # Never the factory's own repr, which is not stable across test doubles.
        fingerprint = dict(component='DiscoveredResearchProvider-v1',
            domain_anchors=dict(sorted(self.archive_provider.domain_anchors.items())),
            initial_link_hints=self._initial_link_hints,
            max_sources=self.max_sources,seed_official_root=self.seed_official_root,publisher_enabled=self.publisher_verifier is not None,
            yc_profile_context_enabled=bool(self.publisher_verifier and getattr(self.publisher_verifier,'enable_yc_profiles',False)),
            package_enabled=self.package_verifier is not None,
            repository_association_fingerprint=(self.repository_verifier.association_fingerprint if self.repository_verifier else None),
            commoncrawl_enabled=self.commoncrawl_verifier is not None,
            commoncrawl_collection=self.commoncrawl_verifier.collection if self.commoncrawl_verifier else None,
            component_code={name:digest(Path(__file__).with_name(name).read_text(encoding='utf-8'))
                for name in ('discovered_research.py','web_discovery.py','source_process_errors.py','archive_process.py','archive_worker.py','archive_transport.py','archived_publisher.py','yc_profile_context.py','discovered_package.py','package_registry.py','package_source.py','npm_source.py','npm_names.py','registry_process.py','registry_worker.py','archived_repository.py','source_hints.py','historical_links.py','commoncrawl_website.py','commoncrawl_index.py','commoncrawl_record.py','commoncrawl_request.py','commoncrawl_transport.py','commoncrawl_worker.py')})
        return digest(json.dumps(fingerprint, sort_keys=True, separators=(',', ':')))

    def link_hints(self):
        if self._initial_link_hints:self.call_budget.check()
        hints=[dict(h) for h in self._initial_link_hints]
        hints.extend(self.archive_provider.link_hints())
        if self.publisher_verifier is not None:
            hints.extend(self.publisher_verifier.link_hints())
        if self.commoncrawl_verifier is not None:
            hints.extend(self.commoncrawl_verifier.link_hints())
        if self.repository_verifier is not None:
            hints.extend(self.repository_verifier.link_hints())
        unique={}
        for hint in hints:
            unique[(hint['subject_id'],hint['path'],hint['found_in_source_id'],hint['url'])]=hint
        return tuple(unique.values())[:16]

    def _search_archived_path(self, task, subject):
        # An already-observed historical path is re-verified via the trusted
        # archive provider directly; no managed discovery/model dispatch for this route.
        path_hash = digest(task.source_path)
        self.trace.append(dict(event='DISCOVERED_RESEARCH_ARCHIVE_PATH', path_sha256=path_hash))
        try:
            repository_hint=next((h for h in (self.repository_verifier.link_hints() if self.repository_verifier else ())
                if h['subject_id']==subject and h['path']==task.source_path),None)
            if repository_hint is not None:
                urls={h['url'] for h in self.link_hints()
                      if h['subject_id']==subject and h['path']==task.source_path}
                if len(urls)!=1:
                    self.trace.append(dict(event='DISCOVERED_PATH_HELD',path_sha256=path_hash,
                                           reason='AMBIGUOUS_OBSERVED_SOURCE_PATH'))
                    return ()
                candidate=self.repository_verifier.verify_discovered_url(task,repository_hint['url'])
                if candidate is None:return ()
                fact,rejection=self.gateway.admit(candidate,task.subject_id)
                if fact is None:
                    self.trace.append(dict(event='DISCOVERED_SOURCE_HELD',path_sha256=path_hash,
                                           source_id=candidate.source_id,**rejection))
                    return ()
                self.trace.append(dict(event='DISCOVERED_SOURCE_VERIFIED',path_sha256=path_hash,
                                       source_id=candidate.source_id))
                return (candidate,)
            own_paths={h['path'] for h in self.archive_provider.link_hints() if h['subject_id']==subject}
            external_hints=[dict(h) for h in self._initial_link_hints]
            external_hints.extend(self.publisher_verifier.link_hints() if self.publisher_verifier else ())
            if self.commoncrawl_verifier is not None:
                external_hints.extend(self.commoncrawl_verifier.link_hints())
            publisher_hint=next((h for h in external_hints
                if h['subject_id']==subject and h['path']==task.source_path),None)
            if publisher_hint is not None and task.source_path not in own_paths:
                candidate=self.archive_provider.verify_discovered_url(task,publisher_hint['url'])
                candidates=(candidate,) if candidate is not None else ()
            else:
                candidates = self.archive_provider.search(task)
        except BudgetStopped as exc:
            self.call_budget.stop(str(exc))
            self.trace.append(dict(event='DISCOVERED_RESEARCH_STOP', reason=self.call_budget.stop_reason))
            root = self.archive_provider._root_candidates.get(subject)
            candidates = (root,) if root else ()
        found = []
        for candidate in candidates:
            fact, rejection = self.gateway.admit(candidate, task.subject_id)
            if fact is None:
                self.trace.append(dict(event='DISCOVERED_SOURCE_HELD', path_sha256=path_hash,
                    source_id=candidate.source_id, **rejection))
                continue
            self.trace.append(dict(event='DISCOVERED_SOURCE_VERIFIED', path_sha256=path_hash,
                source_id=candidate.source_id))
            found.append(candidate)
        return tuple(found)

    def _verify_primary_url(self, task, url):
        before=len(self.archive_provider.attempts)
        candidate=self.archive_provider.verify_discovered_url(task,url)
        if candidate is not None or self.commoncrawl_verifier is None:return candidate
        # Never change channels after access restrictions, quota or a stopped budget.
        self.call_budget.check()
        statuses=[row.get('status') for row in self.archive_provider.attempts[before:]]
        if (not statuses or statuses[-1]!='NO_ELIGIBLE_RETURNED_CAPTURE' or
                any(status not in ('HTTP_200','NO_ELIGIBLE_RETURNED_CAPTURE') for status in statuses)):
            self.trace.append(dict(event='COMMONCRAWL_ROUTE_NOT_USED',url_sha256=digest(url),reason='PRIMARY_RESULT_NOT_EMPTY_CAPTURE'))
            return None
        if not self.commoncrawl_verifier.accepts_url(url):
            self.trace.append(dict(event='COMMONCRAWL_ROUTE_NOT_USED',url_sha256=digest(url),reason='EXACT_ANCHORED_HOMEPAGE_REQUIRED'))
            return None
        self.trace.append(dict(event='COMMONCRAWL_ROUTE_STARTED',url_sha256=digest(url),collection=self.commoncrawl_verifier.collection))
        return self.commoncrawl_verifier.verify_discovered_url(task,url)

    def search(self, task):
        if not isinstance(task,ResearchRequest) or task.company_id != self.request.company.company_id:
            raise ValueError('research task must match run company')
        self.call_budget.check()
        subject = task.subject_id or task.company_id
        domain = self.archive_provider.domain_anchors.get(subject)
        if domain is None:
            self.trace.append(dict(event='DISCOVERED_RESEARCH_STOP', reason='SUBJECT_DOMAIN_UNRESOLVED'))
            return ()
        if task.source_path is not None:
            return self._search_archived_path(task, subject)
        agent = self.discovery_factory(task)
        if agent.request is not self.request or agent.call_budget is not self.call_budget:
            raise ValueError('discovery agent must share request/call_budget with this provider')
        try:
            result = agent.discover(task)
        except BudgetStopped as exc:
            self.call_budget.stop(str(exc))
            self.trace.append(dict(event='DISCOVERED_RESEARCH_STOP', reason=str(exc)))
            return ()
        if (not isinstance(result, DiscoveryResult) or result.verified is not False or
                type(result.admitted_fact_count) is not int or result.admitted_fact_count != 0 or
                result.status not in _ACCEPTED_STATUSES or result.historical_availability != 'UNVERIFIED' or
                type(result.observed_websearch_count) is not int or result.observed_websearch_count != 1 or
                not isinstance(result.source_urls,tuple) or len(result.source_urls)>5 or
                not all(isinstance(u,str) and u for u in result.source_urls) or
                len(set(result.source_urls))!=len(result.source_urls) or
                (result.status=='NO_LEADS' and bool(result.source_urls))):
            self.call_budget.stop('MALFORMED_DISCOVERY_RESULT')
            self.trace.append(dict(event='DISCOVERED_RESEARCH_STOP', reason='MALFORMED_DISCOVERY_RESULT'))
            raise BudgetStopped(self.call_budget.stop_reason)
        self.trace.append(dict(event='DISCOVERY_COMPLETE', status=result.status,
            lead_count=len(result.source_urls)))
        seeded=()
        if self.seed_official_root and subject not in self._official_root_tried:
            self._official_root_tried.add(subject)
            root_url='https://'+domain+'/'
            if root_url not in result.source_urls:
                seeded=(root_url,)
                self.trace.append(dict(event='OFFICIAL_ROOT_SEEDED',url_sha256=digest(root_url)))
        if (result.status == 'NO_LEADS' or not result.source_urls) and not seeded:
            return ()
        found = []
        attempted = 0
        def host_of(url):
            try:return urlsplit(url).hostname
            except ValueError:return None
        ordered=list(seeded)+sorted(result.source_urls,key=lambda u:host_of(u)!=domain)
        for url in ordered:
            if self.seed_official_root:
                if url in self._attempted_urls:
                    self.trace.append(dict(event='DISCOVERED_URL_ALREADY_ATTEMPTED',url_sha256=digest(url)))
                    continue
            try:
                self.call_budget.check()
            except BudgetStopped as exc:
                self.call_budget.stop(str(exc))
                self.trace.append(dict(event='DISCOVERED_RESEARCH_STOP', reason=str(exc)))
                break
            url_hash = digest(url)
            try:
                host = urlsplit(url).hostname
            except ValueError:
                host = None
            package_supported=(self.package_verifier is not None and
                subject==self.request.company.company_id and self.package_verifier.accepts_url(url))
            repository_supported=(self.repository_verifier is not None and
                subject==self.request.company.company_id and self.repository_verifier.accepts_url(url))
            if host != domain and self.publisher_verifier is None and not package_supported and not repository_supported:
                self.trace.append(dict(event='DISCOVERED_URL_HELD',url_sha256=url_hash,
                    reason='INDEPENDENT_PUBLISHER_OR_IDENTITY_VERIFIER_REQUIRED'))
                continue
            if attempted >= self.max_sources:
                self.trace.append(dict(event='DISCOVERED_URL_HELD',url_sha256=url_hash,
                    reason='SOURCE_VERIFICATION_CAP'))
                continue
            attempted += 1
            if self.seed_official_root:
                self._attempted_urls.add(url)
            try:
                verifier=(self.archive_provider if host==domain else
                    self.package_verifier if package_supported else
                    self.repository_verifier if repository_supported else self.publisher_verifier)
                candidate = (self._verify_primary_url(task,url) if verifier is self.archive_provider
                    else verifier.verify_discovered_url(task,url))
            except BudgetStopped as exc:
                self.call_budget.stop(str(exc))
                self.trace.append(dict(event='DISCOVERED_RESEARCH_STOP', reason=self.call_budget.stop_reason))
                break
            if candidate is None:
                self.trace.append(dict(event='DISCOVERED_URL_HELD', url_sha256=url_hash))
                continue
            fact, rejection = self.gateway.admit(candidate, task.subject_id)
            if fact is None:
                self.trace.append(dict(event='DISCOVERED_SOURCE_HELD', url_sha256=url_hash,
                    source_id=candidate.source_id, **rejection))
                continue
            self.trace.append(dict(event='DISCOVERED_SOURCE_VERIFIED', url_sha256=url_hash,
                source_id=candidate.source_id))
            found.append(candidate)
        return tuple(found)
