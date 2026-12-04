"""Prepare dated source-only references and one saved-report review, offline.

No dispatch, credentials, source retrieval, reference labels or report scores.
Input hashes are operator bindings, not proof of transport or claim truth.
"""
import argparse,hashlib,json
from dataclasses import fields
from datetime import datetime
from pathlib import Path
from types import SimpleNamespace
from .contracts import Fact,CompanySeed,digest
from .runtime import FactStore,committee_input
from .typed_claim_inventory import build_typed_review_packet
from .dated_reference_context import dated_draft_prompt
from .automated_reference import DraftReference,BlindReferenceAudit
from .compact_typed_review import compact_review_input,CompactReview,COMPACT_INSTRUCTION
from .compact_review_audit import CompactAudit
from .openai_backend import schema_for

SCHEMA='quality-input-preparation-v1'

_CODE_FILES=('prepare_quality_inputs.py','compact_typed_review.py','compact_review_audit.py',
    'dated_reference_context.py','semantic_review_policy.py','typed_claim_inventory.py',
    'typed_review_audit.py','automated_reference.py','openai_backend.py','contracts.py','runtime.py',
    'complete_report_review.py','prepare_complete_review.py','ai_reference_validation.py',
    'analysis_acceptance.py','guards.py','indexed_reference.py')

def _candidate_code_bindings():
    base=Path(__file__).resolve().parent
    return {name:hashlib.sha256((base/name).read_bytes().replace(b'\r\n',b'\n')).hexdigest() for name in _CODE_FILES}


def _pairs(rows):
    result={}
    for key,value in rows:
        if key in result:raise ValueError('PREPARATION_DUPLICATE_KEY')
        result[key]=value
    return result

def _load(raw):
    return json.loads(raw.decode('utf-8-sig'),object_pairs_hook=_pairs,parse_constant=lambda _:(_ for _ in ()).throw(ValueError('PREPARATION_NONFINITE')))

def _path(root,rel):
    if type(rel) is not str or Path(rel).is_absolute() or '..' in Path(rel).parts:raise ValueError('PREPARATION_RELATIVE_PATH_REQUIRED')
    path=root/rel
    if path.is_symlink() or not path.resolve().is_relative_to(root):raise ValueError('PREPARATION_PATH_OUTSIDE_ROOT')
    return path

def _read(root,entry):
    if type(entry) is not dict or set(entry)!={'path','sha256'}:raise ValueError('PREPARATION_INPUT_BINDING_SCHEMA')
    path=_path(root,entry['path'])
    if not path.is_file() or path.stat().st_size>4000000:raise ValueError('PREPARATION_INPUT_BOUND')
    with path.open('rb') as f:raw=f.read(4000001)
    if len(raw)>4000000:raise ValueError('PREPARATION_INPUT_BOUND')
    if hashlib.sha256(raw).hexdigest()!=entry['sha256']:raise ValueError('PREPARATION_INPUT_CHANGED')
    return _load(raw)

def prepare(root,*,manifest_path,manifest_sha256,output_relative_path):
    root=Path(root).resolve(strict=True);manifest_path=Path(manifest_path)
    manifest_rel=(manifest_path if manifest_path.is_absolute() else root/manifest_path).resolve(strict=True).relative_to(root).as_posix()
    specification=_read(root,dict(path=manifest_rel,sha256=manifest_sha256))
    if type(specification) is not dict or set(specification)!={'schema','scope','company_id','arm','pair_result','pair_plan','facts','protocol'} or specification['schema']!=SCHEMA or specification['scope']!='EXPOSED_DEVELOPMENT_ONLY':raise ValueError('PREPARATION_SPECIFICATION_SCHEMA')
    if specification['arm'] not in ('single_analyst','committee') or type(specification['facts']) is not list or not 1<=len(specification['facts'])<=8:raise ValueError('PREPARATION_SCOPE')
    bindings=[specification[k] for k in ('pair_result','pair_plan','protocol')]+specification['facts']
    output=_path(root,output_relative_path)
    if output.exists() or any(_path(root,b['path']).parent==output or (_path(root,b['path']).parent!=root and _path(root,b['path']).parent in output.parents) for b in bindings):raise ValueError('PREPARATION_NEW_OUTSIDE_INPUT_DIRECTORY_REQUIRED')
    result=_read(root,specification['pair_result']);plan=_read(root,specification['pair_plan']);protocol=_read(root,specification['protocol'])
    if any(type(value) is not dict for value in (result,plan,protocol)):raise ValueError('PREPARATION_OBJECT_INPUT_REQUIRED')
    unsigned={k:v for k,v in plan.items() if k!='fingerprint'}
    if digest(json.dumps(unsigned,sort_keys=True))!=plan['fingerprint'] or result['plan_fingerprint']!=plan['fingerprint']:raise ValueError('PREPARATION_PLAN_BINDING')
    company=CompanySeed(**plan['company']);as_of=datetime.fromisoformat(plan['as_of'])
    if company.company_id!=specification['company_id'] or as_of!=datetime.fromisoformat(protocol['historical_cutoff']) or plan.get('Y_read') is not False:raise ValueError('PREPARATION_SUBJECT_CUTOFF_OR_Y_POLICY')
    facts=[]
    for binding in specification['facts']:
        value=_read(root,binding)
        if type(value) is not dict or set(value)!={f.name for f in fields(Fact)}:raise ValueError('PREPARATION_FACT_SCHEMA')
        value['availability_upper_bound']=datetime.fromisoformat(value['availability_upper_bound']);facts.append(Fact(**value))
    proofs=[dict(source_id=f.source_id,proof_kind=f.proof_kind,availability_upper_bound=f.availability_upper_bound.isoformat(),content_sha256=f.content_sha256) for f in facts]
    if sorted(proofs,key=lambda p:p['source_id'])!=sorted(plan.get('source_proofs',[]),key=lambda p:p['source_id']):raise ValueError('PREPARATION_SOURCE_PROOF_SET')
    store=FactStore();store.merge(facts);view=committee_input(SimpleNamespace(company=company,mandate=plan['mandate'],as_of=as_of),store,1)
    evidence_sha=digest(json.dumps(list(view.qa_pairs),sort_keys=True))
    if evidence_sha!=plan['evidence_sha256']:raise ValueError('PREPARATION_EVIDENCE_CONTEXT_CHANGED')
    chosen=[a for a in result['arms'] if a.get('arm')==specification['arm']]
    if len(chosen)!=1 or chosen[0]['status']!='EXECUTED_REVIEW_PENDING' or chosen[0]['evidence_sha256']!=evidence_sha:raise ValueError('PREPARATION_ARM_NOT_AVAILABLE')
    packet=build_typed_review_packet(chosen[0]['proposal'],plan['fingerprint']+':'+specification['arm'])
    review_input=compact_review_input(packet,facts=facts,company_id=company.company_id,as_of=as_of)
    questions=protocol['questions']
    if type(questions) is not list or len(questions)!=5 or any(type(q) is not str or not q.strip() for q in questions):raise ValueError('PREPARATION_FIVE_FROZEN_QUESTIONS_REQUIRED')
    questions=[dict(question_id='q'+str(i+1),question=q) for i,q in enumerate(questions)]
    context=review_input['source_context']
    payloads={'reference/source_context.json':json.dumps(context,ensure_ascii=False,indent=2),'reference/draft_prompt.txt':dated_draft_prompt(context,questions),'reference/draft_schema.json':json.dumps(schema_for(DraftReference),indent=2),'reference/audit_schema.json':json.dumps(schema_for(BlindReferenceAudit),indent=2),'report/review_input.json':json.dumps(review_input,ensure_ascii=False,indent=2),'report/review_prompt.txt':COMPACT_INSTRUCTION+json.dumps(review_input,ensure_ascii=False),'report/review_schema.json':json.dumps(schema_for(CompactReview),indent=2),'report/audit_schema.json':json.dumps(schema_for(CompactAudit),indent=2),'report/original_typed_packet.json':json.dumps(packet,ensure_ascii=False,indent=2)}
    # All validation completes before creating an output. A completion manifest
    # is written last; incomplete directories cannot be accepted or overwritten.
    output.mkdir(parents=True,exist_ok=False);hashes={}
    for rel,text in payloads.items():
        target=output/rel;target.parent.mkdir(exist_ok=True)
        raw=text.encode('utf-8')
        with target.open('xb') as f:f.write(raw)
        hashes[rel]=hashlib.sha256(raw).hexdigest()
    receipt=dict(schema=SCHEMA,code_sha256_lf=_candidate_code_bindings(),code_hash_scope='SHA256 with CRLF normalized to LF; UTF8 BOM retained. Direct preparation dependencies, not whole runtime.',status='PREPARED_NOT_EXECUTED',scope=specification['scope'],company_id=company.company_id,arm=specification['arm'],as_of=as_of.isoformat(),preparation_manifest=dict(path=manifest_rel,sha256=manifest_sha256),original_inputs=bindings,files_sha256=hashes,classification_input_sha256=review_input['input_sha256'],field_count=len(packet['fields']),source_count=len(facts),source_dates=[f.availability_upper_bound.isoformat() for f in facts],reference_includes_report_text=False,question_coverage_reference_included=False,model_calls=0,source_HTTP=0,quality_gate_passed=False,independent_holdout=False)
    with (output/'PREPARATION_MANIFEST.json').open('x',encoding='utf-8') as f:json.dump(receipt,f,ensure_ascii=False,indent=2)
    return receipt

def verify_prepared(root,output_relative_path,*,expected_manifest_sha256):
    root=Path(root).resolve(strict=True);output=_path(root,output_relative_path)
    receipt=_read(root,dict(path=(output/'PREPARATION_MANIFEST.json').relative_to(root).as_posix(),sha256=expected_manifest_sha256))
    if receipt.get('schema')!=SCHEMA or receipt.get('status')!='PREPARED_NOT_EXECUTED':raise ValueError('PREPARATION_NOT_COMPLETE')
    for rel,sha in receipt['files_sha256'].items():
        path=_path(output,rel)
        if not path.is_file() or hashlib.sha256(path.read_bytes()).hexdigest()!=sha:raise ValueError('PREPARATION_OUTPUT_CHANGED')
    actual={p.relative_to(output).as_posix() for p in output.rglob('*') if p.is_file()}
    if actual!=set(receipt['files_sha256'])|{'PREPARATION_MANIFEST.json'}:raise ValueError('PREPARATION_OUTPUT_SET_CHANGED')
    _read(root,receipt['preparation_manifest'])
    for binding in receipt['original_inputs']:_read(root,binding)
    if receipt.get('code_sha256_lf')!=_candidate_code_bindings():raise ValueError('PREPARATION_CANDIDATE_CODE_CHANGED')
    report_input=_load((output/'report/review_input.json').read_bytes())
    packet=_load((output/'report/original_typed_packet.json').read_bytes())
    from .compact_typed_review import validate_compact_input
    validate_compact_input(packet,report_input)
    if _load((output/'report/review_schema.json').read_bytes())!=schema_for(CompactReview) or _load((output/'report/audit_schema.json').read_bytes())!=schema_for(CompactAudit):raise ValueError('PREPARATION_CURRENT_SCHEMA_CHANGED')
    if (output/'report/review_prompt.txt').read_text(encoding='utf-8')!=COMPACT_INSTRUCTION+json.dumps(report_input,ensure_ascii=False):raise ValueError('PREPARATION_PROMPT_INPUT_MISMATCH')
    context=_load((output/'reference/source_context.json').read_bytes())
    if context!=report_input['source_context']:raise ValueError('PREPARATION_REFERENCE_SOURCE_MISMATCH')
    specification=_read(root,receipt['preparation_manifest']);protocol=_read(root,specification['protocol'])
    questions=[dict(question_id='q'+str(i+1),question=q) for i,q in enumerate(protocol['questions'])]
    if (output/'reference/draft_prompt.txt').read_text(encoding='utf-8')!=dated_draft_prompt(context,questions):raise ValueError('PREPARATION_REFERENCE_PROMPT_MISMATCH')
    if _load((output/'reference/draft_schema.json').read_bytes())!=schema_for(DraftReference) or _load((output/'reference/audit_schema.json').read_bytes())!=schema_for(BlindReferenceAudit):raise ValueError('PREPARATION_CURRENT_REFERENCE_SCHEMA_CHANGED')
    return dict(status='PREPARATION_HASHES_AND_CURRENT_INPUT_BINDINGS_VERIFIED_NOT_MODEL_QUALITY',field_count=receipt['field_count'],model_calls=0,source_HTTP=0,quality_gate_passed=False)

def main(argv=None):
    parser=argparse.ArgumentParser(description='Offline input preparation only; no execute option, auth or model construction.')
    parser.add_argument('--root',required=True);parser.add_argument('--manifest',required=True);parser.add_argument('--manifest-sha256',required=True);parser.add_argument('--output',required=True)
    args=parser.parse_args(argv)
    try:result=prepare(args.root,manifest_path=args.manifest,manifest_sha256=args.manifest_sha256,output_relative_path=args.output)
    except (ValueError,OSError,KeyError,TypeError):print(json.dumps(dict(status='PREPARATION_REJECTED',model_calls=0,source_HTTP=0)));return 1
    print(json.dumps({k:result[k] for k in ('status','company_id','arm','field_count','source_count','model_calls','source_HTTP','quality_gate_passed')}));return 0
if __name__=='__main__':raise SystemExit(main())
