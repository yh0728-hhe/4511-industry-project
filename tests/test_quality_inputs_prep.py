import copy, json, shutil, socket, sys, tempfile, unittest
from pathlib import Path
REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / 'src'))
from closed_loop import candidate_manifest, evaluator_pack, heldout_source_pack as H
from closed_loop.quality_dispatch_gate import Ledger, LedgerError, Limits, check_bindings, canonical_sha, file_sha

CM = 'coordination/quality_20261130'
PROT = json.loads((REPO / CM / 'protocol.json').read_text('utf8'))
MAN = json.loads((REPO / CM / 'case_manifest.json').read_text('utf8'))
LIM = Limits(PROT['resources'])


def synthetic_root(line_endings=None):
    r = Path(tempfile.mkdtemp())
    (r / CM).mkdir(parents=True)
    for n in ('protocol.json', 'protocol_freeze.json', 'case_manifest.json', 'case_manifest_freeze.json'):
        shutil.copy(REPO / CM / n, r / CM / n)
    for rel in PROT['starting_code_sha256']:
        (r / rel).parent.mkdir(parents=True, exist_ok=True)
        shutil.copy(REPO / rel, r / rel)
        if line_endings == 'LF':
            source = r / rel
            source.write_bytes(source.read_bytes().replace(b'\r\n', b'\n'))
    # This is a synthetic test protocol, not the production freeze. Bind the
    # actual copied bytes so checkout newline conventions cannot create drift.
    protocol = copy.deepcopy(PROT)
    protocol['starting_code_sha256'] = {rel: file_sha(r / rel) for rel in PROT['starting_code_sha256']}
    (r / CM / 'protocol.json').write_text(json.dumps(protocol), encoding='utf8')
    freeze = json.loads((r / CM / 'protocol_freeze.json').read_text('utf8'))
    freeze['canonical_sha256'] = canonical_sha(protocol)
    (r / CM / 'protocol_freeze.json').write_text(json.dumps(freeze), encoding='utf8')
    return r


class NoNetwork(unittest.TestCase):
    def setUp(self):
        self._s = socket.socket
        def boom(*a, **k): raise AssertionError('network used')
        socket.socket = boom

    def tearDown(self):
        socket.socket = self._s


class CandidateTests(NoNetwork):
    def setUp(self):
        super().setUp()
        self.r = synthetic_root()

    def tearDown(self):
        shutil.rmtree(self.r, ignore_errors=True)
        super().tearDown()

    def test_pending_manifest_never_claims_freeze_or_observation(self):
        c, paths = candidate_manifest.build(self.r, CM + '/candidate', 't')
        self.assertEqual(c['candidate_status'], 'PENDING_FREEZE')
        self.assertIsNone(c['observed_model_ids'])
        self.assertIsNone(c['code_changed_after_holdout_exposure'])
        self.assertEqual(c['drift_from_protocol_start'], [])
        self.assertIn('debugging complete', c['not_claimed'])
        self.assertEqual(c['files']['prompt']['sha256'], file_sha(self.r / 'src/closed_loop/agent_prompts.py'))

    def test_lf_checkout_fixture_has_no_synthetic_drift(self):
        other = synthetic_root(line_endings='LF')
        try:
            c, _ = candidate_manifest.build(other, CM + '/candidate', 'lf')
            self.assertEqual(c['drift_from_protocol_start'], [])
            p = other / 'src/closed_loop/guards.py'
            p.write_bytes(p.read_bytes() + b'\n# deliberate change\n')
            changed, _ = candidate_manifest.build(other, CM + '/candidate', 'changed')
            self.assertEqual(changed['drift_from_protocol_start'], ['src/closed_loop/guards.py'])
        finally:
            shutil.rmtree(other, ignore_errors=True)

    def test_no_overwrite_and_drift_detected(self):
        candidate_manifest.build(self.r, CM + '/candidate', 't')
        with self.assertRaises(candidate_manifest.CandidateError):
            candidate_manifest.build(self.r, CM + '/candidate', 't')
        p = self.r / 'src/closed_loop/guards.py'
        p.write_text(p.read_text('utf8') + '\n# changed\n')
        c, _ = candidate_manifest.build(self.r, CM + '/candidate', 'u')
        self.assertEqual(c['drift_from_protocol_start'], ['src/closed_loop/guards.py'])

    def test_binding_mismatch_refuses(self):
        (self.r / CM / 'protocol_freeze.json').write_text(json.dumps({'canonical_sha256': '0'}))
        with self.assertRaises(candidate_manifest.CandidateError):
            candidate_manifest.build(self.r, CM + '/candidate', 't')

    def test_pending_candidate_blocks_gate(self):
        _, paths = candidate_manifest.build(self.r, CM + '/candidate', 't')
        b = dict(kind='pair', case_id='resonance', unit_id='x', reference_path='nope.json', reference_sha256='0',
                 candidate_path=paths['manifest'], candidate_sha256=file_sha(self.r / paths['manifest']),
                 independence_path='nope2.json', independence_sha256='0')
        bl = check_bindings(b, self.r, LIM, self.r / 'l.jsonl')
        for code in ('CANDIDATE_NOT_FROZEN', 'CANDIDATE_OBSERVED_MODEL_IDS_MISSING', 'CANDIDATE_FREEZE_STATUS_UNKNOWN_OR_TAINTED',
                     'REFERENCE_FILE_MISSING_OR_OUTSIDE_ROOT'):
            self.assertIn(code, bl)


class HeldOutPackTests(NoNetwork):
    def setUp(self):
        super().setUp()
        self.d = Path(tempfile.mkdtemp())
        (self.d / 'a.html').write_text('Resonance does a thing. Sentence two.')
        (self.d / 'dup.html').write_text('Resonance does a thing. Sentence two.')
        (self.d / 'empty.html').write_text('   ')
        (self.d / 'late.html').write_text('x')
        self.case = MAN['held_out'][0]  # resonance, www.useresonance.com

    def tearDown(self):
        shutil.rmtree(self.d, ignore_errors=True)
        super().tearDown()

    def e(self, **kw):
        base = dict(source_kind='OFFICIAL_SITE', url='https://www.useresonance.com/', captured_at='2024-03-01T00:00:00Z',
                    outcome='CAPTURED', local_file='a.html')
        base.update(kw)
        return base

    def status(self, **kw):
        return H.validate_entry(self.case, self.e(**kw), self.d)['status']

    def test_plan_is_plan_only_and_flags_budget(self):
        p = H.plan(MAN)
        self.assertEqual(p['status'], 'PLAN_ONLY_NOTHING_FETCHED')
        self.assertEqual((p['minimum_http_total'], p['protocol_http_cap'], p['consumes_entire_cap']), (8, 8, True))

    def test_accept_and_all_rejections_are_recorded(self):
        self.assertEqual(self.status(), 'ACCEPTED_FOR_REVIEW')
        self.assertEqual(self.status(captured_at='2024-04-05T00:00:00Z'), 'POST_CUTOFF_REJECTED')
        self.assertEqual(self.status(captured_at='2024-03-01T00:00:00'), 'TIMESTAMP_INVALID_OR_NAIVE')
        self.assertEqual(self.status(url='https://useresonance.com.evil.com/'), 'IDENTITY_MISMATCH_REJECTED')
        self.assertEqual(self.status(url='http://www.useresonance.com/'), 'IDENTITY_MISMATCH_REJECTED')
        self.assertEqual(self.status(url='https://www.ycombinator.com/companies/attunement'), 'IDENTITY_MISMATCH_REJECTED')
        self.assertEqual(self.status(url='https://www.ycombinator.com/companies/resonance'), 'ACCEPTED_FOR_REVIEW')
        self.assertEqual(self.status(local_file='../x'), 'FILE_OUTSIDE_PACK')
        self.assertEqual(self.status(local_file='gone.html'), 'FILE_MISSING')
        self.assertEqual(self.status(local_file='empty.html'), 'UNREADABLE_EMPTY')
        self.assertEqual(self.status(outcome='WEIRD'), 'INVALID_OUTCOME')

    def test_rate_limited_recorded_not_retried_not_dropped(self):
        ix = H.intake(MAN, 'resonance', [self.e(), self.e(outcome='RATE_LIMITED', url='https://www.ycombinator.com/companies/resonance', local_file=None)], self.d)
        self.assertEqual(ix['reported_not_dropped'], 2)
        rl = [r for r in ix['rows'] if r['status'] == 'RATE_LIMITED'][0]
        self.assertIs(rl['retried'], False)

    def test_duplicate_content_flagged_and_reviewer_fields_blank(self):
        ix = H.intake(MAN, 'resonance', [self.e(), self.e(local_file='dup.html')], self.d)
        self.assertEqual(ix['accepted'], 1)
        self.assertTrue(ix['rows'][1]['status'].startswith('DUPLICATE_CONTENT_OF_'))
        self.assertFalse(ix['independent_review_complete'])
        for r in ix['rows']:
            self.assertIs(r['independently_reviewed'], False)
            self.assertIsNone(r['answerable_questions'])

    def test_only_held_out_cases_and_blank_worksheet(self):
        with self.assertRaises(ValueError):
            H.intake(MAN, 'million-js', [], self.d)
        ix = H.intake(MAN, 'resonance', [self.e()], self.d)
        ws = H.worksheet(MAN, [ix], self.d, PROT['questions'])
        self.assertIn('Resonance does a thing.', ws)
        self.assertEqual(ws.count('| | | | | |'), 5)  # five blank question rows
        self.assertNotIn('reference_answer', ws)


class EvaluatorPackTests(NoNetwork):
    SRC = {'A': 'Alpha is a fast queue that handles 100 jobs per second today. It can retry failed tasks with a policy. '
                'Alpha supports up to 50 workers in the beta release. Beta users report no data loss at all.\n',
           'B': 'Beta renders pages in two phases for every update. It is built for react developers working on web apps. '
                'Beta can skip work when nothing changed in the tree. The tool provides a compiler for components.\n'}

    def test_deterministic_and_recipe_not_exposed(self):
        a, ka = evaluator_pack.build_pool(self.SRC, 'seed', per_recipe=2)
        b, kb = evaluator_pack.build_pool(self.SRC, 'seed', per_recipe=2)
        self.assertEqual((a, ka), (b, kb))
        for it in a:
            self.assertEqual(set(it), {'item_id', 'source_name', 'source_passage', 'claim'})
        self.assertTrue(all(k['NOT_A_LABEL'] for k in ka))
        ws = evaluator_pack.worksheet(a, '2024-04-04T23:59:59Z')
        for word in ('VERBATIM', 'CROSS_SOURCE', 'EDITED', 'HEDGE'):
            self.assertNotIn(word, ws)

    def test_select16_rule_uses_reviewer_labels_only(self):
        labs = {}
        for i, lab in enumerate(evaluator_pack.LABELS * 6):
            labs['EV%03d' % i] = lab
        sel, probs = evaluator_pack.select16(labs)
        self.assertEqual((len(sel), probs), (16, []))
        labs2 = dict(labs)
        for k in [k for k, v in labs2.items() if v == 'UNRESOLVED'][:4]:
            labs2[k] = 'SUPPORTED'
        sel2, probs2 = evaluator_pack.select16(labs2)
        self.assertEqual(sel2, [])
        self.assertTrue(probs2[0].startswith('NOT_ESTIMABLE_UNRESOLVED'))
        self.assertTrue(evaluator_pack.select16({'EV1': 'maybe'})[1][0].startswith('INVALID_LABELS'))


class SyntheticEndToEnd(NoNetwork):
    """Synthetic only: simulates the human freeze/review steps with fake data to prove the plumbing."""

    def test_full_chain_and_failure_handling(self):
        r = synthetic_root(line_endings='LF')
        try:
            local_protocol = json.loads((r / CM / 'protocol.json').read_text('utf8'))
            cand, paths = candidate_manifest.build(r, CM + '/candidate', 't')
            frozen = dict(cand, candidate_status='FROZEN', candidate_version='v1', observed_model_ids=['synthetic-model'],
                          code_changed_after_holdout_exposure=False)
            (r / 'cand_frozen.json').write_text(json.dumps(frozen, sort_keys=True))
            (r / 'src.txt').write_text('synthetic source')
            qs = [dict(question=q, question_id='Q%d' % (i + 1), answerable=(i != 3), reference_answer='a' if i != 3 else None,
                       source_ids=['S001'] if i != 3 else [], exact_support_spans=['x'] if i != 3 else [],
                       attribution='publisher' if i != 3 else None, review_status='REVIEWED') for i, q in enumerate(local_protocol['questions'])]
            ref = dict(protocol_sha256=canonical_sha(local_protocol), case_id='resonance', reviewer_id='syn-reviewer', reviewed_at='x',
                       independent_review_complete=True, sources=[dict(path='src.txt', sha256=file_sha(r / 'src.txt'))],
                       questions=qs, annotation_sha256=canonical_sha(qs))
            (r / 'ref.json').write_text(json.dumps(ref))
            att = dict(reference_sha256=file_sha(r / 'ref.json'), reviewer_id='syn-reviewer', case_id='resonance',
                       confirmed_by='syn-owner', reviewer_saw_model_output_before_answers=False)
            (r / 'att.json').write_text(json.dumps(att))
            b = dict(kind='pair', case_id='resonance', unit_id='pair|resonance|v1', reference_path='ref.json',
                     reference_sha256=file_sha(r / 'ref.json'), candidate_path='cand_frozen.json',
                     candidate_sha256=file_sha(r / 'cand_frozen.json'), independence_path='att.json',
                     independence_sha256=file_sha(r / 'att.json'))
            led = Ledger(r / 'l.jsonl', LIM)
            self.assertEqual(check_bindings(b, r, LIM, r / 'l.jsonl'), [])
            led.start(b['unit_id'], 'pair', 20)
            self.assertIn('UNIT_ALREADY_STARTED', check_bindings(b, r, LIM, r / 'l.jsonl'))
            led.end(b['unit_id'], 20, 0, 'TIMEOUT')                       # failure keeps reservation
            self.assertEqual(led.usage()['total_cli'], 20)
            with self.assertRaises(LedgerError):
                led.start(b['unit_id'], 'pair', 20)                         # no retry
            (r / 'src.txt').write_text('tampered after review')            # post-review tamper
            self.assertIn('REFERENCE_SOURCE_FILE_HASH_MISMATCH', check_bindings(dict(b, unit_id='pair|resonance|v1'), r, LIM, r / 'l2.jsonl'))
        finally:
            shutil.rmtree(r, ignore_errors=True)

    def test_real_repo_state_is_blocked(self):
        b = dict(kind='pair', case_id='resonance', unit_id='pair|resonance|PENDING', reference_path=CM + '/independent_reference_template.json',
                 reference_sha256=file_sha(REPO / CM / 'independent_reference_template.json'), candidate_path='missing.json',
                 candidate_sha256='0', independence_path='missing2.json', independence_sha256='0')
        d = Path(tempfile.mkdtemp())
        try:
            bl = check_bindings(b, REPO, LIM, d / 'l.jsonl')
        finally:
            shutil.rmtree(d, ignore_errors=True)
        self.assertTrue(bl)
        self.assertIn('CANDIDATE_FILE_MISSING_OR_OUTSIDE_ROOT', bl)


if __name__ == '__main__':
    unittest.main()
