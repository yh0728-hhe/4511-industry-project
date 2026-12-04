"""Schema checks for internally verified hints, not provenance authentication.

Trusted caller must derive hints from hash-checked archived HTML and admit its
source independently. A matching source ID is not proof of target content.
"""
import re
from datetime import datetime, timezone
from urllib.parse import urlsplit, parse_qs

def validate_source_hints(hints, *, company_id, domain, source_id, observed_at):
    err = ValueError('INVALID_SOURCE_HINTS')
    try:
        if type(hints) not in (list, tuple) or len(hints) > 16:
            raise err
        for s in (company_id, domain, source_id):
            if type(s) is not str or not s:
                raise err
        if type(observed_at) is not datetime or observed_at.tzinfo is None or observed_at.utcoffset() is None:
            raise err

        allowed_keys = {'subject_id', 'url', 'path', 'label', 'observed_at',
                         'found_in_source_id', 'target_content_verified'}
        sensitive = re.compile(r'(?:^|_)(token|password|secret|auth|api_key|key|code)(?:_|$)', re.I)
        ctrl = re.compile(r'[\x00-\x1f\x7f]')
        dot_bypass = re.compile(r'(?:%2e|%2f|%5c)', re.I)

        results = []
        seen = set()

        for h in hints:
            if type(h) is not dict or set(h.keys()) != allowed_keys:
                raise err

            subject_id = h['subject_id']
            url = h['url']
            path = h['path']
            label = h['label']
            h_observed_at = h['observed_at']
            found_in_source_id = h['found_in_source_id']
            verified = h['target_content_verified']

            if type(subject_id) is not str or subject_id != company_id:
                raise err
            if type(found_in_source_id) is not str or found_in_source_id != source_id:
                raise err
            if verified is not False or type(verified) is not bool:
                raise err
            if type(label) is not str or len(label) > 160 or ctrl.search(label):
                raise err

            if type(h_observed_at) is not str:
                raise err
            try:
                parsed = datetime.fromisoformat(h_observed_at)
            except Exception:
                raise err
            if parsed.tzinfo is None or parsed.utcoffset() is None:
                raise err
            if parsed.astimezone(timezone.utc) != observed_at.astimezone(timezone.utc):
                raise err

            if type(url) is not str or len(url) > 1024 or ctrl.search(url):
                raise err

            parts = urlsplit(url)
            if parts.scheme not in ('http', 'https'):
                raise err
            if '@' in (parts.netloc or ''):
                raise err
            hostname = parts.hostname
            if hostname != domain:
                raise err
            port = parts.port
            if port is not None:
                default = 80 if parts.scheme == 'http' else 443
                if port != default:
                    raise err
            if '#' in url:
                raise err
            # path params (old-style ;param) check on path segments
            if ';' in parts.path:
                raise err
            url_path = parts.path or '/'

            if type(path) is not str or len(path) > 512:
                raise err
            expected = url_path
            if parts.query:
                expected = url_path + '?' + parts.query
            if path != expected:
                raise err

            if '\\' in path or any(segment in ('.','..') for segment in parts.path.split('/')) or dot_bypass.search(path):
                raise err
            if ctrl.search(path):
                raise err

            if parts.query:
                qs = parse_qs(parts.query, keep_blank_values=True)
                for k in qs:
                    if sensitive.search(k):
                        raise err

            dup_key = (subject_id, path, found_in_source_id)
            if dup_key in seen:
                raise err
            seen.add(dup_key)

            results.append(dict(h))

        return tuple(results)
    except ValueError:
        raise err
    except Exception:
        raise err
