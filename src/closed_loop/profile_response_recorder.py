"""Claude draft and own-method refinement; Codex exact-header-type hardening. Serial caller only."""
from pathlib import Path
import json
import hashlib
import math
import copy


class ResponseRecorder:
    def __init__(self, inner, root, max_requests=2):
        if type(max_requests) is not int or isinstance(max_requests, bool):
            raise ValueError("max_requests must be an exact int")
        if not (1 <= max_requests <= 2):
            raise ValueError("max_requests out of range")
        self._inner = inner
        self._root = Path(root)
        self._max_requests = max_requests
        self._dir_created = False
        self._attempts = 0
        self._used_urls = set()
        self._rows = []

    def _ensure_root(self):
        if not self._dir_created:
            self._root.mkdir(parents=True, exist_ok=False)
            self._dir_created = True

    @staticmethod
    def _validate_inputs(url, timeout, max_bytes, check_deadline):
        if not isinstance(url, str) or url.strip() == "":
            raise ValueError("url must be a nonblank string")
        if isinstance(timeout, bool) or not isinstance(timeout, (int, float)):
            raise ValueError("timeout must be int or float, not bool")
        if not math.isfinite(timeout):
            raise ValueError("timeout must be finite")
        if not (0 < timeout <= 10):
            raise ValueError("timeout out of range")
        if type(max_bytes) is not int or isinstance(max_bytes, bool):
            raise ValueError("max_bytes must be an exact int")
        if not (1 <= max_bytes <= 524288):
            raise ValueError("max_bytes out of range")
        if not callable(check_deadline):
            raise ValueError("check_deadline must be callable")

    @staticmethod
    def _validate_response(response, url, max_bytes):
        status = getattr(response, "status", None)
        if type(status) is not int or isinstance(status, bool):
            raise ValueError("response.status must be an exact int")
        if not (100 <= status <= 599):
            raise ValueError("response.status out of range")
        resp_url = getattr(response, "url", None)
        if type(resp_url) is not str or resp_url != url:
            raise ValueError("response.url must equal requested url exactly")
        headers = getattr(response, "headers", None)
        if type(headers) is not dict:
            raise ValueError("response.headers must be a dict")
        if len(headers) > 100:
            raise ValueError("response.headers too many fields")
        for k, v in headers.items():
            if type(k) is not str or type(v) is not str:
                raise ValueError("response.headers must be dict of str:str")
        serialized = json.dumps(headers).encode("utf-8")
        if len(serialized) > 65536:
            raise ValueError("response.headers serialized too large")
        body = getattr(response, "body", None)
        if type(body) is not bytes:
            raise ValueError("response.body must be exact bytes")
        if len(body) > max_bytes:
            raise ValueError("response.body exceeds max_bytes")
        return status, resp_url, headers, body

    def get(self, url, timeout, max_bytes, check_deadline=lambda: None):
        self._validate_inputs(url, timeout, max_bytes, check_deadline)

        check_deadline()

        self._ensure_root()

        if url in self._used_urls:
            raise ValueError("repeated url rejected")

        if self._attempts >= self._max_requests:
            raise ValueError("max_requests cap reached")

        self._attempts += 1
        attempt_index = self._attempts
        self._used_urls.add(url)

        suffix = "%03d" % attempt_index
        body_path = self._root / ("response_%s.body" % suffix)
        response_meta_path = self._root / ("response_%s.response.json" % suffix)
        attempt_path = self._root / ("response_%s.attempt.json" % suffix)

        attempt_record = {"url": url, "status": "DISPATCHING"}
        attempt_path.write_text(json.dumps(attempt_record), encoding="utf-8")

        try:
            response = self._inner.get(url, timeout, max_bytes, check_deadline)

            status, resp_url, headers, body = self._validate_response(
                response, url, max_bytes
            )

            headers_snapshot = copy.deepcopy(headers)

            body_path.write_bytes(body)
            body_sha256 = hashlib.sha256(body).hexdigest()

            response_meta = {
                "status": status,
                "url": resp_url,
                "headers": headers_snapshot,
            }
            response_meta_path.write_text(
                json.dumps(response_meta), encoding="utf-8"
            )

            check_deadline()

            row = {
                "request_url": url,
                "status": status,
                "response_url": resp_url,
                "headers": headers_snapshot,
                "body_file": body_path.name,
                "body_sha256": body_sha256,
            }

            completed_record = {
                "url": url,
                "status": "COMPLETED",
                "http_status": status,
            }
            attempt_path.write_text(json.dumps(completed_record), encoding="utf-8")

            self._rows.append(row)

            return response
        except Exception as e:
            failed_record = {
                "url": url,
                "status": "FAILED",
                "error_type": type(e).__name__,
            }
            try:
                attempt_path.write_text(json.dumps(failed_record), encoding="utf-8")
            except Exception:
                pass
            raise

    def entries(self):
        return copy.deepcopy(self._rows)
