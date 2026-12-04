"""Injected six-call development diagnostic. No implicit model or authorization.

Caller supplies a verified allocation, append-only ledger, bound saved inputs and
an invoker factory. The production entrypoint must gate before calling this.
Fixture completion is engineering evidence, never model-quality acceptance.
"""
import json,time
from dataclasses import asdict,is_dataclass
from pathlib import Path
from .automated_reference import DraftReference,BlindReferenceAudit,validate_audit
from .ai_reference_validation import validate_reference
from .dated_reference_context import dated_draft_prompt,dated_audit_prompt
from .complete_report_review import (CompleteReportClassification,CompleteReportAudit,
 complete_review_input,normalize_complete_classification,complete_audit_input,
 summarize_complete_audit,COMPLETE_CLASSIFICATION_INSTRUCTION,COMPLETE_AUDIT_INSTRUCTION)
from .prepare_quality_inputs import verify_prepared,_load
from .quality_dispatch_gate import canonical_sha,count
from .contracts import digest
from .openai_backend import schema_for


def _write(path,value):
    with path.open('x',encoding='utf-8') as stream:
        json.dump(value,stream,ensure_ascii=False,indent=2);stream.write('\n')


def execute_development_review(*,root,prepared,questions,ledger,invoker_factory,output,
                               unit_namespace,clock=time.monotonic,max_seconds=420):
    """No caller-facing CLI; invoker receives prompts, not private code or Y.

    All units reserve two calls; failed units retain reservations. No retries.
    Reference drafting/audit complete before any report is sent to an invoker.
    """
    root=Path(root).resolve();output=Path(output).resolve()
    if not output.is_relative_to(root) or output.exists():raise ValueError('NEW_OUTPUT_REQUIRED')
    if type(unit_namespace) is not str or not unit_namespace.strip():raise ValueError('UNIT_NAMESPACE_REQUIRED')
    if type(max_seconds) is not int or not 1<=max_seconds<=420:raise ValueError('BOUNDED_DEVELOPMENT_DEADLINE_REQUIRED')
    if type(questions) is not list or len(questions)!=5:raise ValueError('FIVE_QUESTIONS_REQUIRED')
    if type(prepared) is not list or [r.get('arm') for r in prepared]!=['single_analyst','committee']:raise ValueError('EXACT_TWO_ARMS_REQUIRED')
    for row in prepared:verify_prepared(root,row['output'],expected_manifest_sha256=row['preparation_manifest_sha256'])
    bases=[root/r['output'] for r in prepared]
    contexts=[_load((base/'reference/source_context.json').read_bytes()) for base in bases]
    if contexts[0]!=contexts[1] or contexts[0]['packet']['company_id']!='marr-labs':raise ValueError('EXACT_SHARED_MARR_CONTEXT_REQUIRED')
    for schema in (DraftReference,BlindReferenceAudit,CompleteReportClassification,CompleteReportAudit):schema_for(schema)
    context=contexts[0];qids=['q'+str(i) for i in range(1,6)]
    if any(q!={'question_id':qid,'question':q.get('question')} or type(q.get('question')) is not str or not q['question'].strip() for q,qid in zip(questions,qids)):raise ValueError('ORDERED_QUESTIONS_REQUIRED')
    output.mkdir(parents=True,exist_ok=False)
    started=clock();invoker=invoker_factory(output);count(invoker.process_count,'INVOKER_COUNT')
    if invoker.process_count!=0:raise ValueError('FRESH_INVOKER_REQUIRED')
    result=dict(status='DEVELOPMENT_STARTED',development_exposed=True,independent_holdout=False,
                quality_gate_passed=False,whole_workflow_accuracy=None,source_HTTP=0,units=[],arm_results=[])
    def invoke(schema,prompt,stage):
        if clock()-started>=max_seconds:raise TimeoutError('GLOBAL_DEVELOPMENT_DEADLINE')
        value=invoker.invoke(schema,prompt,stage)
        if clock()-started>=max_seconds:raise TimeoutError('GLOBAL_DEVELOPMENT_DEADLINE')
        return asdict(value) if is_dataclass(value) else value
    def unit(label,body):
        identifier='evaluator|'+label+'|'+unit_namespace
        ledger.start(identifier,'evaluator',2,0)
        before=count(invoker.process_count,'INVOKER_COUNT');status='FAILED'
        try:
            value=body();status='COMPLETED';return value
        except TimeoutError:
            status='TIMEOUT';raise
        except (KeyboardInterrupt,SystemExit):
            status='ABORTED';raise
        finally:
            after=count(invoker.process_count,'INVOKER_COUNT')
            if after<before:raise ValueError('INVOKER_COUNT_DECREASED')
            ledger.end(identifier,after-before,0,status)
            result['units'].append(dict(unit=identifier,status=status,actual_CLI=after-before))
            _write(output/(label+'_unit_receipt.json'),result['units'][-1])
    try:
        def reference():
            draft_text=dated_draft_prompt(context,questions)
            draft=invoke(DraftReference,draft_text,'reference_draft');_write(output/'reference_draft_raw.json',draft)
            validated=validate_reference(draft,context['packet']['sources'],qids)
            audit_text=dated_audit_prompt(context,questions,validated['payload'])
            raw=invoke(BlindReferenceAudit,audit_text,'reference_audit');_write(output/'reference_audit_raw.json',raw)
            audit=validate_audit(raw,qids)
            if not audit['all_accepted']:raise ValueError('REFERENCE_DISAGREEMENT_STOP')
            bundle=dict(source_context_sha256=context['packet_sha256'],draft=draft,audit=raw,
              drafter_id='marr-dated-development-reference-drafter',auditor_id='marr-dated-development-reference-auditor',
              source_only_declared=True,draft_prompt_sha256=digest(draft_text),audit_prompt_sha256=digest(audit_text))
            _write(output/'dated_reference_bundle.json',bundle)
            result['reference_answerability']={k:sum(a['answerability']==k for a in validated['payload']['answers']) for k in ('ANSWERABLE','PARTIAL','UNANSWERABLE')}
            result['reference_report_inputs_sent']=False
            return bundle
        bundle=unit('marr-dated-reference',reference)
        for row,base in zip(prepared,bases):
            def review(row=row,base=base):
                packet=_load((base/'report/original_typed_packet.json').read_bytes())
                partial=_load((base/'report/review_input.json').read_bytes())
                prepared_input=complete_review_input(packet,input_packet=partial,questions=questions,reference_bundle=bundle)
                arm=row['arm'];prompt=COMPLETE_CLASSIFICATION_INSTRUCTION+json.dumps(prepared_input,ensure_ascii=False)
                raw=invoke(CompleteReportClassification,prompt,arm+'_classification');_write(output/(arm+'_classification_raw.json'),raw)
                classification=normalize_complete_classification(packet,raw,prepared_input=prepared_input,reviewer_id=arm+'-development-classifier')
                audit_input=complete_audit_input(packet,classification,prepared_input=prepared_input)
                audit=invoke(CompleteReportAudit,COMPLETE_AUDIT_INSTRUCTION+json.dumps(audit_input,ensure_ascii=False),arm+'_audit');_write(output/(arm+'_audit_raw.json'),audit)
                summary=summarize_complete_audit(packet,classification,audit,prepared_input=prepared_input,auditor_id=arm+'-development-auditor')
                _write(output/(arm+'_summary.json'),summary)
                return dict(arm=arm,summary=summary)
            result['arm_results'].append(unit('marr-'+row['arm']+'-complete-review',review))
        result['status']='EXPOSED_DEVELOPMENT_DIAGNOSTIC_COMPLETED_NOT_ACCEPTANCE'
    except Exception as error:
        result.update(status='DEVELOPMENT_FAILED_SEALED_NO_RETRY',error_type=type(error).__name__)
    except (KeyboardInterrupt,SystemExit) as error:
        result.update(status='DEVELOPMENT_ABORTED_SEALED_NO_RETRY',error_type=type(error).__name__)
        raise
    finally:
        result.update(actual_CLI=count(invoker.process_count,'INVOKER_COUNT'),charged_usage=ledger.usage(),elapsed_seconds=round(clock()-started,3))
        _write(output/'result.json',result)
    return result
