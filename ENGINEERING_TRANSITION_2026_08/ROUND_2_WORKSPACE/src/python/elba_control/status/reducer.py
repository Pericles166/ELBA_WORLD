from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timezone
from typing import Any, Iterable, Mapping

from elba_world_runtime.canonical_json import canonical_sha256

from .clocks import ClockKind, HistoricalClock, REQUIRED_FRONTIER_KINDS, StatusFrontier


@dataclass(frozen=True, slots=True)
class StatusContribution:
    component_id: str
    component_status: str
    clocks: tuple[HistoricalClock, ...] = ()
    frontiers: tuple[StatusFrontier, ...] = ()
    errors: tuple[Mapping[str, Any], ...] = ()
    source_refs: tuple[Mapping[str, Any], ...] = ()


class ProjectStatusReducer:
    """Create one coherent snapshot without merging independent time/status lanes."""

    def reduce(self, contributions: Iterable[StatusContribution], *, as_of: str | None = None) -> dict[str, Any]:
        items = tuple(sorted(contributions, key=lambda item: item.component_id))
        snapshot_as_of = as_of or datetime.now(timezone.utc).isoformat()
        clocks: dict[str, dict[str, Any]] = {}
        frontiers: dict[str, dict[str, Any]] = {}
        components: list[dict[str, Any]] = []
        errors: list[Mapping[str, Any]] = []
        sources: list[Mapping[str, Any]] = []
        for item in items:
            components.append({"component_id": item.component_id, "status": item.component_status})
            errors.extend(item.errors)
            sources.extend(item.source_refs)
            for clock in item.clocks:
                key = clock.kind.value
                if key in clocks and clocks[key] != clock.to_dict():
                    clocks[key] = {
                        "kind": key,
                        "value": None,
                        "precision": "UNKNOWN",
                        "source_ref": None,
                        "authority_ref": None,
                        "status": "CONFLICT",
                        "unknown_reason": "MULTIPLE_COMPONENT_VALUES",
                    }
                else:
                    clocks[key] = clock.to_dict()
            for frontier in item.frontiers:
                if frontier.kind in frontiers and frontiers[frontier.kind] != frontier.to_dict():
                    frontiers[frontier.kind] = {
                        "kind": frontier.kind,
                        "value": None,
                        "status": "CONFLICT",
                        "subject_ref": None,
                        "evidence_refs": [],
                        "as_of": snapshot_as_of,
                        "reason_key": "MULTIPLE_COMPONENT_VALUES",
                    }
                else:
                    frontiers[frontier.kind] = frontier.to_dict()
        for kind in ClockKind:
            clocks.setdefault(kind.value, {
                "kind": kind.value, "value": None, "precision": "UNKNOWN", "source_ref": None,
                "authority_ref": None, "status": "UNKNOWN", "unknown_reason": "NO_CONTRIBUTION",
            })
        for kind in REQUIRED_FRONTIER_KINDS:
            frontiers.setdefault(kind, {
                "kind": kind, "value": None, "status": "UNKNOWN", "subject_ref": None,
                "evidence_refs": [], "as_of": snapshot_as_of, "reason_key": "NO_CONTRIBUTION",
            })
        body = {
            "schema_version": "3.0.0",
            "snapshot_as_of": snapshot_as_of,
            "clocks": clocks,
            "frontiers": frontiers,
            "components": components,
            "errors": errors,
            "source_refs": sources,
            "partial": any(item.component_status not in {"READY", "AVAILABLE"} for item in items),
        }
        # Explicitly no current_month field is ever serialized.
        body["snapshot_id"] = canonical_sha256(body)
        body["snapshot_token"] = body["snapshot_id"]
        return body
