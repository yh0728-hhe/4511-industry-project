"""Pre-dispatch gate for the QUALITY-ACCEPTANCE protocol: shared budget ledger
and evaluation-input binding validation.

Offline and passive: this module never calls a model, never fetches anything and
never starts an evaluation. check_bindings() can only report blockers; an empty
blocker list is a necessary, not sufficient, condition and is not authorisation.

Ledger accounting
  * START records the RESERVED counts; END records the ACTUAL counts separately.
  * A unit that did not COMPLETE (failed, timed out, aborted, or still unfinished)
    is charged max(reserved, actual): the reservation is never released.
  * A COMPLETED unit is charged its actual use (which may be below the reservation).
  * actual > reserved on any unit is a reservation VIOLATION, derived from the
    recorded numbers (not from a flag). It blocks every later start and makes the
    ledger not ready, even when the global caps are not reached.
  * UNKNOWN is never converted to zero; restart never resets the ledger.
"""
import hashlib, json, math, os
from pathlib import Path

KINDS = ('pair', 'evaluator', 'retrieval')
ALLOC_KEY = dict(pair='held_out_fixed_evidence_pairs', evaluator='evaluator_items_batched',
                 retrieval='managed_retrieval_discovery')
END_STATUSES = ('COMPLETED', 'FAILED', 'TIMEOUT', 'ABORTED')


class LedgerError(Exception):
    pass


def count(v, name='COUNT'):
    """Strict non-negative integer: rejects bool, float (incl. 3.0, nan, inf), str, None, negatives."""
    if type(v) is not int or v < 0:
        raise LedgerError('INVALID_' + name)
    return v


def canonical_sha(obj):
    return hashlib.sha256(json.dumps(obj, sort_keys=True, separators=(',', ':'), ensure_ascii=False).encode()).hexdigest()


def file_sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


class Limits:
    def __init__(self, resources):
        r = resources
        self.total = count(r['max_evaluation_outer_cli_total'], 'LIMIT')
        self.alloc = {k: count(r['allocation_ceiling'][ALLOC_KEY[k]], 'LIMIT') for k in KINDS}
        self.per_pair = count(r['per_pair_max_outer_cli'], 'LIMIT')
        self.http = count(r['max_new_source_http_total'], 'LIMIT')
        if sum(self.alloc.values()) > self.total:
            raise LedgerError('ALLOCATION_EXCEEDS_TOTAL')


class Ledger:
    """Append-only JSONL. START(unit, kind, reserved_cli, reserved_http) / END(unit, actual_cli, actual_http, status)."""

    def __init__(self, path, limits):
        self.path, self.limits = Path(path), limits

    def _events(self):
        if not self.path.exists():
            return []
        out = []
        for n, line in enumerate(self.path.read_text('utf8').splitlines(), 1):
            if not line.strip():
                continue
            try:
                e = json.loads(line)
                if e['event'] == 'START':
                    if e['kind'] not in KINDS:
                        raise LedgerError('x')
                    count(e['reserved_cli']); count(e['reserved_http'])
                elif e['event'] == 'END':
                    count(e['actual_cli']); count(e['actual_http'])
                    if e['status'] not in END_STATUSES:
                        raise LedgerError('x')
                else:
                    raise LedgerError('x')
                if not isinstance(e['unit'], str) or not e['unit']:
                    raise LedgerError('x')
            except (ValueError, KeyError, LedgerError):
                raise LedgerError('CORRUPT_LINE_' + str(n))
            out.append(e)
        return out

    def state(self):
        units = {}
        for e in self._events():
            u = units.setdefault(e['unit'], dict(kind=None, reserved_cli=0, reserved_http=0, actual_cli=None,
                                                 actual_http=None, ended=False, status='STARTED_UNFINISHED'))
            if e['event'] == 'START':
                if u['kind'] is not None:
                    raise LedgerError('CORRUPT_DUPLICATE_START_' + e['unit'])
                u.update(kind=e['kind'], reserved_cli=e['reserved_cli'], reserved_http=e['reserved_http'])
            else:
                if u['kind'] is None or u['ended']:
                    raise LedgerError('CORRUPT_END_WITHOUT_OPEN_START_' + e['unit'])
                u.update(actual_cli=e['actual_cli'], actual_http=e['actual_http'], ended=True, status=e['status'])
        for u in units.values():
            if u['kind'] is None:
                raise LedgerError('CORRUPT_UNIT_WITHOUT_START')
            a_c, a_h = u['actual_cli'], u['actual_http']
            u['violation'] = bool(u['ended'] and (a_c > u['reserved_cli'] or a_h > u['reserved_http']))
            if u['ended'] and u['status'] == 'COMPLETED':
                u['charged_cli'], u['charged_http'] = a_c, a_h
            else:  # failed / timeout / aborted / unfinished: reservation retained, never released
                u['charged_cli'] = max(u['reserved_cli'], a_c or 0)
                u['charged_http'] = max(u['reserved_http'], a_h or 0)
        return units

    def usage(self):
        st = self.state()
        by = {k: sum(u['charged_cli'] for u in st.values() if u['kind'] == k) for k in KINDS}
        return dict(total_cli=sum(by.values()), by_kind=by, http=sum(u['charged_http'] for u in st.values()),
                    unfinished=sorted(k for k, u in st.items() if not u['ended']),
                    violations=sorted(k for k, u in st.items() if u['violation']))

    def ready_problems(self):
        try:
            us = self.usage()
        except LedgerError as e:
            return [str(e)]
        lim, p = self.limits, []
        if us['total_cli'] > lim.total:
            p.append('TOTAL_CLI_OVER_CAP')
        if us['http'] > lim.http:
            p.append('HTTP_OVER_CAP')
        for k in KINDS:
            if us['by_kind'][k] > lim.alloc[k]:
                p.append(k.upper() + '_ALLOCATION_OVER_CAP')
        p += ['RESERVATION_VIOLATION_' + u for u in us['violations']]
        return p

    def _append(self, ev):
        with open(self.path, 'a', encoding='utf8') as f:
            f.write(json.dumps(ev, sort_keys=True) + '\n')
            f.flush()
            os.fsync(f.fileno())

    def start(self, unit, kind, cli, http=0):
        """Reserve before any dispatch. Refuses retries, violations, over-cap reservations and concurrent units."""
        if kind not in KINDS:
            raise LedgerError('UNKNOWN_KIND')
        if not isinstance(unit, str) or not unit:
            raise LedgerError('INVALID_UNIT')
        count(cli, 'RESERVATION'); count(http, 'RESERVATION')
        if cli == 0 and http == 0:
            raise LedgerError('INVALID_RESERVATION')
        lock = self.path.with_suffix(self.path.suffix + '.lock')
        try:
            fd = os.open(lock, os.O_CREAT | os.O_EXCL | os.O_WRONLY)
        except FileExistsError:
            raise LedgerError('LEDGER_LOCKED_SERIAL_ONLY')
        try:
            st = self.state()
            if unit in st:
                raise LedgerError('UNIT_ALREADY_STARTED_NO_RETRY')
            if any(not u['ended'] for u in st.values()):
                raise LedgerError('PREVIOUS_UNIT_UNFINISHED_SERIAL_ONLY')
            if any(u['violation'] for u in st.values()):
                raise LedgerError('PRIOR_RESERVATION_VIOLATION_BLOCKS_RUNS')
            if kind == 'pair' and cli > self.limits.per_pair:
                raise LedgerError('PER_PAIR_CAP')
            us, lim = self.usage(), self.limits
            if us['total_cli'] + cli > lim.total:
                raise LedgerError('TOTAL_CLI_CAP')
            if us['by_kind'][kind] + cli > lim.alloc[kind]:
                raise LedgerError('KIND_ALLOCATION_CAP')
            if us['http'] + http > lim.http:
                raise LedgerError('HTTP_CAP')
            self._append(dict(event='START', unit=unit, kind=kind, reserved_cli=cli, reserved_http=http))
        finally:
            os.close(fd)
            os.unlink(lock)

    def end(self, unit, actual_cli, actual_http, status):
        """Record actual use. Exceeding the reservation is recorded and blocks later runs."""
        count(actual_cli, 'ACTUAL'); count(actual_http, 'ACTUAL')
        u = self.state().get(unit)
        if u is None or u['ended']:
            raise LedgerError('NO_OPEN_UNIT')
        if status not in END_STATUSES:
            raise LedgerError('UNKNOWN_STATUS')
        self._append(dict(event='END', unit=unit, actual_cli=actual_cli, actual_http=actual_http, status=status))


# ---------------------------------------------------------------- bindings

def _inside(root, rel):
    p = (Path(root) / rel).resolve()
    if Path(root).resolve() not in p.parents:
        raise ValueError('PATH_ESCAPES_ROOT')
    return p


def _load(root, rel, expected_sha, bl, label):
    """Read the real file, recompute its sha256 and compare. Returns parsed JSON or None."""
    try:
        p = _inside(root, rel)
        raw = p.read_bytes()
    except (ValueError, OSError, TypeError):
        bl.append(label + '_FILE_MISSING_OR_OUTSIDE_ROOT')
        return None
    if hashlib.sha256(raw).hexdigest() != expected_sha:
        bl.append(label + '_SHA_MISMATCH')
        return None
    try:
        return json.loads(raw.decode('utf8'))
    except ValueError:
        bl.append(label + '_NOT_JSON')
        return None


def check_bindings(b, root, limits, ledger_path):
    """Return a list of blockers; empty means only that these static checks pass.

    b = dict(kind, case_id, unit_id, reference_path/_sha256, candidate_path/_sha256,
             independence_path/_sha256). Every referenced file is read and re-hashed.
    A hash proves the bytes are the ones bound, NOT that the reviewer was independent;
    independence rests on a separate, human-made attestation that is checked for
    presence, binding and non-self-confirmation only.
    """
    root, bl = Path(root), []
    cm = root / 'coordination/quality_20261130'
    prot = json.loads((cm / 'protocol.json').read_text('utf8'))
    pshaw = canonical_sha(prot)
    if pshaw != json.loads((cm / 'protocol_freeze.json').read_text('utf8'))['canonical_sha256']:
        bl.append('PROTOCOL_NOT_MATCHING_FREEZE')
    fm = json.loads((cm / 'case_manifest_freeze.json').read_text('utf8'))
    manifest = json.loads((cm / 'case_manifest.json').read_text('utf8'))
    mshaw = canonical_sha(manifest)
    if mshaw != fm['sha256']:
        bl.append('CASE_MANIFEST_NOT_MATCHING_FREEZE')
    case = b.get('case_id')
    if case not in fm['case_ids']:
        bl.append('CASE_NOT_IN_FROZEN_HELD_OUT_SET')

    ref = _load(root, b.get('reference_path'), b.get('reference_sha256'), bl, 'REFERENCE')
    if ref is not None:
        if ref.get('protocol_sha256') != pshaw: bl.append('REFERENCE_PROTOCOL_BINDING_MISMATCH')
        if ref.get('case_id') != case: bl.append('REFERENCE_CASE_BINDING_MISMATCH')
        srcs = ref.get('sources')
        if not isinstance(srcs, list) or not srcs:
            bl.append('REFERENCE_SOURCES_MISSING')
        else:
            for s in srcs:
                try:
                    ok = isinstance(s, dict) and file_sha(_inside(root, s['path'])) == s['sha256']
                except (ValueError, OSError, KeyError, TypeError):
                    ok = False
                if not ok:
                    bl.append('REFERENCE_SOURCE_FILE_HASH_MISMATCH')
        qs = ref.get('questions')
        if not isinstance(qs, list) or [q.get('question') for q in qs if isinstance(q, dict)] != prot['questions']:
            bl.append('REFERENCE_QUESTIONS_NOT_THE_FROZEN_SET')
        else:
            if ref.get('annotation_sha256') != canonical_sha(qs):
                bl.append('REFERENCE_ANNOTATION_SHA_MISMATCH')
            for q in qs:
                if q.get('review_status') != 'REVIEWED' or not isinstance(q.get('answerable'), bool):
                    bl.append('REFERENCE_QUESTION_NOT_REVIEWED')
                elif q['answerable'] and not (q.get('reference_answer') and q.get('source_ids') and q.get('exact_support_spans') and q.get('attribution')):
                    bl.append('REFERENCE_ANSWERABLE_WITHOUT_SUPPORT')
        if not ref.get('reviewer_id') or ref.get('independent_review_complete') is not True or not ref.get('reviewed_at'):
            bl.append('INDEPENDENT_REVIEW_NOT_COMPLETE')
        att = _load(root, b.get('independence_path'), b.get('independence_sha256'), bl, 'INDEPENDENCE_ATTESTATION')
        if att is not None:
            if (att.get('reference_sha256') != b.get('reference_sha256') or att.get('reviewer_id') != ref.get('reviewer_id')
                    or att.get('case_id') != case):
                bl.append('INDEPENDENCE_ATTESTATION_BINDING_MISMATCH')
            if not att.get('confirmed_by') or att.get('confirmed_by') == att.get('reviewer_id'):
                bl.append('INDEPENDENCE_NOT_CONFIRMED_BY_ANOTHER_PERSON')
            if att.get('reviewer_saw_model_output_before_answers') is not False:
                bl.append('INDEPENDENCE_MODEL_EXPOSURE_NOT_DENIED')

    cand = _load(root, b.get('candidate_path'), b.get('candidate_sha256'), bl, 'CANDIDATE')
    version = None
    if cand is not None:
        version = cand.get('candidate_version')
        if cand.get('candidate_status') != 'FROZEN': bl.append('CANDIDATE_NOT_FROZEN')
        if not version: bl.append('CANDIDATE_VERSION_MISSING')
        if cand.get('protocol_sha256') != pshaw: bl.append('CANDIDATE_PROTOCOL_BINDING_MISMATCH')
        if cand.get('case_manifest_sha256') != mshaw: bl.append('CANDIDATE_CASE_MANIFEST_BINDING_MISMATCH')
        files = cand.get('files') or {}
        for k in ('source', 'prompt', 'config'):
            f = files.get(k)
            try:
                ok = isinstance(f, dict) and file_sha(_inside(root, f['path'])) == f['sha256']
            except (ValueError, OSError, KeyError, TypeError):
                ok = False
            if not ok:
                bl.append('CANDIDATE_' + k.upper() + '_FILE_HASH_MISMATCH')
        ids = cand.get('observed_model_ids')
        if not (isinstance(ids, list) and ids and all(isinstance(i, str) and i for i in ids)):
            bl.append('CANDIDATE_OBSERVED_MODEL_IDS_MISSING')
        if cand.get('code_changed_after_holdout_exposure') is not False:
            bl.append('CANDIDATE_FREEZE_STATUS_UNKNOWN_OR_TAINTED')

    unit, kind = b.get('unit_id'), b.get('kind')
    if kind not in KINDS:
        bl.append('KIND_INVALID')
    if version and unit != '|'.join((str(kind), str(case), str(version))):
        bl.append('UNIT_ID_NOT_BOUND_TO_KIND_CASE_VERSION')
    elif not version and not unit:
        bl.append('UNIT_ID_MISSING')
    led = Ledger(ledger_path, limits)
    bl += ['LEDGER_' + p for p in led.ready_problems()]
    try:
        if unit in led.state():
            bl.append('UNIT_ALREADY_STARTED')
    except LedgerError:
        pass
    return bl
