import copy, json, math, shutil, sys, tempfile, unittest
from pathlib import Path
REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / 'src'))
from closed_loop.quality_dispatch_gate import Ledger, LedgerError, Limits, check_bindings, canonical_sha, file_sha

CM = 'coordination/quality_20261130'
PROT = json.loads((REPO / CM / 'protocol.json').read_text('utf8'))
MAN = json.loads((REPO / CM / 'case_manifest.json').read_text('utf8'))
LIM = Limits(PROT['resources'])


def jw(path, obj):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(obj, sort_keys=True), 'utf8')
    return file_sha(path)


class Base(unittest.TestCase):
    def setUp(self):
        self.root = Path(tempfile.mkdtemp())
        self.led = Ledger(self.root / 'l.jsonl', LIM)

    def tearDown(self):
        shutil.rmtree(self.root, ignore_errors=True)


class LedgerTests(Base):
    def test_limits_from_frozen_protocol(self):
        self.assertEqual((LIM.total, LIM.per_pair, LIM.http, LIM.alloc['evaluator']), (48, 20, 8, 4))

    def test_reserved_and_actual_stored_separately(self):
        self.led.start('a', 'pair', 10, 2)
        self.led.end('a', 4, 1, 'COMPLETED')
        ev = [json.loads(x) for x in (self.root / 'l.jsonl').read_text().splitlines()]
        self.assertEqual((ev[0]['reserved_cli'], ev[0]['reserved_http']), (10, 2))
        self.assertEqual((ev[1]['actual_cli'], ev[1]['actual_http']), (4, 1))
        self.assertEqual(self.led.usage()['total_cli'], 4)  # completed: charged actual

    def test_failure_timeout_abort_unfinished_keep_reservation(self):
        for i, st in enumerate(('FAILED', 'TIMEOUT', 'ABORTED')):
            self.led.start('u%d' % i, 'pair', 6)
            self.led.end('u%d' % i, 1, 0, st)
        self.assertEqual(self.led.usage()['total_cli'], 18)  # 3 x reserved 6, not 3 x actual 1
        self.led.start('crash', 'retrieval', 3)
        self.assertEqual(self.led.usage()['by_kind']['retrieval'], 3)
        self.assertEqual(Ledger(self.root / 'l.jsonl', LIM).usage()['total_cli'], 21)  # restart does not reset
        self.assertEqual(self.led.usage()['unfinished'], ['crash'])

    def test_strict_counts(self):
        bad = (-1, True, False, 1.0, 2.5, float('nan'), float('inf'), -float('inf'), '3', None, [1])
        for v in bad:
            with self.assertRaises(LedgerError, msg=repr(v)):
                self.led.start('x', 'pair', v)
            with self.assertRaises(LedgerError, msg=repr(v)):
                self.led.start('x', 'pair', 1, v)
        self.led.start('ok', 'pair', 3)
        for v in bad:
            with self.assertRaises(LedgerError, msg=repr(v)):
                self.led.end('ok', v, 0, 'COMPLETED')
            with self.assertRaises(LedgerError, msg=repr(v)):
                self.led.end('ok', 0, v, 'COMPLETED')
        self.assertEqual(self.led.usage()['unfinished'], ['ok'])  # nothing was appended by rejected calls

    def test_hand_edited_ledger_with_bad_counts_is_corrupt(self):
        for bad in ('-1', 'true', '1.5', '1e400', '"3"'):
            (self.root / 'l.jsonl').write_text('{"event":"START","unit":"u","kind":"pair","reserved_cli":%s,"reserved_http":0}\n' % bad)
            self.assertTrue(self.led.ready_problems()[0].startswith('CORRUPT'), bad)

    def test_violation_blocks_next_run_below_total_cap(self):
        self.led.start('a', 'pair', 2)
        self.led.end('a', 3, 0, 'COMPLETED')  # 3 > reserved 2, total far below 48
        self.assertEqual(self.led.usage()['violations'], ['a'])
        self.assertIn('RESERVATION_VIOLATION_a', self.led.ready_problems())
        with self.assertRaises(LedgerError) as c:
            self.led.start('b', 'pair', 1)
        self.assertIn('VIOLATION', str(c.exception))

    def test_http_overuse_is_violation(self):
        self.led.start('a', 'retrieval', 1, 1)
        self.led.end('a', 1, 2, 'FAILED')
        self.assertEqual(self.led.usage()['violations'], ['a'])
        self.assertEqual(self.led.usage()['http'], 2)

    def test_no_retry_serial_and_caps(self):
        self.led.start('u1', 'pair', 20)
        with self.assertRaises(LedgerError):
            self.led.start('u2', 'pair', 5)
        self.led.end('u1', 7, 0, 'TIMEOUT')
        with self.assertRaises(LedgerError):
            self.led.start('u1', 'pair', 5)
        self.led.start('u2', 'pair', 20)
        self.led.end('u2', 20, 0, 'COMPLETED')
        with self.assertRaises(LedgerError):
            self.led.start('u3', 'pair', 1)  # pair allocation 40 consumed (u1 keeps its 20)
        with self.assertRaises(LedgerError):
            self.led.start('x', 'pair', 21)
        self.led.start('h', 'retrieval', 1, 8)
        self.led.end('h', 1, 8, 'COMPLETED')
        with self.assertRaises(LedgerError):
            self.led.start('h2', 'retrieval', 1, 1)

    def test_lock_prevents_concurrency(self):
        (self.root / 'l.jsonl.lock').write_text('')
        with self.assertRaises(LedgerError):
            self.led.start('a', 'pair', 1)


class BindingTests(Base):
    def setUp(self):
        super().setUp()
        d = self.root / CM
        d.mkdir(parents=True)
        for n in ('protocol.json', 'protocol_freeze.json', 'case_manifest.json', 'case_manifest_freeze.json'):
            shutil.copy(REPO / CM / n, d / n)
        self.pshaw, self.mshaw = canonical_sha(PROT), canonical_sha(MAN)
        self.build()

    def build(self, mut_ref=None, mut_cand=None, mut_att=None):
        r = self.root
        (r / 'src.txt').write_text('source text')
        src_sha = file_sha(r / 'src.txt')
        qs = [dict(question=q, question_id='Q%d' % (i + 1), answerable=True, reference_answer='a', source_ids=['S001'],
                   exact_support_spans=['x'], attribution='publisher', review_status='REVIEWED') for i, q in enumerate(PROT['questions'])]
        ref = dict(protocol_sha256=self.pshaw, case_id='resonance', reviewer_id='rev', reviewed_at='2026-12-02',
                   independent_review_complete=True, sources=[dict(path='src.txt', sha256=src_sha)],
                   questions=qs, annotation_sha256=canonical_sha(qs))
        if mut_ref: mut_ref(ref)
        ref_sha = jw(r / 'ref.json', ref)
        for k in ('prompt', 'config'):
            (r / (k + '.txt')).write_text(k)
        (r / 'code.txt').write_text('code')
        cand = dict(candidate_status='FROZEN', candidate_version='v1', protocol_sha256=self.pshaw, case_manifest_sha256=self.mshaw,
                    files={k: dict(path=p, sha256=file_sha(r / p)) for k, p in (('source', 'code.txt'), ('prompt', 'prompt.txt'), ('config', 'config.txt'))},
                    observed_model_ids=['m1'], code_changed_after_holdout_exposure=False)
        if mut_cand: mut_cand(cand)
        cand_sha = jw(r / 'cand.json', cand)
        att = dict(reference_sha256=ref_sha, reviewer_id='rev', case_id='resonance', confirmed_by='owner',
                   reviewer_saw_model_output_before_answers=False)
        if mut_att: mut_att(att)
        att_sha = jw(r / 'att.json', att)
        self.b = dict(kind='pair', case_id='resonance', unit_id='pair|resonance|v1', reference_path='ref.json', reference_sha256=ref_sha,
                      candidate_path='cand.json', candidate_sha256=cand_sha, independence_path='att.json', independence_sha256=att_sha)

    def blockers(self):
        return check_bindings(self.b, self.root, LIM, self.root / 'l.jsonl')

    def test_fully_bound_inputs_pass_static_checks(self):
        self.assertEqual(self.blockers(), [])

    def test_missing_file_and_path_escape(self):
        (self.root / 'ref.json').unlink()
        self.assertIn('REFERENCE_FILE_MISSING_OR_OUTSIDE_ROOT', self.blockers())
        self.build()
        self.b['candidate_path'] = '../outside.json'
        self.assertIn('CANDIDATE_FILE_MISSING_OR_OUTSIDE_ROOT', self.blockers())

    def test_tampered_files_detected_by_recomputed_hash(self):
        (self.root / 'ref.json').write_text((self.root / 'ref.json').read_text() + ' ')
        self.assertIn('REFERENCE_SHA_MISMATCH', self.blockers())
        self.build()
        (self.root / 'src.txt').write_text('changed')
        self.assertIn('REFERENCE_SOURCE_FILE_HASH_MISMATCH', self.blockers())
        self.build()
        (self.root / 'prompt.txt').write_text('changed')
        self.assertIn('CANDIDATE_PROMPT_FILE_HASH_MISMATCH', self.blockers())
        self.build()
        (self.root / 'code.txt').write_text('changed')
        self.assertIn('CANDIDATE_SOURCE_FILE_HASH_MISMATCH', self.blockers())
        self.build()
        (self.root / 'att.json').write_text('{}')
        self.assertIn('INDEPENDENCE_ATTESTATION_SHA_MISMATCH', self.blockers())

    def test_non_empty_fields_alone_are_not_enough(self):
        self.build(mut_ref=lambda r: r.update(annotation_sha256='deadbeef'))
        self.assertIn('REFERENCE_ANNOTATION_SHA_MISMATCH', self.blockers())

    def test_case_and_version_bindings(self):
        self.build(mut_ref=lambda r: r.update(case_id='attunement'))
        self.assertIn('REFERENCE_CASE_BINDING_MISMATCH', self.blockers())
        self.build(mut_ref=lambda r: r.update(protocol_sha256='0'))
        self.assertIn('REFERENCE_PROTOCOL_BINDING_MISMATCH', self.blockers())
        self.build(mut_cand=lambda c: c.update(case_manifest_sha256='0'))
        self.assertIn('CANDIDATE_CASE_MANIFEST_BINDING_MISMATCH', self.blockers())
        self.build(mut_cand=lambda c: c.update(protocol_sha256='0'))
        self.assertIn('CANDIDATE_PROTOCOL_BINDING_MISMATCH', self.blockers())
        self.build()
        self.b['unit_id'] = 'pair|resonance|v2'
        self.assertIn('UNIT_ID_NOT_BOUND_TO_KIND_CASE_VERSION', self.blockers())
        self.b['unit_id'] = 'pair|resonance|v1'
        self.b['case_id'] = 'million-js'
        self.assertIn('CASE_NOT_IN_FROZEN_HELD_OUT_SET', self.blockers())

    def test_review_content_requirements(self):
        def notrev(r):
            r['questions'][0]['review_status'] = 'NOT_REVIEWED'; r['annotation_sha256'] = canonical_sha(r['questions'])
        self.build(mut_ref=notrev)
        self.assertIn('REFERENCE_QUESTION_NOT_REVIEWED', self.blockers())
        def nosupport(r):
            r['questions'][1]['exact_support_spans'] = []; r['annotation_sha256'] = canonical_sha(r['questions'])
        self.build(mut_ref=nosupport)
        self.assertIn('REFERENCE_ANSWERABLE_WITHOUT_SUPPORT', self.blockers())
        def fewer(r):
            r['questions'] = r['questions'][:3]
        self.build(mut_ref=fewer)
        self.assertIn('REFERENCE_QUESTIONS_NOT_THE_FROZEN_SET', self.blockers())
        self.build(mut_ref=lambda r: r.update(independent_review_complete=False))
        self.assertIn('INDEPENDENT_REVIEW_NOT_COMPLETE', self.blockers())

    def test_unanswerable_with_answerable_false_is_valid_review(self):
        def un(r):
            r['questions'][3].update(answerable=False, reference_answer=None, source_ids=[], exact_support_spans=[], attribution=None)
            r['annotation_sha256'] = canonical_sha(r['questions'])
        self.build(mut_ref=un)
        self.assertEqual(self.blockers(), [])

    def test_independence_needs_separate_attestation_hash_is_not_proof(self):
        self.build(mut_att=lambda a: a.update(confirmed_by='rev'))
        self.assertIn('INDEPENDENCE_NOT_CONFIRMED_BY_ANOTHER_PERSON', self.blockers())
        self.build(mut_att=lambda a: a.update(reviewer_saw_model_output_before_answers=None))
        self.assertIn('INDEPENDENCE_MODEL_EXPOSURE_NOT_DENIED', self.blockers())
        self.build(mut_att=lambda a: a.update(reviewer_id='someone-else'))
        self.assertIn('INDEPENDENCE_ATTESTATION_BINDING_MISMATCH', self.blockers())
        self.build()
        self.b['independence_path'] = None
        self.assertIn('INDEPENDENCE_ATTESTATION_FILE_MISSING_OR_OUTSIDE_ROOT', self.blockers())

    def test_pending_candidate_blocks(self):
        self.build(mut_cand=lambda c: c.update(candidate_status='PENDING_FREEZE'))
        self.assertIn('CANDIDATE_NOT_FROZEN', self.blockers())

    def test_candidate_taint_and_model_ids(self):
        self.build(mut_cand=lambda c: c.update(code_changed_after_holdout_exposure=None))
        self.assertIn('CANDIDATE_FREEZE_STATUS_UNKNOWN_OR_TAINTED', self.blockers())
        self.build(mut_cand=lambda c: c.update(observed_model_ids=[]))
        self.assertIn('CANDIDATE_OBSERVED_MODEL_IDS_MISSING', self.blockers())

    def test_ledger_state_blocks(self):
        self.led.start('pair|resonance|v1', 'pair', 1)
        self.assertIn('UNIT_ALREADY_STARTED', self.blockers())
        self.led.end('pair|resonance|v1', 5, 0, 'FAILED')
        self.assertIn('LEDGER_RESERVATION_VIOLATION_pair|resonance|v1', self.blockers())

    def test_unreviewed_repo_state_is_not_ready(self):
        self.build(mut_ref=lambda r: r.update(reviewer_id=None, independent_review_complete=False))
        self.assertNotEqual(self.blockers(), [])


if __name__ == '__main__':
    unittest.main()
