"""Passive gate for a prospectively approved fresh-company evaluation phase.

Never records consent, changes an old protocol, reserves a call, runs a model or
reads a report. An operator's local approval declaration is not authentication;
the real user reply and host approval remain required before external action.
"""
import json
from pathlib import Path
from .automated_review_gate import BASE,inside
from .quality_dispatch_gate import canonical_sha,Ledger,Limits,count,LedgerError
from .revision_campaign import verify_progress_checkpoint

PROPOSAL=BASE+'fresh_retest_phase_budget_proposal_20261202.json'
ROSTER=BASE+'fresh_retest_case_manifest_20261202.json'
AUTHORIZATION=BASE+'fresh_retest_phase_authorization.json'

def load(root,relative):
    def pairs(items):
        out={}
        for key,value in items:
            if key in out:raise ValueError('DUPLICATE_GATE_KEY')
            out[key]=value
        return out
    path=inside(root,relative)
    with path.open('rb') as stream:raw=stream.read(1000001)
    if len(raw)>1000000:raise ValueError('GATE_FILE_TOO_LARGE')
    return json.loads(raw.decode('utf-8'),object_pairs_hook=pairs,
        parse_constant=lambda _:(_ for _ in ()).throw(ValueError('NONFINITE_GATE_VALUE')))

def approved_fresh_phase(root,protocol_path,freeze_path):
    root=Path(root).resolve()
    # Do this first: a proposal, resume message or CLI startup flag is not consent.
    if not inside(root,AUTHORIZATION).is_file():raise PermissionError('EXPLICIT_FRESH_PHASE_APPROVAL_REQUIRED')
    approval=load(root,AUTHORIZATION);proposal=load(root,PROPOSAL);roster=load(root,ROSTER)
    required={'status','proposal_sha256','case_manifest_sha256','destination','caps','allow_new_report_crosscheck',
              'exclude_legacy_reports','exclude_source_code_Y_credentials','user_approval_quote','source_user_message_id'}
    if type(approval) is not dict or set(approval)!=required:raise PermissionError('FRESH_APPROVAL_SCHEMA')
    if approval['status']!='EXPLICIT_USER_APPROVAL' or approval['destination']!='EXISTING_CLAUDE_SUBSCRIPTION':raise PermissionError('FRESH_APPROVAL_SCOPE')
    if approval['proposal_sha256']!=canonical_sha(proposal) or approval['case_manifest_sha256']!=canonical_sha(roster):raise PermissionError('FRESH_APPROVAL_BINDING')
    for field in ('allow_new_report_crosscheck','exclude_legacy_reports','exclude_source_code_Y_credentials'):
        if approval[field] is not True:raise PermissionError('FRESH_TRANSFER_SCOPE_NOT_APPROVED')
    for field in ('user_approval_quote','source_user_message_id'):
        if type(approval[field]) is not str or not approval[field].strip():raise PermissionError('REAL_USER_REPLY_RECORD_REQUIRED')
    caps=proposal['proposed_cumulative_caps']
    if type(approval['caps']) is not dict or set(approval['caps'])!={'outer_CLI','source_HTTP'}:raise PermissionError('FRESH_APPROVAL_CAP_SCHEMA')
    for key in caps:
        if count(approval['caps'][key],'APPROVED_CAP')!=count(caps[key],'PROPOSED_CAP'):raise PermissionError('FRESH_APPROVAL_CAP_MISMATCH')
    protocol=load(root,protocol_path);freeze=load(root,freeze_path)
    if freeze['protocol_id']!=protocol['protocol_id'] or canonical_sha(protocol)!=freeze['canonical_sha256']:raise ValueError('FRESH_PROTOCOL_FREEZE_CHANGED')
    if protocol['proposal_sha256']!=canonical_sha(proposal) or protocol['case_manifest_sha256']!=canonical_sha(roster):raise ValueError('FRESH_PHASE_SCOPE_CHANGED')
    if [row['company_ref'] for row in roster['cases']]!=['marr-labs','drymerge']:raise ValueError('FRESH_ROSTER_CHANGED')
    # Follow immutable parent hashes, without applying an obsolete48-call cap
    # to later calls that a new real approval may prospectively permit.
    reference=protocol['parent_protocol'];seen=set()
    if reference['path']!=BASE+'protocol_public_nli_v5.json':raise ValueError('FRESH_PARENT_NOT_CURRENT_PHASE')
    parent_freeze=load(root,BASE+'protocol_public_nli_v5_freeze.json')
    if reference['canonical_sha256']!=parent_freeze['canonical_sha256']:raise ValueError('FRESH_PARENT_FREEZE_CHANGED')
    for _ in range(8):
        path=reference['path']
        if path in seen:raise ValueError('PARENT_CYCLE')
        seen.add(path);parent=load(root,path)
        if canonical_sha(parent)!=reference['canonical_sha256']:raise ValueError('FRESH_PARENT_CHANGED')
        if path==BASE+'protocol.json':break
        reference=parent['parent_protocol']
    else:raise ValueError('PARENT_CHAIN_TOO_LONG')
    original=load(root,BASE+'protocol.json');original_freeze=load(root,BASE+'protocol_freeze.json')
    if canonical_sha(original)!=original_freeze['canonical_sha256'] or BASE+'protocol.json' not in seen:raise ValueError('ORIGINAL_PROTOCOL_CHANGED')
    automated=load(root,BASE+'protocol_automated_v2.json');automated_freeze=load(root,BASE+'protocol_automated_v2_freeze.json')
    if canonical_sha(automated)!=automated_freeze['canonical_sha256']:raise ValueError('ORIGINAL_AUTOMATED_CRITERIA_CHANGED')
    if protocol['historical_cutoff']!=automated['historical_cutoff']:raise ValueError('HISTORICAL_CUTOFF_CHANGED')
    if protocol['acceptance']!=automated['acceptance']:raise ValueError('FRESH_ACCEPTANCE_LOOSENED_OR_CHANGED')
    if protocol['metrics']!=automated['metrics'] or protocol['questions']!=automated['questions'] or protocol['reference_requirements']!=automated['cases']['reference_requirements']:
        raise ValueError('FRESH_METRICS_OR_REFERENCE_SCOPE_CHANGED')
    if canonical_sha(load(root,BASE+'case_manifest.json'))!=freeze['original_case_manifest_sha256']:raise ValueError('ORIGINAL_CASE_MANIFEST_CHANGED')
    resources=protocol['resources'];limits=Limits(resources)
    if limits.total!=caps['outer_CLI'] or limits.http!=caps['source_HTTP']:raise ValueError('FRESH_CAP_NOT_APPROVED')
    if limits.alloc!={'pair':44,'evaluator':28,'retrieval':0} or limits.per_pair!=16:raise ValueError('FRESH_ALLOCATION_CHANGED')
    for field,expected in (('global_concurrency',1),('per_cli_timeout_seconds',60)):
        if count(resources[field],'RESOURCE_BOUND')!=expected:raise ValueError('FRESH_RESOURCE_BOUND_CHANGED')
    if resources['retries'] is not False or resources['fallback_models'] is not False or resources['cap_reset_on_restart'] is not False:raise ValueError('FRESH_RETRY_RESET_NOT_ALLOWED')
    binding=protocol['required_progress_checkpoint'];checkpoint=load(root,binding['path'])
    ledger=Ledger(inside(root,checkpoint['ledger_relative_path']),limits)
    verify_progress_checkpoint(root,ledger,dict(path=BASE+'shared_budget_progress_20261202_public_nli.json',canonical_sha256='6963e62b76ef765aba28008ce53ee1b59c2269e943e66f6ebd5ad314d2b920e0'))
    verify_progress_checkpoint(root,ledger,binding)
    problems=ledger.ready_problems();usage=ledger.usage()
    if problems or usage['unfinished']:raise LedgerError('FRESH_LEDGER_NOT_READY')
    return protocol,ledger
