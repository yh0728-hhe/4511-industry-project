"""Reconstruct DGI's historical homepage with archived inputs and NO live assets."""
from datetime import date, datetime, timezone
from email.utils import parsedate_to_datetime
import gzip
import hashlib
import json
from pathlib import Path
from urllib.parse import urlsplit
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[2]
META = ROOT/'data/metadata/survival_no_funding_20261107'
CACHE = ROOT/'data/interim/survival_no_funding/raw_archives'


def verify():
    bundle = json.loads((META/'dgi_archived_bundle.json').read_text(encoding='utf-8'))
    probes = json.loads((META/'archive_probe_observations.json').read_text(encoding='utf-8'))
    document = next(r for r in probes if r['company_id']=='dgi-apparel')
    dates = [parsedate_to_datetime(x['memento_datetime']).date() for x in (document,bundle)]
    if not all(d <= date(2026,4,4) for d in dates):
        raise ValueError('Archive input is after historical cutoff')
    archived_html = (CACHE/'dgi-apparel-replay.txt').read_bytes()
    raw_js = (CACHE/'dgi-apparel-referenced-bundle.js').read_bytes()
    if hashlib.sha256(archived_html).hexdigest()!=document['replay_content_sha256'] or hashlib.sha256(raw_js).hexdigest()!=bundle['content_sha256']:
        raise ValueError('Archive input hash mismatch')
    javascript = gzip.decompress(raw_js) if raw_js.startswith(b'\x1f\x8b') else raw_js
    asset_path = urlsplit(bundle['url'].split('id_/',1)[1]).path
    served, blocked = [], []
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch(headless=True,
            executable_path='C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe')
        context = browser.new_context(service_workers='block')
        def route(request):
            parts = urlsplit(request.request.url)
            if parts.hostname in ('www.dgiapparel.com','dgiapparel.com') and parts.path in ('/',''):
                served.append('ARCHIVED_HTML')
                request.fulfill(status=200,content_type='text/html',body=archived_html)
            elif parts.hostname in ('www.dgiapparel.com','dgiapparel.com') and parts.path==asset_path:
                served.append('ARCHIVED_REFERENCED_JS')
                request.fulfill(status=200,content_type='application/javascript',body=javascript)
            else:
                blocked.append(request.request.url)
                request.abort()
        context.route('**/*', route)
        page=context.new_page()
        page.goto('https://www.dgiapparel.com/',wait_until='domcontentloaded',timeout=15000)
        page.wait_for_timeout(1000)
        text=page.locator('body').inner_text(timeout=4000)
        verified = 'wind down operations at DGI Apparel' in text and 'ARCHIVED_REFERENCED_JS' in served
        record=dict(company_id='dgi-apparel', verified=verified, live_network_requests=0,
            method='OFFLINE_RECONSTRUCTION_USING_TWO_PRE_CUTOFF_ARCHIVED_INPUTS',
            observed_utc=datetime.now(timezone.utc).isoformat(),
            archived_HTML_memento=document['memento_datetime'], archived_JS_memento=bundle['memento_datetime'],
            closure_statement_evidenced_no_later_than=max(dates).isoformat(),
            actual_shutdown_date='UNKNOWN', served_input_types=served, blocked_live_asset_requests=len(blocked),
            visible_word_count=len(text.split()), rendered_text_sha256=hashlib.sha256(text.encode()).hexdigest(),
            evidence_summary='Company wind-down notice is visibly rendered from archived homepage HTML and its referenced archived JS. Not a single complete original replay: capture dates differ and latest input supplies the evidence upper bound.')
        (META/'dgi_archived_render_verification.json').write_text(json.dumps(record,indent=2)+'\n',encoding='utf-8')
        context.close()
        browser.close()
        return record


if __name__=='__main__':
    print(json.dumps(verify()))
