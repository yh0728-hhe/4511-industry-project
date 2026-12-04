"""A transport or ownership error must not look like a verified empty history."""
from pathlib import Path
import io
import json
import sys
import tempfile
import unittest
import urllib.error
from unittest.mock import patch
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from round_batch_validation import require_usable_round_batch, register_organization_owner, known_amount_sum
import crunchbase_build_y as base_collector
import crunchbase_recover as recovery_collector


class RoundBatchValidationTests(unittest.TestCase):
    def test_reverse_company_ambiguity_cannot_duplicate_a_cohort_outcome(self):
        owners = {}
        register_organization_owner(owners, "same-registry-organization", "cohort-row-one")
        register_organization_owner(owners, "same-registry-organization", "cohort-row-one")
        with self.assertRaises(ValueError):
            register_organization_owner(owners, "same-registry-organization", "cohort-row-two")
        self.assertEqual(owners, {"same-registry-organization": "cohort-row-one"})

    def test_zero_and_unknown_amounts_remain_distinct_and_cents_are_preserved(self):
        self.assertEqual(known_amount_sum([None, ""], lambda x:x), "")
        self.assertEqual(known_amount_sum([0, None], lambda x:x), "0")
        self.assertEqual(known_amount_sum(["0.10", "0.20", None], lambda x:x), "0.30")
        for bad in ("NaN", "Infinity", -1):
            with self.assertRaises(ValueError):
                known_amount_sum([bad], lambda x:x)

    def test_transport_and_embedded_errors_fail_instead_of_empty_history(self):
        for data, error in [(None, "HTTP 429"), ({"error": "denied"}, None),
                            ({"entities": [], "count": 0}, "HTTP 500")]:
            with self.assertRaises(RuntimeError):
                require_usable_round_batch(data, error, ["superagent-23ef"])

    def test_truncated_or_unverifiable_count_is_not_complete(self):
        for data in [{"count": 2000, "entities": []}, {"entities": []},
                     {"count": True, "entities": []}, {"count": 0, "entities": None}]:
            with self.assertRaises(RuntimeError):
                require_usable_round_batch(data, None, ["superagent-23ef"])

    def test_wrong_or_missing_company_identifier_is_not_silently_dropped(self):
        for properties in [{}, {"funded_organization_identifier": {"permalink": "wrong-entity"}}]:
            with self.assertRaises(RuntimeError):
                require_usable_round_batch({"count": 1, "entities": [{"uuid": "00000000-0000-0000-0000-000000000001", "properties": properties}]},
                                             None, ["superagent-23ef"])

    def test_valid_zero_and_owned_rows_are_query_observations_only(self):
        self.assertEqual(require_usable_round_batch({"count": 0, "entities": []}, None,
                                                      ["superagent-23ef"]), [])
        record = {"funded_organization_identifier": {"permalink": "superagent-23ef"},
                  "announced_on": "2024-06-20"}
        self.assertEqual(require_usable_round_batch({"count": 1, "entities": [{"uuid": "00000000-0000-0000-0000-000000000001", "properties": record}]},
                                                      None, ["superagent-23ef"]), [record])

    def test_duplicate_uuid_cannot_inflate_rounds_even_when_response_counts_match(self):
        entity = {"uuid": "00000000-0000-0000-0000-000000000001",
                  "properties": {"funded_organization_identifier": {"permalink": "superagent-23ef"}}}
        with self.assertRaises(RuntimeError):
            require_usable_round_batch({"count": 2, "entities": [entity, entity]}, None, ["superagent-23ef"])
        for uid in (None, "bad-uuid"):
            with self.assertRaises(RuntimeError):
                require_usable_round_batch({"count": 1, "entities": [dict(entity, uuid=uid)]}, None,
                                          ["superagent-23ef"])


class LegacyTransportBudgetTests(unittest.TestCase):
    def test_cache_write_failure_retains_response_without_a_second_http_request(self):
        for module in (base_collector, recovery_collector):
            with self.subTest(collector=module.__name__), tempfile.TemporaryDirectory() as temp:
                response = {"count": 0, "entities": []}
                with patch.object(module.urllib.request, "urlopen", return_value=io.BytesIO(json.dumps(response).encode())) as call:
                    with patch.object(module.io, "open", side_effect=PermissionError()):
                        with self.assertWarnsRegex(RuntimeWarning, "cache write failed"):
                            result = module.post("unit-test-placeholder", "/searches/funding_rounds", {}, temp, "probe")
                self.assertEqual(call.call_count, 1)
                self.assertEqual(result, (response, None, True))

    def test_http_rate_limit_spends_one_attempt_not_three(self):
        for module in (base_collector, recovery_collector):
            with self.subTest(collector=module.__name__), tempfile.TemporaryDirectory() as temp:
                error = urllib.error.HTTPError("https://example.invalid", 429, "limit", {},
                                               io.BytesIO(b"do-not-echo-response-body"))
                with patch.object(module.urllib.request, "urlopen", side_effect=error) as call:
                    data, message, spent = module.post("unit-test-placeholder", "/searches/funding_rounds", {}, temp, "probe")
                self.assertEqual(call.call_count, 1)
                self.assertTrue(spent)
                self.assertIsNone(data)
                self.assertEqual(message, "HTTP 429")
                self.assertNotIn("do-not-echo", message)
                self.assertFalse((Path(temp)/"probe.json").exists())

    def test_timeout_is_not_silently_retried(self):
        for module in (base_collector, recovery_collector):
            with self.subTest(collector=module.__name__), tempfile.TemporaryDirectory() as temp:
                with patch.object(module.urllib.request, "urlopen", side_effect=TimeoutError()) as call:
                    data, message, spent = module.post("unit-test-placeholder", "/searches/funding_rounds", {}, temp, "probe")
                self.assertEqual(call.call_count, 1)
                self.assertEqual((data, message, spent), (None, "TimeoutError", True))

    def test_valid_cache_reads_make_no_http_attempt(self):
        for module in (base_collector, recovery_collector):
            with self.subTest(collector=module.__name__), tempfile.TemporaryDirectory() as temp:
                cached = {"count": 0, "entities": []}
                (Path(temp)/"probe.json").write_text(json.dumps(cached), encoding="utf-8")
                with patch.object(module.urllib.request, "urlopen", side_effect=AssertionError("network forbidden")) as call:
                    data, message, spent = module.post("unit-test-placeholder", "/searches/funding_rounds", {}, temp, "probe")
                call.assert_not_called()
                self.assertEqual((data, message, spent), (cached, None, False))


if __name__ == "__main__":
    unittest.main()
