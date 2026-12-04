"""Pure stream/optional backend checks; no live provider or source calls."""
import json,subprocess
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from closed_loop.cli_stream import decode_events,StreamParseError
from closed_loop.cli_backend import ClaudeCliBackend
from closed_loop.guards import BudgetStopped
from closed_loop.native_support import ArgumentCritique,HumanMessage
from test_cli_backend import setup,FakeExecutor


def frames(*events):return b'\n'.join(json.dumps(e).encode() for e in events)+b'\n'
def final(**changes):
    value=dict(type='result',is_error=False,structured_output={'critique':'observed source only'},usage={'input_tokens':3,'output_tokens':4})
    value.update(changes);return value


class EventDecodeTests(unittest.TestCase):
    def test_valid_last_frame_and_blank_lines(self):
        self.assertEqual(decode_events(b'\n{"type":"system"}\n{"type":"result"}'),({'type':'system'},{'type':'result'}))
    def test_duplicate_nonfinite_and_wrong_shape_rejected_in_partial_mode(self):
        for raw in (b'{"type":"a","type":"b"}',b'{"type":"a","x":{"k":1,"k":2}}',b'{"type":"a","x":NaN}',b'{"type":"a","x":1e999}',b'[]',b'{"type":true}',b'{"type":""}'):
            with self.subTest(raw=raw),self.assertRaises(StreamParseError):decode_events(raw,allow_partial_tail=True)
    def test_only_genuinely_incomplete_final_frame_can_be_dropped(self):
        prefix=b'{"type":"system"}\n'
        for tail in (b'{"type":',b'{"type":"unfinished',b'{"type":"'+bytes([226,130]),b'{"type":"\\u12'):
            with self.subTest(tail=tail):self.assertEqual(decode_events(prefix+tail,allow_partial_tail=True),({'type':'system'},))
        for tail in (b'{bad}',b'{"type":,}',b'{"type":"'+bytes([255])+b'"}',b'{"type":\n'):
            with self.subTest(tail=tail),self.assertRaises(StreamParseError):decode_events(prefix+tail,allow_partial_tail=True)
        with self.assertRaises(StreamParseError):decode_events(prefix+b'{"type":\n{"type":"result"}',allow_partial_tail=True)
    def test_argument_byte_event_and_nesting_caps_are_static(self):
        for kwargs in ({'max_bytes':True},{'max_events':False},{'allow_partial_tail':1},{'max_bytes':0}):
            with self.assertRaises(StreamParseError):decode_events(b'',**kwargs)
        with self.assertRaises(StreamParseError):decode_events(b'x'*11,max_bytes=10)
        with self.assertRaises(StreamParseError):decode_events(frames({'type':'a'},{'type':'b'}),max_events=1)
        with self.assertRaises(StreamParseError):decode_events(b'{"type":"a","x":'+b'['*2000+b'0'+b']'*2000+b'}')


class OptionalStreamBackendTests(unittest.TestCase):
    def test_stream_success_flags_and_requested_effort_are_explicit(self):
        executor=FakeExecutor([frames({'type':'system','subtype':'init'},final())])
        backend,executor,budget,journal=setup(executor=executor,stream_output=True,effort='low')
        result=backend.generate(ArgumentCritique,[HumanMessage('fixture')],0)
        self.assertEqual(result.critique,'observed source only')
        argv=executor.calls[0][0]
        self.assertEqual(argv[argv.index('--output-format')+1],'stream-json');self.assertIn('--verbose',argv)
        self.assertEqual(argv[argv.index('--effort')+1],'low')
        events=[json.loads(line) for line in journal.read_text().splitlines()]
        self.assertTrue(all(e['output_format']=='stream-json' and e['requested_effort']=='low' for e in events))
        self.assertEqual(budget.used['model'],1)
    def test_default_legacy_wire_flags_stay_json_without_effort(self):
        backend,executor,_,journal=setup();backend.generate(ArgumentCritique,[HumanMessage('fixture')],0)
        argv=executor.calls[0][0]
        self.assertEqual(argv[argv.index('--output-format')+1],'json');self.assertNotIn('--effort',argv);self.assertNotIn('--verbose',argv)
    def test_missing_duplicate_or_invalid_terminal_frame_cannot_release_result(self):
        for raw in (frames({'type':'assistant','message':{'text':'not final'}}),frames(final(),final()),frames(final())+b'broken'):
            with self.subTest(raw=raw[:30]):
                backend,executor,_,_=setup(executor=FakeExecutor([raw]),stream_output=True)
                with self.assertRaisesRegex(BudgetStopped,'CLI_MALFORMED_RESULT'):backend.generate(ArgumentCritique,[HumanMessage('fixture')],0)
                self.assertEqual(len(executor.calls),1)
    def test_primary_rejection_wins_but_allowed_secondary_rejection_is_not_quota(self):
        rejected={'type':'rate_limit_event','rate_limit_info':{'status':'rejected'}}
        allowed={'type':'rate_limit_event','rate_limit_info':{'status':'allowed','overageStatus':'rejected'}}
        backend,_,_,_=setup(executor=FakeExecutor([frames(rejected,allowed,final())]),stream_output=True)
        with self.assertRaisesRegex(BudgetStopped,'CLI_QUOTA_EXHAUSTED'):backend.generate(ArgumentCritique,[HumanMessage('fixture')],0)
        backend,_,_,_=setup(executor=FakeExecutor([frames(allowed,final())]),stream_output=True)
        self.assertEqual(backend.generate(ArgumentCritique,[HumanMessage('fixture')],0).critique,'observed source only')
    def test_partial_timeout_never_releases_result_and_keeps_first_quota_cause(self):
        reject=frames({'type':'rate_limit_event','rate_limit_info':{'status':'rejected'}})+bytes([226,130])
        class Timeout:
            def run(self,*args):raise subprocess.TimeoutExpired('fake',1,output=reject)
        backend,_,budget,_=setup(executor=Timeout(),stream_output=True)
        with self.assertRaisesRegex(BudgetStopped,'CLI_QUOTA_EXHAUSTED'):backend.generate(ArgumentCritique,[HumanMessage('fixture')],0)
        self.assertTrue(budget.stopped)
        self.assertFalse(ClaudeCliBackend._partial_stream_quota(frames({'type':'assistant','message':{'text':json.dumps({'type':'rate_limit_event','rate_limit_info':{'status':'rejected'}})}})))
    def test_invalid_options_refused_before_journal_creation(self):
        for kwargs in ({'stream_output':'yes'},{'effort':True},{'effort':'MAX'}):
            with TemporaryDirectory() as directory:
                path=Path(directory)/'new'/'journal.jsonl'
                with self.assertRaises(ValueError):setup(journal=path,**kwargs)
                self.assertFalse(path.parent.exists())


if __name__=='__main__':unittest.main()
