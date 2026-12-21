from __future__ import annotations

from typing import Any, Mapping, Protocol


class WorldRuntimePort(Protocol):
    def submit(self, request: Mapping[str, Any]) -> Mapping[str, Any]: ...
    def cancel_safe_boundary(self, reference: Mapping[str, Any]) -> Mapping[str, Any]: ...


class WorldRuntimeAdapter:
    def __init__(self, port: WorldRuntimePort) -> None:
        self.port = port

    def submit_execution(self, request: Mapping[str, Any]) -> Mapping[str, Any]:
        return self.port.submit(request)

    def cancel_at_safe_boundary(self, execution_ref: Mapping[str, Any]) -> Mapping[str, Any]:
        return self.port.cancel_safe_boundary(execution_ref)
