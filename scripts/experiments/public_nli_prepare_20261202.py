"""Offline public human-labelled QA selection; never runs a model or reads predictions."""
from __future__ import annotations
import argparse
import hashlib
import importlib.util
import json
from pathlib import Path

SEED = "quality-nli-20261202-v1"

def rank(value):
    return hashlib.sha256((SEED + str(value)).encode()).hexdigest()

def select(responses, sources, excluded):
    grouped = {}
    for row in responses:
        sid = row.get("source_id")
        src = sources.get(sid, {})
        info = src.get("source_info")
        if sid in excluded or not isinstance(sid, str) or src.get("task_type") != "QA":
            continue
        if row.get("split") != "test" or row.get("quality") != "good" or not isinstance(info, dict):
            continue
        values = (info.get("question"), info.get("passages"), row.get("response"))
        if any(not isinstance(v, str) or not v.strip() or len(v.encode()) > cap
               for v, cap in zip(values, (1024, 6000, 1200))):
            continue
        if not isinstance(row.get("labels"), list) or not isinstance(row.get("id"), str):
            continue
        label = int(not row["labels"])
        grouped.setdefault(sid, {0: [], 1: []})[label].append(row)
    batches, gold = [], []
    used_contexts, used_responses, used_ids = set(), set(), set()
    for sid in sorted(grouped, key=rank):
        info = sources[sid]["source_info"]
        context_key = (info["question"], info["passages"])
        if context_key in used_contexts:
            continue
        picked = []
        local_text, local_ids = set(), set()
        for label in (0, 1):
            for row in sorted(grouped[sid][label], key=lambda r: rank(r["id"])):
                if row["response"] in used_responses | local_text or row["id"] in used_ids | local_ids:
                    continue
                picked.append((row, label))
                local_text.add(row["response"])
                local_ids.add(row["id"])
                if sum(y == label for _, y in picked) == 2:
                    break
        if len(picked) != 4:
            continue
        picked.sort(key=lambda item: rank(item[0]["id"]))
        batches.append({"source_id": sid, "question": info["question"], "context": info["passages"],
                        "responses": [{"case_id": r["id"], "response": r["response"]} for r, _ in picked]})
        gold.extend({"case_id": r["id"], "source_id": sid, "expected_supported": y} for r, y in picked)
        used_contexts.add(context_key)
        used_responses.update(local_text)
        used_ids.update(local_ids)
        if len(batches) == 4:
            return batches, gold
    raise ValueError("Fewer than four eligible source-disjoint balanced groups; do not relax selection")

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--cache", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    root = Path(__file__).resolve().parents[2]
    intent_path = root / "coordination/quality_20261130/public_nli_selection_intent_20261202.json"
    intent_raw = intent_path.read_bytes()
    intent = json.loads(intent_raw)
    if intent["seed"] != SEED or intent["model_calls_authorized_by_this_file"] != 0:
        raise ValueError("Selection intent mismatch")
    if args.output.exists():
        raise FileExistsError("Refusing overwrite")
    spec = importlib.util.spec_from_file_location("prior", Path(__file__).with_name("ragtruth_reference_prepare_20261126.py"))
    prior = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(prior)
    responses, rr = prior._read_verified_jsonl(args.cache / "response.jsonl", prior.RESPONSES_BLOB_SHA1, prior.RESPONSES_SIZE_BYTES, prior.RESPONSES_MAX_BYTES)
    source_rows, sr = prior._read_verified_jsonl(args.cache / "source_info.jsonl", prior.SOURCES_BLOB_SHA1, prior.SOURCES_SIZE_BYTES, prior.SOURCES_MAX_BYTES)
    protocol_path = root / "data/metadata/workflow_20261121/followup_reference_protocol_20261126.json"
    protocol_raw = protocol_path.read_bytes()
    protocol = json.loads(protocol_raw)
    previous_ids = set(prior.EXPECTED_CASE_IDS) | {int(v.rsplit("-", 1)[1]) for v in protocol["case_ids"]}
    prior_rows = [r for r in responses if int(r["id"]) in previous_ids]
    if {int(r["id"]) for r in prior_rows} != previous_ids:
        raise ValueError("Prior exclusion cases missing")
    excluded = set(protocol["excluded_source_ids"]) | {r["source_id"] for r in prior_rows}
    batches, gold = select(responses, {r["source_id"]: r for r in source_rows}, excluded)
    inputs_raw = (json.dumps(batches, ensure_ascii=False, indent=2) + "\n").encode()
    gold_raw = (json.dumps(gold, indent=2) + "\n").encode()
    manifest = {"status": "PREPARED_NOT_EXECUTED", "intent_sha256": hashlib.sha256(intent_raw).hexdigest(),
                "prior_protocol_sha256": hashlib.sha256(protocol_raw).hexdigest(),
                "response_corpus_sha256": hashlib.sha256(rr).hexdigest(), "source_corpus_sha256": hashlib.sha256(sr).hexdigest(),
                "preparer_sha256": hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
                "inputs_sha256": hashlib.sha256(inputs_raw).hexdigest(), "gold_sha256": hashlib.sha256(gold_raw).hexdigest(),
                "excluded_source_ids": sorted(excluded), "source_ids": [b["source_id"] for b in batches],
                "case_ids": [g["case_id"] for g in gold], "source_count": 4, "response_count": 16,
                "human_binary_labels": {"supported": 8, "not_supported": 8}, "new_model_calls": 0, "new_HTTP": 0,
                "quality_gate_passed": False}
    args.output.mkdir(parents=True)
    (args.output / "inputs.json").write_bytes(inputs_raw)
    (args.output / "gold.json").write_bytes(gold_raw)
    (args.output / "manifest.json").write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(manifest))

if __name__ == "__main__":
    main()
