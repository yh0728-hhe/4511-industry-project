"""Narrow, passive authorization gate; does not infer consent or dispatch."""
import copy,hashlib
from pathlib import Path
from .automated_review_gate import BASE,inside
from .fresh_phase_gate import load,approved_fresh_phase
from .quality_dispatch_gate import canonical_sha,Ledger,Limits,count
from .prepare_quality_inputs import verify_prepared

PROPOSAL=BASE+'marr_complete_review_allocation_proposal_20261203.json'
APPROVAL=BASE+'marr_complete_review_allocation_authorization_20261203.json'
FREEZE=BASE+'marr_complete_review_execution_freeze_v3_20261203.json'
PARENT=BASE+'protocol_fresh_retest_v6.json'
PARENT_FREEZE=BASE+'protocol_fresh_retest_v6_freeze.json'


def execution_code_hashes(root):
    root=Path(root).resolve()
    paths=sorted((root/'src/closed_loop').glob('*.py'))+[root/'scripts/run_marr_complete_review_development_20261203.py']
    return {p.relative_to(root).as_posix():hashlib.sha256(p.read_bytes().replace(b'\r\n',b'\n')).hexdigest() for p in paths}


def approved_development_reallocation(root):
    root=Path(root).resolve()
    # Consent first: not even the old approved parent is consulted without it.
    if not inside(root,APPROVAL).is_file():raise PermissionError('EXPLICIT_SIX_CALL_REALLOCATION_APPROVAL_REQUIRED')
    approval=load(root,APPROVAL);proposal=load(root,PROPOSAL)
    keys={'status','proposal_sha256','destination','caps','allocation','user_approval_quote','source_user_message_id'}
    if type(approval) is not dict or set(approval)!=keys:raise PermissionError('REALLOCATION_APPROVAL_SCHEMA')
    if approval['status']!='EXPLICIT_USER_APPROVAL' or approval['proposal_sha256']!=canonical_sha(proposal) or approval['destination']!='EXISTING_CLAUDE_SUBSCRIPTION':raise PermissionError('REALLOCATION_APPROVAL_BINDING')
    if any(type(approval[k]) is not str or not approval[k].strip() for k in ('user_approval_quote','source_user_message_id')):raise PermissionError('REAL_ALLOCATION_REPLY_REQUIRED')
    for key,expected in (('caps',{'outer_CLI':72,'source_HTTP':20}),('allocation',{'pair':38,'evaluator':34,'retrieval':0})):
        value=approval[key]
        if type(value) is not dict or set(value)!=set(expected) or any(count(value[k])!=n for k,n in expected.items()):raise PermissionError('REALLOCATION_SCOPE_CHANGED')
    freeze=load(root,FREEZE)
    if freeze.get('status')!='FROZEN_CANDIDATE_NOT_EXECUTION_AUTHORIZATION' or freeze.get('proposal_sha256')!=canonical_sha(proposal) or freeze.get('code_sha256_lf')!=execution_code_hashes(root):raise ValueError('REALLOCATION_EXECUTION_CANDIDATE_CHANGED')
    protocol,old=approved_fresh_phase(root,PARENT,PARENT_FREEZE)
    if proposal['status']!='PROPOSED_NOT_AUTHORIZED_NOT_EXECUTABLE' or proposal['parent_protocol']!={'path':PARENT,'canonical_sha256':canonical_sha(protocol)}:raise ValueError('REALLOCATION_PARENT_CHANGED')
    if proposal['existing_allocation']!={'pair':44,'evaluator':28,'retrieval':0} or proposal['proposed_allocation']!=approval['allocation']:raise ValueError('REALLOCATION_DELTA_CHANGED')
    if proposal['existing_cumulative_caps']!=approval['caps'] or proposal['proposed_cumulative_caps']!=approval['caps']:raise ValueError('REALLOCATION_TOTAL_CAP_CHANGED')
    ceiling=proposal['new_run_ceiling']
    if set(ceiling)!={'outer_CLI','source_HTTP','per_CLI_seconds','global_seconds','concurrency','retries','fallback_models'}:raise ValueError('REALLOCATION_RUN_SCOPE_CHANGED')
    for key,n in {'outer_CLI':6,'source_HTTP':0,'per_CLI_seconds':60,'global_seconds':420,'concurrency':1}.items():
        if count(ceiling[key])!=n:raise ValueError('REALLOCATION_RUN_BOUND_CHANGED')
    if ceiling['retries'] is not False or ceiling['fallback_models'] is not False:raise ValueError('NO_RETRIES_OR_FALLBACK')
    expected_scope=dict(company_id='marr-labs',development_exposed=True,independent_holdout=False,original_saved_pair_unchanged=True,source_only_reference_phase_must_not_read_reports=True,report_arms=['single_analyst','committee'])
    if proposal['case_scope']!=expected_scope:raise ValueError('REALLOCATION_CASE_SCOPE_CHANGED')
    expected_rules=dict(historical_cutoff=protocol['historical_cutoff'],acceptance_sha256=canonical_sha(protocol['acceptance']),questions_sha256=canonical_sha(protocol['questions']),reference_requirements_sha256=canonical_sha(protocol['reference_requirements']),source_stop_policy=protocol['source_stop_policy'])
    if proposal['unchanged_rules']!=expected_rules:raise ValueError('REALLOCATION_ACCEPTANCE_CHANGED')
    checkpoint=proposal['checkpoint'];raw=old.path.read_bytes();size=count(checkpoint['bytes'])
    if size==0 or len(raw)<size or hashlib.sha256(raw[:size]).hexdigest()!=checkpoint['sha256']:raise ValueError('REALLOCATION_LEDGER_PREFIX_CHANGED')
    current=old.usage();prior=checkpoint['charged_usage']
    if current['total_cli']<prior['total_cli'] or current['http']<prior['http'] or any(current['by_kind'][k]<prior['by_kind'][k] for k in prior['by_kind']):raise ValueError('REALLOCATION_PRIOR_USAGE_MISSING')
    if old.path.relative_to(root).as_posix()!=checkpoint['path']:raise ValueError('REALLOCATION_LEDGER_PATH_CHANGED')
    resources=copy.deepcopy(protocol['resources'])
    resources['allocation_ceiling']=dict(held_out_fixed_evidence_pairs=38,evaluator_items_batched=34,managed_retrieval_discovery=0)
    ledger=Ledger(old.path,Limits(resources))
    if ledger.ready_problems() or ledger.usage()['unfinished']:raise ValueError('REALLOCATION_LEDGER_NOT_READY')
    if current['total_cli']+6>72 or current['by_kind']['evaluator']+6>34:raise ValueError('SIX_CALL_RESERVATION_NOT_AVAILABLE')
    inputs=proposal['inputs']
    if type(inputs) is not list or [r.get('arm') for r in inputs]!=['single_analyst','committee']:raise ValueError('REALLOCATION_EXACT_REPORT_ARMS_REQUIRED')
    prepared=[]
    for row in inputs:
        if set(row)!={'arm','path','sha256'}:raise ValueError('REALLOCATION_INPUT_BINDING_SCHEMA')
        path=inside(root,row['path'])
        if hashlib.sha256(path.read_bytes()).hexdigest()!=row['sha256']:raise ValueError('REALLOCATION_INPUT_CHANGED')
        receipt=load(root,row['path'])
        if receipt['company_id']!='marr-labs' or receipt['arm']!=row['arm']:raise ValueError('REALLOCATION_REPORT_IDENTITY_CHANGED')
        base=path.parent.relative_to(root).as_posix()
        verify_prepared(root,base,expected_manifest_sha256=row['sha256'])
        prepared.append(dict(arm=row['arm'],output=base,preparation_manifest_sha256=row['sha256']))
    return dict(proposal=proposal,protocol=protocol,prepared=prepared,ledger=ledger,freeze_sha256=canonical_sha(freeze),authorization_sha256=canonical_sha(approval),authorization_is_local_declaration_not_authentication=True)
