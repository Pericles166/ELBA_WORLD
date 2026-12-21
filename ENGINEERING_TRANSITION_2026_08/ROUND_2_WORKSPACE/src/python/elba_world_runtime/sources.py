"""Historically situated source revisions, access policy, and custody clocks."""

from __future__ import annotations

import re
from dataclasses import dataclass, replace
from types import MappingProxyType
from typing import Mapping

from .canonical_json import canonical_sha256
from .identity import HistoricalInstant, TypedRef, system_instant

_SHA256 = re.compile(r"^[0-9a-f]{64}$")


def _instant_dict(value: HistoricalInstant) -> dict[str, object]:
    result = value.to_dict()
    if result["uncertainty"] is None:
        result["uncertainty"] = {}
    return result


def _unique(values: tuple[object, ...], label: str) -> None:
    identities = [canonical_sha256(value.to_dict()) if isinstance(value, TypedRef) else canonical_sha256(value) for value in values]
    if len(identities) != len(set(identities)):
        raise ValueError(f"duplicate {label}")


@dataclass(frozen=True)
class AccessPolicy:
    policy_id: str
    permitted_observer_ids: frozenset[str]
    permitted_roles: frozenset[str]
    available_from: HistoricalInstant
    available_until: HistoricalInstant | None = None
    redacted_selectors: tuple[str, ...] = ()

    def __post_init__(self) -> None:
        if not self.policy_id or (not self.permitted_observer_ids and not self.permitted_roles):
            raise ValueError("access policy identity and subject/role grant are required")
        if any(not value for value in self.permitted_observer_ids | self.permitted_roles):
            raise ValueError("access policy grants cannot contain empty identities")
        if self.available_until is not None and self.available_until <= self.available_from:
            raise ValueError("access policy interval is empty or reversed")
        if any(not value for value in self.redacted_selectors) or len(self.redacted_selectors) != len(set(self.redacted_selectors)):
            raise ValueError("access policy redactions must be nonempty and unique")

    def permits(self, observer_id: str, roles: frozenset[str], at: HistoricalInstant) -> bool:
        time_ok = self.available_from <= at and (self.available_until is None or at < self.available_until)
        identity_ok = observer_id in self.permitted_observer_ids or bool(roles & self.permitted_roles)
        return time_ok and identity_ok

    def to_dict(self) -> dict[str, object]:
        return {
            "policy_id": self.policy_id,
            "permitted_observer_ids": sorted(self.permitted_observer_ids),
            "permitted_roles": sorted(self.permitted_roles),
            "available_from": _instant_dict(self.available_from),
            "available_until": _instant_dict(self.available_until) if self.available_until else None,
            "redacted_selectors": list(self.redacted_selectors),
        }

    @property
    def object_ref(self) -> TypedRef:
        digest = canonical_sha256(self.to_dict())
        return TypedRef("object", digest, self.policy_id, f"{self.policy_id}:{digest}")


@dataclass(frozen=True)
class SourceArtifact:
    source_id: str
    producer_entity_ref: TypedRef
    producer_representation_ref: TypedRef
    perspective_ref: TypedRef | None
    production_time: HistoricalInstant
    medium: str
    content_sha256: str
    blob_ref: TypedRef
    access_policy_ref: TypedRef
    intended_audience: str | None
    preservation_state: str
    fabrication_error_uncertainty_refs: tuple[TypedRef, ...]
    suppression_destruction_event_refs: tuple[TypedRef, ...]
    source_class: str
    provenance_refs: tuple[TypedRef, ...]

    def __post_init__(self) -> None:
        if not self.source_id or not self.medium:
            raise ValueError("source identity and medium are required")
        if _SHA256.fullmatch(self.content_sha256) is None or self.blob_ref.sha256 != self.content_sha256:
            raise ValueError("source content and blob reference must bind the same SHA-256")
        if self.preservation_state not in {"EXTANT", "PARTIAL", "SUPPRESSED", "DESTROYED", "UNKNOWN"}:
            raise ValueError("invalid preservation state")
        if self.source_class not in {"HISTORICAL_WORLD_SOURCE", "RUNTIME_DIAGNOSTIC"}:
            raise ValueError("invalid source class")
        for values, label in (
            (self.fabrication_error_uncertainty_refs, "source uncertainty reference"),
            (self.suppression_destruction_event_refs, "suppression/destruction reference"),
            (self.provenance_refs, "source provenance reference"),
        ):
            _unique(values, label)

    def to_dict(self) -> dict[str, object]:
        return {
            "source_id": self.source_id,
            "producer_entity_ref": self.producer_entity_ref.to_dict(),
            "producer_representation_ref": self.producer_representation_ref.to_dict(),
            "perspective_ref": self.perspective_ref.to_dict() if self.perspective_ref else None,
            "production_time": _instant_dict(self.production_time),
            "medium": self.medium,
            "content_sha256": self.content_sha256,
            "blob_ref": self.blob_ref.to_dict(),
            "access_policy_ref": self.access_policy_ref.to_dict(),
            "intended_audience": self.intended_audience,
            "preservation_state": self.preservation_state,
            "fabrication_error_uncertainty_refs": [item.to_dict() for item in self.fabrication_error_uncertainty_refs],
            "suppression_destruction_event_refs": [item.to_dict() for item in self.suppression_destruction_event_refs],
            "source_class": self.source_class,
            "provenance_refs": [item.to_dict() for item in self.provenance_refs],
        }

    @property
    def object_ref(self) -> TypedRef:
        digest = canonical_sha256(self.to_dict())
        return TypedRef("object", digest, self.source_id, f"{self.source_id}:{digest}")

    def suppress(self, event_ref: TypedRef) -> "SourceArtifact":
        if self.preservation_state in {"SUPPRESSED", "DESTROYED"}:
            raise ValueError("source cannot be suppressed from its current state")
        return replace(
            self,
            preservation_state="SUPPRESSED",
            suppression_destruction_event_refs=self.suppression_destruction_event_refs + (event_ref,),
        )

    def destroy(self, event_ref: TypedRef) -> "SourceArtifact":
        if self.preservation_state == "DESTROYED":
            raise ValueError("source is already destroyed")
        return replace(
            self,
            preservation_state="DESTROYED",
            suppression_destruction_event_refs=self.suppression_destruction_event_refs + (event_ref,),
        )


@dataclass(frozen=True)
class AccessEvent:
    access_event_id: str
    observer_ref: TypedRef
    source_ref: TypedRef
    access_time: HistoricalInstant
    access_mechanism: str
    authorization_ref: TypedRef
    completeness: float
    redactions: tuple[Mapping[str, object], ...]
    custody_refs: tuple[TypedRef, ...]
    result_sha256: str

    def __post_init__(self) -> None:
        if not self.access_event_id or not self.access_mechanism:
            raise ValueError("access event identity and mechanism are required")
        if not 0 <= self.completeness <= 1:
            raise ValueError("access completeness must be in [0,1]")
        if _SHA256.fullmatch(self.result_sha256) is None:
            raise ValueError("access result must be SHA-256 bound")
        if any(not redaction for redaction in self.redactions):
            raise ValueError("access redaction records cannot be empty")
        _unique(self.redactions, "access redaction")
        _unique(self.custody_refs, "custody reference")

    def to_dict(self) -> dict[str, object]:
        return {
            "access_event_id": self.access_event_id,
            "observer_ref": self.observer_ref.to_dict(),
            "source_ref": self.source_ref.to_dict(),
            "access_time": _instant_dict(self.access_time),
            "access_mechanism": self.access_mechanism,
            "authorization_ref": self.authorization_ref.to_dict(),
            "completeness": self.completeness,
            "redactions": [dict(item) for item in self.redactions],
            "custody_refs": [item.to_dict() for item in self.custody_refs],
            "result_sha256": self.result_sha256,
        }

    @property
    def object_ref(self) -> TypedRef:
        digest = canonical_sha256(self.to_dict())
        return TypedRef("object", digest, self.access_event_id, f"{self.access_event_id}:{digest}")


class SourceArchive:
    """Append-only source revision and access ledger with separate clocks."""

    def __init__(self):
        self._policies: dict[str, AccessPolicy] = {}
        self._revisions: dict[str, dict[str, SourceArtifact]] = {}
        self._heads: dict[str, TypedRef] = {}
        self._access: dict[str, AccessEvent] = {}
        self._access_transaction_times: dict[str, str] = {}

    def register_policy(self, policy: AccessPolicy) -> TypedRef:
        reference = policy.object_ref
        existing = self._policies.get(policy.policy_id)
        if existing is not None and existing != policy:
            raise ValueError("access policy identity is immutable")
        self._policies[policy.policy_id] = policy
        return reference

    def add(self, source: SourceArtifact, *, previous_revision_ref: TypedRef | None = None) -> TypedRef:
        policy = self._policies.get(source.access_policy_ref.object_id or "")
        if policy is None or policy.object_ref != source.access_policy_ref:
            raise ValueError("source access policy is unresolved or hash-mismatched")
        head = self._heads.get(source.source_id)
        if head is None and previous_revision_ref is not None:
            raise ValueError("initial source revision cannot declare a predecessor")
        if head is not None and previous_revision_ref != head:
            raise ValueError("source revision predecessor changed")
        reference = source.object_ref
        revisions = self._revisions.setdefault(source.source_id, {})
        if reference.sha256 in revisions:
            raise ValueError("source revision identity is immutable")
        revisions[reference.sha256] = source
        self._heads[source.source_id] = reference
        return reference

    def head_ref(self, source_id: str) -> TypedRef:
        return self._heads[source_id]

    def get(self, source_ref: TypedRef) -> SourceArtifact:
        source = self._revisions[source_ref.object_id or ""][source_ref.sha256]
        if source.object_ref != source_ref:
            raise ValueError("source reference revision mismatch")
        return source

    def access(
        self,
        *,
        source_id: str,
        observer_ref: TypedRef,
        observer_roles: frozenset[str],
        historical_access_time: HistoricalInstant,
        recorded_access_time: str,
        mechanism: str,
        authorization_ref: TypedRef,
        result_sha256: str,
        access_event_id: str,
        completeness: float = 1.0,
        custody_refs: tuple[TypedRef, ...] = (),
    ) -> AccessEvent:
        if access_event_id in self._access:
            raise ValueError("access event identity is immutable")
        recorded = system_instant(recorded_access_time)
        source_ref = self.head_ref(source_id)
        source = self.get(source_ref)
        if source.preservation_state in {"DESTROYED", "SUPPRESSED"}:
            raise PermissionError("source is unavailable through ordinary access")
        if historical_access_time < source.production_time:
            raise ValueError("source access predates source production")
        policy = self._policies[source.access_policy_ref.object_id or ""]
        if policy.object_ref != source.access_policy_ref:
            raise ValueError("source access policy hash mismatch")
        if not policy.permits(observer_ref.object_id or "", observer_roles, historical_access_time):
            raise PermissionError("source access denied")
        redactions = tuple(
            {"selector": selector, "reason": "ACCESS_POLICY"}
            for selector in policy.redacted_selectors
        )
        event = AccessEvent(
            access_event_id,
            observer_ref,
            source_ref,
            historical_access_time,
            mechanism,
            authorization_ref,
            completeness,
            redactions,
            custody_refs,
            result_sha256,
        )
        self._access[event.access_event_id] = event
        self._access_transaction_times[event.access_event_id] = recorded
        return event

    def access_event(self, access_event_id: str) -> AccessEvent:
        return self._access[access_event_id]

    def access_transaction_time(self, access_event_id: str) -> str:
        return self._access_transaction_times[access_event_id]

    @property
    def source_heads(self) -> Mapping[str, TypedRef]:
        return MappingProxyType(self._heads)
