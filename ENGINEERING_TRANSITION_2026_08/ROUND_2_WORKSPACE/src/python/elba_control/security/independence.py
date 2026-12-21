from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class IndependenceInput:
    submitter_id: str
    reviewer_id: str
    submitter_context_hashes: tuple[str, ...]
    reviewer_context_hashes: tuple[str, ...]
    frozen_packet_hash: str
    supplemental_evidence_hashes: tuple[str, ...] = ()
    authorized_supplemental_hashes: tuple[str, ...] = ()


def evaluate_independence(value: IndependenceInput) -> tuple[bool, tuple[str, ...]]:
    reasons: list[str] = []
    if value.submitter_id == value.reviewer_id:
        reasons.append("SELF_REVIEW")
    if set(value.submitter_context_hashes) & set(value.reviewer_context_hashes):
        reasons.append("SHARED_MUTABLE_CONTEXT")
    unauthorized = set(value.supplemental_evidence_hashes) - set(value.authorized_supplemental_hashes)
    if unauthorized:
        reasons.append("UNBOUND_SUPPLEMENTAL_EVIDENCE")
    return not reasons, tuple(reasons)
