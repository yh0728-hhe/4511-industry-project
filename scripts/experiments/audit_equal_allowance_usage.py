"""Offline audit of complete OR stopped equal-allowance arms; not billing/quality."""
import argparse
import hashlib
import json
import math
from pathlib import Path
import re

from closed_loop.cli_backend import ClaudeCliBackend
from closed_loop.cli_stream import decode_events
from closed_loop.contracts import digest

FIELDS=('input_tokens','output_tokens','cache_creation_input_tokens','cache_read_input_tokens')
ARMS={'single_analyst','committee'}


def read(path):
    with Path(path).open('rb') as stream:raw=stream.read(2000001)
    if len(raw)>2000000:raise ValueError('AUDIT_INPUT_TOO_LARGE')
    return raw


def sha(raw):return hashlib.sha256(raw).hexdigest()


def parse(raw):
    def pairs(items):
        value={}
        for key,item in items:
            if key in value:raise ValueError('AUDIT_DUPLICATE_KEY')
            value[key]=item
        return value
    def number(value):
        result=float(value)
        if not math.isfinite(result):raise ValueError('AUDIT_NONFINITE_NUMBER')
        return result
    def reject(value):raise ValueError('AUDIT_NONFINITE_NUMBER')
    return json.loads(raw.decode('utf-8'),object_pairs_hook=pairs,parse_constant=reject,parse_float=number)


def checked_pair(root):
    root=Path(root);plan=parse(read(root/'plan.json'));result=parse(read(root/'result.json'))
    if not isinstance(plan,dict) or not isinstance(result,dict):raise ValueError('PAIR_OBJECTS_REQUIRED')
    if result.get('status')!='EQUAL_ALLOWANCE_EXECUTION_RECORDED_NOT_A_QUALITY_RESULT':raise ValueError('EQUAL_ALLOWANCE_RESULT_REQUIRED')
    if plan.get('mode')!='EQUAL_ALLOWANCE_FIXED_EVIDENCE_NOT_QUALITY_VALIDATION':raise ValueError('EQUAL_ALLOWANCE_PLAN_REQUIRED')
    body={k:v for k,v in plan.items() if k!='fingerprint'}
    if digest(json.dumps(body,sort_keys=True))!=plan.get('fingerprint') or result.get('plan_fingerprint')!=plan['fingerprint']:
        raise ValueError('PAIR_PLAN_FINGERPRINT_MISMATCH')
    cap=plan.get('per_arm_calls');arms=result.get('arms')
    if type(cap) is not int or not 1<=cap<=12:raise ValueError('BOUNDED_CALLS_REQUIRED')
    if plan.get('max_total_model_calls')!=2*cap or result.get('max_total_model_calls')!=2*cap:raise ValueError('TOTAL_ALLOCATION_MISMATCH')
    if not isinstance(arms,list) or len(arms)!=2 or any(not isinstance(a,dict) for a in arms) or [a.get('arm') for a in arms]!=plan.get('arm_order') or {a.get('arm') for a in arms}!=ARMS:
        raise ValueError('TWO_TERMINAL_ARMS_REQUIRED')
    if any(a.get('status') not in ('EXECUTED_REVIEW_PENDING','STOPPED_NO_RETRY','FAILED_NO_RETRY','SETUP_FAILED_NO_RETRY','NOT_RUN_GLOBAL_STOP') for a in arms):
        raise ValueError('TERMINAL_ARM_STATUS_REQUIRED')
    if any(type(a.get('model_reservations')) is not int or not 0<=a['model_reservations']<=cap for a in arms):raise ValueError('ARM_RESERVATION_INVALID')
    if type(result.get('model_reservations')) is not int or sum(a['model_reservations'] for a in arms)!=result.get('model_reservations'):raise ValueError('MODEL_RESERVATION_SUM_MISMATCH')
    if any(a['status']=='NOT_RUN_GLOBAL_STOP' and a['model_reservations']!=0 for a in arms):raise ValueError('NOT_RUN_ARM_HAS_DISPATCHES')
    if any(a.get('evidence_sha256')!=plan.get('evidence_sha256') for a in arms):raise ValueError('ARM_EVIDENCE_MISMATCH')
    return plan,result


def input_paths(root,result):
    root=Path(root);paths=[root/'plan.json',root/'result.json']
    for arm in result['arms']:
        parent=root/arm['arm'];journal=parent/'dispatch.jsonl'
        if journal.exists():paths.append(journal)
        wire=parent/'wire'
        if wire.exists():
            if wire.is_symlink():raise ValueError('AUDIT_CAPTURE_SYMLINK')
            for path in sorted(wire.iterdir()):
                match=re.fullmatch(r'call_(\d{3})\.(?:stdin|stdout|stderr|json)',path.name)
                if match:
                    if path.is_symlink():raise ValueError('AUDIT_CAPTURE_SYMLINK')
                    if not 1<=int(match[1])<=arm['model_reservations']:raise ValueError('UNRECONCILED_WIRE_CALL')
                    if path.is_file():paths.append(path)
                elif path.name.startswith('call_'):raise ValueError('UNKNOWN_CAPTURE_FILENAME')
    if len(paths)>104:raise ValueError('AUDIT_FILE_COUNT_CAP')
    return paths


def seal_inputs(root,output):
    root=Path(root);_,result=checked_pair(root)
    value=dict(format='equal-allowance-local-capture-seal-v1',raw_sha256={p.relative_to(root).as_posix():sha(read(p)) for p in input_paths(root,result)},independently_authenticated=False)
    with Path(output).open('x',encoding='utf-8') as stream:stream.write(json.dumps(value,indent=2)+'\n')
    return value


def envelope(raw,mode):
    if mode=='stream-json':
        events=decode_events(raw);results=[e for e in events if e.get('type')=='result']
        if len(results)!=1:raise ValueError('ONE_TERMINAL_RESULT_REQUIRED')
        return results[0]
    if mode not in (None,'json'):raise ValueError('UNKNOWN_OUTPUT_FORMAT')
    value=parse(raw)
    if not isinstance(value,dict):raise ValueError('RESULT_OBJECT_REQUIRED')
    return value


def audit(root,seal_path):
    root=Path(root);plan,result=checked_pair(root);seal=parse(read(seal_path))
    hashes={p.relative_to(root).as_posix():sha(read(p)) for p in input_paths(root,result)}
    if seal.get('format')!='equal-allowance-local-capture-seal-v1' or seal.get('raw_sha256')!=hashes:raise ValueError('SEALED_CAPTURE_MISMATCH')
    arms=[]
    for arm in result['arms']:
        parent=root/arm['arm'];count=arm['model_reservations'];path=parent/'dispatch.jsonl'
        rows=[parse(line) for line in read(path).splitlines() if line.strip()] if path.exists() else []
        if any(not isinstance(e,dict) for e in rows):raise ValueError('JOURNAL_EVENT_OBJECT_REQUIRED')
        starts=[e for e in rows if e.get('status')=='DISPATCHING'];ends=[e for e in rows if e.get('status')!='DISPATCHING']
        if (len(starts)!=count or len(ends)!=count or
                [e.get('process_count') for e in starts]!=list(range(1,count+1)) or
                any(type(e.get('process_count')) is not int for e in starts+ends) or
                len({e.get('attempt_id') for e in starts})!=count or
                any(not isinstance(e.get('attempt_id'),str) or not e['attempt_id'] for e in starts)):
            raise ValueError('UNRECONCILED_DISPATCH_JOURNAL')
        terminal_statuses={'SUCCEEDED','PROCESS_TIMEOUT','PROCESS_FAILED','QUOTA_EXHAUSTED','MALFORMED','CLI_QUOTA_EXHAUSTED','CLI_NONZERO_RETURNCODE'}
        if any(e.get('status') not in terminal_statuses for e in ends):raise ValueError('UNKNOWN_TERMINAL_DISPATCH_STATUS')
        if any(e.get('output_format') not in (None,'json','stream-json') for e in starts):raise ValueError('UNKNOWN_OUTPUT_FORMAT')
        # ClaudeCliBackend serializes each dispatch and terminal append under its lock.
        # Validate causal order, not just the unordered set of matching event IDs.
        if ([e.get('status')=='DISPATCHING' for e in rows] != [True,False]*count or
                any(a.get('process_count')!=b.get('process_count') or a.get('attempt_id')!=b.get('attempt_id')
                    for a,b in zip(rows[::2],rows[1::2]))):
            raise ValueError('NON_SERIAL_DISPATCH_JOURNAL')
        if count and (type(arm.get('cli_process_attempts')) is not int or arm.get('cli_process_attempts')!=count):raise ValueError('CLI_ATTEMPT_COUNT_MISMATCH')
        if arm['status']=='EXECUTED_REVIEW_PENDING' and any(e.get('status')!='SUCCEEDED' for e in ends):raise ValueError('EXECUTED_ARM_WITH_FAILED_DISPATCH')
        attempts=[]
        for start in starts:
            n=start['process_count'];matches=[e for e in ends if e.get('process_count')==n and e.get('attempt_id')==start['attempt_id']]
            if len(matches)!=1:raise ValueError('UNIQUE_TERMINAL_JOURNAL_REQUIRED')
            end=matches[0];wire=parent/'wire'/f'call_{n:03d}';stdin=read(str(wire)+'.stdin')
            if sha(stdin)!=start.get('prompt_hash') or sha(stdin)!=end.get('prompt_hash'):raise ValueError('PROMPT_HASH_MISMATCH')
            if start.get('model_id')!=plan.get('model') or end.get('model_id')!=plan.get('model'):raise ValueError('MODEL_ID_MISMATCH')
            usage=None;raw=read(str(wire)+'.stdout') if Path(str(wire)+'.stdout').exists() else None;value=None
            if raw is not None:
                try:value=envelope(raw,start.get('output_format'))
                except (ValueError,RecursionError,UnicodeError):pass
            if end.get('status')=='SUCCEEDED' and (value is None or value.get('is_error') is not False):raise ValueError('SUCCESS_ENVELOPE_MISSING')
            reported=end.get('actual_usage')
            if isinstance(reported,dict):
                observed=ClaudeCliBackend._usage_from_envelope(value) if value is not None else 'UNKNOWN'
                if observed!=reported:raise ValueError('REPORTED_USAGE_MISSING_OR_CONFLICTING')
                usage=reported
            attempts.append(dict(process_count=n,journal_status=end['status'],usage=usage,stdout_sha256=sha(raw) if raw is not None else None))
        coverage={field:sum(a['usage'] is not None and field in a['usage'] for a in attempts) for field in FIELDS}
        sums={field:sum(a['usage'][field] for a in attempts) if count and coverage[field]==count else None for field in FIELDS}
        known={field:sum(a['usage'][field] for a in attempts if a['usage'] is not None and field in a['usage']) if coverage[field] else None for field in FIELDS}
        arms.append(dict(arm=arm['arm'],run_status=arm['status'],run_reason=arm.get('reason'),observed_dispatch_intents=count,attempts=attempts,reported_counter_sums=sums,known_counter_subtotals=known,counter_coverage=coverage))
    return dict(status='SEALED_EQUAL_ALLOWANCE_COUNTER_AUDIT_NOT_BILLING_OR_QUALITY',auditor_normalized_source_sha256=sha(Path(__file__).read_bytes().replace(bytes([13,10]),bytes([10]))),arms=arms,input_sha256=hashes,new_model_calls=0,new_source_http_requests=0,amount_charged='UNKNOWN',quota_debit='UNKNOWN',inner_inference_count='UNKNOWN',independently_authenticated_billing=False,incomplete_usage_is_not_zero=True,source_research_complete=False,predictive_accuracy_evaluated=False,Y_changed=False,training=False)


def main():
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--pair-root',required=True);parser.add_argument('--seal',required=True);parser.add_argument('--output',required=True);args=parser.parse_args()
    value=audit(args.pair_root,args.seal)
    with Path(args.output).open('x',encoding='utf-8') as stream:stream.write(json.dumps(value,indent=2)+'\n')
    print(json.dumps(dict(status=value['status'],arms=[dict(arm=a['arm'],status=a['run_status'],dispatches=a['observed_dispatch_intents'],coverage=a['counter_coverage']) for a in value['arms']])))


if __name__=='__main__':main()
