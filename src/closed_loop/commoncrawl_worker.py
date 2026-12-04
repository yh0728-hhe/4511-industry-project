"""Import-safe child worker: one bounded Common Crawl HTTPS request."""
import base64
import json
import sys
import urllib.request
import urllib.error
from datetime import datetime

from .commoncrawl_index import CapturePointer
from . import commoncrawl_request

_STDIN_CAP = 8193
_USER_AGENT = 'closed_loop-commoncrawl-worker/1.0'


def _reject_duplicate_keys(pairs):
    seen = set()
    out = {}
    for k, v in pairs:
        if k in seen:
            raise ValueError('DUPLICATE_KEY')
        seen.add(k)
        out[k] = v
    return out


class _NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


def _check_timeout(timeout):
    if type(timeout) is bool or type(timeout) not in (int, float):
        raise ValueError('BAD_TIMEOUT')
    if not (timeout == timeout and 0 < timeout <= 60):
        raise ValueError('BAD_TIMEOUT')


def _capture_headers(items):
    headers = {};seen = set()
    for k, v in items:
        if not isinstance(k, str) or not isinstance(v, str):raise ValueError('BAD_HEADER')
        if len(headers) >= 100 or k.lower() in seen:raise ValueError('DUPLICATE_OR_EXCESS_HEADER')
        seen.add(k.lower());headers[k] = v
    if len(json.dumps(headers, separators=(',', ':')).encode('utf-8')) > 65536:
        raise ValueError('HEADERS_TOO_LARGE')
    return headers


def perform(payload):
    if not isinstance(payload, dict):
        raise ValueError('MALFORMED_PAYLOAD')
    mode = payload.get('mode')
    required = {'mode','homepage','collection','timeout'} if mode == 'index' else {'mode','pointer','collection','timeout'}
    if mode not in ('index','record') or set(payload) != required:raise ValueError('MALFORMED_PAYLOAD')
    timeout = payload.get('timeout')
    _check_timeout(timeout)

    if mode == 'index':
        homepage = payload['homepage']
        collection = payload['collection']
        url, headers = commoncrawl_request.build_index_request(homepage, collection)
        cap = 65536
    elif mode == 'record':
        pointer_data = payload['pointer']
        collection = payload['collection']
        required = {'url', 'captured_at', 'digest_sha1_base32', 'filename', 'offset', 'length'}
        if type(pointer_data) is not dict or set(pointer_data.keys()) != required:
            raise ValueError('BAD_POINTER')
        pointer = CapturePointer(
            url=pointer_data['url'],
            captured_at=datetime.fromisoformat(pointer_data['captured_at']),
            digest_sha1_base32=pointer_data['digest_sha1_base32'],
            filename=pointer_data['filename'],
            offset=pointer_data['offset'],
            length=pointer_data['length'],
        )
        url, headers = commoncrawl_request.build_record_request(pointer, collection)
        cap = pointer.length
    else:
        raise ValueError('BAD_MODE')

    req_headers = dict(headers)
    req_headers['User-Agent'] = _USER_AGENT
    request = urllib.request.Request(url, headers=req_headers, method='GET')

    opener = urllib.request.build_opener(_NoRedirect())
    try:
        resp = opener.open(request, timeout=timeout)
    except urllib.error.HTTPError as e:
        try:
            if e.url != url:raise ValueError('URL_MISMATCH')
            resp_headers = _capture_headers(e.headers.items() if e.headers else ())
            return dict(status=e.code,url=e.url,headers=resp_headers,body_b64='')
        finally:e.close()

    with resp:
        final_url = resp.url
        if final_url != url:
            raise ValueError('URL_MISMATCH')
        resp_headers = _capture_headers(resp.headers.items())
        body = resp.read(cap + 1)
        if len(body) > cap:
            raise ValueError('BODY_TOO_LARGE')
        status = resp.status
        if type(status) is not int or not 100 <= status <= 599:raise ValueError('BAD_STATUS')
        return dict(status=status, url=final_url, headers=resp_headers,
                    body_b64=base64.b64encode(body).decode('ascii'))


def main():
    try:
        raw = sys.stdin.buffer.read(_STDIN_CAP)
        if len(raw) >= _STDIN_CAP:
            raise ValueError('STDIN_TOO_LARGE')
        payload = json.loads(
            raw.decode('utf-8'),
            object_pairs_hook=_reject_duplicate_keys,
            parse_constant=lambda v: (_ for _ in ()).throw(ValueError('NONFINITE_JSON')),
        )
        if not isinstance(payload, dict):
            raise ValueError('MALFORMED_PAYLOAD')
        result = perform(payload)
        sys.stdout.write(json.dumps(result, separators=(',', ':')))
        return 0
    except Exception as exc:
        error={'error':'COMMONCRAWL_WORKER_FAILURE','error_type':type(exc).__name__}
        from .archive_transport import _transport_diagnostic_code
        if _transport_diagnostic_code(exc)=='TIMEOUT':error['diagnostic_code']='TIMEOUT'
        print(json.dumps(error))
        return 2


if __name__ == '__main__':
    sys.exit(main())
