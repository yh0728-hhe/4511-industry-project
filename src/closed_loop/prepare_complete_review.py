"""Offline completion of review input preparation after a dated reference exists.

This CLI has no execute option and cannot authorize or reserve a model call.
Reference identities/prompt receipts are supplied declarations, not authentication.
"""
import argparse,hashlib,json
from pathlib import Path
from .prepare_quality_inputs import verify_prepared,_path,_read,_load
from .complete_report_review import complete_review_input,CompleteReportClassification,CompleteReportAudit,COMPLETE_CLASSIFICATION_INSTRUCTION
from .openai_backend import schema_for

SCHEMA='complete-quality-input-preparation-v1'

def _base(root,base_relative,manifest_sha):
    verify_prepared(root,base_relative,expected_manifest_sha256=manifest_sha)
    base=_path(root,base_relative)
    receipt=_load((base/'PREPARATION_MANIFEST.json').read_bytes())
    packet=_load((base/'report/original_typed_packet.json').read_bytes())
    input_packet=_load((base/'report/review_input.json').read_bytes())
    spec=_read(root,receipt['preparation_manifest']);protocol=_read(root,spec['protocol'])
    questions=[dict(question_id='q'+str(i+1),question=q) for i,q in enumerate(protocol['questions'])]
    return base,receipt,packet,input_packet,questions

def prepare_complete(root,*,base_relative,base_manifest_sha256,reference_binding,output_relative):
    root=Path(root).resolve(strict=True);base,base_receipt,packet,partial,questions=_base(root,base_relative,base_manifest_sha256)
    output=_path(root,output_relative)
    reference_parent=_path(root,reference_binding['path']).parent
    # A root-level bound reference file does not make the entire workspace an
    # immutable source package. Nested reference/run directories remain sealed.
    if output.exists() or base==output or base in output.parents or (reference_parent!=root and reference_parent in output.parents):raise ValueError('COMPLETE_PREPARATION_NEW_OUTSIDE_INPUT_DIRECTORY_REQUIRED')
    bundle=_read(root,reference_binding)
    value=complete_review_input(packet,input_packet=partial,questions=questions,reference_bundle=bundle)
    payloads={'classification_input.json':json.dumps(value,ensure_ascii=False,indent=2),'classification_prompt.txt':COMPLETE_CLASSIFICATION_INSTRUCTION+json.dumps(value,ensure_ascii=False),'classification_schema.json':json.dumps(schema_for(CompleteReportClassification),indent=2),'audit_schema.json':json.dumps(schema_for(CompleteReportAudit),indent=2)}
    output.mkdir(parents=True,exist_ok=False);hashes={}
    for rel,text in payloads.items():
        raw=text.encode('utf-8')
        with (output/rel).open('xb') as f:f.write(raw)
        hashes[rel]=hashlib.sha256(raw).hexdigest()
    count=sum(a['answerability']=='ANSWERABLE' for a in value['reference']['answers'])
    receipt=dict(schema=SCHEMA,status='PREPARED_NOT_EXECUTED_NOT_DISPATCH_AUTHORIZED',scope='EXPOSED_DEVELOPMENT_ONLY',base_relative=base_relative,base_manifest_sha256=base_manifest_sha256,reference_binding=reference_binding,company_id=base_receipt['company_id'],arm=base_receipt['arm'],report_input_sha256=value['report_input_sha256'],files_sha256=hashes,all_five_questions_included=True,source_sufficiency_answerable_questions=count,three_question_reference_threshold_met=count>=3,reference_independence_authenticated=False,model_calls=0,source_HTTP=0,quality_gate_passed=False)
    with (output/'COMPLETE_PREPARATION_MANIFEST.json').open('x',encoding='utf-8') as f:json.dump(receipt,f,indent=2)
    return receipt

def verify_complete(root,output_relative,*,expected_manifest_sha256):
    root=Path(root).resolve(strict=True);output=_path(root,output_relative)
    receipt=_read(root,dict(path=(output/'COMPLETE_PREPARATION_MANIFEST.json').relative_to(root).as_posix(),sha256=expected_manifest_sha256))
    if receipt.get('schema')!=SCHEMA or receipt.get('status')!='PREPARED_NOT_EXECUTED_NOT_DISPATCH_AUTHORIZED':raise ValueError('COMPLETE_PREPARATION_NOT_COMPLETE')
    _,_,packet,partial,questions=_base(root,receipt['base_relative'],receipt['base_manifest_sha256'])
    bundle=_read(root,receipt['reference_binding']);expected=complete_review_input(packet,input_packet=partial,questions=questions,reference_bundle=bundle)
    for rel,sha in receipt['files_sha256'].items():
        path=_path(output,rel)
        if not path.is_file() or path.stat().st_size>4000000 or hashlib.sha256(path.read_bytes()).hexdigest()!=sha:raise ValueError('COMPLETE_PREPARATION_OUTPUT_CHANGED')
    actual={p.relative_to(output).as_posix() for p in output.rglob('*') if p.is_file()}
    if actual!=set(receipt['files_sha256'])|{'COMPLETE_PREPARATION_MANIFEST.json'}:raise ValueError('COMPLETE_PREPARATION_OUTPUT_SET_CHANGED')
    if _load((output/'classification_input.json').read_bytes())!=expected or receipt['report_input_sha256']!=expected['report_input_sha256']:raise ValueError('COMPLETE_PREPARATION_INPUT_CHANGED')
    if (output/'classification_prompt.txt').read_text(encoding='utf-8')!=COMPLETE_CLASSIFICATION_INSTRUCTION+json.dumps(expected,ensure_ascii=False):raise ValueError('COMPLETE_PREPARATION_PROMPT_CHANGED')
    if _load((output/'classification_schema.json').read_bytes())!=schema_for(CompleteReportClassification) or _load((output/'audit_schema.json').read_bytes())!=schema_for(CompleteReportAudit):raise ValueError('COMPLETE_PREPARATION_SCHEMA_CHANGED')
    return dict(status='COMPLETE_INPUT_BINDINGS_VERIFIED_NOT_DISPATCH_AUTHORIZED',all_five_questions_included=True,model_calls=0,source_HTTP=0,quality_gate_passed=False)

def main(argv=None):
    parser=argparse.ArgumentParser(description='Offline full-review input preparation after a dated source-only reference. No model execution or authorization.')
    for name in ('root','base-relative','base-manifest-sha256','reference','reference-sha256','output'):parser.add_argument('--'+name,required=True)
    args=parser.parse_args(argv)
    try:receipt=prepare_complete(args.root,base_relative=args.base_relative,base_manifest_sha256=args.base_manifest_sha256,reference_binding=dict(path=args.reference,sha256=args.reference_sha256),output_relative=args.output)
    except (ValueError,OSError,KeyError,TypeError):print(json.dumps(dict(status='COMPLETE_PREPARATION_REJECTED',model_calls=0,source_HTTP=0)));return 1
    print(json.dumps({k:receipt[k] for k in ('status','company_id','arm','all_five_questions_included','three_question_reference_threshold_met','model_calls','source_HTTP','quality_gate_passed')}));return 0
if __name__=='__main__':raise SystemExit(main())
