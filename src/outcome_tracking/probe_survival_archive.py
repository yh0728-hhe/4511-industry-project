"""Bounded archive evidence probe: 3 indexes plus at most 3 readable replays."""
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import re
from urllib.parse import urlencode
import urllib.request

ROOT = Path(__file__).resolve().parents[2]
META = ROOT/'data/metadata/survival_no_funding_20261107'
CACHE = ROOT/'data/interim/survival_no_funding/raw_archives'


def probe(target):
    cid, domain = target
    index = 'https://web.archive.org/cdx/search/cdx?'+urlencode(dict(url=domain+'/',
        matchType='exact', output='json', fl='timestamp,original,digest,statuscode',
        filter='statuscode:200', to='20260404', limit='-3'))
    out = dict(company_id=cid, index_url=index, observed_utc=datetime.now(timezone.utc).isoformat(),
        archived_replay_verified=False, request_cap=2, requests_attempted=0)
    for phase in ('index', 'replay'):
        if phase == 'replay':
            captures = out.get('captures', [])
            if not captures:
                break
            stamp, original = captures[-1][:2]
            url = 'https://web.archive.org/web/'+stamp+'id_/'+original
            out['replay_url'] = url
        else:
            url = index
        out['requests_attempted'] += 1
        try:
            req = urllib.request.Request(url, headers={'User-Agent':'Mozilla/5.0 (academic public company survival research)'})
            with urllib.request.urlopen(req, timeout=12) as response:
                body = response.read(1500000)
                status = response.status
                memento = response.headers.get('Memento-Datetime','')
            (CACHE/(cid+'-'+phase+'.txt')).write_bytes(body)
            out[phase+'_http_status'] = status
            out[phase+'_content_sha256'] = hashlib.sha256(body).hexdigest()
            if phase == 'index':
                data = json.loads(body)
                out['captures'] = data[1:] if data and data[0][0]=='timestamp' else []
            else:
                text = re.sub('<[^>]+>', ' ', body.decode('utf-8','replace'))
                out['memento_datetime'] = memento
                out['archived_replay_verified'] = bool(memento and status==200)
                out['closure_phrase_observed'] = bool(re.search('wind down operations|decision to shut|shutting down', text, re.I))
        except Exception as error:
            out[phase+'_error_type'] = type(error).__name__
            break
    return out


if __name__ == '__main__':
    CACHE.mkdir(parents=True, exist_ok=True)
    path = META/'archive_probe_observations.json'
    if path.exists():
        print('Existing probe retained: no automatic retry')
    else:
        with ThreadPoolExecutor(max_workers=2) as pool:
            results = list(pool.map(probe, [('dgi-apparel','www.dgiapparel.com'),
                ('engines','www.engines.dev'), ('RM-skygaze','skygaze.io')]))
        path.write_text(json.dumps(results,indent=2)+'\n',encoding='utf-8')
        print(json.dumps(results))
