"""Integrated baseline identities and exact dependency binding."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Iterable

from .canonical_json import canonical_sha256
from .identity import TypedRef


@dataclass(frozen=True)
class BaselineBinding:
    baseline_id: str
    baseline_version: str
    status: str
    artifact_refs: tuple[TypedRef, ...]
    permitted_uses: tuple[str, ...] = ()
    prohibited_claims: tuple[str, ...] = ()

    @classmethod
    def bind(cls, baseline_id: str, baseline_version: str, status: str, artifacts: Iterable[TypedRef], **kwargs):
        refs = tuple(artifacts)
        if len({(ref.ref_type, ref.object_id, ref.revision_id, ref.sha256) for ref in refs}) != len(refs):
            raise ValueError("duplicate baseline artifact binding")
        return cls(baseline_id, baseline_version, status, refs, **kwargs)

    @property
    def identity_hash(self) -> str:
        return canonical_sha256({"baseline_id": self.baseline_id, "baseline_version": self.baseline_version, "artifacts": [ref.to_dict() for ref in self.artifact_refs]})

    def verify(self, observed: Iterable[TypedRef]) -> None:
        expected = {(r.object_id, r.revision_id, r.sha256) for r in self.artifact_refs}
        actual = {(r.object_id, r.revision_id, r.sha256) for r in observed}
        if expected != actual:
            raise ValueError("EW-HASH-422-CONTENT_MISMATCH")
