"""Claude-authored constrained span transport, reviewed by Codex.

F=factual assertion,I=inference,Q=question,R=recommendation,U=qualified unknown.
Only factual assertions emit S/N/C/U verdicts; nonfacts omit the field.
The transport adapter inserts the legacy null invariant after schema validation.
No semantic truth or quality gate follows from a structurally valid response.
"""
from dataclasses import dataclass
from typing import Annotated, Literal

Anchor = Annotated[str, "length", 1, 64]
Reason = Annotated[str, "length", 1, 200]


@dataclass
class FactualSpan:
    end_anchor: Anchor | None
    final: bool
    kind: Literal["F"]
    sources: list[int]
    verdict: Literal["S", "N", "C", "U"]
    reason: Reason


@dataclass
class NonfactualSpan:
    end_anchor: Anchor | None
    final: bool
    kind: Literal["I", "Q", "R", "U"]
    sources: list[int]
    reason: Reason


@dataclass
class StrictField:
    field_id: str
    spans: list[FactualSpan | NonfactualSpan]


@dataclass
class StrictReview:
    report_packet_sha256: str
    classification_input_sha256: str
    fields: list[StrictField]
