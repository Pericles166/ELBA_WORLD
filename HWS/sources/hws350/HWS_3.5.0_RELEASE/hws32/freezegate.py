from __future__ import annotations

"""Artifact-derived Canonical Freeze diagnostics for HWS 3.5.

HWS 3.4 qualifies a generic institution-bound agency mechanism. It still
cannot issue a Canonical certificate until a historically evidenced Europe-
1890 capability pack is separately qualified. The gate nevertheless
recomputes identity, actual-row selection, event replay, state audit, and
shared random primitives so campaign work cannot substitute self-declared
booleans for evidence.
"""

import hashlib
import json
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any, Callable

from .audit import audit_report
from .ensemble import validate_rom_candidate
from .identity import (
    assert_lifted_state_matches_manifest,
    trace_identity,
    validate_execution_manifest,
    validate_realization_manifest,
    validate_scenario_manifest,
)
from .replay import replay_events
from .rng import compare_rng_access_traces, validate_rng_access_trace
from .state import canonical_json_hash
from .version import (
    CANONICAL_FREEZE_POLICY,
    MODEL_VERSION,
    RELEASE_CANONICAL_ACCREDITATION,
    TRACE_MANIFEST_SCHEMA,
)


class FreezeGateError(RuntimeError):
    pass


FREEZE_MANIFEST_SCHEMA = "HWS35-FREEZE-MANIFEST-1"
REQUIRED_ARTIFACTS = (
    "release_manifest",
    "campaign_manifest",
    "scenario_state",
    "rom_candidate",
    "detailed_trace_bundle",
    "evidence_coverage_report",
    "model_form_report",
    "epistemic_report",
    "rdm_report",
    "confidence_report",
    "issue_ledger",
)


@dataclass
class FreezeEvidence:
    """Rejected compatibility type: a list of booleans is not evidence."""

    detailed_trace_replayed: bool = False
    state_audit_passed: bool = False
    anchor_integrity_passed: bool = False
    evidence_registry_complete: bool = False
    model_form_stress_tested: bool = False
    epistemic_stress_tested: bool = False
    rdm_robustness_checked: bool = False
    canonical_is_actual_realization: bool = False
    model_internal_probability_labeled: bool = False
    historical_confidence_assigned: bool = False
    unresolved_critical_errors: int = 0


def sha256_file(path: str | Path) -> str:
    digest = hashlib.sha256()
    with Path(path).open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def artifact_descriptor(
    path: str | Path,
    root: str | Path,
    *,
    media_type: str = "application/json",
) -> dict:
    path_obj, root_obj = Path(path).resolve(), Path(root).resolve()
    try:
        relative = path_obj.relative_to(root_obj)
    except ValueError as exc:
        raise ValueError("freeze artifact must be inside the campaign root") from exc
    return {
        "path": relative.as_posix(),
        "sha256": sha256_file(path_obj),
        "media_type": media_type,
    }


def _load_json(path: Path) -> Any:
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise FreezeGateError(f"cannot read JSON artifact {path}: {exc}") from exc


def _resolve_artifact(root: Path, descriptor: dict) -> tuple[Path, str]:
    raw_path = descriptor.get("path")
    if not isinstance(raw_path, str) or not raw_path:
        raise FreezeGateError("artifact path missing")
    candidate = (root / raw_path).resolve()
    try:
        candidate.relative_to(root)
    except ValueError as exc:
        raise FreezeGateError(f"artifact path escapes campaign root: {raw_path}") from exc
    if not candidate.is_file():
        raise FreezeGateError(f"artifact does not exist: {raw_path}")
    expected = descriptor.get("sha256")
    actual = sha256_file(candidate)
    if not isinstance(expected, str) or expected != actual:
        raise FreezeGateError(f"artifact hash mismatch: {raw_path}")
    return candidate, actual


def _content_checks(manifest: dict, artifacts: dict[str, Any]) -> list[dict]:
    checks: list[dict] = []

    def add(check_id: str, passed: bool, detail: str) -> None:
        checks.append({"check_id": check_id, "passed": bool(passed), "detail": str(detail)})

    def derived(check_id: str, action: Callable[[], str], success: str) -> None:
        try:
            detail = action()
        except Exception as exc:  # fail closed while preserving all diagnostics
            add(check_id, False, f"{type(exc).__name__}: {exc}")
        else:
            add(check_id, True, detail or success)

    release = artifacts["release_manifest"]
    add(
        "release.version",
        release.get("version") == MODEL_VERSION,
        f"release must identify HWS {MODEL_VERSION}",
    )
    add(
        "release.historical_agency_qualification",
        release.get("canonical_accreditation") == RELEASE_CANONICAL_ACCREDITATION,
        "release qualification must match the HWS 3.5 candidate identity",
    )

    campaign = artifacts["campaign_manifest"]
    candidate = artifacts["rom_candidate"]
    candidate_record = manifest.get("candidate", {})
    add(
        "campaign.id",
        campaign.get("campaign_id") == manifest.get("campaign_id"),
        "campaign identifiers must agree",
    )
    add("campaign.complete", campaign.get("status") == "COMPLETE", "campaign must be complete")
    add(
        "campaign.sample",
        campaign.get("candidate_sample_index")
        == candidate_record.get("sample_index")
        == candidate.get("sample_index"),
        "campaign, freeze manifest, and ROM candidate sample must agree",
    )
    add(
        "campaign.realization",
        candidate_record.get("realization_id") == candidate.get("realization_id"),
        "freeze candidate and ROM candidate realization must agree",
    )

    scenario_state = artifacts["scenario_state"]
    derived(
        "candidate.actual_ensemble_row",
        lambda: validate_rom_candidate(candidate, base_state=scenario_state)[
            "candidate_sha256"
        ],
        "ROM candidate is a reproducible actual ensemble row",
    )

    bundle = artifacts["detailed_trace_bundle"]
    add(
        "trace_bundle.schema",
        bundle.get("schema") == "HWS35-DETAILED-TRACE-BUNDLE-1",
        "Detailed bundle must use the HWS 3.5 schema",
    )
    realization = bundle.get("realization_manifest", {})
    execution = bundle.get("execution_manifest", {})
    trace = bundle.get("trace_manifest", {})
    detailed_rng = bundle.get("rng_access_trace", {})
    genesis = bundle.get("genesis_state", {})
    final_state = bundle.get("state", {})
    events = bundle.get("events", [])

    derived(
        "identity.scenario_manifest",
        lambda: validate_scenario_manifest(realization.get("scenario", {}))["scenario_id"],
        "scenario manifest validated",
    )
    derived(
        "identity.realization_manifest",
        lambda: validate_realization_manifest(realization)["realization_id"],
        "realization manifest validated",
    )
    add(
        "identity.rom_detailed_realization",
        realization == candidate.get("realization_manifest"),
        "ROM and Detailed must archive the exact same realization manifest",
    )
    derived(
        "identity.detailed_execution",
        lambda: validate_execution_manifest(execution, realization)["execution_id"],
        "Detailed execution manifest validated",
    )
    add(
        "identity.execution_fidelity",
        execution.get("fidelity") == "DETAILED"
        and candidate.get("execution_manifest", {}).get("fidelity") == "ROM"
        and execution.get("execution_id") != candidate.get("execution_id"),
        "ROM and Detailed require distinct execution identities",
    )
    derived(
        "identity.lifted_genesis",
        lambda: (
            assert_lifted_state_matches_manifest(genesis, realization) or "lifted state verified"
        ),
        "lifted state verified",
    )

    replay_box: dict[str, Any] = {}

    def replay_check() -> str:
        result = replay_events(genesis, events)
        replay_box["result"] = result
        if result.state != final_state:
            raise ValueError("replayed final state differs from archived final state")
        return result.final_state_sha256

    derived("trace.independent_replay", replay_check, "event log independently replayed")

    def audit_check() -> str:
        report = audit_report(
            final_state,
            canonical_json_hash(final_state.get("canonical_anchor")),
        )
        if not report["passed"]:
            raise ValueError("final state audit failed: " + "; ".join(report["errors"]))
        return "audit passed"

    derived("trace.final_state_audit", audit_check, "final state audit passed")
    derived(
        "rng.detailed_access_trace",
        lambda: validate_rng_access_trace(
            detailed_rng,
            realization_id=realization.get("realization_id"),
            fidelity="DETAILED",
        )["trace_sha256"],
        "Detailed RNG access trace validated",
    )

    def coupling_check() -> str:
        report = compare_rng_access_traces(
            candidate.get("rom_rng_access_trace", {}), detailed_rng
        )
        if not report["passed"]:
            raise ValueError("shared primitive coupling failed")
        return report["report_sha256"]

    derived("rng.rom_detailed_coupling", coupling_check, "shared primitives verified")

    replay_result = replay_box.get("result")
    expected_trace = bool(
        isinstance(trace, dict)
        and set(trace)
        == {
            "schema",
            "model_version",
            "master_seed",
            "realization_id",
            "execution_id",
            "genesis_state_sha256",
            "final_state_sha256",
            "event_count",
            "final_event_sha256",
            "replay_verified",
            "rng_access_trace_sha256",
            "trace_id",
        }
        and trace.get("schema") == TRACE_MANIFEST_SCHEMA
        and trace.get("model_version") == MODEL_VERSION
        and trace.get("realization_id") == realization.get("realization_id")
        and trace.get("execution_id") == execution.get("execution_id")
        and trace.get("master_seed")
        == realization.get("stochastic_root", {}).get("master_seed")
        and trace.get("genesis_state_sha256") == canonical_json_hash(genesis)
        and trace.get("final_state_sha256") == canonical_json_hash(final_state)
        and trace.get("event_count") == len(events)
        and trace.get("rng_access_trace_sha256") == detailed_rng.get("trace_sha256")
        and trace.get("replay_verified") is True
        and trace.get("trace_id") == trace_identity(trace)
        and (
            replay_result is None
            or trace.get("final_event_sha256") == replay_result.final_event_sha256
        )
    )
    add("trace.manifest_identity", expected_trace, "trace manifest must derive from contents")

    coverage = artifacts["evidence_coverage_report"]
    add(
        "evidence.coverage",
        float(coverage.get("fraction", 0.0)) == 1.0 and not coverage.get("missing"),
        "all required evidence paths must be covered",
    )
    add(
        "evidence.registry_hash",
        isinstance(coverage.get("registry_sha256"), str)
        and len(coverage.get("registry_sha256", "")) == 64,
        "evidence coverage must bind a registry",
    )
    for artifact_id, count_key in (
        ("model_form_report", "cases"),
        ("epistemic_report", "draws"),
        ("rdm_report", "cases"),
    ):
        report = artifacts[artifact_id]
        add(
            f"{artifact_id}.executed",
            report.get("passed") is True and int(report.get(count_key, 0)) > 0,
            f"{artifact_id} must contain an executed passing analysis",
        )

    confidence = artifacts["confidence_report"]
    add(
        "confidence.assigned",
        confidence.get("all_outputs_assigned") is True and bool(confidence.get("outputs")),
        "historical confidence must be assigned to every frozen output",
    )
    add(
        "probability.label",
        confidence.get("model_internal_frequencies_labeled") is True,
        "model-internal frequencies must not be presented as objective probability",
    )
    unresolved = [
        issue
        for issue in artifacts["issue_ledger"].get("issues", [])
        if issue.get("status") != "resolved"
        and issue.get("severity") in {"critical", "blocker"}
    ]
    add("issues.clear", not unresolved, "no unresolved critical/blocker issue may remain")

    approvals = manifest.get("approvals", [])
    roles = {
        approval.get("role")
        for approval in approvals
        if approval.get("decision") == "approve"
        and isinstance(approval.get("approver"), str)
        and isinstance(approval.get("timestamp"), str)
    }
    add(
        "approvals.roles",
        {"simulation_owner", "independent_reviewer"}.issubset(roles),
        "owner and independent reviewer approvals are required",
    )
    return checks


def evaluate_freeze_gate(
    manifest_or_legacy: str | Path | dict | FreezeEvidence,
    root: str | Path | None = None,
) -> dict:
    if isinstance(manifest_or_legacy, FreezeEvidence):
        return {
            "passed": False,
            "missing": ["legacy_boolean_evidence_rejected"],
            "checks": [],
            "legacy_evidence": asdict(manifest_or_legacy),
        }
    if isinstance(manifest_or_legacy, (str, Path)):
        manifest_path = Path(manifest_or_legacy).resolve()
        manifest = _load_json(manifest_path)
        campaign_root = Path(root).resolve() if root is not None else manifest_path.parent
    elif isinstance(manifest_or_legacy, dict):
        manifest = manifest_or_legacy
        if root is None:
            return {
                "passed": False,
                "missing": ["root_required_for_in_memory_manifest"],
                "checks": [],
            }
        campaign_root = Path(root).resolve()
    else:
        raise TypeError("freeze gate expects a manifest path/object or legacy FreezeEvidence")

    if manifest.get("schema") != FREEZE_MANIFEST_SCHEMA:
        return {"passed": False, "missing": ["invalid_manifest_schema"], "checks": []}
    result = _evaluate_artifacts_for_diagnostics(manifest, campaign_root.resolve())
    interlock = "canonical_freeze_disabled_pending_europe_1890_capability_pack"
    if interlock not in result["missing"]:
        result["missing"].append(interlock)
    result["checks"].append(
        {
            "check_id": "release.canonical_freeze_policy",
            "passed": False,
            "detail": CANONICAL_FREEZE_POLICY,
        }
    )
    result["passed"] = False
    return result


def _evaluate_artifacts_for_diagnostics(manifest: dict, campaign_root: Path) -> dict:
    descriptors = manifest.get("artifacts", {})
    missing = [artifact_id for artifact_id in REQUIRED_ARTIFACTS if artifact_id not in descriptors]
    if missing:
        return {"passed": False, "missing": missing, "checks": []}
    loaded: dict[str, Any] = {}
    artifact_checks = []
    try:
        for artifact_id in REQUIRED_ARTIFACTS:
            path, digest = _resolve_artifact(campaign_root, descriptors[artifact_id])
            loaded[artifact_id] = _load_json(path)
            artifact_checks.append(
                {"check_id": f"artifact.{artifact_id}.sha256", "passed": True, "detail": digest}
            )
    except FreezeGateError as exc:
        return {
            "passed": False,
            "missing": [str(exc)],
            "checks": artifact_checks,
            "manifest_sha256": canonical_json_hash(manifest),
        }
    checks = artifact_checks + _content_checks(manifest, loaded)
    failed = [check["check_id"] for check in checks if not check["passed"]]
    return {
        "passed": not failed,
        "missing": failed,
        "checks": checks,
        "manifest_sha256": canonical_json_hash(manifest),
        "campaign_id": manifest.get("campaign_id"),
        "candidate": manifest.get("candidate"),
    }


def assert_freezable(manifest_or_legacy, root: str | Path | None = None) -> dict:
    result = evaluate_freeze_gate(manifest_or_legacy, root=root)
    if not result["passed"]:
        raise FreezeGateError("Canonical freeze gate failed: " + ", ".join(result["missing"]))
    return result


def freeze_certificate(gate_result: dict) -> dict:
    del gate_result
    raise FreezeGateError(
        "HWS 3.5.0 cannot issue a Canonical certificate: " + CANONICAL_FREEZE_POLICY
    )
