"""Import-safe child worker: one bounded registry GET, no retries/fallback.

Runs in a separate process so a hung DNS/connect/read can be killed by the
parent's process-group timeout instead of outliving the socket timeout.
"""
import base64
import json
import sys
import time

_STDIN_CAP = 8193


def _read_request(stream):
    raw = stream.read(_STDIN_CAP)
    if len(raw) >= _STDIN_CAP:
        raise ValueError('STDIN_TOO_LARGE')
    from .package_registry import _reject_duplicate_keys,registry_url_allowed
    payload = json.loads(raw.decode('utf-8'),object_pairs_hook=_reject_duplicate_keys,
        parse_constant=lambda value:(_ for _ in ()).throw(ValueError('NONFINITE_JSON')))
    if not isinstance(payload, dict) or set(payload.keys()) != {'url', 'timeout', 'max_bytes'}:
        raise ValueError('MALFORMED_REQUEST')
    url = payload['url']
    timeout = payload['timeout']
    max_bytes = payload['max_bytes']
    if not isinstance(url, str) or not registry_url_allowed(url):
        raise ValueError('MALFORMED_REQUEST')
    if type(timeout) is bool or type(timeout) not in (int, float):
        raise ValueError('MALFORMED_REQUEST')
    if not (0 < timeout <= 60):
        raise ValueError('MALFORMED_REQUEST')
    if type(max_bytes) is not int or not (1 <= max_bytes <= 8_000_000):
        raise ValueError('MALFORMED_REQUEST')
    return url, timeout, max_bytes


def main():
    try:
        url, timeout, max_bytes = _read_request(sys.stdin.buffer)
        from .package_registry import RegistryHTTPClient

        deadline = time.monotonic() + timeout

        def check_deadline():
            if time.monotonic() > deadline:
                raise TimeoutError('WORKER_DEADLINE_EXCEEDED')

        response = RegistryHTTPClient().get(url, timeout, max_bytes, check_deadline=check_deadline)
        headers = dict(response.headers)
        if len(json.dumps(headers, separators=(',', ':'))) > 65536:
            raise ValueError('HEADERS_TOO_LARGE')
        body_b64 = base64.b64encode(response.body).decode('ascii')
        envelope = dict(status='ok', http_status=response.status, url=response.url,
                         headers=headers, body_b64=body_b64)
        sys.stdout.buffer.write(json.dumps(envelope, separators=(',', ':')).encode('utf-8'))
        sys.stdout.buffer.flush()
        return 0
    except Exception as exc:
        try:
            error=dict(status='error',error='REGISTRY_WORKER_FAILED')
            from .package_registry import RegistryTransportError,RegistryTransportTimeout
            from .archive_transport import ARCHIVE_DIAGNOSTIC_CODES
            if isinstance(exc,RegistryTransportTimeout):error['diagnostic_code']='TIMEOUT'
            elif isinstance(exc,RegistryTransportError):
                code=(str(exc) if str(exc) in ARCHIVE_DIAGNOSTIC_CODES
                      else getattr(exc,'diagnostic_code','UNCLASSIFIED_TRANSPORT_FAILURE'))
                if type(code) is str and code in ARCHIVE_DIAGNOSTIC_CODES:error['diagnostic_code']=code
            sys.stdout.buffer.write(json.dumps(error,
                                                separators=(',', ':')).encode('utf-8'))
            sys.stdout.buffer.flush()
        except Exception:
            pass
        return 2


if __name__ == '__main__':
    sys.exit(main())
