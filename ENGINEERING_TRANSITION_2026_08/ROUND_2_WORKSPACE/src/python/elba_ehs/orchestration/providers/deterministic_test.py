from __future__ import annotations

from typing import Any, Callable

from ...core import content_sha256
from ..provider_registry import ProviderRequest, ProviderResponse


class DeterministicTestProvider:
    provider_id = "deterministic-test"

    def __init__(self, transform: Callable[[ProviderRequest], Any] | None = None, *, failures_before_success: int = 0) -> None:
        self._transform = transform or (lambda request: {"input_refs": [ref.object_id for ref in request.input_refs]})
        self._remaining_failures = failures_before_success

    def invoke(self, request: ProviderRequest) -> ProviderResponse:
        if self._remaining_failures:
            self._remaining_failures -= 1
            raise RuntimeError("DETERMINISTIC_PROVIDER_FAILURE")
        output = self._transform(request)
        return ProviderResponse(
            response_id=f"det-{content_sha256((request.request_id, output))[:24]}",
            output=output,
            provider_model_revision=request.model_revision_or_digest,
            token_usage=(("input_units", len(request.input_payloads)), ("output_units", 1)),
            nondeterminism_disclosure=(("deterministic", True),),
        )
