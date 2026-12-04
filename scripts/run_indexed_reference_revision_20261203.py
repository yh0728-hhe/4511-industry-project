"""One new material quote-transport revision, within the approved6slot amendment.

Not a retry of the sealed free-text reference. Max4additional charged calls,
source-only indexed reference+audit,then preselected baseline review+audit.
"""
import copy,hashlib,json,re,time
from pathlib import Path
from dataclasses import asdict
from datetime import datetime,timedelta,timezone
from types import SimpleNamespace
from closed_loop.fresh_phase_gate import load
from closed_loop.automated_review_gate import BASE,inside
from closed_loop.quality_dispatch_gate import canonical_sha,Ledger,Limits,count
from closed_loop.development_reallocation_gate import APPROVAL,PROPOSAL,execution_code_hashes
from closed_loop.prepare_quality_inputs import verify_prepared
from closed_loop.indexed_reference import quote_catalog,indexed_draft_prompt,normalize_indexed_reference,IndexedDraftReference
from closed_loop.automated_reference import BlindReferenceAudit,validate_audit
from closed_loop.dated_reference_context import dated_audit_prompt
from closed_loop.complete_report_review import (complete_review_input,normalize_complete_classification,complete_audit_input,summarize_complete_audit,CompleteReportClassification,CompleteReportAudit,COMPLETE_CLASSIFICATION_INSTRUCTION,COMPLETE_AUDIT_INSTRUCTION)
from closed_loop.openai_backend import schema_for
from closed_loop.contracts import CompanySeed,RunRequest,digest
from closed_loop.guards import CallBudget
from closed_loop.native_support import NativeBinding,get_llm,HumanMessage
from closed_loop.discovery_workflow import make_backend_factory
from closed_loop.package_workflow import _forbidden_env_present,_verify_subscription_auth

PLAN=BASE+'indexed_reference_revision_plan_20261203.json'
FREEZE=BASE+'indexed_reference_revision_freeze_20261203.json'
EXE=r'C:\Users\user1\.local\bin\claude.exe'

def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()
def write(path,value):
    with path.open('x',encoding='utf-8') as stream:json.dump(value,stream,ensure_ascii=False,indent=2);stream.write('\n')
def code_hashes(root):
    values=execution_code_hashes(root);rel='scripts/run_indexed_reference_revision_20261203.py'
    values[rel]=hashlib.sha256((root/rel).read_bytes().replace(b'\r\n',b'\n')).hexdigest();return values


def preflight(root):
    # Real user approval is mandatory; do not fabricate a new reply.
    approval=load(root,APPROVAL);proposal=load(root,PROPOSAL);plan=load(root,PLAN);freeze=load(root,FREEZE)
    if approval['status']!='EXPLICIT_USER_APPROVAL' or approval['destination']!='EXISTING_CLAUDE_SUBSCRIPTION' or approval['proposal_sha256']!=canonical_sha(proposal) or not approval['user_approval_quote'].strip() or not approval['source_user_message_id'].strip():raise PermissionError('EXPLICIT_EXISTING_AMENDMENT_REQUIRED')
    if approval['caps']!={'outer_CLI':72,'source_HTTP':20} or approval['allocation']!={'pair':38,'evaluator':34,'retrieval':0}:raise PermissionError('APPROVED_AMENDMENT_SCOPE_CHANGED')
    if plan['authorization_sha256']!=canonical_sha(approval) or plan['parent_proposal_sha256']!=canonical_sha(proposal) or freeze['plan_sha256']!=canonical_sha(plan) or freeze['code_sha256_lf']!=code_hashes(root):raise ValueError('REVISION_BINDING_CHANGED')
    p=load(root,BASE+'protocol_fresh_retest_v6.json');pf=load(root,BASE+'protocol_fresh_retest_v6_freeze.json')
    if canonical_sha(p)!=pf['canonical_sha256'] or proposal['parent_protocol']!={'path':BASE+'protocol_fresh_retest_v6.json','canonical_sha256':canonical_sha(p)}:raise ValueError('ORIGINAL_PROTOCOL_CHANGED')
    binding=p['parent_protocol'];seen=set()
    for _ in range(8):
        if binding['path'] in seen:raise ValueError('PARENT_CYCLE')
        seen.add(binding['path']);parent=load(root,binding['path'])
        if canonical_sha(parent)!=binding['canonical_sha256']:raise ValueError('PARENT_PROTOCOL_CHANGED')
        if binding['path']==BASE+'protocol.json':break
        binding=parent['parent_protocol']
    else:raise ValueError('PARENT_CHAIN_BOUND')
    if canonical_sha(load(root,BASE+'case_manifest.json'))!=pf['original_case_manifest_sha256']:raise ValueError('ORIGINAL_CASES_CHANGED')
    if plan['acceptance_sha256']!=canonical_sha(p['acceptance']) or plan['questions_sha256']!=canonical_sha(p['questions']) or plan['reference_requirements_sha256']!=canonical_sha(p['reference_requirements']):raise ValueError('CRITERIA_CHANGED')
    if plan['additional_CLI_ceiling']!=4 or type(plan['additional_CLI_ceiling']) is not int or plan['source_HTTP']!=0 or plan['selected_arm']!='single_analyst' or plan['independent_holdout'] is not False or plan['retry_of_sealed_unit'] is not False:raise ValueError('MATERIAL_REVISION_SCOPE_CHANGED')
    cp=plan['checkpoint'];path=inside(root,cp['path']);raw=path.read_bytes()
    if len(raw)!=cp['bytes'] or hashlib.sha256(raw).hexdigest()!=cp['sha256']:raise ValueError('REVISION_LEDGER_CHECKPOINT_CHANGED')
    resources=copy.deepcopy(p['resources']);resources['allocation_ceiling']=dict(held_out_fixed_evidence_pairs=38,evaluator_items_batched=34,managed_retrieval_discovery=0)
    ledger=Ledger(path,Limits(resources));usage=ledger.usage()
    if usage!=cp['usage'] or ledger.ready_problems() or usage['unfinished'] or usage['total_cli']+4>72 or usage['by_kind']['evaluator']+4>34:raise ValueError('REVISION_BUDGET_NOT_READY')
    if usage['total_cli']+4-proposal['checkpoint']['charged_usage']['total_cli']!=6:raise ValueError('SIX_APPROVED_SLOTS_EXCEEDED')
    prior=inside(root,plan['prior_sealed_result']['path'])
    if sha(prior)!=plan['prior_sealed_result']['sha256'] or json.loads(prior.read_text())['status']!='DEVELOPMENT_FAILED_SEALED_NO_RETRY':raise ValueError('SEALED_RESULT_CHANGED')
    prep=plan['prepared'];verify_prepared(root,prep['output'],expected_manifest_sha256=prep['preparation_manifest_sha256'])
    base=inside(root,prep['output']);context=json.loads((base/'reference/source_context.json').read_text());catalog=quote_catalog(context)
    if context['packet']['company_id']!='marr-labs' or catalog['catalog_sha256']!=plan['catalog_sha256']:raise ValueError('REVISION_SOURCE_CHANGED')
    output=inside(root,plan['output'])
    if output.exists() or any(u in ledger.state() for u in plan['units']):raise ValueError('NEW_REVISION_NO_RETRY')
    return plan,p,ledger,base,context,catalog,output


def main():
    root=Path(__file__).resolve().parents[1];plan,p,ledger,base,context,catalog,out=preflight(root)
    for schema in (IndexedDraftReference,BlindReferenceAudit,CompleteReportClassification,CompleteReportAudit):schema_for(schema)
    if _forbidden_env_present() or not _verify_subscription_auth(EXE):raise PermissionError('EXISTING_SUBSCRIPTION_AUTH_REQUIRED')
    request=RunRequest(CompanySeed('marr-labs','Marr Labs','www.marrlabs.com'),'Exposed development reference transport and one saved baseline diagnosis only.',datetime.fromisoformat(p['historical_cutoff']),'APPROVED_PUBLIC_MARR_SOURCE_AND_FRESH_REPORT_ONLY',p['model'],'indexed-source-reference-v1',datetime.now(timezone.utc)+timedelta(seconds=300),4,0,1,1)
    budget=CallBudget(request);backends=[];out.mkdir(parents=True,exist_ok=False);questions=[dict(question_id='q'+str(i+1),question=q) for i,q in enumerate(p['questions'])];qids=[q['question_id'] for q in questions]
    result=dict(status='REVISION_STARTED',development_exposed=True,independent_holdout=False,whole_workflow_accuracy=None,quality_gate_passed=False,source_HTTP=0,units=[],committee_review_executed=False,prior_failed_result_unchanged=True,plan_sha256=canonical_sha(plan))
    started=time.monotonic();write(out/'bindings.json',dict(plan_sha256=canonical_sha(plan),requested_model_alias=p['model'],resolved_model_version='UNKNOWN',source_context_sha256=context['packet_sha256'],catalog_sha256=catalog['catalog_sha256'],invoice='UNKNOWN'))
    def invoke(schema,prompt,stage):
        budget.check();backend=make_backend_factory(request,EXE,stream_output=True,effort='low')(budget,out/stage);backend.max_process_count=1;backends.append(backend)
        view=SimpleNamespace(company_id='marr-labs',mandate=request.mandate,as_of=request.as_of.isoformat(),fact_revision=0,argument_revision=0,qa_pairs=())
        with NativeBinding(backend,budget,view).activate():return asdict(get_llm(temperature=0).with_structured_output(schema).invoke([HumanMessage(prompt)]))
    def unit(index,body):
        uid=plan['units'][index];ledger.start(uid,'evaluator',2,0);before=sum(b.process_count for b in backends);status='FAILED'
        try:value=body();status='COMPLETED';return value
        except (KeyboardInterrupt,SystemExit):status='ABORTED';raise
        finally:
            actual=sum(b.process_count for b in backends)-before;ledger.end(uid,actual,0,status);row=dict(unit=uid,status=status,actual_CLI=actual);result['units'].append(row);write(out/('unit_'+str(index)+'.json'),row)
    try:
        def reference():
            draft_text=indexed_draft_prompt(context,questions,catalog);raw=invoke(IndexedDraftReference,draft_text,'indexed_draft');write(out/'indexed_draft_raw.json',raw)
            normalized=normalize_indexed_reference(raw,context=context,questions=questions,catalog=catalog);write(out/'mechanical_reference_check.json',normalized)
            audit_text=dated_audit_prompt(context,questions,normalized['payload']);audit_raw=invoke(BlindReferenceAudit,audit_text,'reference_audit');write(out/'reference_audit_raw.json',audit_raw)
            if not validate_audit(audit_raw,qids)['all_accepted']:raise ValueError('REFERENCE_DISAGREEMENT_HOLD')
            bundle=dict(source_context_sha256=context['packet_sha256'],draft=normalized['payload'],audit=audit_raw,drafter_id='indexed-source-drafter-v1',auditor_id='blind-source-auditor-v1',source_only_declared=True,draft_prompt_sha256=digest(draft_text),audit_prompt_sha256=digest(audit_text),reference_transport='INDEXED_QUOTE_UNITS_V1',indexed_draft=raw,quote_catalog=catalog)
            write(out/'reference_bundle.json',bundle);result['answerability']={k:sum(a['answerability']==k for a in normalized['payload']['answers']) for k in ('ANSWERABLE','PARTIAL','UNANSWERABLE')};return bundle
        bundle=unit(0,reference)
        def baseline():
            packet=json.loads((base/'report/original_typed_packet.json').read_text());partial=json.loads((base/'report/review_input.json').read_text());prepared=complete_review_input(packet,input_packet=partial,questions=questions,reference_bundle=bundle)
            raw=invoke(CompleteReportClassification,COMPLETE_CLASSIFICATION_INSTRUCTION+json.dumps(prepared,ensure_ascii=False),'baseline_classification');write(out/'baseline_classification_raw.json',raw)
            classification=normalize_complete_classification(packet,raw,prepared_input=prepared,reviewer_id='indexed-baseline-classifier-v1');audit_input=complete_audit_input(packet,classification,prepared_input=prepared)
            audit=invoke(CompleteReportAudit,COMPLETE_AUDIT_INSTRUCTION+json.dumps(audit_input,ensure_ascii=False),'baseline_audit');write(out/'baseline_audit_raw.json',audit)
            summary=summarize_complete_audit(packet,classification,audit,prepared_input=prepared,auditor_id='indexed-baseline-auditor-v1');write(out/'baseline_summary.json',summary);return summary
        result['baseline_summary']=unit(1,baseline);result['status']='MATERIAL_DEVELOPMENT_REVISION_COMPLETED_NOT_ACCEPTANCE'
    except Exception as error:
        result.update(status='MATERIAL_REVISION_FAILED_SEALED_NO_RETRY',error_type=type(error).__name__,error_code=str(error) if re.fullmatch('[A-Z0-9_]{1,100}',str(error)) else None)
    except (KeyboardInterrupt,SystemExit) as error:result.update(status='MATERIAL_REVISION_ABORTED_NO_RETRY',error_type=type(error).__name__);raise
    finally:
        result.update(actual_CLI=sum(b.process_count for b in backends),charged_usage=ledger.usage(),elapsed_seconds=round(time.monotonic()-started,3));write(out/'result.json',result);print(json.dumps(result))
    return 0 if result['status']=='MATERIAL_DEVELOPMENT_REVISION_COMPLETED_NOT_ACCEPTANCE' else 1

if __name__=='__main__':raise SystemExit(main())
