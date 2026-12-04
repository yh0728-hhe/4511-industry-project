"""Same-origin local research UI assets; no model calls, CDN or source requests."""
import html

PAGE = """<!doctype html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<meta name="research-session" content="__SESSION_TOKEN__"><title>Historical Research Workspace</title>
<link rel="stylesheet" href="/assets/research.css"><script src="/assets/research.js" defer></script></head>
<body><main><header><p class="eyebrow">CLOSED-LOOP DUE DILIGENCE</p><h1>Historical research workspace</h1>
<p class="intro">Review source-grounded findings, essential unknowns, and the next diligence questions.</p>
<p class="notice">Local development version. Analysis quality has not yet passed acceptance.</p></header>
<section class="card" aria-labelledby="choose-title"><h2 id="choose-title">Start a research task</h2>
<p>Choose a company from the historical identity list. Research starts only when you select Start research.</p>
<label for="search">Find a company</label><input id="search" type="search" placeholder="Search by company name" autocomplete="off">
<label for="company">Company</label><select id="company" disabled><option value="">Loading companies…</option></select>
<p id="catalog-note" class="muted"></p><button id="start" disabled>Start research</button>
<p id="error" class="error" role="alert" hidden></p></section>
<section id="job" class="card" aria-labelledby="job-title" hidden><div class="section-head"><h2 id="job-title">Task progress</h2><span id="status" class="badge">Not started</span></div>
<p id="job-company"></p><p id="progress" role="status" aria-live="polite"></p>
<div class="actions"><button id="cancel" class="secondary">Cancel task</button><button id="reconnect" class="secondary" hidden>Check status</button></div>
<p id="leave-note" class="muted">Closing this page does not cancel the task. Use Cancel task first.</p></section>
<section id="report" class="card" aria-labelledby="report-title" hidden><p class="eyebrow">RESEARCH REPORT</p><h2 id="report-title">Findings</h2>
<p id="report-scope" class="muted"></p><p id="decision" class="badge"></p><p id="summary" class="summary"></p>
<h3>Questions to resolve</h3><ul id="questions"></ul><h3>Evidence retained</h3><ul id="sources" class="sources"></ul>
<details><summary>Interpretation and limits</summary><ul id="limits"></ul></details>
<button id="download" class="secondary">Download report JSON</button></section>
<footer>Historical evidence availability is not a fundraising transaction date. Missing evidence remains unknown.</footer>
</main></body></html>"""

CSS = """:root{font:16px/1.55 system-ui,-apple-system,BlinkMacSystemFont,'Segoe UI',sans-serif;color:#17263b;background:#f0f4f9}*{box-sizing:border-box}body{margin:0}main{max-width:1000px;margin:auto;padding:3rem 1.25rem}header{margin-bottom:2rem}.eyebrow{font-size:.875rem;font-weight:750;letter-spacing:.12em;color:#3f5f8e;margin:0 0 .5rem}h1{font-size:clamp(2rem,5vw,3rem);line-height:1.15;letter-spacing:-.035em;margin:.5rem 0 1rem}h2{font-size:1.4rem;margin:0 0 .75rem}h3{font-size:1.1rem;margin:1.5rem 0 .5rem}.intro{font-size:1.125rem;max-width:720px;color:#45566e}.notice{background:#fff3cc;border-left:4px solid #b98619;padding:.75rem 1rem;font-size:.95rem;border-radius:4px}.card{background:#fff;border:1px solid #d5deeb;border-radius:14px;padding:1.75rem;margin:1.25rem 0;box-shadow:0 5px 20px #20335208}.card>p:first-of-type{margin-top:.25rem}label{display:block;font-size:.95rem;font-weight:650;margin:.9rem 0 .4rem}input,select{width:100%;border:1px solid #91a3bd;border-radius:7px;padding:.75rem;font:inherit;background:#fff;color:inherit}select{appearance:none;background-image:linear-gradient(45deg,transparent 50%,#45566e 50%),linear-gradient(135deg,#45566e 50%,transparent 50%);background-position:calc(100% - 19px) 50%,calc(100% - 13px) 50%;background-size:6px 6px;background-repeat:no-repeat;padding-right:2.5rem}button{font:inherit;font-weight:650;background:#234d84;color:#fff;border:1px solid #234d84;border-radius:7px;padding:.7rem 1.15rem;cursor:pointer;margin-top:.7rem}button.secondary{background:#fff;color:#234d84}button:disabled{opacity:.5;cursor:default}button:focus-visible,input:focus-visible,select:focus-visible,a:focus-visible{outline:3px solid #6b9edf;outline-offset:3px}.muted,footer{color:#58697e;font-size:.95rem}.error{color:#9b2332;background:#fff0f1;padding:.75rem;border-radius:6px}.section-head{display:flex;align-items:center;justify-content:space-between;gap:1rem;flex-wrap:wrap}.badge{display:inline-block;background:#e8eef8;color:#264d80;border-radius:999px;font-weight:650;font-size:.9rem;padding:.35rem .8rem}.summary{white-space:pre-wrap;overflow-wrap:anywhere}.actions{display:flex;gap:.7rem;flex-wrap:wrap}ul{padding-left:1.25rem}li{margin:.5rem 0;overflow-wrap:anywhere}a{color:#234d84}.sources li{padding:.65rem 0;border-bottom:1px solid #e2e8f1}.source-meta{display:block;font-size:.9rem;color:#58697e}details{padding:1rem 0}details summary{cursor:pointer;font-weight:650}footer{padding:1rem .25rem}[hidden]{display:none!important}@media(max-width:600px){main{padding:1.5rem .9rem}.card{padding:1.1rem}button{width:100%}}"""

JS = r"""'use strict';
const el = id => document.getElementById(id);
const token = document.querySelector('meta[name="research-session"]').content;
const terminal = new Set(['SUCCEEDED','FAILED','CANCELLED','INTERRUPTED']);
const labels = {QUEUED:'Queued',RUNNING:'Researching',CANCELLING:'Stopping',SUCCEEDED:'Run complete',FAILED:'Run failed',CANCELLED:'Cancelled',INTERRUPTED:'Interrupted'};
let companies = [], current = null, timer = null, closed = false, latestReport = null, starting = false, startUnconfirmed = false;
const storageKey = 'research-task:' + token;
function persist() { try { sessionStorage.setItem(storageKey,JSON.stringify({row:current,startUnconfirmed})); return true; } catch (_) { startUnconfirmed = true; error('Browser session storage is unavailable. Enable it before starting research; ask the session owner about any existing task.'); return false; } }
function error(message) { el('error').textContent = message; el('error').hidden = !message; }
async function api(body) {
  const controller = new AbortController(); const timeout = setTimeout(() => controller.abort(),15000);
  try {
    const response = await fetch('/api/jobs',{method:'POST',headers:{'Content-Type':'application/json','X-Research-Token':token},body:JSON.stringify(body),signal:controller.signal,cache:'no-store'});
    const data = await response.json(); if (!response.ok || data.ok !== true) throw new Error('operation failed'); return data.result;
  } finally { clearTimeout(timeout); }
}
function controls() {
  const active = starting || startUnconfirmed || (current && !terminal.has(current.status));
  el('company').disabled = !!active; el('search').disabled = !!active;
  el('start').disabled = !!active || !el('company').value;
}
function renderChoices() {
  const selected = el('company').value; const term = el('search').value.toLowerCase().trim();
  el('company').replaceChildren(new Option('Choose a company',''));
  for (const company of companies) if (company.name.toLowerCase().includes(term)) el('company').add(new Option(company.name,company.company_ref));
  if (Array.from(el('company').options).some(o => o.value === selected)) el('company').value = selected;
  controls();
}
function progress(row) {
  current = row; startUnconfirmed = false; persist(); el('job').hidden = false; el('status').textContent = labels[row.status] || 'Status unavailable'; el('job').dataset.state = row.status;
  el('cancel').hidden = terminal.has(row.status); el('cancel').disabled = row.status === 'CANCELLING';
  el('leave-note').hidden = terminal.has(row.status); el('reconnect').hidden = true;
  const messages = {QUEUED:'Task accepted. Waiting to begin.',RUNNING:'Collecting and reviewing historical evidence.',CANCELLING:'Cancellation requested. Waiting for the worker to stop.',SUCCEEDED:'The research run is complete. Its findings still require quality review.',FAILED:'The task stopped after an error. It will not restart automatically.',CANCELLED:'The worker has stopped or the queued task was cancelled.',INTERRUPTED:'The task was interrupted. No automatic restart is scheduled.'};
  el('progress').textContent = messages[row.status] || 'Check the task status before starting another task.'; controls();
}
function schedule() { clearTimeout(timer); if (!closed && current && !terminal.has(current.status)) timer = setTimeout(check,2000); }
async function check() {
  clearTimeout(timer); if (!current || closed) return; const checkedId = current.job_id;
  try {
    const row = await api({operation:'job_status',job_id:checkedId});
    if (closed || current?.job_id !== checkedId) return;
    if (row.job_id !== checkedId) throw new Error('job mismatch'); progress(row);
    if (row.status === 'SUCCEEDED') {
      try { const report = await api({operation:'job_report',job_id:checkedId}); if (!closed && current?.job_id === checkedId) showReport(report); }
      catch (_) { if (current?.job_id === checkedId) { error('The run completed, but the report could not be loaded. Check status to try loading it again.'); el('reconnect').hidden = false; } }
    } else schedule();
  } catch (_) { if (current?.job_id === checkedId) { error('Connection lost. Check status to reconnect to this same task.'); el('reconnect').hidden = false; } }
}
function list(id,items,empty) {
  const node = el(id); node.replaceChildren();
  for (const text of Array.isArray(items) && items.length ? items : [empty]) { const li = document.createElement('li'); li.textContent = String(text); node.append(li); }
}
function showReport(report) {
  latestReport = report; el('report-title').textContent = report.company_name || 'Research findings';
  el('report-scope').textContent = report.historical_cutoff ? 'Historical cutoff: ' + report.historical_cutoff : 'Historical cutoff not recorded in this report.';
  el('decision').textContent = {MORE_DILIGENCE:'Further diligence needed',INVEST:'Proposed outcome: Invest',PASS:'Proposed outcome: Pass'}[report.decision] || 'Assessment requires review';
  el('summary').textContent = report.summary || report.rationale || 'No summary was recorded.';
  list('questions',report.questions,'No follow-up questions were recorded.'); list('limits',report.limitations,'No additional limitations were recorded. Quality acceptance remains incomplete.');
  el('sources').replaceChildren();
  for (const source of Array.isArray(report.sources) ? report.sources : []) {
    const li = document.createElement('li'); let url;
    try { url = new URL(source.url); if (!['http:','https:'].includes(url.protocol) || url.username || url.password) url = null; } catch (_) { url = null; }
    const label = document.createElement(url ? 'a' : 'span'); label.textContent = source.label || 'Retained source';
    if (url) { label.href = url.href; label.target = '_blank'; label.rel = 'noopener noreferrer'; }
    li.append(label); const meta = document.createElement('span'); meta.className = 'source-meta'; meta.textContent = 'Evidence available by: ' + (source.available_by || 'Unknown') + ' · ' + (source.scope || 'Scope not recorded'); li.append(meta); el('sources').append(li);
  }
  if (!el('sources').children.length) list('sources',[],'No source context passed this run’s checks. This does not establish that evidence does not exist.');
  el('report').hidden = false;
}
el('search').addEventListener('input',renderChoices); el('company').addEventListener('change',controls);
el('start').addEventListener('click',async () => {
  if (starting || !el('company').value || (current && !terminal.has(current.status))) return;
  starting = true; startUnconfirmed = true; current = null; if (!persist()) { starting = false; controls(); return; } error(''); el('job').hidden = true; el('report').hidden = true; latestReport = null; controls();
  const ref = el('company').value; el('job-company').textContent = companies.find(c => c.company_ref === ref)?.name || ref;
  try { progress(await api({operation:'start_research',company_ref:ref})); schedule(); }
  catch (_) { error('The start response was not received. It may have been accepted: check with the session owner before trying again.'); el('start').disabled = true; }
  finally { starting = false; controls(); }
});
el('cancel').addEventListener('click',async () => {
  if (!current || terminal.has(current.status)) return; error(''); el('cancel').disabled = true;
  const cancelledId = current.job_id;
  try { const row = await api({operation:'cancel_research',job_id:cancelledId}); if (current?.job_id === cancelledId) { progress(row); schedule(); } }
  catch (_) { if (current?.job_id === cancelledId) { error('Cancellation could not be confirmed. Check this task’s status; closing the page does not stop it.'); el('reconnect').hidden = false; el('cancel').disabled = false; } }
});
el('reconnect').addEventListener('click',() => { error(''); check(); });
el('download').addEventListener('click',() => {
  if (!latestReport) return; const url = URL.createObjectURL(new Blob([JSON.stringify(latestReport,null,2)],{type:'application/json'}));
  const a = document.createElement('a'); a.href = url; a.download = 'research-report.json'; a.click(); setTimeout(() => URL.revokeObjectURL(url),1000);
});
window.addEventListener('pagehide',() => { closed = true; clearTimeout(timer); });
window.addEventListener('pageshow',event => { if (event.persisted) { closed = false; check(); } });
(async () => { try { const result = await api({operation:'list_companies'}); companies = result.companies; try { const saved = JSON.parse(sessionStorage.getItem(storageKey)); if (saved) { current = saved.row; startUnconfirmed = saved.startUnconfirmed === true; } } catch (_) {} renderChoices(); if (current) { el('company').value = current.company_ref || ''; el('job-company').textContent = companies.find(c => c.company_ref === current.company_ref)?.name || 'Existing task'; controls(); check(); } else if (startUnconfirmed) { error('A previous start response was lost. Ask the session owner to check it before starting again.'); controls(); } const held = Array.isArray(result.held) ? result.held.length : 0; el('catalog-note').textContent = companies.length + ' selectable companies' + (held ? ' · ' + held + ' identities need confirmation' : ''); } catch (_) { error('The company list could not be loaded. Ask the session owner to confirm the service is running.'); } })();
"""

def page(session_token):
    return PAGE.replace('__SESSION_TOKEN__',html.escape(session_token,quote=True)).encode('utf-8')
