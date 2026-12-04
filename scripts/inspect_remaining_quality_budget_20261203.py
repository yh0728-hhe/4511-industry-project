"""Offline budget feasibility snapshot; never reserves, dispatches or edits limits."""
import copy,json
from pathlib import Path
from closed_loop.quality_dispatch_gate import Ledger,Limits,canonical_sha,file_sha

BASE=Path('coordination/quality_20261130')
def inspect(root):
 root=Path(root).resolve()
 protocol=json.loads((root/BASE/'protocol_fresh_retest_v6.json').read_text(encoding='utf-8'))
 auth=json.loads((root/BASE/'marr_complete_review_allocation_authorization_20261203.json').read_text(encoding='utf-8'))
 proposal=json.loads((root/BASE/'marr_complete_review_allocation_proposal_20261203.json').read_text(encoding='utf-8'))
 if auth['status']!='EXPLICIT_USER_APPROVAL' or auth['proposal_sha256']!=canonical_sha(proposal):raise ValueError('APPROVAL_BINDING')
 resources=copy.deepcopy(protocol['resources'])
 resources['allocation_ceiling']={ 'held_out_fixed_evidence_pairs':auth['allocation']['pair'],'evaluator_items_batched':auth['allocation']['evaluator'],'managed_retrieval_discovery':auth['allocation']['retrieval']}
 if auth['caps']!={'outer_CLI':resources['max_evaluation_outer_cli_total'],'source_HTTP':resources['max_new_source_http_total']}:raise ValueError('CAP_CHANGED')
 path=root/'results/scratch/workflow_20261130/quality_campaign_001/budget.jsonl';before=file_sha(path)
 ledger=Ledger(path,Limits(resources));usage=ledger.usage();problems=ledger.ready_problems()
 limits=ledger.limits
 prior=json.loads((root/BASE/'fresh_retest_phase_budget_proposal_20261202.json').read_text(encoding='utf-8'))
 phase=prior['max_new_calls_by_phase'];pair=phase['fixed_evidence_baseline_and_workflow_2_pairs_max16_each'];evaluation=sum(phase.values())-pair
 remaining=limits.total-usage['total_cli']
 result=dict(status='OFFLINE_FEASIBILITY_NOT_EXECUTION_AUTHORIZATION',ledger_sha256=before,usage=usage,ledger_problems=problems,active_limits=dict(total_cli=limits.total,allocation=limits.alloc,source_HTTP=limits.http),remaining=dict(total_cli=remaining,allocation={k:limits.alloc[k]-usage['by_kind'][k] for k in limits.alloc},source_HTTP=limits.http-usage['http']),original_complete_two_case_plan=dict(historical_plan_path=str((BASE/'fresh_retest_phase_budget_proposal_20261202.json').as_posix()),phase_maximums=phase,pair_maximum=pair,evaluator_maximum=evaluation,total_maximum=sum(phase.values()),maximum_plan_exceeds_remaining_by=max(0,sum(phase.values())-remaining),fits_current_remaining_budget=sum(phase.values())<=remaining and pair<=limits.alloc['pair']-usage['by_kind']['pair'] and evaluation<=limits.alloc['evaluator']-usage['by_kind']['evaluator']),interpretation='This is the original bounded full-plan reservation, not a lower bound on possible actual usage. It does not prove every redesigned evaluation is impossible. A fresh scope-complete prospective plan and allocation decision are required before dispatch; do not narrow acceptance or silently reuse exposed cases.',new_model_calls=0,new_source_HTTP=0,budget_modified=False,quality_gate_passed=False)
 if file_sha(path)!=before:raise ValueError('CONCURRENT_LEDGER_CHANGE')
 return result
if __name__=='__main__':print(json.dumps(inspect(Path(__file__).resolve().parents[1]),ensure_ascii=False,indent=2))
