import re
import hashlib


def validate_reference(payload, sources, question_ids):
    """Deterministically validate mechanical quotation support of AI-generated
    draft answers against supplied sources.

    This function performs ONLY mechanical/structural checks:
      - schema/type/shape validation
      - exact literal substring presence of quotes within source text
      - sha256 hash integrity of source text
      - consistency rules between answerability/answer/quotes/attribution

    It does NOT perform, and must never be construed as performing:
      - semantic truth verification
      - human review
      - any evaluation of answer quality, correctness, or relevance
      - any judgment on whether a quote actually supports an answer's content

    Any malformed, missing, empty, or corrupt input is rejected via
    ValueError with a stable short code (no raw input echoed back).
    Output always marks reviewer_type='AI_DRAFT', semantic_truth_verified=False,
    human_review_complete=False, admissible_as_new_evidence=False,
    quality_gate_passed=False -- this is a mechanical check only, never
    legal/evidentiary admissibility or quality certification.
    """

    def fail(code):
        raise ValueError(code)

    # ---- question_ids validation ----
    if not isinstance(question_ids, list) or len(question_ids) == 0:
        fail("ERR_QUESTION_IDS_INVALID")
    if len(question_ids) > 32:
        fail("ERR_QUESTION_IDS_TOO_MANY")
    seen_q = set()
    for qid in question_ids:
        if not isinstance(qid, str) or isinstance(qid, bool) or len(qid) == 0:
            fail("ERR_QUESTION_IDS_INVALID")
        if qid in seen_q:
            fail("ERR_QUESTION_IDS_DUPLICATE")
        seen_q.add(qid)

    # ---- sources validation ----
    if not isinstance(sources, list) or len(sources) == 0:
        fail("ERR_SOURCES_INVALID")
    if len(sources) > 8:
        fail("ERR_SOURCES_TOO_MANY")

    allowed_source_keys = {"source_id", "text", "content_sha256", "publisher_claim_only"}
    sources_by_id = {}
    sha_re = re.compile(r"^[0-9a-f]{64}$")

    for src in sources:
        if not isinstance(src, dict):
            fail("ERR_SOURCE_SHAPE")
        if set(src.keys()) != allowed_source_keys:
            fail("ERR_SOURCE_SHAPE")

        sid = src["source_id"]
        text = src["text"]
        sha = src["content_sha256"]
        pco = src["publisher_claim_only"]

        if not isinstance(sid, str) or isinstance(sid, bool) or len(sid) == 0 or len(sid) > 128:
            fail("ERR_SOURCE_ID_INVALID")
        if sid in sources_by_id:
            fail("ERR_SOURCE_ID_DUPLICATE")
        if not isinstance(text, str) or isinstance(text, bool) or len(text) < 1 or len(text) > 20000:
            fail("ERR_SOURCE_TEXT_INVALID")
        if not isinstance(sha, str) or isinstance(sha, bool) or not sha_re.fullmatch(sha):
            fail("ERR_SOURCE_HASH_FORMAT")
        if not isinstance(pco, bool):
            fail("ERR_SOURCE_PUBLISHER_FLAG_TYPE")

        computed = hashlib.sha256(text.encode("utf-8")).hexdigest()
        if computed != sha:
            fail("ERR_SOURCE_HASH_MISMATCH")

        sources_by_id[sid] = {"text": text, "publisher_claim_only": pco}

    # ---- payload validation ----
    if not isinstance(payload, dict):
        fail("ERR_PAYLOAD_SHAPE")
    if set(payload.keys()) != {"answers"}:
        fail("ERR_PAYLOAD_SHAPE")

    answers = payload["answers"]
    if not isinstance(answers, list) or len(answers) == 0:
        fail("ERR_ANSWERS_INVALID")
    if len(answers) > 16:
        fail("ERR_ANSWERS_TOO_MANY")
    if len(answers) != len(question_ids):
        fail("ERR_ANSWERS_COUNT_MISMATCH")

    allowed_answer_keys = {
        "question_id", "answerability", "answer",
        "support_quotes", "attribution", "limitations",
    }
    allowed_answerability = {"ANSWERABLE", "PARTIAL", "UNANSWERABLE"}
    allowed_attribution = {"PUBLISHER_CLAIM", "INDEPENDENT_CORROBORATION", "NONE"}

    out_answers = []
    quote_spans = []

    for idx, ans in enumerate(answers):
        if not isinstance(ans, dict):
            fail("ERR_ANSWER_SHAPE")
        if set(ans.keys()) != allowed_answer_keys:
            fail("ERR_ANSWER_SHAPE")

        qid = ans["question_id"]
        if not isinstance(qid, str) or isinstance(qid, bool) or len(qid) == 0:
            fail("ERR_ANSWER_QUESTION_ID_INVALID")
        if qid != question_ids[idx]:
            fail("ERR_ANSWER_ORDER_MISMATCH")

        answerability = ans["answerability"]
        if not isinstance(answerability, str) or answerability not in allowed_answerability:
            fail("ERR_ANSWERABILITY_INVALID")

        answer_text = ans["answer"]
        if not isinstance(answer_text, str) or isinstance(answer_text, bool):
            fail("ERR_ANSWER_TEXT_TYPE")
        if len(answer_text) > 3000:
            fail("ERR_ANSWER_TEXT_TOO_LONG")

        support_quotes = ans["support_quotes"]
        if not isinstance(support_quotes, list):
            fail("ERR_SUPPORT_QUOTES_TYPE")
        if len(support_quotes) > 8:
            fail("ERR_SUPPORT_QUOTES_TOO_MANY")

        attribution = ans["attribution"]
        if not isinstance(attribution, str) or attribution not in allowed_attribution:
            fail("ERR_ATTRIBUTION_INVALID")

        limitations = ans["limitations"]
        if not isinstance(limitations, list):
            fail("ERR_LIMITATIONS_TYPE")
        if len(limitations) > 8:
            fail("ERR_LIMITATIONS_TOO_MANY")
        for lim in limitations:
            if not isinstance(lim, str) or isinstance(lim, bool) or len(lim) == 0 or len(lim) > 1000:
                fail("ERR_LIMITATION_ITEM_INVALID")

        validated_quotes = []
        seen_pairs = set()
        cited_source_ids = []

        for sq in support_quotes:
            if not isinstance(sq, dict):
                fail("ERR_QUOTE_SHAPE")
            if set(sq.keys()) != {"source_id", "quote"}:
                fail("ERR_QUOTE_SHAPE")
            sq_sid = sq["source_id"]
            quote = sq["quote"]
            if not isinstance(sq_sid, str) or isinstance(sq_sid, bool) or len(sq_sid) == 0:
                fail("ERR_QUOTE_SOURCE_ID_INVALID")
            if sq_sid not in sources_by_id:
                fail("ERR_QUOTE_SOURCE_UNKNOWN")
            if not isinstance(quote, str) or isinstance(quote, bool):
                fail("ERR_QUOTE_TEXT_TYPE")
            if len(quote) < 8 or len(quote) > 1000:
                fail("ERR_QUOTE_LENGTH_INVALID")

            pair_key = (sq_sid, quote)
            if pair_key in seen_pairs:
                fail("ERR_QUOTE_DUPLICATE")
            seen_pairs.add(pair_key)

            src_text = sources_by_id[sq_sid]["text"]
            start = src_text.find(quote)
            if start == -1:
                fail("ERR_QUOTE_NOT_FOUND")
            occurrences = sum(1 for pos in range(len(src_text) - len(quote) + 1) if src_text.startswith(quote, pos))
            end = start + len(quote)

            validated_quotes.append({"source_id": sq_sid, "quote": quote})
            cited_source_ids.append(sq_sid)
            quote_spans.append({
                "question_id": qid,
                "source_id": sq_sid,
                "quote": quote,
                "start": start,
                "end": end,
                "occurrences": occurrences,
            })

        # ---- cross-field consistency rules ----
        if answerability == "UNANSWERABLE":
            if answer_text != "":
                fail("ERR_UNANSWERABLE_ANSWER_NOT_EMPTY")
            if len(support_quotes) != 0:
                fail("ERR_UNANSWERABLE_QUOTES_NOT_EMPTY")
            if attribution != "NONE":
                fail("ERR_UNANSWERABLE_ATTRIBUTION_NOT_NONE")
            if len(limitations) < 1:
                fail("ERR_UNANSWERABLE_LIMITATIONS_MISSING")
        else:
            if answer_text.strip() == "":
                fail("ERR_ANSWER_TEXT_BLANK")
            if len(support_quotes) < 1:
                fail("ERR_SUPPORT_QUOTES_MISSING")
            if attribution == "NONE":
                fail("ERR_ATTRIBUTION_REQUIRED")

        if attribution == "INDEPENDENT_CORROBORATION":
            if len(cited_source_ids) == 0:
                fail("ERR_ATTRIBUTION_NO_SOURCES")
            if all(sources_by_id[sid_]["publisher_claim_only"] for sid_ in cited_source_ids):
                fail("ERR_ATTRIBUTION_UPGRADE_FORBIDDEN")

        out_answers.append({
            "question_id": qid,
            "answerability": answerability,
            "answer": answer_text,
            "support_quotes": validated_quotes,
            "attribution": attribution,
            "limitations": list(limitations),
        })

    result = {
        "payload": {"answers": out_answers},
        "quote_spans": quote_spans,
        "reviewer_type": "AI_DRAFT",
        "semantic_truth_verified": False,
        "human_review_complete": False,
        "admissible_as_new_evidence": False,
        "quality_gate_passed": False,
    }
    return result
