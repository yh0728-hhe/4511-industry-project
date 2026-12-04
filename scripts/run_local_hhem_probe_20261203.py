"""Offline, fixed-threshold public HHEM probe. Never opens reference labels."""
import argparse,hashlib,json,os,time
from pathlib import Path
from closed_loop.local_hhem import LocalHHEMScorer,file_sha
from closed_loop.offline_network import OfflineSocketGuard

def main():
    ap=argparse.ArgumentParser();ap.add_argument('--protocol',required=True);args=ap.parse_args()
    protocol_path=Path(args.protocol);protocol=json.loads(protocol_path.read_text(encoding='utf-8'))
    root=Path.cwd().resolve()
    for rel,digest in protocol['code_sha256'].items():
        if file_sha(root/rel)!=digest:raise ValueError('FROZEN_CODE_CHANGED')
    output=root/protocol['output_relative_path'];output.mkdir(parents=True,exist_ok=False)
    started=time.monotonic();predictions=[];scores=[];failures=[]
    with OfflineSocketGuard() as guard:
        scorer=LocalHHEMScorer(protocol['model_directory'],protocol['model_manifest_sha256'],max_input_tokens=protocol['max_input_tokens'],cpu_threads=protocol['cpu_threads'])
        for dataset in protocol['datasets']:
            path=root/dataset['inputs_relative_path']
            if file_sha(path)!=dataset['inputs_sha256']:raise ValueError('INPUT_CHANGED')
            inputs=json.loads(path.read_text(encoding='utf-8'))
            for group in inputs:
                for row in group['responses']:
                    if time.monotonic()-started>protocol['max_wall_seconds']:raise TimeoutError('LOCAL_WALL_LIMIT')
                    if scorer.calls>=protocol['max_pairs']:raise ValueError('LOCAL_PAIR_LIMIT')
                    base=dict(dataset=dataset['name'],case_id=row['case_id'],source_id=group['source_id'])
                    try:
                        result=scorer.score(group['context'],row['response'])
                    except ValueError as exc:
                        failures.append({**base,'error':str(exc)});continue
                    prediction={**base,'statement':row['response'],'verdict':result['verdict']}
                    predictions.append(prediction);scores.append({**base,**result})
                    with (output/'predictions.jsonl').open('a',encoding='utf-8') as f:f.write(json.dumps(prediction,ensure_ascii=False)+'\n')
                    with (output/'scores.jsonl').open('a',encoding='utf-8') as f:f.write(json.dumps(scores[-1])+'\n')
                    print(json.dumps({**base,'completed':len(predictions)},ensure_ascii=False),flush=True)
        if guard.blocked_operations or guard.allowed_loopback_connections:raise ValueError('UNEXPECTED_NETWORK_OPERATION')
        receipt=dict(status='SEALED_COMPLETE' if not failures else 'SEALED_INCOMPLETE',protocol_sha256=file_sha(protocol_path),predictions_sha256=file_sha(output/'predictions.jsonl'),scores_sha256=file_sha(output/'scores.jsonl'),completed=len(predictions),failed=failures,local_inference_pairs=scorer.calls,elapsed_seconds=round(time.monotonic()-started,3),threshold=0.5,weights_training=False,Claude_calls=0,company_HTTP=0,blocked_network_operations=guard.blocked_operations,loading_info=scorer.loading_info)
    with (output/'receipt.json').open('x',encoding='utf-8') as f:json.dump(receipt,f,ensure_ascii=False,indent=2)
    print(json.dumps(receipt),flush=True)
if __name__=='__main__':main()
