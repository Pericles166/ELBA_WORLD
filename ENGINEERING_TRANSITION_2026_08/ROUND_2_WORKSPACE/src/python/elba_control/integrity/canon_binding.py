from __future__ import annotations

from dataclasses import dataclass
from typing import Mapping


@dataclass(frozen=True, slots=True)
class CanonAdmission:
    decision_sha256: str
    branch_sha256: str
    realization_sha256: str
    run_sha256: str
    input_checkpoint_sha256: str
    output_checkpoint_sha256: str
    target_frontier: str
    status: str
    superseded_by: str | None = None


def verify_canon_binding(
    admission: CanonAdmission | None,
    candidate: Mapping[str, str],
    *,
    canon_frontier: str | None,
) -> tuple[str, tuple[str, ...]]:
    if admission is None:
        if canon_frontier and candidate.get("target_frontier", "") <= canon_frontier:
            return "UNBOUND_TO_CANON", ("NO_EXACT_ADMISSION",)
        return "NOT_CANON", ("NO_EXACT_ADMISSION",)
    if admission.status == "SUPERSEDED":
        return "SUPERSEDED", ((f"SUPERSEDED_BY:{admission.superseded_by}" if admission.superseded_by else "SUPERSEDED"),)
    fields = (
        "decision_sha256", "branch_sha256", "realization_sha256", "run_sha256",
        "input_checkpoint_sha256", "output_checkpoint_sha256", "target_frontier",
    )
    mismatches = tuple(field for field in fields if candidate.get(field) != getattr(admission, field))
    if mismatches:
        return "CANON_BINDING_INVALID", mismatches
    if admission.status != "ACTIVE":
        return "NOT_CANON", (f"ADMISSION_{admission.status}",)
    return "CANON_VERIFIED", ()
