import copy, json, shutil, sys, tempfile, unittest
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'scripts'))
import build_quality_review_packet as B
from build_quality_review_packet import chunks, sha, build, filled_fields


def make_tree(root):
    pkt, cm = root / B.PKT, root / B.CM
    pkt.mkdir(parents=True); cm.mkdir(parents=True)
    prot = {'a': 1}
    ph = sha(json.dumps(prot, sort_keys=True, separators=(',', ':'), ensure_ascii=False).encode())
    (cm / 'protocol.json').write_text(json.dumps(prot))
    (cm / 'protocol_freeze.json').write_text(json.dumps({'canonical_sha256': ph}))
    ctx = 'Line one.\r\nLine two.\r\n'
    (pkt / 'c.txt').write_bytes(ctx.encode())
    qs = [dict(question_id=f'Q{i}', question='q', **copy.deepcopy(B.Q_EMPTY)) for i in (1, 2)]
    refs = dict(protocol_id=B.PROTOCOL_ID, reviewer_id=None, reviewed_at=None, independent_review_complete=False,
                cases=[dict(company_ref='x', original_name='X', identity_date_review='NOT_REVIEWED', disagreements=[],
                            source_records=[dict(company_ref='x', source_id='s' * 30, source_url='u', available_by='t',
                                                 interpretation='i', independently_reviewed=False,
                                                 context_sha256=sha(ctx.replace('\r\n', '\n').encode()),
                                                 local_packet_file=B.PKT.replace('/', chr(92)) + chr(92) + 'c.txt')],
                            questions=qs)])
    (pkt / 'reference_questions.json').write_text(json.dumps(refs))
    ev = lambda st, texts: dict(stage=st, arguments=[dict(tracking_id=f'a{i}', role='pro', text=t, cited_fact_ids=[]) for i, t in enumerate(texts)])
    trace = [ev('generation', ['gen text']), ev('final_aggregation', ['final text'])]
    tp = root / 'trace.json'
    tp.write_text(json.dumps(trace))
    reg = dict(issues=[dict(id='D1', company_ref='x', stage='generation', observation='o', required_check='r',
                            source_trace='trace.json', trace_sha256=sha(tp.read_bytes()),
                            argument_text_hashes=[sha(b'gen text')])])
    (cm / 'development_defect_register.json').write_text(json.dumps(reg))
    files = [dict(relative_path=B.PKT + '/c.txt', sha256=sha(ctx.encode()))]
    (pkt / 'local_restore_receipt_20261201.json').write_text(json.dumps(dict(files=files)))
    return pkt, cm, tp


class T(unittest.TestCase):
    def setUp(self):
        self.d = Path(tempfile.mkdtemp())
        self.pkt, self.cm, self.tp = make_tree(self.d)

    def tearDown(self):
        shutil.rmtree(self.d, ignore_errors=True)

    def outputs(self):
        return sorted(p.name for p in self.pkt.glob('*_T.md'))

    def test_success_writes_two_separate_files(self):
        p, s = build(self.d, 'T')
        self.assertEqual(p, [])
        self.assertEqual(self.outputs(), ['MODEL_ARGUMENT_ADJUDICATION_T.md', 'SOURCES_AND_BLANK_REFERENCE_T.md'])
        a = (self.pkt / 'SOURCES_AND_BLANK_REFERENCE_T.md').read_text('utf8')
        self.assertNotIn('gen text', a)  # model output must not leak into the source step

    def test_no_overwrite(self):
        build(self.d, 'T')
        before = {n: (self.pkt / n).read_bytes() for n in self.outputs()}
        p, _ = build(self.d, 'T')
        self.assertIn('OUTPUT_EXISTS_NO_OVERWRITE', [x[0] for x in p])
        self.assertEqual(before, {n: (self.pkt / n).read_bytes() for n in self.outputs()})

    def test_hash_failures_write_nothing(self):
        (self.pkt / 'c.txt').write_bytes(b'tampered')
        p, _ = build(self.d, 'T')
        self.assertTrue(p); self.assertEqual(self.outputs(), [])

    def test_wrong_stage_binding_fails(self):
        reg = json.loads((self.cm / 'development_defect_register.json').read_text())
        reg['issues'][0]['stage'] = 'final_aggregation'  # hash only exists in generation
        (self.cm / 'development_defect_register.json').write_text(json.dumps(reg))
        p, _ = build(self.d, 'T')
        self.assertIn('ARGUMENT_HASH_NOT_IN_REGISTERED_STAGE', [x[0] for x in p])
        self.assertEqual(self.outputs(), [])

    def test_answerable_false_counts_as_filled(self):
        refs = json.loads((self.pkt / 'reference_questions.json').read_text())
        refs['cases'][0]['questions'][0]['answerable'] = False
        self.assertIn('x.Q1.answerable', filled_fields(refs))
        (self.pkt / 'reference_questions.json').write_text(json.dumps(refs))
        p, _ = build(self.d, 'T')
        self.assertIn('REVIEWER_FIELD_ALREADY_FILLED', [x[0] for x in p])
        self.assertEqual(self.outputs(), [])

    def test_other_review_fields_detected(self):
        refs = json.loads((self.pkt / 'reference_questions.json').read_text())
        for mut in (lambda r: r.update(reviewer_id='r'),
                    lambda r: r['cases'][0].update(disagreements=['d']),
                    lambda r: r['cases'][0].update(identity_date_review='OK'),
                    lambda r: r['cases'][0]['questions'][1].update(review_status='REVIEWED'),
                    lambda r: r['cases'][0]['questions'][1].update(source_ids=['S001'])):
            r = copy.deepcopy(refs); mut(r)
            self.assertTrue(filled_fields(r))
        self.assertEqual(filled_fields(refs), [])

    def test_offsets_and_split(self):
        t = 'Alpha line.\n\n' + 'One. Two. ' * 60 + '\nLast'
        for off, p in chunks(t):
            self.assertEqual(t[off:off + len(p)], p)
        self.assertGreater(len(chunks('Sentence one. ' * 80)), 1)

    def test_cli_exit_code_nonzero(self):
        (self.pkt / 'c.txt').write_bytes(b'tampered')
        self.assertEqual(B.main(['x', str(self.d), 'T']), 1)


if __name__ == '__main__':
    unittest.main()
