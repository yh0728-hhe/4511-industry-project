"""Explicit six-call development runner; no authorization is created here."""
import argparse,json
from pathlib import Path


def main(argv=None):
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--execute',action='store_true')
    args=parser.parse_args(argv)
    if not args.execute:
        print(json.dumps(dict(status='NOT_EXECUTED_EXPLICIT_EXECUTE_AND_ALLOCATION_APPROVAL_REQUIRED',model_calls=0,source_HTTP=0)));return 0
    from closed_loop.development_reallocation_gate import approved_development_reallocation
    from closed_loop.quality_dispatch_gate import LedgerError
    root=Path(__file__).resolve().parents[1]
    try:context=approved_development_reallocation(root)
    except (PermissionError,ValueError,OSError,KeyError,TypeError,LedgerError):
        print(json.dumps(dict(status='REALLOCATION_PREFLIGHT_REJECTED_NO_MODEL_CONSTRUCTED',model_calls=0,source_HTTP=0)));return 1
    # Imports below the approval gate; no real client is constructed above it.
    from datetime import datetime,timezone,timedelta
    from types import SimpleNamespace
    from closed_loop.contracts import CompanySeed,RunRequest
    from closed_loop.guards import CallBudget
    from closed_loop.native_support import NativeBinding,get_llm,HumanMessage
    from closed_loop.discovery_workflow import make_backend_factory
    from closed_loop.package_workflow import _forbidden_env_present,_verify_subscription_auth
    from closed_loop.development_review_execution import execute_development_review
    exe=r'C:\Users\user1\.local\bin\claude.exe'
    if _forbidden_env_present() or not _verify_subscription_auth(exe):
        print(json.dumps(dict(status='EXISTING_SUBSCRIPTION_AUTH_NOT_VERIFIED',model_calls=0,source_HTTP=0)));return 1
    protocol=context['protocol']
    request=RunRequest(CompanySeed('marr-labs','Marr Labs','www.marrlabs.com'),
      'Source-grounded exposed development reference and report diagnosis only; never an investment outcome test.',
      datetime.fromisoformat(protocol['historical_cutoff']), 'MARR_PUBLIC_ARCHIVE_AND_FRESH_REPORT_ONLY',
      protocol['model'],'dated-compact-development-v1',datetime.now(timezone.utc)+timedelta(seconds=420),6,0,1,1)
    budget=CallBudget(request)
    class Invoker:
        def __init__(self,folder):
            from closed_loop.quality_dispatch_gate import canonical_sha
            self.folder=folder;self.backends=[]
            bindings=dict(proposal_sha256=canonical_sha(context['proposal']),freeze_sha256=context['freeze_sha256'],authorization_sha256=context['authorization_sha256'],requested_model_alias=protocol['model'],resolved_model_version='UNKNOWN',inner_inference_and_invoice='UNKNOWN',source_only_reference_before_report_review=True,development_exposed=True,independent_holdout=False,quality_gate_passed=False)
            with (folder/'execution_bindings.json').open('x',encoding='utf-8') as stream:json.dump(bindings,stream,indent=2)

        @property
        def process_count(self):return sum(b.process_count for b in self.backends)
        def invoke(self,schema,prompt,stage):
            budget.check();backend=make_backend_factory(request,exe,stream_output=True,effort='low')(budget,self.folder/stage)
            backend.max_process_count=1;self.backends.append(backend)
            view=SimpleNamespace(company_id='marr-labs',mandate=request.mandate,as_of=request.as_of.isoformat(),fact_revision=0,argument_revision=0,qa_pairs=())
            with NativeBinding(backend,budget,view).activate():return get_llm(temperature=0).with_structured_output(schema).invoke([HumanMessage(prompt)])
    questions=[dict(question_id='q'+str(i+1),question=q) for i,q in enumerate(protocol['questions'])]
    result=execute_development_review(root=root,prepared=context['prepared'],questions=questions,
      ledger=context['ledger'],invoker_factory=Invoker,
      output=root/'results/scratch/workflow_20261130/marr_dated_complete_development_20261203_001',
      unit_namespace='MARR-DATED-COMPLETE-DEVELOPMENT-20261203-001')
    print(json.dumps({k:result[k] for k in ('status','actual_CLI','source_HTTP','quality_gate_passed')}))
    return 0 if result['status']=='EXPOSED_DEVELOPMENT_DIAGNOSTIC_COMPLETED_NOT_ACCEPTANCE' else 1

if __name__=='__main__':raise SystemExit(main())
