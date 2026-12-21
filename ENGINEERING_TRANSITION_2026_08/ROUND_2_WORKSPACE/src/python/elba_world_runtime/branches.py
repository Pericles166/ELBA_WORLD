"""Immutable branch identities and replay-verifiable semantic random draws."""

from __future__ import annotations

import hashlib
import hmac
import math
import re
from dataclasses import dataclass
from types import MappingProxyType
from typing import Iterable, Mapping

from .canonical_json import canonical_bytes, canonical_sha256
from .identity import HistoricalInstant, TypedRef

BRANCH_LANES = frozenset({"ACTUAL", "ENSEMBLE", "COUNTERFACTUAL", "BENCHMARK", "SENSITIVITY", "INTERVENTION"})
_SHA256 = re.compile(r"^[0-9a-f]{64}$")


def _instant_dict(value: HistoricalInstant) -> dict[str, object]:
    result = value.to_dict()
    if result["uncertainty"] is None:
        result["uncertainty"] = {}
    return result


@dataclass(frozen=True)
class BranchManifest:
    branch_id: str
    lane: str
    parent_branch_id: str | None
    parent_checkpoint_ref: TypedRef
    fork_time: HistoricalInstant
    intervention_ref: TypedRef | None
    realization_id: str
    random_root: str
    random_address_policy_ref: TypedRef
    world_version: str
    model_version: str
    schema_version: str
    purpose: str
    permitted_claims: tuple[str, ...]
    prohibited_claims: tuple[str, ...]
    authority_ref: TypedRef

    def __post_init__(self) -> None:
        if self.lane not in BRANCH_LANES:
            raise ValueError("invalid branch lane")
        if not all((self.branch_id, self.realization_id, self.world_version, self.model_version, self.schema_version, self.purpose)):
            raise ValueError("branch identity and version bindings are required")
        if _SHA256.fullmatch(self.random_root) is None:
            raise ValueError("random root must be a lowercase 256-bit hexadecimal value")
        if self.parent_branch_id == self.branch_id:
            raise ValueError("branch cannot parent itself")
        if self.lane != "ACTUAL" and self.parent_branch_id is None:
            raise ValueError("analytical/intervention branch requires parent identity")
        if self.lane == "INTERVENTION" and self.intervention_ref is None:
            raise ValueError("intervention branch requires an intervention record")
        for claims, label in ((self.permitted_claims, "permitted"), (self.prohibited_claims, "prohibited")):
            if any(not claim.strip() for claim in claims) or len({claim.casefold() for claim in claims}) != len(claims):
                raise ValueError(f"{label} claims must be nonempty and unique")
        if {claim.casefold() for claim in self.permitted_claims} & {claim.casefold() for claim in self.prohibited_claims}:
            raise ValueError("a claim cannot be both permitted and prohibited")

    def to_dict(self) -> dict[str, object]:
        return {
            "branch_id": self.branch_id,
            "lane": self.lane,
            "parent_branch_id": self.parent_branch_id,
            "parent_checkpoint_ref": self.parent_checkpoint_ref.to_dict(),
            "fork_time": _instant_dict(self.fork_time),
            "intervention_ref": self.intervention_ref.to_dict() if self.intervention_ref else None,
            "realization_id": self.realization_id,
            "random_root": self.random_root,
            "random_address_policy_ref": self.random_address_policy_ref.to_dict(),
            "world_version": self.world_version,
            "model_version": self.model_version,
            "schema_version": self.schema_version,
            "purpose": self.purpose,
            "permitted_claims": list(self.permitted_claims),
            "prohibited_claims": list(self.prohibited_claims),
            "authority_ref": self.authority_ref.to_dict(),
        }


class BranchRegistry:
    def __init__(self, manifests: Iterable[BranchManifest] = ()):
        self._manifests: dict[str, BranchManifest] = {}
        for manifest in manifests:
            self.add(manifest)

    @property
    def manifests(self) -> Mapping[str, BranchManifest]:
        return MappingProxyType(self._manifests)

    def add(self, manifest: BranchManifest) -> None:
        if manifest.branch_id in self._manifests:
            raise ValueError("branch identities are immutable")
        if manifest.parent_branch_id is not None and manifest.parent_branch_id not in self._manifests:
            raise ValueError("parent branch unresolved")
        if any(item.realization_id == manifest.realization_id for item in self._manifests.values()):
            if manifest.lane == "ACTUAL":
                raise ValueError("Actual rerun cannot replace existing realization")
            raise ValueError("realization identity collision")
        self._manifests[manifest.branch_id] = manifest

    def get(self, branch_id: str) -> BranchManifest:
        return self._manifests[branch_id]

    def claim_allowed(self, branch_id: str, claim: str, *, calibration_ref: TypedRef | None = None) -> bool:
        manifest = self.get(branch_id)
        normalized = claim.strip().casefold()
        if not normalized or normalized in {item.casefold() for item in manifest.prohibited_claims}:
            return False
        if normalized not in {item.casefold() for item in manifest.permitted_claims}:
            return False
        if manifest.lane == "ACTUAL" and "most probable" in normalized and calibration_ref is None:
            return False
        if manifest.lane == "ENSEMBLE" and "calibrated historical probability" in normalized and calibration_ref is None:
            return False
        if manifest.lane != "ACTUAL" and any(token in normalized for token in ("promote to actual", "is actual", "actual identity")):
            return False
        return True


@dataclass(frozen=True)
class RngAddress:
    baseline_id: str
    branch_id: str
    realization_id: str
    component_id: str
    semantic_entity_id: str
    process_id: str
    variable_id: str
    valid_time: HistoricalInstant
    draw_purpose: str
    draw_index: int

    def __post_init__(self) -> None:
        identities = (
            self.baseline_id,
            self.branch_id,
            self.realization_id,
            self.component_id,
            self.semantic_entity_id,
            self.process_id,
            self.variable_id,
            self.draw_purpose,
        )
        if any(not identity for identity in identities) or self.draw_index < 0:
            raise ValueError("semantic RNG address fields are required and draw index must be nonnegative")

    def tuple(self) -> tuple[object, ...]:
        return (
            self.baseline_id,
            self.branch_id,
            self.realization_id,
            self.component_id,
            self.semantic_entity_id,
            self.process_id,
            self.variable_id,
            _instant_dict(self.valid_time),
            self.draw_purpose,
            self.draw_index,
        )

    @property
    def content_sha256(self) -> str:
        return canonical_sha256(self.tuple())


@dataclass(frozen=True)
class RngTraceEntry:
    address: RngAddress
    address_sha256: str
    algorithm_id: str
    profile_id: str
    policy_ref: TypedRef
    digest_hex: str
    value: float

    def __post_init__(self) -> None:
        if self.address_sha256 != self.address.content_sha256:
            raise ValueError("RNG trace address hash mismatch")
        if _SHA256.fullmatch(self.digest_hex) is None or not all((self.algorithm_id, self.profile_id)):
            raise ValueError("invalid RNG trace algorithm/profile/digest binding")
        if not math.isfinite(self.value) or not 0 <= self.value < 1:
            raise ValueError("invalid RNG trace value")

    def to_dict(self) -> dict[str, object]:
        return {
            "address": list(self.address.tuple()),
            "address_sha256": self.address_sha256,
            "algorithm_id": self.algorithm_id,
            "profile_id": self.profile_id,
            "policy_ref": self.policy_ref.to_dict(),
            "digest_hex": self.digest_hex,
            "value": self.value,
        }


class SemanticRng:
    algorithm_id = "HMAC-SHA256"
    profile_id = "UNIFORM-U53/v1"

    def __init__(
        self,
        random_root: str,
        policy_ref: TypedRef,
        *,
        algorithm_id: str = algorithm_id,
        profile_id: str = profile_id,
    ):
        if _SHA256.fullmatch(random_root) is None:
            raise ValueError("random root must be lowercase 256-bit hex")
        if algorithm_id != self.algorithm_id or profile_id != self.profile_id:
            raise ValueError("unsupported semantic RNG algorithm/profile")
        self._key = bytes.fromhex(random_root)
        self.policy_ref = policy_ref
        self.bound_algorithm_id = algorithm_id
        self.bound_profile_id = profile_id
        self._trace: list[RngTraceEntry] = []
        self._consumed_addresses: set[str] = set()

    def _calculate(self, address: RngAddress) -> RngTraceEntry:
        digest = hmac.new(self._key, canonical_bytes(address.tuple()), hashlib.sha256).digest()
        value = (int.from_bytes(digest[:8], "big") >> 11) / (1 << 53)
        return RngTraceEntry(
            address,
            address.content_sha256,
            self.bound_algorithm_id,
            self.bound_profile_id,
            self.policy_ref,
            digest.hex(),
            value,
        )

    def uniform(self, address: RngAddress) -> float:
        if address.content_sha256 in self._consumed_addresses:
            raise ValueError("semantic RNG address cannot be consumed twice")
        entry = self._calculate(address)
        self._consumed_addresses.add(entry.address_sha256)
        self._trace.append(entry)
        return entry.value

    def verify_replay(self, expected_entries: Iterable[RngTraceEntry]) -> tuple[float, ...]:
        if self._trace:
            raise ValueError("replay verifier must start with an empty trace")
        values: list[float] = []
        for expected in expected_entries:
            if (
                expected.algorithm_id != self.bound_algorithm_id
                or expected.profile_id != self.bound_profile_id
                or expected.policy_ref != self.policy_ref
            ):
                raise ValueError("RNG replay algorithm/profile/policy mismatch")
            observed = self._calculate(expected.address)
            if observed.address_sha256 in self._consumed_addresses:
                raise ValueError("RNG replay consumed a duplicate address")
            if observed.digest_hex != expected.digest_hex or observed.value != expected.value:
                raise ValueError("RNG replay address/value mismatch")
            self._consumed_addresses.add(observed.address_sha256)
            self._trace.append(observed)
            values.append(observed.value)
        return tuple(values)

    @property
    def trace(self) -> tuple[RngTraceEntry, ...]:
        return tuple(self._trace)
