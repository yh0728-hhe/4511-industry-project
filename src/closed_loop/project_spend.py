"""Shared conservative USD reservation ledger; no provider calls or billing claims.

Keep one fixed path across providers/tasks. Every reservation remains charged,
even after failure. Amounts are integer microdollars. A provider cost estimate
must be verified before using this ledger; it cannot establish a price itself.
"""
import json,os
from pathlib import Path
from .guards import BudgetStopped

LIMIT_MICRO_USD=5_000_000

def _count(value):
    if type(value) is not int or value<0:raise ValueError('NONNEGATIVE_INTEGER_MICRO_USD_REQUIRED')
    return value

class ProjectSpendLedger:
    def __init__(self,path,approval_sha256):
        self.path=Path(path)
        if type(approval_sha256) is not str or len(approval_sha256)!=64 or any(c not in '0123456789abcdef' for c in approval_sha256):raise ValueError('APPROVAL_HASH_REQUIRED')
        self.approval=approval_sha256

    def snapshot(self):
        reservations={};settled=set();violations=[]
        if self.path.exists():
            try:
                for line in self.path.read_text(encoding='utf-8').splitlines():
                    e=json.loads(line)
                    if e['approval_sha256']!=self.approval or e['limit_micro_usd']!=LIMIT_MICRO_USD:raise ValueError('APPROVAL_CHANGED')
                    ident=e['request_id']
                    if type(ident) is not str or not ident.strip():raise ValueError('INVALID_REQUEST_ID')
                    if e['event']=='RESERVE':
                        if ident in reservations:raise ValueError('DUPLICATE_RESERVATION')
                        amount=_count(e['reserved_micro_usd'])
                        if amount==0 or type(e['provider']) is not str or not e['provider'].strip():raise ValueError('RESERVATION_REQUIRED')
                        reservations[ident]=amount
                    elif e['event']=='USAGE':
                        if ident not in reservations or ident in settled:raise ValueError('USAGE_BINDING')
                        actual=_count(e['usage_estimate_micro_usd']);settled.add(ident)
                        if actual>reservations[ident]:violations.append(ident)
                    else:raise ValueError('UNKNOWN_EVENT')
            except (ValueError,KeyError,TypeError) as exc:raise BudgetStopped('PROJECT_SPEND_LEDGER_CORRUPT') from exc
        used=sum(reservations.values())
        if used>LIMIT_MICRO_USD:violations.append('TOTAL_OVER_CAP')
        return dict(limit_micro_usd=LIMIT_MICRO_USD,reserved_micro_usd=used,remaining_micro_usd=max(0,LIMIT_MICRO_USD-used),requests=reservations,settled=sorted(settled),violations=violations,actual_invoice_known=False)

    def _append(self,event,request_id,**values):
        self.path.parent.mkdir(parents=True,exist_ok=True)
        lock=self.path.with_suffix(self.path.suffix+'.lock')
        try:fd=os.open(lock,os.O_CREAT|os.O_EXCL|os.O_WRONLY,0o600)
        except FileExistsError:raise BudgetStopped('PROJECT_SPEND_SERIAL_LOCKED') from None
        try:
            os.close(fd);state=self.snapshot()
            if state['violations']:raise BudgetStopped('PROJECT_SPEND_PRIOR_VIOLATION')
            if event=='RESERVE':
                if request_id in state['requests']:raise BudgetStopped('PROJECT_SPEND_DUPLICATE_NO_RETRY')
                if values['reserved_micro_usd']>state['remaining_micro_usd']:raise BudgetStopped('PROJECT_USD5_CAP')
            elif request_id not in state['requests'] or request_id in state['settled']:raise BudgetStopped('PROJECT_SPEND_USAGE_BINDING')
            row=dict(event=event,request_id=request_id,approval_sha256=self.approval,limit_micro_usd=LIMIT_MICRO_USD,**values)
            with self.path.open('a',encoding='utf-8',newline='\n') as f:f.write(json.dumps(row,sort_keys=True)+'\n');f.flush();os.fsync(f.fileno())
            after=self.snapshot()
            if after['violations']:raise BudgetStopped('PROJECT_SPEND_RESERVATION_EXCEEDED')
            return after
        finally:lock.unlink(missing_ok=True)

    def reserve(self,request_id,provider,reserved_micro_usd):
        _count(reserved_micro_usd)
        if reserved_micro_usd==0 or type(request_id) is not str or not request_id.strip() or type(provider) is not str or not provider.strip():raise ValueError('EXPLICIT_REQUEST_PROVIDER_RESERVATION_REQUIRED')
        return self._append('RESERVE',request_id,provider=provider,reserved_micro_usd=reserved_micro_usd)

    def record_usage(self,request_id,usage_estimate_micro_usd):
        _count(usage_estimate_micro_usd)
        return self._append('USAGE',request_id,usage_estimate_micro_usd=usage_estimate_micro_usd)
