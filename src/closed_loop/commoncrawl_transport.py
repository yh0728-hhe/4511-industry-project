"""One process-isolated Common Crawl request, no retry, admission or fallback."""
import base64
from dataclasses import asdict
import json
import math
from pathlib import Path
import subprocess
import sys
from .archive_transport import HTTPResponse, RetrievalFailed
from .cli_backend import ProcessExecutor
from .guards import BudgetStopped
from .source_process_errors import completed_source_timeout
from .commoncrawl_request import build_index_request, build_record_request

_SRC_ROOT=str(Path(__file__).resolve().parent.parent)


def worker_argv():
    bootstrap=f'import sys,runpy;sys.path.insert(0,{_SRC_ROOT!r});runpy.run_module("closed_loop.commoncrawl_worker",run_name="__main__")'
    return [sys.executable,'-X','utf8','-c',bootstrap]


def _pairs(items):
    value={}
    for k,v in items:
        if k in value:raise ValueError('DUPLICATE_CHILD_KEY')
        value[k]=v
    return value


def _reject(_):raise ValueError('NONFINITE_CHILD_NUMBER')


class IsolatedCommonCrawlHTTPClient:
    def __init__(self,executor=None):
        self.executor=executor if executor is not None else ProcessExecutor()

    def fetch_index(self,homepage,collection,*,timeout,check_deadline=lambda:None):
        url,_=build_index_request(homepage,collection)
        payload=dict(mode='index',homepage=homepage,collection=collection,timeout=timeout)
        return self._request(payload,url,65536,timeout,check_deadline)

    def fetch_record(self,pointer,collection,*,timeout,check_deadline=lambda:None):
        url,_=build_record_request(pointer,collection)
        data=asdict(pointer);data['captured_at']=pointer.captured_at.isoformat()
        payload=dict(mode='record',pointer=data,collection=collection,timeout=timeout)
        return self._request(payload,url,pointer.length,timeout,check_deadline)

    def _request(self,payload,expected_url,limit,timeout,check_deadline):
        if type(timeout) not in (int,float) or not 0<timeout<=60 or not math.isfinite(timeout):
            raise RetrievalFailed('COMMONCRAWL_REQUEST_BOUNDS')
        raw=json.dumps(payload,separators=(',',':')).encode('utf-8')
        if len(raw)>8192:raise RetrievalFailed('COMMONCRAWL_REQUEST_BOUNDS')
        check_deadline()
        try:
            code,stdout,_=self.executor.run(worker_argv(),raw,timeout)
        except subprocess.TimeoutExpired:
            check_deadline()
            raise BudgetStopped('COMMONCRAWL_REQUEST_TIMEOUT') from None
        except BudgetStopped:raise
        except Exception:raise RetrievalFailed('COMMONCRAWL_TRANSPORT_ERROR') from None
        check_deadline()
        if completed_source_timeout(code,stdout,worker='commoncrawl'):
            raise BudgetStopped('COMMONCRAWL_REQUEST_TIMEOUT')
        try:
            if type(code) is not int or code!=0 or type(stdout) is not bytes or len(stdout)>524288:raise ValueError()
            value=json.loads(stdout.decode('utf-8'),object_pairs_hook=_pairs,parse_constant=_reject,parse_float=_reject)
            if type(value) is not dict or set(value)!={'status','url','headers','body_b64'}:raise ValueError()
            if type(value['status']) is not int or not 100<=value['status']<=599 or value['url']!=expected_url:raise ValueError()
            headers=value['headers']
            if (type(headers) is not dict or len(headers)>100 or
                    any(type(k) is not str or type(v) is not str for k,v in headers.items()) or
                    len({k.lower() for k in headers})!=len(headers) or
                    len(json.dumps(headers).encode('utf-8'))>65536):raise ValueError()
            encoded=value['body_b64']
            if type(encoded) is not str or len(encoded)>4*((limit+2)//3):raise ValueError()
            body=base64.b64decode(encoded,validate=True)
            if len(body)>limit:raise ValueError()
            return HTTPResponse(value['status'],value['url'],dict(headers),body)
        except (ValueError,TypeError,KeyError,UnicodeError,RecursionError,OverflowError):
            raise RetrievalFailed('INVALID_COMMONCRAWL_CHILD_RESPONSE') from None
