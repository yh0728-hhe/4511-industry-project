"""Explicit trusted local profile replay before model construction; never a network fallback."""
from dataclasses import replace
import hashlib,json
from pathlib import Path
from .sealed_profile_config import validate_sealed_profile_config
from .sealed_archive_replay import SealedArchiveReplayClient
from .archived_publisher import ArchivedPublisherVerifier,YC_PROFILE_TOPIC
from .contracts import ResearchRequest,digest
from .guards import CallBudget,TemporalGateway,VerifiedRecord

def load_sealed_profile_bundle(*,request,manifest_path,trusted_manifest_sha256,original_url):
    return _load_profile_bundle(request=request,manifest_path=manifest_path,
        trusted_manifest_sha256=trusted_manifest_sha256,original_url=original_url,
        verifier_type=ArchivedPublisherVerifier,expected_topic=YC_PROFILE_TOPIC)


def _load_profile_bundle(*,request,manifest_path,trusted_manifest_sha256,original_url,verifier_type,expected_topic):
    """Internal verifier chosen by trusted code, never input or manifest fields."""
    config=validate_sealed_profile_config(dict(manifest_path=manifest_path,
        trusted_manifest_sha256=trusted_manifest_sha256,original_url=original_url))
    path=Path(config['manifest_path'])
    if path.is_symlink():raise ValueError('SEALED_PROFILE_SYMLINK')
    path=path.resolve(strict=True)
    with path.open('rb') as stream:raw=stream.read(65537)
    if len(raw)>65536 or hashlib.sha256(raw).hexdigest()!=trusted_manifest_sha256:
        raise ValueError('SEALED_PROFILE_MANIFEST_CHANGED')
    # The existing replay client performs strict duplicate/nonfinite/schema/path
    # validation and rechecks body hashes on every read. Limit this route to two
    # local responses, not an arbitrary archive catalogue.
    manifest=json.loads(raw.decode('utf-8'))
    if type(manifest) is not dict or type(manifest.get('responses')) is not list or len(manifest['responses'])!=2:
        raise ValueError('SEALED_PROFILE_TWO_RESPONSES_REQUIRED')
    client=SealedArchiveReplayClient(path,trusted_manifest_sha256=trusted_manifest_sha256,max_gets=2)
    local_request=replace(request,max_model_calls=0,max_search_calls=2)
    budget=CallBudget(local_request);gateway=TemporalGateway(local_request,[])
    provider=verifier_type(local_request,gateway,budget,client=client,max_requests=2,
        max_body_bytes=524288,enable_yc_profiles=True)
    candidate=provider.verify_discovered_url(ResearchRequest('product','Read trusted historical profile',request.company.company_id),original_url)
    if candidate is None or candidate.topic!=expected_topic:raise ValueError('SEALED_PROFILE_CONTEXT_NOT_ADMITTED')
    fact,error=gateway.admit(candidate)
    if error is not None or fact is None:raise ValueError('SEALED_PROFILE_GATE_REJECTED')
    when=fact.availability_upper_bound
    record=VerifiedRecord(candidate.source_id,candidate.url,candidate.company_id,candidate.topic,
        digest(candidate.text),when,'READABLE_ARCHIVE',True,when,when)
    receipt=dict(input_manifest_sha256=trusted_manifest_sha256,
        bundle_input_sha256={'manifest':trusted_manifest_sha256},source_id=candidate.source_id,
        fact_id=fact.fact_id,context_sha256=fact.content_sha256,availability_upper_bound=when.isoformat(),
        observed_link_hints=[],local_replay_gets=client._count,source_http=0,model_calls=0,
        transport_independently_authenticated=False,claim_truth='UNKNOWN',legal_ownership='UNKNOWN',
        source_receipts=provider.receipts)
    return candidate,record,receipt
