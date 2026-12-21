"""Stdlib OpenAI Responses API adapter with external credential handling.

No credential value is retained on the provider object, request, response or
AgentRun.  The environment variable is read only at invocation time.
"""

from __future__ import annotations

import json
import os
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

from ...core import EHSValidationError
from ..provider_registry import ProviderRequest, ProviderResponse


class OpenAIResponsesProvider:
    provider_id = "openai-responses"

    def __init__(
        self,
        *,
        endpoint: str = "https://api.openai.com/v1/responses",
        credential_env: str = "OPENAI_API_KEY",
        timeout_seconds: int = 120,
    ) -> None:
        self.endpoint = endpoint
        self.credential_env = credential_env
        self.timeout_seconds = timeout_seconds

    def invoke(self, request: ProviderRequest) -> ProviderResponse:
        secret = os.environ.get(self.credential_env)
        if not secret:
            raise EHSValidationError("EHS_PROVIDER_CREDENTIAL_MISSING", self.credential_env)
        payload = {
            "model": request.model_id,
            "instructions": request.system_prompt
            + "\n\nBound instruction bundles:\n"
            + json.dumps(request.instruction_bundle_payloads, ensure_ascii=False, default=str),
            "input": json.dumps(request.input_payloads, ensure_ascii=False, default=str),
            "metadata": {
                "ehs_request_id": request.request_id,
                "system_prompt_sha256": request.system_prompt_sha256,
            },
        }
        config = dict(request.inference_configuration)
        for key in ("temperature", "top_p", "max_output_tokens"):
            if key in config:
                payload[key] = config[key]
        http_request = Request(
            self.endpoint,
            data=json.dumps(payload, ensure_ascii=False).encode("utf-8"),
            headers={"Authorization": f"Bearer {secret}", "Content-Type": "application/json"},
            method="POST",
        )
        try:
            with urlopen(http_request, timeout=self.timeout_seconds) as response:  # noqa: S310 - fixed/configured HTTPS endpoint
                body = json.loads(response.read().decode("utf-8"))
        except HTTPError as exc:
            raise EHSValidationError("EHS_PROVIDER_HTTP_FAILURE", f"HTTP {exc.code}") from exc
        except (URLError, TimeoutError, json.JSONDecodeError) as exc:
            raise EHSValidationError("EHS_PROVIDER_TRANSPORT_FAILURE", type(exc).__name__) from exc

        output_text = body.get("output_text")
        if output_text is None:
            fragments: list[str] = []
            for item in body.get("output", []):
                for content in item.get("content", []):
                    if content.get("type") == "output_text":
                        fragments.append(content.get("text", ""))
            output_text = "".join(fragments)
        usage = body.get("usage") or {}
        return ProviderResponse(
            response_id=str(body.get("id") or request.request_id),
            output=output_text,
            provider_model_revision=str(body.get("model") or request.model_revision_or_digest),
            token_usage=(
                ("input_units", int(usage.get("input_tokens", 0))),
                ("output_units", int(usage.get("output_tokens", 0))),
            ),
            limitations=() if body.get("status") == "completed" else (f"provider_status:{body.get('status', 'unknown')}",),
            nondeterminism_disclosure=(("provider_managed_nondeterminism", True),),
        )
