from __future__ import annotations

from typing import Any, Mapping

from .base import QueryService


class QueryRegistry:
    def __init__(self) -> None:
        self._services: dict[str, QueryService] = {}

    def register(self, service_id: str, service: QueryService) -> None:
        if service_id in self._services:
            raise ValueError(f"duplicate query service: {service_id}")
        self._services[service_id] = service

    def dispatch(self, service_id: str, operation_id: str, request: Mapping[str, Any]) -> dict[str, Any]:
        service = self._services.get(service_id) or QueryService(service_id)
        return service.execute(operation_id, request)
