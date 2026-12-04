"""Report publication is deterministic, source-bound and read-only; no real models."""
import io,json,tempfile,unittest,math
from contextlib import redirect_stdout
from pathlib import Path
from html.parser import HTMLParser
from closed_loop.contracts import digest
from closed_loop.research_report import build_research_report
from closed_loop.report_saved_run import export_saved_report,main
from closed_loop.research_report_renderer import render_report_html,render_report_markdown
from closed_loop.offline_network import OfflineSocketGuard

FID='a'*64;SID='b'*64;CONTENT='c'*64
class ReportTests(unittest.TestCase):
 def setUp(self):
  self.temp=tempfile.TemporaryDirectory();self.addCleanup(self.temp.cleanup);self.root=Path(self.temp.name)/'run';self.root.mkdir()
  self.plan=dict(company=dict(company_id='internal_later_brand',name='Target Co',domain='target.example'),as_of='2024-04-04T23:59:59+00:00',max_model_calls=24)
  self.result=dict(status='DISCOVERY_RUNTIME_EXECUTED',decision='MORE_DILIGENCE',rationale='More independent evidence is needed.',stop_reason='NO_NEW_EVIDENCE',admitted_fact_ids=[FID],essential_gaps=['Verify paying customers.'],source_index=[dict(fact_id=FID,source_id=SID,topic='ARCHIVED_YC_COMPANY_PROFILE_CONTEXT_V1',url='https://web.archive.org/web/20240301000000id_/https://www.ycombinator.com/companies/target',available_by='2024-03-01T00:00:00+00:00',content_sha256=CONTENT,proof_kind='READABLE_ARCHIVE')],backend_process_attempts=2,managed_discovery_process_attempts=1,direct_source_http_attempts=4,logical_call_budget=dict(caps=dict(model=24,search=12)))
  self.save()
 def save(self):
  self.plan['fingerprint']=digest(json.dumps({k:v for k,v in self.plan.items() if k!='fingerprint'},sort_keys=True))
  (self.root/'plan.json').write_text(json.dumps(self.plan));(self.root/'result.json').write_text(json.dumps(self.result))
 def build(self,**kwargs):
  with OfflineSocketGuard():return build_research_report(self.root,**kwargs)
 def test_public_report_omits_internal_ids_raw_prompts_headers_and_paths(self):
  self.result.update(raw_prompt='PRIVATE_PROMPT',headers={'Authorization':'PRIVATE_CREDENTIAL'});self.save();r,p=self.build();text=json.dumps(r)
  for secret in ['internal_later_brand','PRIVATE_PROMPT','PRIVATE_CREDENTIAL',str(self.root)]:self.assertNotIn(secret,text)
  self.assertEqual(r['sources'][0]['label'],'S1');self.assertEqual(r['admitted_context_count'],1);self.assertEqual(p['model_calls'],0);self.assertFalse(p['original_run_modified'])
 def test_missing_counts_remain_unknown_and_zero_stays_zero(self):
  self.result.pop('backend_process_attempts');self.save();r,_=self.build();self.assertIsNone(r['usage']['model_cli_calls']);self.assertIsNone(r['usage']['new_source_http'])
  self.result.update(backend_process_attempts=0,managed_discovery_process_attempts=0,direct_source_http_attempts=0,elapsed_seconds=0.0);self.save();r,_=self.build();self.assertEqual(r['usage']['model_cli_calls'],0);self.assertEqual(r['usage']['elapsed_seconds'],0)
 def test_plan_tampering_rejected(self):
  p=json.loads((self.root/'plan.json').read_text());p['company']['name']='Changed';(self.root/'plan.json').write_text(json.dumps(p))
  with self.assertRaisesRegex(ValueError,'FINGERPRINT'):self.build()
 def test_unadmitted_or_future_source_rejected(self):
  self.result['source_index'][0]['fact_id']='d'*64;self.save()
  with self.assertRaisesRegex(ValueError,'MISMATCH'):self.build()
  self.result['source_index'][0]['fact_id']=FID;self.result['source_index'][0]['available_by']='2025-01-01T00:00:00+00:00';self.save()
  with self.assertRaisesRegex(ValueError,'AFTER_CUTOFF'):self.build()
 def test_missing_legacy_metadata_is_partial_not_invented(self):
  self.result.pop('source_index');self.save();r,_=self.build();self.assertEqual(r['report_state'],'PARTIAL_SOURCE_METADATA');self.assertEqual(r['unmapped_context_count'],1);self.assertEqual(r['sources'],[])
 def test_legacy_profile_binding_reproduces_admitted_fact(self):
  from closed_loop.archived_publisher import YC_PROFILE_TOPIC
  fid=digest('|'.join(('internal_later_brand',YC_PROFILE_TOPIC,SID,CONTENT)))
  self.result.pop('source_index');self.result['admitted_fact_ids']=[fid]
  self.plan['sealed_profile_bootstrap']=dict(fact_id=fid,source_id=SID,availability_upper_bound='2024-03-01T00:00:00+00:00');self.save()
  (self.root/'sealed_profile_receipt.json').write_text(json.dumps(dict(fact_id=fid,source_id=SID,context_sha256=CONTENT,source_receipts=[dict(context_source_id=SID,replay_url='https://archive.example/profile')])))
  r,_=self.build();self.assertEqual(len(r['sources']),1);self.assertEqual(r['sources'][0]['fact_id'],fid)
 def test_unrelated_draft_citation_is_omitted(self):
  trace=[dict(stage='final_aggregation',arguments=[dict(role='pro',text='UNRELATED',cited_fact_ids=['f'*64]),dict(role='contra',text='Needs evidence',cited_fact_ids=[FID])])]
  (self.root/'committee_trace.json').write_text(json.dumps(trace));r,_=self.build();self.assertEqual(len(r['considerations']),1);self.assertEqual(r['considerations'][0]['side'],'Risk')
 def test_operator_measurements_must_match_and_cannot_exceed_intents(self):
  data=dict(decision='MORE_DILIGENCE',run_status='DISCOVERY_RUNTIME_EXECUTED',stop_reason='NO_NEW_EVIDENCE',admitted_fact_ids=[FID],backend_process_attempts=2,managed_discovery_process_attempts=1,elapsed_seconds=12.5,new_source_http=3)
  file=self.root.parent/'operator.json';file.write_text(json.dumps(data));r,_=self.build(execution_receipt=file);self.assertEqual(r['usage']['new_source_http'],3);self.assertEqual(r['usage']['elapsed_seconds'],12.5)
  data['new_source_http']=5;file.write_text(json.dumps(data))
  with self.assertRaisesRegex(ValueError,'CONTRADICTION'):self.build(execution_receipt=file)
  data['new_source_http']=3;data['decision']='INVEST';file.write_text(json.dumps(data))
  with self.assertRaisesRegex(ValueError,'MISMATCH'):self.build(execution_receipt=file)
 def test_unsafe_or_private_url_not_copied_into_public_report(self):
  self.result['source_index'][0]['url']='file:///C:/PRIVATE_DATA';self.save();r,_=self.build();self.assertIsNone(r['sources'][0]['url']);self.assertNotIn('PRIVATE_DATA',json.dumps(r));self.assertEqual(r['report_state'],'PARTIAL_SOURCE_METADATA')
 def test_public_source_url_policy_matches_all_renderers(self):
  for bad in ['https://example.com/<script>', 'https://example.com/`value', 'https://example.com/'+chr(92)+'path', 'https://example.com/'+chr(34)+'value']:
   self.result['source_index'][0]['url']=bad;self.save();r,_=self.build();self.assertIsNone(r['sources'][0]['url']);self.assertEqual(r['report_state'],'PARTIAL_SOURCE_METADATA')
   for render in [render_report_html,render_report_markdown]:self.assertNotIn('<a href=',render(r))
 def test_error_run_retains_unknown_not_zero_outcome(self):
  self.result.update(status='DISCOVERY_RUNTIME_STOPPED',stop_reason='ARCHIVE_REQUEST_TIMEOUT',admitted_fact_ids=[],source_index=[]);self.save();r,_=self.build();self.assertEqual(r['decision'],'MORE_DILIGENCE');self.assertEqual(r['sources'],[]);self.assertTrue(any('does not prove' in x for x in r['limitations']))
 def test_export_never_modifies_or_overwrites_source(self):
  before={p.name:p.read_bytes() for p in self.root.iterdir()};out=self.root.parent/'report'
  with OfflineSocketGuard():r=export_saved_report(self.root,out)
  self.assertEqual(r['status'],'RESEARCH_REPORT_EXPORTED');self.assertEqual(before,{p.name:p.read_bytes() for p in self.root.iterdir()})
  self.assertTrue((out/'report.html').is_file());self.assertTrue((out/'report.md').is_file())
  for target in [out,self.root,self.root/'inside']:
   with self.assertRaises(ValueError):export_saved_report(self.root,target)
 def test_duplicate_json_and_wrong_acceptance_rejected(self):
  (self.root/'result.json').write_text('{"decision":"INVEST","decision":"PASS"}')
  with self.assertRaisesRegex(ValueError,'DUPLICATE'):self.build()
  self.result['acceptance']=dict(decision='INVEST');self.save()
  with self.assertRaisesRegex(ValueError,'ACCEPTANCE'):self.build()
 def test_cli_success_has_no_network_or_model_calls(self):
  out=self.root.parent/'cli_report'
  with redirect_stdout(io.StringIO()) as stream,OfflineSocketGuard():code=main(['--run-dir',str(self.root),'--output-dir',str(out)])
  self.assertEqual(code,0);r=json.loads(stream.getvalue());self.assertEqual(r['model_calls'],0);self.assertEqual(r['network_calls'],0)

 def test_stopped_report_explains_access_and_budget_without_negative_label(self):
  for reason,phrase in [('ARCHIVE_ACCESS_RESTRICTED','access was restricted'),('ARCHIVE_RATE_LIMITED','rate-limited'),('CALL_CAP','call limit')]:
   self.result.update(status='DISCOVERY_RUNTIME_STOPPED',decision='MORE_DILIGENCE',stop_reason=reason);self.save();report,_=self.build()
   self.assertEqual(report['decision'],'MORE_DILIGENCE');self.assertEqual(report['execution_status'],'DISCOVERY_RUNTIME_STOPPED');self.assertTrue(any(phrase in text for text in report['limitations']))

class RendererTests(unittest.TestCase):
 def test_html_escapes_all_payload_fields_and_has_no_executable_content(self):
  payload='<img src=x onerror=alert(1)>';r=dict(company_name=payload,summary=payload,questions=[payload],sources=[dict(label=payload,url='javascript:alert(1)',available_by=payload,scope=payload)],considerations=[dict(side=payload,text=payload,citations=[payload],review_note=payload)],limitations=[payload],integrity_note=payload)
  text=render_report_html(r);self.assertNotIn('<img',text);self.assertNotIn('href="javascript:',text);self.assertIn('&lt;img',text);self.assertNotIn('<script',text)
 def test_invalid_source_urls_not_linked_but_valid_http_is(self):
  for url in ['javascript:alert(1)','file:///private','https://u:p@example.com','https://example.com:99999','https://example.com:0','https://example.com/\n','https://example.com/`bad']:
   text=render_report_html(dict(sources=[dict(url=url)]));self.assertNotIn('<a href=',text)
  self.assertIn('<a href="https://example.com/',render_report_html(dict(sources=[dict(url='https://example.com/')])) )
 def test_unknown_numeric_values_and_zero(self):
  for value in [None,True,float('inf'),float('nan')]:
   self.assertIn('Recorded model dispatches: Unknown',render_report_html(dict(usage=dict(model_cli_calls=value))))
  self.assertIn('Recorded model dispatches: 0',render_report_html(dict(usage=dict(model_cli_calls=0))))
 def test_markdown_payload_cannot_introduce_html_or_markdown_links(self):
  text=render_report_markdown(dict(company_name='<script>alert(1)</script>',summary='[x](javascript:alert(1))',sources=[dict(url='javascript:alert(1)')]))
  self.assertNotIn('<script>',text);self.assertNotIn('[x](javascript:',text);self.assertIn('\\<script',text)
 def test_user_report_translates_internal_codes_without_changing_data(self):
  r=dict(execution_status='DISCOVERY_RUNTIME_EXECUTED',stop_reason='NO_NEW_EVIDENCE')
  for render in [render_report_html,render_report_markdown]:
   text=render(r);self.assertIn('Run completed',text);self.assertIn('No additional evidence passed verification',text);self.assertNotIn('DISCOVERY_RUNTIME_EXECUTED',text)
  self.assertEqual(r['execution_status'],'DISCOVERY_RUNTIME_EXECUTED')
 def test_dates_are_evidence_availability_not_funding_dates(self):
  text=render_report_html(dict(decision='MORE_DILIGENCE',sources=[dict(available_by='2024-03-01')]))
  self.assertIn('Further research needed',text);self.assertIn('Evidence available by:',text);self.assertIn('not fundraising transaction dates',text);self.assertIn('width=device-width',text)
if __name__=='__main__':unittest.main()
