from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from elba_world_runtime.observation import DiagnosticObservation, Observation

from ..catalog.observations import ObservationBinding as LegacyObservationBinding
from ..core import EHSValidationError
from ..validation.schemas import validate_canonical_observation


@dataclass(frozen=True, slots=True)
class ObservationAccessPolicy:
    activity_class: str
    allow_omniscient_diagnostic: bool = False


class ObservationReader:
    """Consume the exact WP13 Observation type without caller-supplied truth labels.

    ``Observation`` is ordinary by construction: WP13's boundary refuses to
    create it from an omniscient diagnostic source.  Diagnostic records are a
    distinct exact type and require an explicitly diagnostic activity.  The
    old EHS-local binding remains readable only in that diagnostic compatibility
    path; it can never be admitted as ordinary historiographical evidence.
    """

    def read(
        self,
        binding: Any,
        *,
        policy: ObservationAccessPolicy,
        visibility_class: str | None = None,
    ) -> Observation | DiagnosticObservation | LegacyObservationBinding:
        if type(binding) is Observation:
            if visibility_class not in (None, "ORDINARY_OBSERVATION"):
                raise EHSValidationError(
                    "EHS_OBSERVATION_CLASSIFICATION_SPOOF",
                    "caller cannot relabel a canonical ordinary Observation",
                )
            validate_canonical_observation(binding)
            return binding

        if type(binding) is DiagnosticObservation:
            if visibility_class not in (None, "OMNISCIENT_DIAGNOSTIC"):
                raise EHSValidationError(
                    "EHS_OBSERVATION_CLASSIFICATION_SPOOF",
                    "caller label differs from exact diagnostic type",
                )
            self._require_diagnostic_policy(policy)
            return binding

        if type(binding) is LegacyObservationBinding:
            # Compatibility is intentionally one-way: this private legacy
            # record is never ordinary evidence, regardless of caller labels.
            if visibility_class != "OMNISCIENT_DIAGNOSTIC":
                raise EHSValidationError(
                    "EHS_CANONICAL_OBSERVATION_REQUIRED",
                    "legacy ObservationBinding is diagnostic compatibility only",
                )
            self._require_diagnostic_policy(policy)
            return binding

        raise EHSValidationError(
            "EHS_CANONICAL_OBSERVATION_REQUIRED",
            f"unsupported observation type {type(binding).__name__}",
        )

    @staticmethod
    def _require_diagnostic_policy(policy: ObservationAccessPolicy) -> None:
        if not policy.allow_omniscient_diagnostic:
            raise EHSValidationError(
                "EHS_OMNISCIENT_EVIDENCE_DENIED",
                "ordinary historiography cannot consume diagnostic world truth",
            )
        if policy.activity_class != "DIAGNOSTIC_BENCHMARK":
            raise EHSValidationError(
                "EHS_DIAGNOSTIC_LABEL_REQUIRED",
                "omniscient access requires diagnostic benchmark activity",
            )
