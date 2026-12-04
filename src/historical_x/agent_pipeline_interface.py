"""Interface/spec for the baseline (DIALECTIC) vs improved Multi-Agent IC
comparison. No decision logic is implemented here.

PURPOSE
    Pin down the contract both pipelines must satisfy so that, once real
    Evidence Packets exist, both can be run on IDENTICAL packet inputs and
    produce comparable decisions/rankings. This module defines that contract
    and deliberately refuses to produce a decision from a PENDING packet,
    so the skeleton cannot be mistaken for a live experiment.

WHAT THIS DOES NOT DO
    - It does not call any model, API, or external service.
    - It does not produce an INVEST/PASS/MORE_DD decision for any real
      company. PendingEvidenceError is raised instead, by design.
    - Decisions and rankings are future outputs: they can only exist once
      an Evidence Packet's packet_status is COLLECTED, which requires a
      separate, not-yet-run evidence collection stage.
"""

import abc
try:
    from .evidence_packet_schema import validate_packet
except ImportError:
    from evidence_packet_schema import validate_packet
from dataclasses import dataclass, field
from enum import Enum


class PendingEvidenceError(Exception):
    """Raised when an agent is asked to decide on a packet that has no
    collected evidence yet. This is the guard that keeps this skeleton
    from fabricating investment decisions."""


class Decision(Enum):
    INVEST = "INVEST"
    PASS = "PASS"
    MORE_DD = "MORE_DD"


class InvalidEvidenceError(ValueError):
    """A COLLECTED flag cannot bypass schema and point-in-time checks."""


@dataclass
class ICDecision:
    company_id: str
    pipeline_name: str
    decision: Decision
    confidence: float
    ranking_score: float
    rationale: str


@dataclass
class PipelineRunResult:
    company_id: str
    pipeline_name: str
    status: str  # "DECIDED" or "NOT_RUN: pending evidence"
    decision: "ICDecision | None" = field(default=None)
    error: "str | None" = field(default=None)


class BaseICAgent(abc.ABC):
    """Common contract for any pipeline that consumes an Evidence Packet
    and produces an ICDecision. Both the baseline and improved pipeline
    must subclass this and take the identical packet dict as input."""

    pipeline_name = "unset"

    def decide(self, packet: dict) -> ICDecision:
        if not isinstance(packet, dict):
            raise InvalidEvidenceError("packet must be an object")
        if packet.get("packet_status") != "COLLECTED":
            raise PendingEvidenceError(
                "packet %s has status %r, not COLLECTED; refusing to invent a decision"
                % (packet.get("company_id"), packet.get("packet_status"))
            )
        errors = validate_packet(packet, allowed_statuses=["COLLECTED"])
        if errors:
            raise InvalidEvidenceError("; ".join(errors))
        return self._decide_from_collected_packet(packet)

    @abc.abstractmethod
    def _decide_from_collected_packet(self, packet: dict) -> ICDecision:
        """Only reachable once packet_status == COLLECTED. Not implemented
        in this skeleton; implementing this is explicitly out of scope
        until Historical X evidence collection exists."""
        raise NotImplementedError(
            "%s decision logic is not implemented in the pilot skeleton" % self.pipeline_name
        )


class DialecticBaselineAgent(BaseICAgent):
    """Baseline architecture: single-pass PRO/CON debate (DIALECTIC-style).
    Placeholder only; see CURRENT_STATE.md Model Status."""

    pipeline_name = "dialectic_baseline"

    def _decide_from_collected_packet(self, packet: dict) -> ICDecision:
        raise NotImplementedError("dialectic_baseline decision logic not implemented")


class ImprovedMultiAgentIC(BaseICAgent):
    """Improved architecture: Lead Investor -> specialist routing -> fact
    base -> PRO/CON debate -> critics -> evidence reviewer -> targeted
    research -> re-review -> thesis synthesis -> decision. Placeholder only."""

    pipeline_name = "improved_multi_agent_ic"

    def _decide_from_collected_packet(self, packet: dict) -> ICDecision:
        raise NotImplementedError("improved_multi_agent_ic decision logic not implemented")


def run_pipeline_comparison(packets, agents):
    """For each (packet, agent) pair, attempt a decision and record the
    outcome. On a PENDING packet (the only state this pilot has), every
    result is NOT_RUN: pending evidence -- never a fabricated decision."""
    results = []
    for packet in packets:
        for agent in agents:
            try:
                decision = agent.decide(packet)
                results.append(PipelineRunResult(
                    company_id=packet["company_id"], pipeline_name=agent.pipeline_name,
                    status="DECIDED", decision=decision,
                ))
            except PendingEvidenceError as e:
                results.append(PipelineRunResult(
                    company_id=packet["company_id"], pipeline_name=agent.pipeline_name,
                    status="NOT_RUN: pending evidence", error=str(e),
                ))
            except InvalidEvidenceError as e:
                results.append(PipelineRunResult(
                    company_id=packet.get("company_id", "") if isinstance(packet, dict) else "", pipeline_name=agent.pipeline_name,
                    status="NOT_RUN: invalid evidence", error=str(e),
                ))
    return results
