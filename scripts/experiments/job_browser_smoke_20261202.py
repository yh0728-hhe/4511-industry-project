"""Existing installed browser + synthetic service only. No live CLI or source access."""
import argparse, json, threading, hashlib, os
from pathlib import Path
from playwright.sync_api import sync_playwright, expect
from closed_loop.job_console import JobCommands
from closed_loop.job_http import ResearchHTTPServer

class SyntheticService:
    def __init__(self):self.jobs={};self.calls=[];self.complete=False;self.report_gate=threading.Event();self.report_gate.set()
    def companies(self):self.calls.append('list');return [dict(company_ref='sample',name='Sample Company'),dict(company_ref='other',name='Other Company')]
    def submit(self,ref):
        self.calls.append('submit');jid='job-'+str(len(self.jobs)+1);self.jobs[jid]=dict(job_id=jid,company_ref=ref,status='QUEUED');self.complete=False;return dict(self.jobs[jid])
    def status(self,jid):
        self.calls.append('status');row=self.jobs[jid]
        row['status']='CANCELLED' if row['status']=='CANCELLING' else ('SUCCEEDED' if self.complete else 'RUNNING')
        return dict(row)
    def cancel(self,jid):self.calls.append('cancel');self.jobs[jid]['status']='CANCELLING';return dict(self.jobs[jid])
    def report(self,jid):
        self.calls.append('report')
        if not self.report_gate.wait(5):raise RuntimeError('synthetic report gate timeout')
        return dict(company_name='Sample Company',historical_cutoff='2024-04-04T23:59:59Z',decision='MORE_DILIGENCE',
            summary='Synthetic QA only. <script>window.injectionExecuted=true</script>',questions=['Verify the missing evidence.'],
            sources=[dict(label='Unsafe link test',url='javascript:alert(1)',available_by='2024-03-01',scope='Synthetic fixture')],
            limitations=['Synthetic test, not a company analysis.'])

def main():
    parser=argparse.ArgumentParser();parser.add_argument('--output',type=Path,required=True);parser.add_argument('--browser-executable',required=True);args=parser.parse_args()
    if args.output.exists():raise ValueError('NO_OVERWRITE')
    args.output.mkdir(parents=True)
    # Keep browser temporary artifacts in this existing project scratch area.
    tmp=(args.output/"browser-temp").resolve();tmp.mkdir();os.environ["TEMP"]=str(tmp);os.environ["TMP"]=str(tmp)
    service=SyntheticService();server=ResearchHTTPServer(JobCommands(service));thread=threading.Thread(target=server.serve_forever,kwargs={'poll_interval':.01});thread.start()
    checks=[];requests=[];errors=[];failure=None;browser_version=None
    try:
        with sync_playwright() as p:
            browser=p.chromium.launch(executable_path=args.browser_executable,headless=True)
            browser_version=browser.version
            try:
                context=browser.new_context(viewport={'width':1280,'height':960},accept_downloads=True)
                context.route('**/*',lambda route:route.continue_() if route.request.url.startswith(server.origin+'/') else route.abort())
                page=context.new_page();page.on('pageerror',lambda error:errors.append(str(error)));page.on('request',lambda request:requests.append(request.url))
                page.goto(server.origin);expect(page.locator('#company')).to_be_enabled();assert service.calls.count('submit')==0;checks.append('No research on page load')
                page.select_option('#company','sample');page.click('#start');expect(page.locator('#job')).to_have_attribute('data-state','QUEUED');expect(page.locator('#start')).to_be_disabled();assert service.calls.count('submit')==1;checks.append('Explicit start and duplicate-start lock')
                page.reload();expect(page.locator('#job')).to_have_attribute('data-state','RUNNING');assert service.calls.count('submit')==1;checks.append('Reload checks same job without redispatch')
                service.complete=True;expect(page.locator('#report')).to_be_visible(timeout=7000)
                assert '<script>' in page.locator('#summary').inner_text();assert page.evaluate('window.injectionExecuted === undefined');assert page.locator('#sources a').count()==0;checks.append('Report text escaped and unsafe URL not linked')
                with page.expect_download() as info:page.click('#download')
                info.value.save_as(args.output/'synthetic-report.json');assert json.loads((args.output/'synthetic-report.json').read_text())['decision']=='MORE_DILIGENCE';checks.append('Report JSON download')
                page.screenshot(path=str(args.output/'desktop.png'),full_page=True)
                page.set_viewport_size({'width':390,'height':844});page.screenshot(path=str(args.output/'mobile.png'),full_page=True)
                assert page.evaluate('document.documentElement.scrollWidth <= innerWidth');checks.append('390px layout no horizontal overflow')
                service.report_gate.clear();page.reload();expect(page.locator('#job')).to_have_attribute('data-state','SUCCEEDED')
                page.select_option('#company','other');page.click('#start');expect(page.locator('#job')).to_have_attribute('data-state','QUEUED')
                with page.expect_response(lambda response: response.url.endswith('/api/jobs') and response.request.post_data_json.get('operation')=='job_report'):
                    service.report_gate.set()
                page.evaluate('() => new Promise(resolve => requestAnimationFrame(() => requestAnimationFrame(resolve)))')
                expect(page.locator('#report')).to_be_hidden();checks.append('Delayed old report cannot overwrite a newly started task')
                page.click('#cancel');expect(page.locator('#job')).to_have_attribute('data-state','CANCELLED',timeout=7000)
                page.click('#start');expect(page.locator('#job')).to_have_attribute('data-state','QUEUED');page.click('#cancel');expect(page.locator('#job')).to_have_attribute('data-state','CANCELLING');expect(page.locator('#job')).to_have_attribute('data-state','CANCELLED',timeout=7000);checks.append('Cancel request waits for terminal status')
                page.click('#start');expect(page.locator('#job')).to_have_attribute('data-state','QUEUED');failed={'done':False}
                def disconnect(route):
                    body=route.request.post_data_json
                    if body.get('operation')=='job_status' and not failed['done']:failed['done']=True;route.abort()
                    else:route.continue_()
                page.route('**/api/jobs',disconnect);expect(page.locator('#reconnect')).to_be_visible(timeout=7000);count=service.calls.count('submit');page.click('#reconnect');expect(page.locator('#job')).to_have_attribute('data-state','RUNNING');assert service.calls.count('submit')==count;checks.append('Network loss reconnects same job without restart');page.unroute('**/api/jobs',disconnect)
                page.click('#cancel');expect(page.locator('#job')).to_have_attribute('data-state','CANCELLED',timeout=7000)
                def lose_start(route):
                    if route.request.post_data_json.get('operation')=='start_research':route.fetch();route.abort()
                    else:route.continue_()
                page.route('**/api/jobs',lose_start);page.click('#start');expect(page.locator('#error')).to_contain_text('may have been accepted');expect(page.locator('#start')).to_be_disabled();count=service.calls.count('submit');page.reload();expect(page.locator('#error')).to_contain_text('previous start response');expect(page.locator('#start')).to_be_disabled();assert service.calls.count('submit')==count;checks.append('Lost start receipt remains locked after reload')
                blocked=context.new_page();blocked.add_init_script("Object.defineProperty(window,'sessionStorage',{get(){throw new DOMException('blocked','SecurityError')}})")
                blocked.goto(server.origin);expect(blocked.locator('#company')).to_be_enabled();blocked.select_option('#company','sample');count=service.calls.count('submit');blocked.click('#start');expect(blocked.locator('#error')).to_contain_text('session storage is unavailable');expect(blocked.locator('#start')).to_be_disabled();assert service.calls.count('submit')==count;blocked.close();checks.append('Unavailable session storage blocks research before submission')
                assert errors==[],errors
                assert all(url.startswith(server.origin+'/') for url in requests)
                context.close()
            finally:browser.close()
    except Exception as exc:
        failure=exc
    finally:
        server.shutdown();server.server_close();thread.join(5)
    if thread.is_alive():raise RuntimeError('LISTENER_NOT_STOPPED')
    if failure is not None:
        (args.output/'receipt.json').write_text(json.dumps(dict(status='BROWSER_SYNTHETIC_SMOKE_FAILED',checks=checks,error_type=type(failure).__name__,listener_thread_joined=True,actual_research_model_calls=0,external_source_HTTP=0),indent=2)+'\n',encoding='utf-8')
        raise failure
    result=dict(status='BROWSER_SYNTHETIC_SMOKE_PASSED',browser_version=browser_version,script_sha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),checks=checks,page_errors=errors,listener_thread_joined=True,
        actual_research_model_calls=0,external_source_HTTP=0,synthetic_submit_count=service.calls.count('submit'),
        asset_sha256={name:hashlib.sha256((Path(__file__).resolve().parents[2]/'src/closed_loop'/name).read_bytes()).hexdigest() for name in ['job_browser.py','job_http.py']},screenshot_files=['desktop.png','mobile.png'],live_company_quality_verified=False,remote_hosting_ready=False)
    (args.output/'receipt.json').write_text(json.dumps(result,indent=2)+'\n',encoding='utf-8');print(json.dumps(result))
if __name__=='__main__':main()
