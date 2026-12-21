from __future__ import annotations

import copy
from dataclasses import asdict, dataclass
from typing import Any, Iterable

from .state import canonical_json_hash, deep_get
from .version import MODEL_VERSION


VALID_LEVELS = {"H", "W", "R", "M"}
VALID_GRADES = {"A", "B", "C", "D", "M"}
VALID_UNCERTAINTY = {"none", "measurement", "epistemic", "aleatory", "model_form"}


@dataclass(frozen=True)
class EvidenceRecord:
    path: str
    value: Any
    evidence_level: str
    evidence_grade: str
    uncertainty_kind: str
    source_id: str
    source_type: str
    source_sha256: str
    source_locator: str
    source_date: str | None = None
    unit: str | None = None
    notes: str = ""

    def validate(self) -> list[str]:
        errors = []
        if not self.path:
            errors.append("evidence path is empty")
        if self.evidence_level not in VALID_LEVELS:
            errors.append(f"invalid evidence level {self.evidence_level}")
        if self.evidence_grade not in VALID_GRADES:
            errors.append(f"invalid evidence grade {self.evidence_grade}")
        if self.uncertainty_kind not in VALID_UNCERTAINTY:
            errors.append(f"invalid uncertainty kind {self.uncertainty_kind}")
        if len(self.source_sha256) != 64:
            errors.append("source_sha256 must be a SHA-256 digest")
        return errors


@dataclass(frozen=True)
class OutputConfidence:
    output_id: str
    historical_confidence: str
    model_internal_frequency: float | None = None
    model_form_robustness: str | None = None
    parameter_robustness: str | None = None
    validation_status: str = "unvalidated"
    rationale: str = ""


class EvidenceRegistry:
    def __init__(self):
        self.records: dict[str, EvidenceRecord] = {}

    def add(self, record: EvidenceRecord) -> None:
        errors = record.validate()
        if errors:
            raise ValueError("; ".join(errors))
        if record.path in self.records and self.records[record.path] != record:
            raise ValueError(f"conflicting evidence already registered for {record.path}")
        self.records[record.path] = record

    def get(self, path: str) -> EvidenceRecord | None:
        return self.records.get(path)

    def to_dict(self) -> dict[str, dict]:
        return {path: asdict(record) for path, record in sorted(self.records.items())}

    def to_document(self) -> dict:
        payload = {
            "schema": "HWS32-EVIDENCE-REGISTRY-1",
            "model_version": MODEL_VERSION,
            "records": self.to_dict(),
        }
        payload["registry_sha256"] = canonical_json_hash(payload)
        return payload

    def coverage(self, required_paths: Iterable[str]) -> dict:
        required = sorted(set(required_paths))
        present = [path for path in required if path in self.records]
        missing = [path for path in required if path not in self.records]
        document = self.to_document()
        return {
            "schema": "HWS32-EVIDENCE-COVERAGE-1",
            "required": len(required),
            "present": len(present),
            "fraction": len(present) / len(required) if required else 1.0,
            "missing": missing,
            "registry_sha256": document["registry_sha256"],
        }

    def verify_values(self, state: dict) -> list[str]:
        errors = []
        missing = object()
        for path, record in sorted(self.records.items()):
            value = deep_get(state, path, missing)
            if value is missing:
                errors.append(f"registered evidence path missing from state: {path}")
            elif value != record.value:
                errors.append(f"state value differs from registered evidence at {path}")
        return errors

    def high_risk(self) -> list[dict]:
        return [
            asdict(record)
            for record in self.records.values()
            if record.evidence_grade in ("D", "M")
            or record.uncertainty_kind in ("model_form", "measurement")
        ]

    @classmethod
    def from_document(cls, document: dict) -> "EvidenceRegistry":
        if document.get("schema") != "HWS32-EVIDENCE-REGISTRY-1":
            raise ValueError("unsupported evidence registry schema")
        expected = document.get("registry_sha256")
        payload = {key: copy.deepcopy(value) for key, value in document.items() if key != "registry_sha256"}
        if expected != canonical_json_hash(payload):
            raise ValueError("evidence registry hash mismatch")
        registry = cls()
        for path, data in document.get("records", {}).items():
            if data.get("path") != path:
                raise ValueError(f"evidence record key/path mismatch at {path}")
            registry.add(EvidenceRecord(**data))
        return registry


def required_baseline_paths(state: dict) -> list[str]:
    required = []
    fields = (
        "demography.population",
        "economy.real_gdp",
        "economy.capital_stock",
        "economy.tfp",
        "fiscal.debt_ratio",
        "finance.stress",
        "education.human_capital",
        "infrastructure.effective_index",
        "politics.regime_type",
        "politics.legitimacy",
        "politics.state_capacity",
        "military.personnel",
        "military.readiness",
    )
    for country in sorted(state.get("structural", {}).get("countries", {})):
        required.extend(f"structural.countries.{country}.{field}" for field in fields)
    required.extend(
        f"canonical_anchor.{binding['anchor_path']}"
        for binding in state.get("provenance", {}).get("anchor_bindings", [])
    )
    return required
