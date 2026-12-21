from __future__ import annotations

from dataclasses import dataclass
import hashlib
from typing import Any, Protocol, runtime_checkable

from ..core import EHSConflictError, EHSValidationError, ObjectRef, content_sha256, require_nonempty, require_sha256
from ..identity.providers import ProviderIdentity, ProviderStatus
from ..identity.tools import ToolReceipt


def payload_matches_ref(ref: ObjectRef, payload: Any) -> bool:
    """Validate raw/external payloads and governed EHS projections correctly."""

    from ..validation.schemas import DOMAIN_TYPES, canonical_object_ref_for

    if ref.kind in DOMAIN_TYPES:
        return ref == canonical_object_ref_for(
            ref.kind, ref.object_id, ref.revision, payload
        )
    return content_sha256(payload) == ref.sha256


@dataclass(frozen=True, slots=True)
class ProviderRequest:
    request_id: str
    model_id: str
    model_revision_or_digest: str
    system_prompt: str
    system_prompt_sha256: str
    instruction_bundle_refs: tuple[ObjectRef, ...]
    instruction_bundle_payloads: tuple[Any, ...]
    input_refs: tuple[ObjectRef, ...]
    input_payloads: tuple[Any, ...]
    inference_configuration: tuple[tuple[str, Any], ...]
    allowed_tool_refs: tuple[ObjectRef, ...]

    def __post_init__(self) -> None:
        require_nonempty(self.request_id, "request_id")
        require_nonempty(self.model_id, "model_id")
        require_nonempty(self.model_revision_or_digest, "model_revision_or_digest")
        require_nonempty(self.system_prompt, "system_prompt")
        require_sha256(self.system_prompt_sha256, "system_prompt_sha256")
        if hashlib.sha256(self.system_prompt.encode("utf-8")).hexdigest() != self.system_prompt_sha256:
            raise EHSValidationError(
                "EHS_PROVIDER_SYSTEM_PROMPT_HASH_MISMATCH",
                "provider request prompt does not match its digest",
            )
        if len(self.instruction_bundle_refs) != len(self.instruction_bundle_payloads):
            raise EHSValidationError(
                "EHS_PROVIDER_INSTRUCTION_BINDING_INVALID", "instruction refs/payloads differ"
            )
        if len(self.input_refs) != len(self.input_payloads):
            raise EHSValidationError("EHS_PROVIDER_INPUT_BINDING_INVALID", "provider input refs/payloads differ")
        for ref, payload in zip(self.instruction_bundle_refs, self.instruction_bundle_payloads, strict=True):
            if not payload_matches_ref(ref, payload):
                raise EHSValidationError("EHS_PROVIDER_INSTRUCTION_HASH_MISMATCH", ref.object_id)
        for ref, payload in zip(self.input_refs, self.input_payloads, strict=True):
            if not payload_matches_ref(ref, payload):
                raise EHSValidationError("EHS_PROVIDER_INPUT_HASH_MISMATCH", ref.object_id)


@dataclass(frozen=True, slots=True)
class ProviderResponse:
    response_id: str
    output: Any
    provider_model_revision: str
    token_usage: tuple[tuple[str, int], ...]
    tool_receipts: tuple[ToolReceipt, ...] = ()
    nondeterminism_disclosure: tuple[tuple[str, Any], ...] = ()
    limitations: tuple[str, ...] = ()

    def __post_init__(self) -> None:
        require_nonempty(self.response_id, "response_id")
        require_nonempty(self.provider_model_revision, "provider_model_revision")
        usage_keys = [key for key, _ in self.token_usage]
        if len(usage_keys) != len(set(usage_keys)):
            raise EHSValidationError("EHS_PROVIDER_USAGE_DUPLICATE", "usage keys must be unique")
        if set(usage_keys) != {"input_units", "output_units"}:
            raise EHSValidationError(
                "EHS_PROVIDER_USAGE_UNNORMALIZED", "usage must contain exact input_units/output_units"
            )
        if any(not isinstance(value, int) or isinstance(value, bool) or value < 0 for _, value in self.token_usage):
            raise EHSValidationError("EHS_PROVIDER_USAGE_INVALID", "usage units must be non-negative integers")

    @property
    def usage(self) -> dict[str, int]:
        return dict(self.token_usage)


@runtime_checkable
class AgentProvider(Protocol):
    provider_id: str

    def invoke(self, request: ProviderRequest) -> ProviderResponse: ...


class ProviderRegistry:
    def __init__(self) -> None:
        self._providers: dict[str, AgentProvider] = {}
        self._identities: dict[str, tuple[ProviderIdentity, ObjectRef]] = {}

    def register(self, provider: AgentProvider, *, identity: ProviderIdentity, identity_ref: ObjectRef) -> None:
        require_nonempty(provider.provider_id, "provider_id")
        if provider.provider_id in self._providers:
            raise EHSConflictError("EHS_PROVIDER_ALREADY_REGISTERED", provider.provider_id)
        if identity.provider_id != provider.provider_id:
            raise EHSValidationError("EHS_PROVIDER_IDENTITY_MISMATCH", "adapter and identity provider IDs differ")
        if identity_ref != identity.ref():
            raise EHSValidationError("EHS_PROVIDER_HASH_MISMATCH", "provider ref is not canonical identity content")
        if identity.status is not ProviderStatus.ACTIVE:
            raise EHSValidationError("EHS_PROVIDER_NOT_ACTIVE", identity.provider_id)
        self._providers[provider.provider_id] = provider
        self._identities[provider.provider_id] = (identity, identity_ref)

    def get(self, provider_id: str) -> AgentProvider:
        try:
            return self._providers[provider_id]
        except KeyError as exc:
            raise EHSConflictError("EHS_PROVIDER_NOT_REGISTERED", provider_id) from exc

    def binding(self, provider_id: str) -> tuple[ProviderIdentity, ObjectRef]:
        try:
            return self._identities[provider_id]
        except KeyError as exc:
            raise EHSConflictError("EHS_PROVIDER_NOT_REGISTERED", provider_id) from exc

    @property
    def provider_ids(self) -> tuple[str, ...]:
        return tuple(sorted(self._providers))
