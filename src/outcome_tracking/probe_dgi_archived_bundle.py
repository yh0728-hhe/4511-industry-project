"""Read the archived JS asset referenced by DGI's verified historical HTML."""
from datetime import datetime, timezone
import hashlib
import gzip
import json
from pathlib import Path
import re
import urllib.request

ROOT = Path(__file__).resolve().parents[2]
META = ROOT/'data/metadata/survival_no_funding_20261107'
CACHE = ROOT/'data/interim/survival_no_funding/raw_archives'
output = META/'dgi_archived_bundle.json'
existing = json.loads(output.read_text(encoding='utf-8')) if output.exists() else None
html = (CACHE/'dgi-apparel-replay.txt').read_text(encoding='utf-8')
match = re.search(r'<script[^>]+src="(/assets/[^\"]+\.js)"', html)
if not match:
    raise SystemExit('No referenced asset')
url = 'https://web.archive.org/web/20260214044304id_/https://www.dgiapparel.com'+match.group(1)
result = dict(url=url, requests_attempted=1, observed_utc=datetime.now(timezone.utc).isoformat(),
    archive_HTML_capture='20260214044304', archived_JS_render_verified=False)
try:
    cache_path = CACHE/'dgi-apparel-referenced-bundle.js'
    if existing:
        if not cache_path.exists():
            raise RuntimeError('Prior request failed; no automatic retry')
        body=cache_path.read_bytes()
        result=existing
        result['offline_cached_reparse']=True
    else:
        with urllib.request.urlopen(urllib.request.Request(url, headers={'User-Agent':'Mozilla/5.0'}), timeout=12) as response:
            body=response.read(4000000)
            result.update(http_status=response.status,memento_datetime=response.headers.get('Memento-Datetime',''))
        cache_path.write_bytes(body)
    decoded = gzip.decompress(body) if body.startswith(b'\x1f\x8b') else body
    text=decoded.decode('utf-8','replace')
    result['decoded_content_sha256']=hashlib.sha256(decoded).hexdigest()
    result['content_sha256']=hashlib.sha256(body).hexdigest()
    result['closure_phrase_present']='wind down operations at DGI Apparel' in text
    result.pop('excerpt',None)
    result['limitation']='Standalone bundle content check; separate offline-render verification records whether the historical route was reconstructed. Memento date must be checked against cutoff.'
except Exception as error:
    result['error_type']=type(error).__name__
output.write_text(json.dumps(result,indent=2)+'\n',encoding='utf-8')
print(json.dumps(result))
