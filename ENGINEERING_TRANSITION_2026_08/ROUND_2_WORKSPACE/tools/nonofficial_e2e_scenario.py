"""Reusable, authority-neutral ELBA WORLD V3 integration scenario.

The scenario composes the implemented migration, world, observation, EHS and
Control Plane boundaries.  It deliberately has no official-execution,
qualification, Canon-admission, Actual-write or publication operation.
"""

from __future__ import annotations

import base64
import hashlib
import json
import sys
from dataclasses import dataclass, replace
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any, Iterable, Mapping


WORKSPACE_ROOT = Path(__file__).resolve().parents[1]
PYTHON_SOURCE = WORKSPACE_ROOT / "src" / "python"
if str(PYTHON_SOURCE) not in sys.path:
    sys.path.insert(0, str(PYTHON_SOURCE))

from migration_common import (  # noqa: E402
    IMPORT_RECORDS,
    canonical_sha256 as migration_canonical_sha256,
    imported_directory,
    imported_file,
    load_json,
    sha256_file,
)
from migrate_europe1890_hws35_to_v3 import DEFAULT_PLAN, migrate  # noqa: E402

from elba_world_runtime.adapters.hws35.checkpoint_bridge import (  # noqa: E402
    import_development_fixture,
)
from elba_world_runtime.adapters.hws35.kernel import (  # noqa: E402
    Hws35KernelAdapter,
    LegacyKernelIdentity,
)
from elba_world_runtime.agency import (  # noqa: E402
    AgencyEpisode,
    Belief,
    BeliefState,
    DecisionEngine,
    DecisionOption,
    office_succession,
)
from elba_world_runtime.branches import BranchManifest, BranchRegistry  # noqa: E402
from elba_world_runtime.canonical_json import canonical_bytes, canonical_sha256  # noqa: E402
from elba_world_runtime.checkpoint import CheckpointManifest, CheckpointRepository  # noqa: E402
from elba_world_runtime.coverage import (  # noqa: E402
    CoverageEdge,
    CoverageManifest,
    CoverageNode,
    FlowContract,
    KnownOmission,
    RepresentationClass,
    validate_global_coverage,
)
from elba_world_runtime.entity_store import (  # noqa: E402
    EntityKindRegistry,
    EntityRecord,
    EntityStore,
)
from elba_world_runtime.federates.global_flows import GlobalFlowFederate  # noqa: E402
from elba_world_runtime.identity import HistoricalInstant, TypedRef  # noqa: E402
from elba_world_runtime.lifecycle import LifecycleEngine, LifecycleEvent  # noqa: E402
from elba_world_runtime.lineage import (  # noqa: E402
    AllocationDisposition,
    ContinuityItem,
    LineageAllocation,
    LineageGraph,
)
from elba_world_runtime.memory import MemoryItem, MemoryState  # noqa: E402
from elba_world_runtime.observation import EhsObservationReader, Observation, ObservationBoundary  # noqa: E402
from elba_world_runtime.processes import CausalProcess, ProcessQueue, ScheduledTransition  # noqa: E402
from elba_world_runtime.resolution import (  # noqa: E402
    InformationLossEntry,
    ResolutionEngine,
    ResolutionProfile,
    ResolutionTransition,
    ResolutionVector,
)
from elba_world_runtime.scheduler import (  # noqa: E402
    ComponentContract,
    EffectProposal,
    RuntimeComponent,
    Scheduler,
)
from elba_world_runtime.sources import AccessPolicy, SourceArchive, SourceArtifact  # noqa: E402
from elba_world_runtime.state import ValidInterval  # noqa: E402
from elba_world_runtime.traces import TraceLedger, WorldTrace  # noqa: E402
from elba_world_runtime.transaction import WorldTransactionEngine  # noqa: E402
from elba_world_runtime.uncertainty import (  # noqa: E402
    PathDependenceCarrier,
    PathDependenceRules,
    PathDependenceState,
    Reducibility,
    UncertaintyCarrier,
    UncertaintyRepresentation,
    UncertaintyType,
    advance_path_dependence,
    propagate_uncertainty,
)


SCENARIO_NOW = datetime(2026, 8, 25, 12, 0, tzinfo=timezone.utc)
GLOBAL_RESOURCE_ROOT = PYTHON_SOURCE / "elba_world_runtime" / "resources" / "global_world_v1"
CONTROL_DIAGNOSTIC_SEED = bytes.fromhex(
    "a403a68c86073fe679467c74557768f7a9fc5af1cd505268ecf0bbd07bc3a447"
)
WP17_SCHEDULER_EXECUTION_BINDINGS = {
    "schema_version": "3.0.0",
    "model_version": "3.0.0",
    "configuration_sha256": hashlib.sha256(
        b"wp17-nonofficial-scenario-config-v1"
    ).hexdigest(),
    "random_address_policy_id": "HMAC-SHA256/U53/v1",
    "execution_profile": "NONOFFICIAL_INTEGRATION",
}
WP17_SCHEDULER_FACTORY_ID = "wp17.delayed-cross-domain-process/v1"


@dataclass(frozen=True, slots=True)
class EhsObservationEvidenceInput:
    """Capability-minimal handoff from the world boundary to EHS.

    This DTO intentionally contains no world-state, lifecycle, scheduler,
    trace-ledger, source-archive or checkpoint-repository handle.  EHS receives
    only the exact content-addressed observation/source/access/trace facts that
    crossed the ObservationBoundary.
    """

    observation: Observation
    observation_id: str
    observation_sha256: str
    source_id: str
    source_content_sha256: str
    producer_entity_ref: TypedRef
    source_ref: TypedRef
    access_event_ref: TypedRef
    trace_ref: TypedRef
    extraction_output_sha256: str
    world_valid_time_scope: HistoricalInstant
    information_cutoff: HistoricalInstant
    uncertainty_refs: tuple[TypedRef, ...]


def _sha(seed: str) -> str:
    return hashlib.sha256(seed.encode("utf-8")).hexdigest()


def _instant(label: str) -> HistoricalInstant:
    return HistoricalInstant.parse(label)


def _ref(kind: str, object_id: str, digest: str | None = None) -> TypedRef:
    return TypedRef("object", digest or _sha(f"{kind}:{object_id}"), object_id, f"{object_id}:rev1")


def _control_ref(object_id: str, digest: str | None = None, *, revision: str = "1") -> dict[str, Any]:
    """Return the exact WP01 TypedRef wire document used by the Control API."""

    return TypedRef("object", digest or _sha(f"control:{object_id}"), object_id, revision).to_dict()


def _base64url(value: bytes) -> str:
    return base64.urlsafe_b64encode(value).decode("ascii").rstrip("=")


def build_diagnostic_command(
    *,
    snapshot_id: str,
    branch_id: str,
    checkpoint_sha256: str,
    requested_at: datetime,
    command_suffix: str = "diagnostic",
    target_subject_id: str = "urn:elba:diagnostic:wp17",
) -> tuple[dict[str, Any], Any]:
    """Build a signed canonical diagnostic command plus its exact verifier."""

    from elba_control.protocol.messages import requested_action_for, sha256_json
    from elba_control.security.signatures import (
        CommandSignatureVerifier,
        signing_message,
        trust_policy_sha256,
    )
    from elba_world_runtime.authority import (
        TrustKey,
        TrustPolicy,
        ed25519_public_from_seed,
        ed25519_sign,
    )

    diagnostic_action = requested_action_for("diagnostics_bundle.export")
    principal_id = "urn:elba:principal:wp17-diagnostic-observer"
    trust_key = TrustKey(
        "wp17-diagnostic-key",
        ed25519_public_from_seed(CONTROL_DIAGNOSTIC_SEED),
        principal_id,
        frozenset({"SIGN"}),
        (requested_at - timedelta(hours=1)).isoformat(),
        (requested_at + timedelta(hours=1)).isoformat(),
        permitted_subject_prefixes=("urn:elba:principal:",),
        permitted_actions=frozenset({diagnostic_action}),
    )
    trust_policy = TrustPolicy(
        "urn:elba:trust-policy:wp17-diagnostic",
        "1",
        {trust_key.key_id: trust_key},
        frozenset({trust_key.key_id}),
    )
    parameters = {"intent": "wp17_audited_nonofficial_diagnostic_dry_run"}
    unsigned = {
        "command_id": f"urn:elba:command:wp17-{command_suffix}",
        "command_type": "diagnostics_bundle.export",
        "idempotency_key": f"urn:elba:idempotency:wp17-{command_suffix}",
        "requested_action": diagnostic_action,
        "target_subject_ref": _control_ref(target_subject_id),
        "target_lane": "DIAGNOSTIC",
        "branch_ref": _control_ref(branch_id),
        "realization_ref": _control_ref("urn:elba:realization:wp17-nonofficial"),
        "expected_snapshot_id": snapshot_id,
        "expected_revision": 0,
        "principal_ref": _control_ref(principal_id),
        "session_ref": _control_ref("urn:elba:session:wp17-diagnostic"),
        "permission_context_ref": _control_ref(
            "urn:elba:permission-context:wp17-diagnostic-grant-scope"
        ),
        "authority_refs": [],
        "qualification_refs": [],
        "input_refs": [
            _control_ref("urn:elba:checkpoint:wp17-final", checkpoint_sha256)
        ],
        "parameters": parameters,
        "parameters_sha256": sha256_json(parameters),
        "requested_at": requested_at.isoformat(),
        "not_after": (requested_at + timedelta(minutes=5)).isoformat(),
        "nonce": f"urn:elba:nonce:wp17-{command_suffix}",
        "dry_run": True,
        "write_plan_hash": None,
        "confirmation_token": None,
        "correlation_id": f"urn:elba:correlation:wp17-{command_suffix}",
    }
    envelope = {
        **unsigned,
        "signature": {
            "profile": "ED25519/JCS-SHA256/v1",
            "key_id": trust_key.key_id,
            "signer_subject": principal_id,
            "signature_base64url": _base64url(
                ed25519_sign(CONTROL_DIAGNOSTIC_SEED, signing_message(unsigned))
            ),
            "signed_at": requested_at.isoformat(),
            "trust_policy_ref": _control_ref(
                trust_policy.policy_id,
                trust_policy_sha256(trust_policy),
                revision=trust_policy.revision_id,
            ),
        },
    }
    return envelope, CommandSignatureVerifier(trust_policy)


def _json(path: Path) -> dict[str, Any]:
    value = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(value, dict):
        raise ValueError(f"expected JSON object: {path}")
    return value


def verify_import_catalog() -> dict[str, Any]:
    """Re-hash every content-addressed import and bind it to the WP00 catalog."""

    records: list[dict[str, Any]] = []
    member_count = 0
    for path in sorted(IMPORT_RECORDS.glob("*.json"), key=lambda item: item.name.casefold()):
        record = load_json(path)
        subject_id = record.get("subject_id")
        if not isinstance(subject_id, str) or not subject_id:
            # import-subjects.json is a plan/catalog, not an imported record.
            continue
        kind = record.get("kind")
        if kind == "file":
            imported_file(subject_id)
        elif kind == "manifest_directory":
            imported_directory(subject_id)
        else:
            raise ValueError(f"unsupported import kind for {subject_id}: {kind}")
        members = record.get("files", [])
        member_count += len(members)
        records.append(
            {
                "subject_id": subject_id,
                "kind": kind,
                "content_sha256": record["content_sha256"],
                "member_count": len(members),
                "source_relative": record["source_relative"],
                "copy_verified": True,
                "qualification_inherited": False,
            }
        )
    if not records:
        raise ValueError("no verified imported dependency records found")
    catalog = {
        "schema": "ELBA-V3-EXACT-IMPORT-VERIFICATION-1",
        "record_count": len(records),
        "member_count": member_count,
        "records": records,
        "status": "PASS_EXACT_CONTENT_ADDRESSED_IMPORTS",
        "authority_effect": "NONE",
    }
    return {**catalog, "catalog_sha256": canonical_sha256(catalog)}


def load_global_coverage() -> tuple[tuple[CoverageManifest, ...], dict[str, Any]]:
    """Load and validate every approved global causal-presence domain file."""

    manifests: list[CoverageManifest] = []
    domain_hashes: dict[str, str] = {}
    for path in sorted((GLOBAL_RESOURCE_ROOT / "coverage").glob("*.json"), key=lambda item: item.name):
        raw = _json(path)
        manifest = CoverageManifest(
            domain=str(raw["domain"]),
            covered_nodes=tuple(
                CoverageNode(
                    str(item["node_id"]),
                    RepresentationClass(str(item["representation_class"])),
                    str(item["resolution_profile_id"]),
                )
                for item in raw["covered_nodes"]
            ),
            covered_edges=tuple(
                CoverageEdge(
                    str(item["edge_id"]),
                    str(item["source_id"]),
                    str(item["target_id"]),
                    RepresentationClass(str(item["representation_class"])),
                    str(item["reciprocity_rule_id"]),
                    str(item["direction"]),
                )
                for item in raw["covered_edges"]
            ),
            boundary_interfaces=tuple(
                FlowContract(
                    str(item["flow_id"]),
                    str(item["source_id"]),
                    str(item["target_id"]),
                    str(item["direction"]),
                    str(item["units"]),
                    str(item["cadence"]),
                    str(item["reciprocity_rule_id"]),
                    str(item["uncertainty_id"]),
                    str(item["residual_account_id"]),
                    str(item["promotion_trigger"]),
                )
                for item in raw["boundary_interfaces"]
            ),
            known_omissions=tuple(
                KnownOmission(
                    str(item["description"]),
                    str(item["causal_effect"]),
                    str(item["treatment"]),
                    str(item["uncertainty_id"]),
                )
                for item in raw.get("known_omissions", [])
            ),
            residual_accounts=tuple(str(item) for item in raw.get("residual_accounts", [])),
            closure_metrics={str(key): float(value) for key, value in raw.get("closure_metrics", {}).items()},
        )
        manifests.append(manifest)
        domain_hashes[manifest.domain] = sha256_file(path)
    registry_path = GLOBAL_RESOURCE_ROOT / "entity_registry.json"
    registry = _json(registry_path)
    identity_ids = {str(item["id"]) for item in registry["entities"]}
    validate_global_coverage(tuple(manifests), identity_ids)
    summary = {
        "status": "PASS_ALL_DOMAIN_BOUNDARIES_EXPLICIT",
        "domains": sorted(manifest.domain for manifest in manifests),
        "domain_count": len(manifests),
        "boundary_interface_count": sum(len(item.boundary_interfaces) for item in manifests),
        "residual_account_count": sum(len(item.residual_accounts) for item in manifests),
        "known_omission_count": sum(len(item.known_omissions) for item in manifests),
        "domain_file_sha256": domain_hashes,
        "entity_registry_sha256": sha256_file(registry_path),
        "identity_count": len(identity_ids),
        "explicit_global_identity_ids": sorted(identity_ids),
        "silent_zero_permitted": False,
    }
    return tuple(manifests), summary


def _branch(
    branch_id: str,
    lane: str,
    parent: str | None,
    checkpoint_ref: TypedRef,
    *,
    realization: str,
    intervention_ref: TypedRef | None = None,
) -> BranchManifest:
    return BranchManifest(
        branch_id=branch_id,
        lane=lane,
        parent_branch_id=parent,
        parent_checkpoint_ref=checkpoint_ref,
        fork_time=_instant("1891-08-31T00:00:00"),
        intervention_ref=intervention_ref,
        realization_id=realization,
        random_root=_sha(f"random-root:{branch_id}"),
        random_address_policy_ref=_ref(
            "random-address-policy", "HMAC-SHA256/U53/v1"
        ),
        world_version="3.0.0",
        model_version="3.0.0",
        schema_version="3.0.0",
        purpose="NONOFFICIAL_INTEGRATION_ONLY",
        permitted_claims=("DETERMINISTIC_ENGINEERING_CONFORMANCE",),
        prohibited_claims=("ACTUAL", "CANON", "OFFICIAL", "PUBLISHED", "QUALIFIED"),
        authority_ref=_ref("boundary-policy", "nonofficial-only"),
    )


def _make_scheduler(
    execution_bindings: Mapping[str, str] | None = None,
) -> Scheduler:
    bindings = dict(WP17_SCHEDULER_EXECUTION_BINDINGS)
    if execution_bindings is not None:
        supplied = {str(key): str(value) for key, value in execution_bindings.items()}
        if supplied != bindings:
            raise ValueError("persisted WP17 scheduler execution binding changed")
    contract = ComponentContract(
        component_id="v3.delayed-cross-domain-process",
        component_version="3.0.0",
        reads=frozenset({"finance.external-pressure"}),
        writes=frozenset({"finance.external-pressure"}),
        dependencies=frozenset(),
        cadence="EVENT",
        owns_process_types=frozenset({"TRADE_TO_FINANCE_DELAYED_INFLUENCE"}),
        input_types=frozenset({"ScheduledTransition"}),
        output_types=frozenset({"EffectProposal"}),
        emitted_event_types=frozenset({"DELAYED_CROSS_DOMAIN_EFFECT"}),
    )

    def evaluate(projection, due_items, at):
        current = float(projection.get("finance.external-pressure", 0.0))
        for item in sorted(due_items, key=lambda value: value.transition_id):
            if item.component_id != contract.component_id:
                continue
            delta = float(item.payload["delta"])
            yield EffectProposal(
                effective_time=at,
                scheduler_phase=4,
                dependency_layer=0,
                component_id=contract.component_id,
                effect_id=f"effect:{item.transition_id}",
                selector="finance.external-pressure",
                operation="SET",
                value=current + delta,
                source_id=item.process_id,
                resolver_id=None,
            )

    return Scheduler(
        (RuntimeComponent(contract, evaluate),),
        execution_bindings=bindings,
    )


def _typed_ref_from_document(value: Mapping[str, Any]) -> TypedRef:
    return TypedRef(
        ref_type=str(value["ref_type"]),
        sha256=str(value["sha256"]),
        object_id=str(value["object_id"]) if value.get("object_id") is not None else None,
        revision_id=(
            str(value["revision_id"]) if value.get("revision_id") is not None else None
        ),
        schema_sha256=(
            str(value["schema_sha256"])
            if value.get("schema_sha256") is not None
            else None
        ),
        artifact_path_hint=(
            str(value["artifact_path_hint"])
            if value.get("artifact_path_hint") is not None
            else None
        ),
        valid_time=value.get("valid_time"),
        selector=str(value["selector"]) if value.get("selector") is not None else None,
    )


def _historical_instant_from_document(value: Mapping[str, Any]) -> HistoricalInstant:
    return HistoricalInstant(
        normalized_ordinal=int(value["normalized_ordinal"]),
        subday_fraction=float(value["subday_fraction"]),
        calendar_id=str(value["calendar_id"]),
        original_label=str(value["original_label"]),
        precision=str(value["precision"]),
        boundary_convention=str(value["boundary_convention"]),
        uncertainty=value.get("uncertainty"),
    )


def _process_queue_document(queue: ProcessQueue) -> list[dict[str, Any]]:
    return [
        {
            "process_id": process.process_id,
            "process_type": process.process_type,
            "owner_ids": list(process.owner_ids),
            "participant_ids": list(process.participant_ids),
            "target_ids": list(process.target_ids),
            "start_time": process.start_time.to_dict(),
            "state": dict(process.state),
            "scheduled_transitions": [
                {
                    "due_ordinal": transition.due_ordinal,
                    "due_subday_fraction": transition.due_subday_fraction,
                    "transition_id": transition.transition_id,
                    "process_id": transition.process_id,
                    "component_id": transition.component_id,
                    "payload": dict(transition.payload),
                }
                for transition in sorted(
                    process.scheduled_transitions, key=lambda item: item.sort_key
                )
            ],
            "termination_conditions": [
                dict(condition) for condition in process.termination_conditions
            ],
            "feedback_ids": list(process.feedback_ids),
            "resource_account_ids": list(process.resource_account_ids),
            "responsibility_refs": [
                reference.to_dict() for reference in process.responsibility_refs
            ],
            "uncertainty_refs": [
                reference.to_dict() for reference in process.uncertainty_refs
            ],
            "active": process.active,
        }
        for process in sorted(queue.processes, key=lambda item: item.process_id)
    ]


def _process_queue_from_document(value: object) -> ProcessQueue:
    if not isinstance(value, list):
        raise TypeError("persisted process queue must be a list")
    processes: list[CausalProcess] = []
    for item in value:
        if not isinstance(item, Mapping):
            raise TypeError("persisted process record must be an object")
        scheduled_value = item.get("scheduled_transitions")
        if not isinstance(scheduled_value, list):
            raise TypeError("persisted scheduled transitions must be a list")
        transitions = tuple(
            ScheduledTransition(
                due_ordinal=int(transition["due_ordinal"]),
                transition_id=str(transition["transition_id"]),
                process_id=str(transition["process_id"]),
                component_id=str(transition["component_id"]),
                payload=dict(transition["payload"]),
                due_subday_fraction=float(transition["due_subday_fraction"]),
            )
            for transition in scheduled_value
            if isinstance(transition, Mapping)
        )
        if len(transitions) != len(scheduled_value):
            raise TypeError("persisted scheduled transition must be an object")
        processes.append(
            CausalProcess(
                process_id=str(item["process_id"]),
                process_type=str(item["process_type"]),
                owner_ids=tuple(str(value) for value in item["owner_ids"]),
                participant_ids=tuple(str(value) for value in item["participant_ids"]),
                target_ids=tuple(str(value) for value in item["target_ids"]),
                start_time=_historical_instant_from_document(item["start_time"]),
                state=dict(item["state"]),
                scheduled_transitions=transitions,
                termination_conditions=tuple(
                    dict(condition) for condition in item["termination_conditions"]
                ),
                feedback_ids=tuple(str(value) for value in item["feedback_ids"]),
                resource_account_ids=tuple(
                    str(value) for value in item["resource_account_ids"]
                ),
                responsibility_refs=tuple(
                    _typed_ref_from_document(reference)
                    for reference in item["responsibility_refs"]
                ),
                uncertainty_refs=tuple(
                    _typed_ref_from_document(reference)
                    for reference in item["uncertainty_refs"]
                ),
                active=bool(item["active"]),
            )
        )
    return ProcessQueue(tuple(processes))


def _resolution_transition_document(transition: ResolutionTransition) -> dict[str, Any]:
    return {
        "transition_id": transition.transition_id,
        "target_id": transition.target_id,
        "from_vector": {
            name: getattr(transition.from_vector, name)
            for name in (
                "temporal",
                "spatial",
                "actor",
                "institutional",
                "material",
                "informational",
                "causal",
                "observational",
            )
        },
        "to_vector": {
            name: getattr(transition.to_vector, name)
            for name in (
                "temporal",
                "spatial",
                "actor",
                "institutional",
                "material",
                "informational",
                "causal",
                "observational",
            )
        },
        "transition_type": transition.transition_type,
        "effective_time": transition.effective_time.to_dict(),
        "loss_ledger": [
            {
                "field": entry.field,
                "treatment": entry.treatment,
                "preserved_statistic": entry.preserved_statistic,
                "uncertainty_change": entry.uncertainty_change,
                "affected_claims": list(entry.affected_claims),
                "archive_ref": entry.archive_ref,
                "reversible": entry.reversible,
                "loss_weight": entry.loss_weight,
            }
            for entry in transition.loss_ledger
        ],
        "epistemic_realization": (
            dict(transition.epistemic_realization)
            if transition.epistemic_realization is not None
            else None
        ),
        "preserved_invariants": sorted(transition.preserved_invariants),
    }


def _checkpoint_manifest(
    *,
    checkpoint_id: str,
    migrated: Mapping[str, Any],
    state_hash: str,
    process_hash: str,
    scheduler_hash: str,
    valid_time: HistoricalInstant,
    parent: TypedRef | None,
    coverage_hash: str,
    uncertainty_hash: str,
    event_head: str,
) -> CheckpointManifest:
    return CheckpointManifest(
        checkpoint_id=checkpoint_id,
        world_id=str(migrated["identities"]["world_id"]),
        branch_id="v3-nonofficial-continuation",
        lane="BENCHMARK",
        baseline_ref=_ref(
            "baseline",
            str(migrated["identities"]["baseline_id"]),
            str(migrated["parent"]["capability_pack_sha256"]),
        ),
        parent_checkpoint_ref=parent,
        world_valid_time=valid_time,
        transaction_time="2026-08-25T12:00:00Z",
        state_root_hash=state_hash,
        entity_registry_hash=canonical_sha256(sorted(item["entity_id"] for item in migrated["entities"])),
        process_queue_hash=process_hash,
        resolution_state_hash=_sha("wp17-resolution-state"),
        coverage_manifest_hash=coverage_hash,
        uncertainty_context_hash=uncertainty_hash,
        event_chain_head=event_head,
        rng_trace_head=_sha("wp17-no-random-draws"),
        scheduler_manifest_hash=scheduler_hash,
        migration_lineage=(
            _ref(
                "legacy-checkpoint",
                "hws35-august-actual-checkpoint",
                str(migrated["parent"]["legacy_checkpoint_file_sha256"]),
            ),
        ),
    )


def run_world_scenario(
    migrated: Mapping[str, Any],
    manifests: tuple[CoverageManifest, ...],
    output_root: Path,
) -> tuple[dict[str, Any], EhsObservationEvidenceInput]:
    """Exercise the world/runtime boundaries and return only committed observations."""

    output_root.mkdir(parents=True, exist_ok=False)
    provenance = _ref("provenance", "wp17-nonofficial-scenario")
    transition_time = _instant("1891-09-01T00:00:00")
    source_entity_id = str(migrated["entities"][0]["entity_id"])
    successor_entity_id = f"{source_entity_id}:successor"
    source_entity = EntityRecord(
        source_entity_id,
        "state",
        "v3",
        ValidInterval(_instant("1891-01-01T00:00:00")),
        "ACTIVE",
        provenance_refs=(provenance,),
    )
    successor_entity = EntityRecord(
        successor_entity_id,
        "state",
        "v3",
        ValidInterval(transition_time),
        "ACTIVE",
        provenance_refs=(provenance,),
    )
    lifecycle_event = LifecycleEvent(
        lifecycle_event_id="wp17-state-succession",
        event_type="SUCCEED",
        effective_time=transition_time,
        recorded_time="2026-08-25T12:00:00Z",
        source_entity_ids=(source_entity_id,),
        target_entity_ids=(successor_entity_id,),
        continuity_items=(ContinuityItem("institutional-continuity", "institution", source_entity_id),),
        allocations=(
            LineageAllocation(
                "institutional-continuity",
                AllocationDisposition.INHERITED,
                {successor_entity_id: 1.0},
            ),
        ),
        provenance_refs=(provenance,),
    )
    lifecycle = LifecycleEngine().apply(
        EntityStore(EntityKindRegistry(), {source_entity_id: source_entity}, {}),
        LineageGraph(),
        lifecycle_event,
        {successor_entity_id: successor_entity},
    )

    actor_observation_ref = _ref("observation", "legacy-actor-permitted-observation")
    memory = MemoryState(
        "memory:successor-office-holder",
        successor_entity_id,
        1,
        (
            MemoryItem(
                "memory:prior-external-shock",
                "external-shock-outcome",
                2.0,
                _instant("1891-06-01T00:00:00"),
                _instant("1891-06-01T00:00:00"),
                None,
                0.9,
                "INSTITUTIONAL",
                False,
                (actor_observation_ref,),
            ),
        ),
    )
    belief = Belief(
        "external-pressure",
        1.5,
        0.8,
        _instant("1891-08-15T00:00:00"),
        (actor_observation_ref,),
    )
    predecessor_episode = AgencyEpisode(
        "agency:predecessor",
        source_entity_id,
        "representation:government-office",
        ValidInterval(_instant("1891-01-01T00:00:00")),
        frozenset({"policy"}),
        {"policy": True},
        BeliefState("belief:predecessor", 1, {}),
        MemoryState("memory:predecessor", source_entity_id, 1),
        {},
        ("wait",),
        "policy:deterministic",
        "office:head-of-government",
        provenance_refs=(provenance,),
    )
    successor_episode = AgencyEpisode(
        "agency:successor",
        successor_entity_id,
        "representation:government-office",
        ValidInterval(transition_time),
        frozenset({"policy"}),
        {"policy": True},
        BeliefState("belief:successor", 1, {belief.predicate: belief}),
        memory,
        {},
        ("adapt", "wait"),
        "policy:deterministic",
        "office:head-of-government",
        provenance_refs=(provenance,),
    )
    episodes = office_succession(
        {predecessor_episode.agency_episode_id: predecessor_episode},
        office_id="office:head-of-government",
        predecessor_episode_id=predecessor_episode.agency_episode_id,
        successor=successor_episode,
        at=transition_time,
    )
    decision = DecisionEngine().decide(
        decision_id="decision:successor-adaptation",
        episode=episodes[successor_episode.agency_episode_id],
        at=_instant("1891-09-15T00:00:00"),
        cutoff=_instant("1891-09-01T00:00:00"),
        options=(
            DecisionOption(
                "adapt",
                0.0,
                required_capabilities=frozenset({"policy"}),
                belief_weights={"external-pressure": 1.0},
                memory_subject_weights={"external-shock-outcome": 1.0},
            ),
            DecisionOption("wait", 0.5, required_capabilities=frozenset({"policy"})),
        ),
        authorization_ref=_ref("actor-scope", "successor-policy-scope"),
    )

    trade = next(item for item in manifests if item.domain == "trade")
    flow_values = {
        flow.flow_id: float(index * 10)
        for index, flow in enumerate(sorted(trade.boundary_interfaces, key=lambda item: item.flow_id), start=1)
    }
    reciprocal_effects = GlobalFlowFederate(trade).reciprocal_effects(
        flow_values, _instant("1891-09-01T00:00:00"), 0
    )
    asia_effect = sum(
        float(effect.value)
        for effect in reciprocal_effects
        if effect.selector == "flow/asia-outside-europe/trade"
    )
    if asia_effect == 0:
        raise AssertionError("external Asia trade influence was silently zero")

    current_vector = ResolutionVector(1, 1, 1, 1, 1, 1, 1, 1)
    detailed_vector = ResolutionVector(2, 2, 2, 2, 2, 2, 2, 2)
    resolution_profile = ResolutionProfile(
        "resolution:wp17-boundary-actor",
        "qing-china",
        current_vector,
        detailed_vector,
        ResolutionVector(1, 1, 0, 0, 1, 0, 1, 0),
        {name: {"archive_ref": f"archive:qing:{name}"} for name in (
            "temporal", "spatial", "actor", "institutional", "material", "informational", "causal", "observational"
        )},
        30,
        0.75,
        0.25,
        frozenset({"identity", "lineage", "conservation"}),
        1.0,
        True,
        _instant("1891-01-01T00:00:00").normalized_ordinal,
    )
    promoted, promotion = ResolutionEngine().evaluate(
        resolution_profile,
        detailed_vector,
        trigger_score=0.9,
        at=_instant("1891-10-01T00:00:00"),
        transition_id="resolution:promotion",
    )
    loss = tuple(
        InformationLossEntry(
            name,
            "aggregate",
            "retained-summary",
            "wider",
            ("claim:wp17",),
            f"archive:qing:{name}",
            True,
            0.1,
        )
        for name in (
            "temporal", "spatial", "actor", "institutional", "material", "informational", "causal", "observational"
        )
    )
    _, demotion = ResolutionEngine().evaluate(
        promoted,
        current_vector,
        trigger_score=0.1,
        at=_instant("1892-02-15T00:00:00"),
        transition_id="resolution:demotion",
        loss_ledger=loss,
    )

    legacy_checkpoint_ref = _ref(
        "legacy-checkpoint",
        "hws35-august-actual-checkpoint",
        str(migrated["parent"]["legacy_checkpoint_file_sha256"]),
    )
    actual = _branch(
        "legacy-actual-readonly",
        "ACTUAL",
        None,
        legacy_checkpoint_ref,
        realization="legacy-actual-existing-realization",
    )
    derived = _branch(
        "v3-nonofficial-continuation",
        "ENSEMBLE",
        actual.branch_id,
        legacy_checkpoint_ref,
        realization="derived-nonofficial-realization",
    )
    counterfactual = _branch(
        "v3-counterfactual",
        "COUNTERFACTUAL",
        derived.branch_id,
        legacy_checkpoint_ref,
        realization="counterfactual-realization",
        intervention_ref=_ref("counterfactual", "withhold-external-shock"),
    )
    intervention = _branch(
        "v3-intervention",
        "INTERVENTION",
        derived.branch_id,
        legacy_checkpoint_ref,
        realization="intervention-realization",
        intervention_ref=_ref("intervention", "accelerate-policy-adaptation"),
    )
    registry = BranchRegistry((actual,))
    for branch in (derived, counterfactual, intervention):
        registry.add(branch)

    branch_ref = _ref("branch", derived.branch_id, canonical_sha256(derived))
    boundary_uncertainty = UncertaintyCarrier(
        "uncertainty:external-trade-boundary",
        UncertaintyType.EPISTEMIC,
        branch_ref,
        UncertaintyRepresentation.INTERVAL,
        {"low": asia_effect * 0.5, "high": asia_effect * 1.5},
        (_ref("flow", "trade:europe-asia"),),
        (_ref("evidence", "global-trade-boundary"),),
        Reducibility.PARTLY_REDUCIBLE,
        _ref("uncertainty-propagation-rule", "bounded-interval/v1"),
        None,
        {"limits_claim": True},
        (provenance,),
    )
    model_uncertainty = UncertaintyCarrier(
        "uncertainty:delayed-process-form",
        UncertaintyType.MODEL_FORM,
        branch_ref,
        UncertaintyRepresentation.SET,
        {"models": ["lag-30d", "lag-60d"]},
        (_ref("process", "trade-finance-delay"),),
        (_ref("evidence", "process-assumption"),),
        Reducibility.PARTLY_REDUCIBLE,
        _ref("uncertainty-propagation-rule", "model-set/v1"),
        None,
        {"limits_claim": True},
        (provenance,),
    )
    combined_uncertainty = propagate_uncertainty(
        "uncertainty:wp17-branch",
        (boundary_uncertainty, model_uncertainty),
        branch_ref,
        _ref("uncertainty-propagation-rule", "bounded-union/v1"),
    )
    path_carrier = PathDependenceCarrier(
        "path:institutional-memory",
        "LEARNING",
        (_ref("entity", successor_entity_id),),
        (_ref("decision", decision.decision_id),),
        _ref("path-state", "institutional-memory-initial"),
        _ref("path-rule", "institutional-memory-persistence"),
        _ref("path-rule", "institutional-memory-decay"),
        _ref("path-rule", "institutional-memory-reinforcement"),
        ({"kind": "EXTERNAL_SHOCK", "threshold": 10.0},),
        _ref("path-rule", "cross-resolution-preservation"),
        (
            _ref(
                "uncertainty",
                combined_uncertainty.uncertainty_id,
                canonical_sha256(combined_uncertainty),
            ),
        ),
        (actor_observation_ref,),
        {"limits_claim": True, "claim_ceiling": "EXPLORATORY_NONOFFICIAL"},
    )
    path_state = PathDependenceState(
        "path-state:institutional-memory-initial",
        path_carrier.path_dependence_carrier_id,
        path_carrier.state_ref,
        legacy_checkpoint_ref,
        _ref("resolution-profile", resolution_profile.profile_id),
        5.0,
    )
    path_rules = PathDependenceRules(
        path_carrier.persistence_rule_ref,
        0.95,
        path_carrier.decay_rule_ref,
        0.05,
        path_carrier.reinforcement_rule_ref,
        0.5,
        10.0,
    )
    path_dependence = advance_path_dependence(
        path_carrier,
        path_state,
        path_rules,
        next_state_id="path-state:institutional-memory-reinforced",
        next_state_ref=_ref("path-state", "institutional-memory-reinforced"),
        checkpoint_ref=legacy_checkpoint_ref,
        resolution_profile_ref=_ref("resolution-profile", resolution_profile.profile_id),
        reinforcement=2.0,
    )

    due_time = _instant("1891-10-01T00:00:00")
    transition = ScheduledTransition(
        due_time.normalized_ordinal,
        "transition:trade-finance-lag",
        "process:trade-finance-delay",
        "v3.delayed-cross-domain-process",
        {"delta": asia_effect, "source_domain": "trade", "target_domain": "finance"},
    )
    process = CausalProcess(
        "process:trade-finance-delay",
        "TRADE_TO_FINANCE_DELAYED_INFLUENCE",
        (source_entity_id,),
        (successor_entity_id, "asia-outside-europe"),
        (successor_entity_id,),
        _instant("1891-09-01T00:00:00"),
        {"status": "ACTIVE", "delay_days": 30},
        (transition,),
        uncertainty_refs=(_ref("uncertainty", combined_uncertainty.uncertainty_id, canonical_sha256(combined_uncertainty)),),
    )
    process_queue = ProcessQueue((process,))
    scheduler = _make_scheduler()
    transaction_engine = WorldTransactionEngine(scheduler)
    initial_values = {
        "finance.external-pressure": 0.0,
        "trade.asia-boundary-influence": asia_effect,
        "agency.selected-action": decision.selected_action_id,
    }
    intermediate_time = _instant("1891-09-15T00:00:00")
    initial_parent = str(migrated["content_identity"])
    intermediate = transaction_engine.execute(
        attempt_id="wp17-intermediate",
        snapshot_values=initial_values,
        parent_hash=initial_parent,
        due_items=process_queue.due(intermediate_time),
        at=intermediate_time,
        expected_parent_hash=initial_parent,
    )

    coverage_hash = canonical_sha256(
        {item.domain: canonical_sha256(item) for item in sorted(manifests, key=lambda value: value.domain)}
    )
    uncertainty_hash = canonical_sha256(combined_uncertainty)
    process_queue_document = _process_queue_document(process_queue)
    process_hash = canonical_sha256(process_queue_document)
    repository = CheckpointRepository(output_root / "checkpoint-store")
    intermediate_manifest = _checkpoint_manifest(
        checkpoint_id="wp17-intermediate",
        migrated=migrated,
        state_hash=intermediate.candidate.content_hash,
        process_hash=process_hash,
        scheduler_hash=intermediate.candidate.schedule_manifest_hash,
        valid_time=intermediate_time,
        parent=legacy_checkpoint_ref,
        coverage_hash=coverage_hash,
        uncertainty_hash=uncertainty_hash,
        event_head=canonical_sha256(lifecycle_event),
    )
    intermediate_state_document = dict(intermediate.candidate.resulting_values)
    runtime_binding = {
        "schema": "ELBA-WORLD-V3-WP17-RUNTIME-RESUME-BINDING-1",
        "scheduler_factory_id": WP17_SCHEDULER_FACTORY_ID,
        "execution_bindings": dict(WP17_SCHEDULER_EXECUTION_BINDINGS),
        "branch_id": "v3-nonofficial-continuation",
        "checkpoint_id": "wp17-intermediate",
        "verification_time": intermediate_time.to_dict(),
        "resume_time": due_time.to_dict(),
        "state_payload_sha256": canonical_sha256(intermediate_state_document),
        "process_queue_sha256": process_hash,
    }
    sealed_intermediate = repository.commit(
        intermediate_manifest,
        expected_parent_hash=None,
        payloads={
            "state.json": canonical_bytes(intermediate_state_document),
            "process-queue.json": canonical_bytes(process_queue_document),
            "runtime-binding.json": canonical_bytes(runtime_binding),
        },
    )
    checkpoint_payload_root = (
        repository.root
        / "checkpoints"
        / "v3-nonofficial-continuation"
        / "wp17-intermediate"
    )
    stored_manifest = repository.load_manifest(
        "v3-nonofficial-continuation", "wp17-intermediate"
    )
    restored_values = json.loads(
        (checkpoint_payload_root / "state.json").read_text(encoding="utf-8")
    )
    restored_process_document = json.loads(
        (checkpoint_payload_root / "process-queue.json").read_text(encoding="utf-8")
    )
    restored_runtime_binding = json.loads(
        (checkpoint_payload_root / "runtime-binding.json").read_text(encoding="utf-8")
    )
    if canonical_sha256(restored_process_document) != stored_manifest["process_queue_hash"]:
        raise AssertionError("persisted process queue does not match checkpoint manifest")
    if restored_runtime_binding != runtime_binding:
        raise AssertionError("persisted runtime resume binding changed")
    if canonical_sha256(restored_values) != restored_runtime_binding["state_payload_sha256"]:
        raise AssertionError("persisted state payload does not match runtime resume binding")
    if (
        restored_runtime_binding["process_queue_sha256"]
        != stored_manifest["process_queue_hash"]
    ):
        raise AssertionError("runtime resume binding does not bind the checkpoint process queue")
    if restored_runtime_binding["scheduler_factory_id"] != WP17_SCHEDULER_FACTORY_ID:
        raise AssertionError("persisted scheduler factory identity changed")
    restored_queue = _process_queue_from_document(restored_process_document)
    restored_scheduler = _make_scheduler(restored_runtime_binding["execution_bindings"])
    verification_plan = restored_scheduler.plan(
        restored_queue.due(intermediate_time), intermediate_time
    )
    if verification_plan.manifest_hash != stored_manifest["scheduler_manifest_hash"]:
        raise AssertionError("persisted scheduler binding does not reproduce checkpoint plan")
    restored_state_verification = restored_scheduler.execute(
        verification_plan, restored_values, initial_parent
    )
    if restored_state_verification.content_hash != stored_manifest["state_root_hash"]:
        raise AssertionError("persisted checkpoint state does not reproduce its state root")
    resumed_transaction_engine = WorldTransactionEngine(restored_scheduler)
    if resumed_transaction_engine is transaction_engine or restored_queue is process_queue:
        raise AssertionError("checkpoint resume reused an in-memory runtime object")
    due_items = process_queue.due(due_time)
    restored_due_items = restored_queue.due(due_time)
    uninterrupted = transaction_engine.execute(
        attempt_id="wp17-final-uninterrupted",
        snapshot_values=intermediate.candidate.resulting_values,
        parent_hash=intermediate.checkpoint_hash,
        due_items=due_items,
        at=due_time,
        expected_parent_hash=intermediate.checkpoint_hash,
    )
    resumed = resumed_transaction_engine.execute(
        attempt_id="wp17-final-resumed",
        snapshot_values=restored_values,
        parent_hash=intermediate.checkpoint_hash,
        due_items=restored_due_items,
        at=due_time,
        expected_parent_hash=intermediate.checkpoint_hash,
    )
    if uninterrupted.candidate.content_hash != resumed.candidate.content_hash:
        raise AssertionError("checkpoint/resume candidate hashes differ")
    if uninterrupted.checkpoint_hash != resumed.checkpoint_hash:
        raise AssertionError("checkpoint/resume transaction checkpoint hashes differ")
    intermediate_ref = _ref(
        "checkpoint", sealed_intermediate.checkpoint_id, sealed_intermediate.content_sha256
    )
    final_manifest = _checkpoint_manifest(
        checkpoint_id="wp17-final",
        migrated=migrated,
        state_hash=resumed.candidate.content_hash,
        process_hash=process_hash,
        scheduler_hash=resumed.candidate.schedule_manifest_hash,
        valid_time=due_time,
        parent=intermediate_ref,
        coverage_hash=coverage_hash,
        uncertainty_hash=uncertainty_hash,
        event_head=canonical_sha256(
            {
                "lifecycle_event_id": lifecycle_event.lifecycle_event_id,
                "lifecycle_event_type": lifecycle_event.event_type,
                "decision_id": decision.decision_id,
                "selected_action_id": decision.selected_action_id,
                "process_id": process.process_id,
                "transition_id": transition.transition_id,
                "transition_payload": dict(transition.payload),
            }
        ),
    )
    final_runtime_binding = {
        **runtime_binding,
        "checkpoint_id": "wp17-final",
        "verification_time": due_time.to_dict(),
        "state_payload_sha256": canonical_sha256(
            dict(resumed.candidate.resulting_values)
        ),
    }
    sealed_final = repository.commit(
        final_manifest,
        expected_parent_hash=sealed_intermediate.content_sha256,
        payloads={
            "state.json": canonical_bytes(dict(resumed.candidate.resulting_values)),
            "process-queue.json": canonical_bytes(restored_process_document),
            "runtime-binding.json": canonical_bytes(final_runtime_binding),
        },
    )
    final_checkpoint_ref = _ref("checkpoint", sealed_final.checkpoint_id, sealed_final.content_sha256)

    emitted_content = {
        "branch_id": derived.branch_id,
        "checkpoint_sha256": sealed_final.content_sha256,
        "selected_action": decision.selected_action_id,
        "external_boundary_influence": asia_effect,
        "delayed_finance_pressure": resumed.candidate.resulting_values["finance.external-pressure"],
        "uncertainty_id": combined_uncertainty.uncertainty_id,
        "claim_ceiling": "EXPLORATORY_NONOFFICIAL",
    }
    emitted_sha = canonical_sha256(emitted_content)
    trace = WorldTrace(
        "trace:wp17-committed-observable",
        final_checkpoint_ref,
        _ref("process", process.process_id, canonical_sha256(process)),
        "PUBLIC_SOURCE_ELIGIBLE",
        emitted_sha,
        due_time,
        ("HISTORICAL_SOURCE",),
        (provenance,),
    )
    trace_ledger = TraceLedger(repository, derived.branch_id)
    trace_ledger.append_committed(trace)
    observer_ref = _ref("observer", "ehs-observer")
    archive = SourceArchive()
    access_policy = AccessPolicy(
        "access-policy:wp17",
        frozenset({observer_ref.object_id or ""}),
        frozenset({"EHS_RESEARCHER"}),
        due_time,
    )
    policy_ref = archive.register_policy(access_policy)
    source = SourceArtifact(
        "source:wp17-generated-record",
        _ref("entity", successor_entity_id),
        _ref("representation", "successor-public-record"),
        _ref("perspective", "successor-government"),
        due_time,
        "structured-record",
        emitted_sha,
        TypedRef("blob", emitted_sha, artifact_path_hint="wp17/generated-source"),
        policy_ref,
        "governed researchers",
        "EXTANT",
        (),
        (),
        "HISTORICAL_WORLD_SOURCE",
        (trace.object_ref, provenance),
    )
    boundary = ObservationBoundary(trace_ledger, archive)
    boundary.materialize_source(trace.trace_id, source)
    source_ref = archive.head_ref(source.source_id)
    access = archive.access(
        source_id=source.source_id,
        observer_ref=observer_ref,
        observer_roles=frozenset({"EHS_RESEARCHER"}),
        historical_access_time=_instant("1891-10-02T00:00:00"),
        recorded_access_time="2026-08-25T12:00:00Z",
        mechanism="content-bound-integration-port",
        authorization_ref=_ref("access-policy", "wp17-ehs-read"),
        result_sha256=canonical_sha256({"source": source.content_sha256, "selector": "complete"}),
        access_event_id="access:wp17-ehs",
    )
    observation = boundary.observe(
        observation_id="observation:wp17-ehs",
        source_ref=source_ref,
        access_event_id=access.access_event_id,
        observer_ref=observer_ref,
        observation_time=_instant("1891-10-03T00:00:00"),
        world_valid_time_scope=due_time,
        information_cutoff=_instant("1891-10-03T00:00:00"),
        method_ref=_ref("method", "deterministic-structured-extraction"),
        extraction_output_sha256=canonical_sha256(emitted_content),
        uncertainty_refs=(_ref("uncertainty", combined_uncertainty.uncertainty_id, uncertainty_hash),),
    )
    reader = EhsObservationReader((observation,))
    if reader.get(observation.observation_id) != observation or hasattr(reader, "world_repository"):
        raise AssertionError("EHS observation port leaked or changed world access")
    ehs_input = EhsObservationEvidenceInput(
        observation=observation,
        observation_id=observation.observation_id,
        observation_sha256=canonical_sha256(observation),
        source_id=source.source_id,
        source_content_sha256=source.content_sha256,
        producer_entity_ref=source.producer_entity_ref,
        source_ref=observation.source_refs[0],
        access_event_ref=observation.access_event_refs[0],
        trace_ref=observation.provenance_refs[0],
        extraction_output_sha256=observation.extraction_output_sha256,
        world_valid_time_scope=observation.world_valid_time_scope,
        information_cutoff=observation.information_cutoff,
        uncertainty_refs=observation.uncertainty_refs,
    )

    world = {
        "status": "PASS_NONOFFICIAL_WORLD_SCENARIO",
        "migration": {
            "status": migrated["status"],
            "official": migrated["official"],
            "identities": dict(migrated["identities"]),
            "content_identity": migrated["content_identity"],
            "entity_count": migrated["field_coverage"]["entity_count"],
            "agency_episode_count": migrated["field_coverage"]["agency_episode_count"],
            "information_loss_ledger": list(migrated["information_loss_ledger"]),
        },
        "lifecycle": {
            "event_id": lifecycle_event.lifecycle_event_id,
            "event_type": lifecycle_event.event_type,
            "source_status": lifecycle.store.entities[source_entity_id].lifecycle_status,
            "successor_status": lifecycle.store.entities[successor_entity_id].lifecycle_status,
            "lineage_successors": list(lifecycle.lineage.successors(source_entity_id)),
            "office_predecessor_active": episodes[predecessor_episode.agency_episode_id].active,
            "office_successor_active": episodes[successor_episode.agency_episode_id].active,
        },
        "agency": {
            "decision_id": decision.decision_id,
            "selected_action": decision.selected_action_id,
            "observation_refs": [item.to_dict() for item in decision.observation_refs],
            "memory_input_ids": list(decision.memory_input_ids),
            "world_truth_accessed": False,
        },
        "causal_process": {
            "process_id": process.process_id,
            "transition_id": transition.transition_id,
            "due_ordinal": transition.due_ordinal,
            "external_asia_trade_influence": asia_effect,
            "final_finance_external_pressure": resumed.candidate.resulting_values[
                "finance.external-pressure"
            ],
            "reciprocal_effect_sha256": canonical_sha256(reciprocal_effects),
        },
        "resolution": {
            "transitions": [
                {
                    "transition_id": item.transition_id,
                    "transition_type": item.transition_type,
                    "sha256": canonical_sha256(
                        _resolution_transition_document(item)
                    ),
                }
                for item in (promotion, demotion)
            ],
            "promotion_and_demotion_complete": True,
            "loss_ledger_count": len(demotion.loss_ledger),
        },
        "branches": {
            "source_actual_read_only": actual.branch_id,
            "nonofficial_uncertainty_branch": derived.branch_id,
            "counterfactual_branch": counterfactual.branch_id,
            "intervention_branch": intervention.branch_id,
            "distinct_branch_identities": len(
                {actual.branch_id, derived.branch_id, counterfactual.branch_id, intervention.branch_id}
            )
            == 4,
            "uncertainty_sha256": uncertainty_hash,
            "path_dependence_sha256": canonical_sha256(path_dependence),
        },
        "checkpoint": {
            "intermediate_manifest_sha256": sealed_intermediate.content_sha256,
            "uninterrupted_candidate_sha256": uninterrupted.candidate.content_hash,
            "resumed_candidate_sha256": resumed.candidate.content_hash,
            "uninterrupted_transaction_checkpoint_sha256": uninterrupted.checkpoint_hash,
            "resumed_transaction_checkpoint_sha256": resumed.checkpoint_hash,
            "final_manifest_sha256": sealed_final.content_sha256,
            "resume_equivalent": True,
            "manifest_reloaded_from_repository": True,
            "state_reloaded_from_checkpoint_payload": True,
            "process_queue_reconstructed_from_payload": True,
            "scheduler_reconstructed_from_persisted_binding": True,
            "transaction_engine_reconstructed": True,
            "runtime_binding_sha256": canonical_sha256(runtime_binding),
        },
        "observation_boundary": {
            "trace_id": trace.trace_id,
            "trace_sha256": canonical_sha256(trace),
            "source_id": source.source_id,
            "source_content_sha256": source.content_sha256,
            "access_event_id": access.access_event_id,
            "access_result_sha256": access.result_sha256,
            "observation_id": observation.observation_id,
            "observation_sha256": canonical_sha256(observation),
            "classification": "ORDINARY_CANONICAL_OBSERVATION",
            "ehs_truth_store_access": False,
        },
    }
    world["content_sha256"] = canonical_sha256(world)
    return world, ehs_input


def _ehs_external_ref(kind: str, object_id: str, digest: str | None = None):
    from elba_ehs.core import ObjectRef

    return ObjectRef(kind, object_id, 1, digest or _sha(f"ehs:{kind}:{object_id}"))


def _permission_snapshot(principal: str, *capabilities):
    from elba_ehs.permissions import CapabilityGrant, PermissionSnapshot

    authority = _ehs_external_ref("authority", f"nonofficial-scenario:{principal}")
    grants = tuple(
        CapabilityGrant(
            grant_id=f"grant:{principal}:{index}",
            principal_id=principal,
            capability=capability.value,
            scope=("*",),
            valid_from=SCENARIO_NOW - timedelta(days=1),
            valid_until=SCENARIO_NOW + timedelta(days=1),
            authority_ref=authority,
        )
        for index, capability in enumerate(capabilities)
    )
    return PermissionSnapshot(
        f"permission:{principal}",
        principal,
        f"session:{principal}",
        SCENARIO_NOW,
        grants,
        (authority,),
    )


def _ehs_context(snapshot, command_id: str):
    from elba_ehs.api import CommandContext
    from elba_ehs.core import object_ref_for

    return CommandContext(
        command_id=command_id,
        idempotency_key=f"idempotency:{command_id}",
        principal_id=snapshot.principal_id,
        session_id=snapshot.session_id,
        permission_snapshot=snapshot,
        permission_snapshot_ref=object_ref_for(
            "permission-snapshot", snapshot.snapshot_id, 1, snapshot
        ),
        authority_ref=snapshot.source_refs[0],
        requested_at=SCENARIO_NOW,
        correlation_id="wp17-nonofficial-ehs-chain",
    )


def _ehs_append(
    service,
    *,
    command_type: str,
    kind: str,
    object_id: str,
    value: object,
    snapshot,
    revision: int = 1,
    predecessor_ref=None,
):
    receipt = service.append(
        command_type=command_type,
        kind=kind,
        object_id=object_id,
        revision=revision,
        value=value,
        context=_ehs_context(snapshot, f"{command_type}:{object_id}:{revision}"),
        predecessor_ref=predecessor_ref,
    )
    if receipt.status != "COMPLETED" or receipt.outcome != "COMMITTED":
        raise AssertionError(f"EHS append did not commit: {command_type}")
    return receipt.object_ref


def _independent_review(
    service,
    *,
    label: str,
    submission,
    submission_ref,
    coordinator,
    reviewer,
    adjudicator,
    revision_required: bool,
):
    from elba_ehs.core import content_sha256, object_ref_for
    from elba_ehs.review import (
        Adjudication,
        FindingCategory,
        FindingDecision,
        IndependenceInputs,
        IndependenceProfile,
        IndependenceResult,
        ReviewFinding,
        ReviewRecord,
        ReviewRecordStatus,
        ReviewReport,
        ReviewSeverity,
        assign_reviewer,
        assess_independence,
    )

    profile = IndependenceProfile("profile:wp17-structural-independence", 1)
    inputs = IndependenceInputs(
        submission_ref=submission_ref,
        frozen_packet_sha256=content_sha256(submission.bundle_refs),
        submitter_principal_id=submission.author_principal_id,
        submitter_agent_instance_id=None,
        submitter_session_id=submission.author_session_id,
        submitter_provider_id=None,
        submitter_model_id=None,
        reviewer_principal_id=reviewer.principal_id,
        reviewer_agent_instance_id=None,
        reviewer_session_id=reviewer.session_id,
        reviewer_provider_id=None,
        reviewer_model_id=None,
        shared_mutable_conversation=False,
        shared_hidden_scratch_state=False,
        shared_mutable_memory=False,
        reviewer_permission_snapshot_ref=object_ref_for(
            "permission-snapshot", reviewer.snapshot_id, 1, reviewer
        ),
        reviewer_execution_ref=_ehs_external_ref("review-execution", f"execution:{label}"),
        conflict_declarations=(
            ("personnel", "none"),
            ("organization", "none"),
            ("provider", "not applicable"),
            ("model", "not applicable"),
            ("tooling", "none"),
        ),
        frozen_packet_refs=submission.bundle_refs,
        supplemental_evidence_refs=(),
        supplemental_access_log_refs=(),
    )
    assessment = assess_independence(
        assessment_id=f"independence:{label}",
        profile=profile,
        profile_ref=submission.requested_profile_ref,
        inputs=inputs,
        assessed_by="wp17-structural-independence-policy",
        profile_resolver=lambda candidate: (
            profile
            if candidate == submission.requested_profile_ref
            else (_ for _ in ()).throw(KeyError(candidate))
        ),
        assessed_at=SCENARIO_NOW,
    )
    if assessment.result is not IndependenceResult.PASS:
        raise AssertionError(assessment.reason_codes)
    assessment_ref = _ehs_append(
        service,
        command_type="reviewer_assignment.evaluate",
        kind="independence-assessment",
        object_id=assessment.assessment_id,
        value=assessment,
        snapshot=coordinator,
    )
    assignment = assign_reviewer(
        assignment_id=f"assignment:{label}",
        submission=submission,
        submission_ref=submission_ref,
        reviewer_principal_id=reviewer.principal_id,
        reviewer_agent_ref=None,
        reviewer_session_id=reviewer.session_id,
        assessment=assessment,
        assessment_ref=assessment_ref,
        review_scope="sealed claims, explanations, citations, evidence and dependencies",
        assigned_at=SCENARIO_NOW + timedelta(hours=1),
        deadline=SCENARIO_NOW + timedelta(days=7),
        assigning_authority_ref=coordinator.source_refs[0],
        permission_snapshot_ref=object_ref_for(
            "permission-snapshot", coordinator.snapshot_id, 1, coordinator
        ),
        signature_ref=_ehs_external_ref("signature", f"assignment:{label}"),
    )
    assignment_ref = _ehs_append(
        service,
        command_type="reviewer_assignment.assign",
        kind="review-assignment",
        object_id=assignment.assignment_id,
        value=assignment,
        snapshot=coordinator,
    )
    finding = ReviewFinding(
        finding_id=f"finding:{label}",
        claim_ref=submission.claim_refs[0],
        category=FindingCategory.UNCERTAINTY_FAILURE,
        severity=ReviewSeverity.MATERIAL if revision_required else ReviewSeverity.ADVISORY,
        rationale=(
            "The source-survival and aggregate-boundary limitations must remain explicit."
        ),
        evidence_refs=submission.dependency_refs[:1],
    )
    report = ReviewReport(
        report_id=f"report:{label}",
        assignment_ref=assignment_ref,
        submission_ref=submission_ref,
        submission_sha256=submission_ref.sha256,
        reviewer_principal_id=reviewer.principal_id,
        reviewer_agent_ref=None,
        findings=(finding,),
        supplemental_evidence_refs=(),
        supplemental_access_log_refs=(),
        submitted_at=SCENARIO_NOW + timedelta(hours=2),
        signature_ref=_ehs_external_ref("signature", f"reviewer:{label}"),
    )
    report.validate_assignment(assignment, assignment_ref)
    report_ref = _ehs_append(
        service,
        command_type="review_report.submit",
        kind="review-report",
        object_id=report.report_id,
        value=report,
        snapshot=reviewer,
    )
    adjudication = Adjudication(
        adjudication_id=f"adjudication:{label}",
        submission_ref=submission_ref,
        report_refs=(report_ref,),
        decisions=(
            (
                finding.finding_id,
                FindingDecision.REVISION_REQUIRED if revision_required else FindingDecision.ACCEPT,
            ),
        ),
        adjudicator_principal_id=adjudicator.principal_id,
        authority_ref=adjudicator.source_refs[0],
        permission_snapshot_ref=object_ref_for(
            "permission-snapshot", adjudicator.snapshot_id, 1, adjudicator
        ),
        required_revisions=(
            ("retain source-survival and boundary-resolution limits",)
            if revision_required
            else ()
        ),
        preserved_dissent=(),
        recorded_at=SCENARIO_NOW + timedelta(hours=3),
    )
    adjudication_ref = _ehs_append(
        service,
        command_type="adjudication.record",
        kind="adjudication",
        object_id=adjudication.adjudication_id,
        value=adjudication,
        snapshot=adjudicator,
    )
    adjudication.validate_closure(
        submission=submission,
        report_refs=(report_ref,),
        reports=(report,),
        permission_snapshot=adjudicator,
        permission_snapshot_ref=object_ref_for(
            "permission-snapshot", adjudicator.snapshot_id, 1, adjudicator
        ),
    )
    review_record_ref = None
    if not revision_required:
        review_record = ReviewRecord(
            review_record_id=f"review-record:{label}",
            revision=1,
            submission_ref=submission_ref,
            assignment_ref=assignment_ref,
            report_ref=report_ref,
            adjudication_ref=adjudication_ref,
            status=ReviewRecordStatus.CLOSED,
            provenance_refs=(assignment_ref, report_ref, adjudication_ref),
        )
        review_record_ref = _ehs_append(
            service,
            command_type="review_record.close",
            kind="review-record",
            object_id=review_record.review_record_id,
            value=review_record,
            snapshot=adjudicator,
        )
    return {
        "assessment": assessment,
        "assessment_ref": assessment_ref,
        "assignment_ref": assignment_ref,
        "report_ref": report_ref,
        "adjudication_ref": adjudication_ref,
        "review_record_ref": review_record_ref,
        "finding_id": finding.finding_id,
    }


def run_ehs_scenario(
    evidence_input: EhsObservationEvidenceInput,
) -> tuple[dict[str, Any], Any]:
    """Run EHS from a restricted observation/evidence DTO, never world truth."""

    from elba_ehs.api import EHSCommandService, EHSWorkflow
    from elba_ehs.catalog import (
        AdmissionDecision,
        Citation,
        CitationMode,
        ContentSelector,
        EHSObjectStore,
        EvidenceAdmission,
        EvidenceItem,
    )
    from elba_ehs.catalog.evidence import SelectorKind
    from elba_ehs.claims import (
        CausalExplanation,
        Claim,
        ClaimEvidenceLink,
        ClaimLevel,
        ClaimStatus,
        ClaimType,
        EvidenceRelation,
    )
    from elba_ehs.core import object_ref_for
    from elba_ehs.permissions import Capability
    from elba_ehs.products import HistoriographicalProduct, ProductStatus
    from elba_ehs.research import ClaimCeiling, QuestionStatus, ResearchCharter, ResearchQuestion
    from elba_ehs.review import seal_submission
    from elba_ehs.synthesis import (
        DependencyEdge,
        DependencyGraph,
        DependencyRelation,
        Materiality,
        StalePolicy,
        Synthesis,
        SynthesisStatus,
        create_revision,
    )

    store = EHSObjectStore()
    service = EHSCommandService(store)
    author = _permission_snapshot(
        "wp17-author",
        Capability.CHARTER_DRAFT,
        Capability.QUESTION_DRAFT,
        Capability.QUESTION_TRANSITION,
        Capability.OBSERVATION_CREATE,
        Capability.EVIDENCE_BIND,
        Capability.CITATION_DRAFT,
        Capability.CLAIM_DRAFT,
        Capability.CLAIM_POLICY_ACTIVATE,
        Capability.CLAIM_LINK,
        Capability.EXPLANATION_DRAFT,
        Capability.REVIEW_SEAL,
        Capability.SYNTHESIS_DRAFT,
        Capability.REVISION_DRAFT,
        Capability.IMPACT_RECORD,
        Capability.PRODUCT_DRAFT,
    )
    admitter = _permission_snapshot("wp17-admitter", Capability.EVIDENCE_ADMIT)
    coordinator = _permission_snapshot("wp17-coordinator", Capability.REVIEW_ASSIGN)
    reviewer = _permission_snapshot("wp17-independent-reviewer", Capability.REVIEW_SUBMIT)
    adjudicator = _permission_snapshot("wp17-adjudicator", Capability.ADJUDICATE)

    successor_entity_id = str(evidence_input.producer_entity_ref.object_id or "")
    if not successor_entity_id:
        raise ValueError("EHS observation input requires a producer entity identity")
    review_profile_ref = _ehs_external_ref("review-profile", "wp17-structural-independence")
    charter = ResearchCharter(
        charter_id="charter:wp17",
        revision=1,
        subject="Nonofficial causal integration evidence",
        lane="HISTORIOGRAPHY",
        temporal_scope="1891-08/1892-02",
        spatial_scope="Europe with explicit global boundary influences",
        entity_refs=(_ehs_external_ref("entity", successor_entity_id),),
        canonical_anchor_ref=None,
        world_cutoff=SCENARIO_NOW,
        evidence_cutoff=SCENARIO_NOW,
        allowed_evidence_classes=("TRACE_DERIVED_SOURCE",),
        excluded_source_refs=(),
        privileged_source_refs=(),
        question_types=("CAUSAL", "COUNTERFACTUAL"),
        claim_ceiling=ClaimCeiling.EXPLORATORY,
        uncertainty_semantics="explicit source, model-form and boundary limitations",
        intended_use="nonofficial architecture integration verification",
        permitted_language=("is consistent with", "suggests"),
        harm_policy_ref=None,
        sensitivity_policy="retain aggregate and source-survival limits",
        resource_budget=100,
        review_profile_ref=review_profile_ref,
        publication_permitted=False,
        authority_ref=author.source_refs[0],
        dependency_refs=(),
        expires_at=SCENARIO_NOW + timedelta(days=365),
    )
    charter_ref = _ehs_append(
        service,
        command_type="charter.create",
        kind="research-charter",
        object_id=charter.charter_id,
        value=charter,
        snapshot=author,
    )
    question = ResearchQuestion(
        question_id="question:wp17",
        revision=1,
        charter_ref=charter_ref,
        wording="How did the observed external influence and institutional memory shape the response?",
        parent_question_ref=None,
        decomposition_refs=(),
        scope="named successor entity and explicit aggregate boundary",
        horizon="1891-08/1892-02",
        vocabulary_refs=(_ehs_external_ref("vocabulary", "global-world-v1"),),
        required_evidence=("admitted trace-derived observation",),
        evaluation_criteria=("retain causal and source limitations",),
        comparison_requirements=("distinct counterfactual and intervention branches",),
        falsification_conditions=("content-bound source contradicts temporal ordering",),
        claim_language_ceiling="EXPLORATORY",
        status=QuestionStatus.DRAFT,
        dependency_refs=(),
        creator_principal_id=author.principal_id,
        provenance_refs=(),
    )
    question_draft_ref = _ehs_append(
        service,
        command_type="question.create_draft",
        kind="research-question",
        object_id=question.question_id,
        value=question,
        snapshot=author,
    )
    question = replace(question, revision=2, status=QuestionStatus.ACTIVE)
    question_ref = _ehs_append(
        service,
        command_type="question.transition_status",
        kind="research-question",
        object_id=question.question_id,
        value=question,
        snapshot=author,
        revision=2,
        predecessor_ref=question_draft_ref,
    )

    source_ref = _ehs_external_ref(
        "generated-source",
        evidence_input.source_id,
        evidence_input.source_content_sha256,
    )
    access_ref = _ehs_external_ref(
        "access-event",
        str(evidence_input.access_event_ref.object_id),
        evidence_input.access_event_ref.sha256,
    )
    trace_ref = _ehs_external_ref(
        "world-trace",
        str(evidence_input.trace_ref.object_id),
        evidence_input.trace_ref.sha256,
    )
    observation_binding_ref = _ehs_append(
        service,
        command_type="observation.create",
        kind="observation-binding",
        object_id=evidence_input.observation_id,
        value=evidence_input.observation,
        snapshot=author,
    )
    admission = EvidenceAdmission(
        admission_id="admission:wp17",
        revision=1,
        observation_refs=(observation_binding_ref,),
        source_refs=(source_ref,),
        charter_ref=charter_ref,
        research_scope=question.question_id,
        admissibility_rule_ids=("TRACE_SOURCE_OBSERVATION_BOUNDARY_V1",),
        decision=AdmissionDecision.LIMITED,
        reason_codes=("CONTENT_BOUND", "SOURCE_LIMITS_RETAINED"),
        evidence_ceiling="EXPLORATORY",
        limitations=("aggregate boundary", "generated source survival scope"),
        deciding_principal_id=admitter.principal_id,
        authority_ref=admitter.source_refs[0],
        permission_snapshot_ref=object_ref_for(
            "permission-snapshot", admitter.snapshot_id, 1, admitter
        ),
        effective_at=SCENARIO_NOW,
        signed_receipt_ref=_ehs_external_ref("signature", "wp17-admission"),
    )
    admission_ref = _ehs_append(
        service,
        command_type="evidence_admission.commit",
        kind="evidence-admission",
        object_id=admission.admission_id,
        value=admission,
        snapshot=admitter,
    )
    selector = ContentSelector(SelectorKind.JSON_POINTER, "/delayed_finance_pressure")
    evidence = EvidenceItem(
        evidence_id="evidence:wp17",
        revision=1,
        admission_ref=admission_ref,
        observation_ref=observation_binding_ref,
        source_ref=source_ref,
        source_content_sha256=evidence_input.source_content_sha256,
        selector=selector,
        transformation_trail=("deterministic structured extraction",),
        relevance_assertion="records the committed delayed cross-domain effect",
        reliability_assessment="exact trace/source/observation binding; limited historical scope",
        limitations=admission.limitations,
        applicable_time="1891-10-01",
        applicable_scope="successor entity with Asia aggregate trade boundary",
        uncertainty="aggregate boundary and source-survival limits remain material",
        custody_refs=(access_ref, observation_binding_ref),
    )
    evidence.validate_against(admission, admission_ref)
    evidence_ref = _ehs_append(
        service,
        command_type="evidence_item.create",
        kind="evidence-item",
        object_id=evidence.evidence_id,
        value=evidence,
        snapshot=author,
    )
    claim_v1 = Claim(
        claim_id="claim:wp17",
        revision=1,
        question_ref=question_ref,
        claim_text="The record is consistent with an adaptive response to a delayed external influence.",
        claim_type=ClaimType.CAUSAL,
        claim_level=ClaimLevel.EXPLORATORY,
        lane="HISTORIOGRAPHY",
        scope="named nonofficial scenario only",
        historical_horizon="1891-08/1892-02",
        knowledge_cutoff="1891-10-02",
        asserted_by=author.principal_id,
        support_link_refs=(),
        opposition_link_refs=(),
        rival_claim_refs=(),
        uncertainty_statement="Aggregate boundary and source scope prevent an exclusive conclusion.",
        uncertainty_kind="EPISTEMIC_AND_MODEL_FORM",
        confidence_basis="one admitted trace-derived observation",
        language_ceiling="is consistent with",
        intended_use="nonofficial integration evidence",
        qualification_refs=(),
        dependency_refs=(evidence_ref,),
        limitations=admission.limitations,
        status=ClaimStatus.READY_FOR_REVIEW,
    )
    claim_v1_ref = _ehs_append(
        service,
        command_type="claim.create_draft",
        kind="claim",
        object_id=claim_v1.claim_id,
        value=claim_v1,
        snapshot=author,
    )
    link = ClaimEvidenceLink(
        link_id="claim-evidence-link:wp17",
        revision=1,
        claim_ref=claim_v1_ref,
        evidence_ref=evidence_ref,
        evidence_span=selector,
        relation=EvidenceRelation.SUPPORTS,
        inference_method="source-critical temporal causal inference",
        strength_basis="exact committed trace with explicit aggregate limitation",
        scope=claim_v1.scope,
        author_principal_id=author.principal_id,
        uncertainty=claim_v1.uncertainty_statement,
    )
    link_ref = _ehs_append(
        service,
        command_type="claim_evidence_link.create",
        kind="claim-evidence-link",
        object_id=link.link_id,
        value=link,
        snapshot=author,
    )
    explanation_v1 = CausalExplanation(
        explanation_id="explanation:wp17",
        revision=1,
        claim_refs=(claim_v1_ref,),
        cause_refs=(_ehs_external_ref("causal-process", "process:trade-finance-delay"),),
        mechanism="a delayed external trade influence altered perceived financial pressure",
        context="institutional memory and permitted observations shaped adaptation",
        mediator_refs=(_ehs_external_ref("agency-episode", "agency:successor"),),
        temporal_ordering=(
            _ehs_external_ref("causal-event", "external-influence"),
            _ehs_external_ref("causal-event", "adaptive-decision"),
        ),
        counter_evidence_refs=(),
        rival_explanation_refs=(_ehs_external_ref("causal-explanation", "rival:domestic-only"),),
        causal_model_refs=(_ehs_external_ref("causal-model", "v3-delayed-process"),),
        trace_refs=(trace_ref,),
        sensitivity="causal language remains exploratory under boundary uncertainty",
        limitations=admission.limitations,
        claim_ceiling="EXPLORATORY",
    )
    explanation_v1_ref = _ehs_append(
        service,
        command_type="causal_explanation.create_draft",
        kind="causal-explanation",
        object_id=explanation_v1.explanation_id,
        value=explanation_v1,
        snapshot=author,
    )
    product_content_ref = _ehs_external_ref("product-content", "wp17-rendering")
    citation = Citation(
        citation_id="citation:wp17",
        revision=1,
        product_ref=product_content_ref,
        product_span=ContentSelector(SelectorKind.TEXT_SPAN, "paragraph:1"),
        evidence_ref=evidence_ref,
        source_ref=source_ref,
        source_content_sha256=evidence_input.source_content_sha256,
        source_locator="generated record /delayed_finance_pressure",
        evidence_selector=selector,
        mode=CitationMode.PARAPHRASED,
        transformation_trail=evidence.transformation_trail,
        rendering_style="content-bound-note",
    )
    citation_ref = _ehs_append(
        service,
        command_type="citation.create_draft",
        kind="citation",
        object_id=citation.citation_id,
        value=citation,
        snapshot=author,
    )
    submission_v1 = seal_submission(
        submission_id="submission:wp17:v1",
        revision=1,
        charter_ref=charter_ref,
        claim_refs=(claim_v1_ref,),
        explanation_refs=(explanation_v1_ref,),
        citation_refs=(citation_ref,),
        dependency_refs=(evidence_ref, link_ref, observation_binding_ref),
        author_principal_id=author.principal_id,
        author_agent_ref=None,
        author_session_id=author.session_id,
        disclosure=("deterministic nonofficial integration scenario",),
        requested_profile_ref=review_profile_ref,
        sealed_at=SCENARIO_NOW,
    )
    submission_v1_ref = _ehs_append(
        service,
        command_type="submission.seal",
        kind="review-submission",
        object_id=submission_v1.submission_id,
        value=submission_v1,
        snapshot=author,
    )
    review_v1 = _independent_review(
        service,
        label="wp17:v1",
        submission=submission_v1,
        submission_ref=submission_v1_ref,
        coordinator=coordinator,
        reviewer=reviewer,
        adjudicator=adjudicator,
        revision_required=True,
    )

    dependencies = DependencyGraph()
    dependencies.register(claim_v1_ref, classification="EXPLORATORY_CLAIM", status="CURRENT")
    dependencies.add_edge(
        DependencyEdge(
            dependency_ref=evidence_ref,
            dependent_ref=claim_v1_ref,
            relation=DependencyRelation.EVIDENCE,
            materiality=Materiality.MATERIAL,
            stale_policy=StalePolicy.MARK_STALE,
            rationale="review requires retained aggregate-boundary limitations",
        )
    )
    impact = dependencies.propagate_change(
        evidence_ref,
        reason_code="REVIEWED_LIMITATION_REQUIRES_REVISION",
        recorded_at=SCENARIO_NOW + timedelta(hours=3, minutes=30),
    )[0]
    impact_ref = _ehs_append(
        service,
        command_type="dependency_impact.record",
        kind="revision-impact",
        object_id=impact.impact_id,
        value=impact,
        snapshot=author,
    )
    claim_v2 = Claim(
        claim_id=claim_v1.claim_id,
        revision=2,
        question_ref=question_ref,
        claim_text=(
            "Within the surviving generated record and aggregate boundary, the evidence is "
            "consistent with an adaptive response to a delayed external influence."
        ),
        claim_type=claim_v1.claim_type,
        claim_level=claim_v1.claim_level,
        lane=claim_v1.lane,
        scope=claim_v1.scope,
        historical_horizon=claim_v1.historical_horizon,
        knowledge_cutoff=claim_v1.knowledge_cutoff,
        asserted_by=author.principal_id,
        support_link_refs=(link_ref,),
        opposition_link_refs=(),
        rival_claim_refs=claim_v1.rival_claim_refs,
        uncertainty_statement=claim_v1.uncertainty_statement,
        uncertainty_kind=claim_v1.uncertainty_kind,
        confidence_basis=claim_v1.confidence_basis,
        language_ceiling=claim_v1.language_ceiling,
        intended_use=claim_v1.intended_use,
        qualification_refs=(),
        dependency_refs=(evidence_ref, impact_ref, review_v1["adjudication_ref"]),
        limitations=("aggregate boundary", "generated source survival scope", "nonofficial scenario"),
        status=ClaimStatus.READY_FOR_REVIEW,
    )
    claim_v2_ref = _ehs_append(
        service,
        command_type="claim.revise",
        kind="claim",
        object_id=claim_v2.claim_id,
        revision=2,
        value=claim_v2,
        snapshot=author,
        predecessor_ref=claim_v1_ref,
    )
    revision = create_revision(
        revision_id="revision:wp17:v2",
        predecessor_ref=claim_v1_ref,
        changed_fields=("claim_text", "support_link_refs", "dependency_refs", "limitations"),
        change_reason="independent review required explicit scope and survival limitations",
        author_principal_id=author.principal_id,
        agent_run_ref=None,
        dependency_refs=(evidence_ref, impact_ref, review_v1["adjudication_ref"]),
        impact_preview_ref=impact_ref,
        supersedes_refs=(claim_v1_ref,),
        created_at=SCENARIO_NOW + timedelta(hours=4),
        successor_ref=claim_v2_ref,
        successor_value=claim_v2,
    )
    if revision.successor_content_sha256 != claim_v2_ref.sha256:
        raise AssertionError("revision does not bind the exact successor claim")
    revision_ref = _ehs_append(
        service,
        command_type="revision.create",
        kind="revision",
        object_id=revision.revision_id,
        value=revision,
        snapshot=author,
    )
    explanation_v2 = CausalExplanation(
        explanation_id=explanation_v1.explanation_id,
        revision=2,
        claim_refs=(claim_v2_ref,),
        cause_refs=explanation_v1.cause_refs,
        mechanism=explanation_v1.mechanism,
        context=explanation_v1.context,
        mediator_refs=explanation_v1.mediator_refs,
        temporal_ordering=explanation_v1.temporal_ordering,
        counter_evidence_refs=explanation_v1.counter_evidence_refs,
        rival_explanation_refs=explanation_v1.rival_explanation_refs,
        causal_model_refs=explanation_v1.causal_model_refs,
        trace_refs=explanation_v1.trace_refs,
        sensitivity="source survival and aggregate boundary are explicit scope conditions",
        limitations=claim_v2.limitations,
        claim_ceiling="EXPLORATORY",
    )
    explanation_v2_ref = _ehs_append(
        service,
        command_type="causal_explanation.revise",
        kind="causal-explanation",
        object_id=explanation_v2.explanation_id,
        revision=2,
        value=explanation_v2,
        snapshot=author,
        predecessor_ref=explanation_v1_ref,
    )
    synthesis = Synthesis(
        synthesis_id="synthesis:wp17",
        revision=1,
        charter_ref=charter_ref,
        question_refs=(question_ref,),
        accepted_claim_refs=(claim_v2_ref,),
        contested_claim_refs=(),
        evidence_refs=(evidence_ref,),
        method="adjudicated source-critical synthesis",
        unresolved_disagreements=("domestic-only rival remains possible",),
        limitations=claim_v2.limitations,
        producing_principal_id=author.principal_id,
        producing_agent_run_ref=None,
        dependency_refs=(evidence_ref, impact_ref, revision_ref),
        review_disposition_refs=(review_v1["adjudication_ref"],),
        status=SynthesisStatus.READY_FOR_REVIEW,
    )
    synthesis_ref = _ehs_append(
        service,
        command_type="synthesis.create",
        kind="synthesis",
        object_id=synthesis.synthesis_id,
        value=synthesis,
        snapshot=author,
    )
    submission_v2 = seal_submission(
        submission_id="submission:wp17:v2",
        revision=1,
        charter_ref=charter_ref,
        claim_refs=(claim_v2_ref,),
        explanation_refs=(explanation_v2_ref,),
        synthesis_candidate_ref=synthesis_ref,
        citation_refs=(citation_ref,),
        dependency_refs=(
            evidence_ref,
            link_ref,
            observation_binding_ref,
            impact_ref,
            revision_ref,
            review_v1["adjudication_ref"],
        ),
        author_principal_id=author.principal_id,
        author_agent_ref=None,
        author_session_id=author.session_id,
        disclosure=("revision follows immutable independent review and adjudication",),
        requested_profile_ref=review_profile_ref,
        sealed_at=SCENARIO_NOW + timedelta(hours=5),
    )
    submission_v2_ref = _ehs_append(
        service,
        command_type="submission.reseal_after_revision",
        kind="review-submission",
        object_id=submission_v2.submission_id,
        value=submission_v2,
        snapshot=author,
    )
    review_v2 = _independent_review(
        service,
        label="wp17:v2",
        submission=submission_v2,
        submission_ref=submission_v2_ref,
        coordinator=coordinator,
        reviewer=reviewer,
        adjudicator=adjudicator,
        revision_required=False,
    )
    review_record_v2_ref = review_v2["review_record_ref"]
    if review_record_v2_ref is None:
        raise AssertionError("accepted independent review lacks a closed review record")
    from elba_ehs.policy import (
        ClaimPolicy,
        ClaimPolicyEngine,
        ClaimPolicyEvaluationInputs,
        ClaimPolicyRule,
        ClaimPolicyStatus,
        PolicyOutcome,
    )

    claim_policy = ClaimPolicy(
        claim_policy_id="claim-policy:wp17:exploratory",
        revision=1,
        target_level=ClaimLevel.EXPLORATORY,
        rules=(
            ClaimPolicyRule(
                "EHS-CLAIM-WP17-EXPLORATORY",
                "admitted support and explicit uncertainty",
                PolicyOutcome.ALLOW,
                "EXPLORATORY_CONTROLS_SATISFIED",
            ),
        ),
        evidence_ceiling_rules=(("NONE", "ABSTAIN"), ("LIMITED", "EXPLORATORY")),
        uncertainty_language_rules=(("EXPLORATORY", "tentative"),),
        downgrade_rules=(("OFFICIAL_INCOMPLETE", "EXPLORATORY"),),
        abstention_rules=(("NO_ADMITTED_SUPPORT", "ABSTAIN"),),
        override_policy_ref=_ehs_external_ref("claim-policy-override", "no-override"),
        status=ClaimPolicyStatus.ACTIVE,
        authority_ref=author.source_refs[0],
    )
    claim_policy_ref = _ehs_append(
        service,
        command_type="claim_policy.activate",
        kind="claim-policy",
        object_id=claim_policy.claim_policy_id,
        value=claim_policy,
        snapshot=author,
    )
    claim_policy_decision = ClaimPolicyEngine(
        claim_policy, claim_policy_ref, resolver=store.resolve
    ).evaluate_persisted(
        ClaimPolicyEvaluationInputs(
            claim_ref=claim_v2_ref,
            review_record_refs=(review_record_v2_ref,),
            citation_refs=(citation_ref,),
        )
    )
    if claim_policy_decision.outcome not in {PolicyOutcome.ALLOW, PolicyOutcome.NARROW}:
        raise AssertionError("active exploratory claim policy blocks the WP17 product")
    author_ref = _ehs_external_ref("principal", author.principal_id)
    editor_ref = _ehs_external_ref("principal", "wp17-editor")
    product = HistoriographicalProduct(
        product_id="product:wp17",
        revision=1,
        charter_ref=charter_ref,
        question_refs=(question_ref,),
        claim_refs=(claim_v2_ref,),
        synthesis_ref=synthesis_ref,
        citation_refs=(citation_ref,),
        author_refs=(author_ref,),
        editor_refs=(editor_ref,),
        agent_run_refs=(),
        historiographical_approach="source-critical causal analysis",
        intended_audience="internal governed reviewers",
        intended_use="nonofficial integration verification",
        language_tier="EXPLORATORY",
        uncertainty=claim_v2.uncertainty_statement,
        limitations=claim_v2.limitations,
        review_submission_ref=submission_v2_ref,
        review_report_refs=(review_v2["report_ref"],),
        adjudication_ref=review_v2["adjudication_ref"],
        harm_representation_refs=(),
        harm_review_refs=(),
        dependency_refs=(
            evidence_ref,
            impact_ref,
            revision_ref,
            claim_policy_ref,
            review_record_v2_ref,
        ),
        rendering_artifact_refs=(product_content_ref,),
        status=ProductStatus.COMPLETED,
        publication_decision_ref=None,
        canon_relation_ref=None,
    )
    product_ref = _ehs_append(
        service,
        command_type="product.create_revision",
        kind="historiographical-product",
        object_id=product.product_id,
        value=product,
        snapshot=author,
    )
    external_objects = {
        object_ref_for(
            "permission-snapshot", adjudicator.snapshot_id, 1, adjudicator
        ): adjudicator,
        author_ref: {"principal_id": author.principal_id},
        editor_ref: {"principal_id": "wp17-editor"},
        product_content_ref: {"artifact_sha256": product_content_ref.sha256},
    }

    def resolve(reference):
        if reference in external_objects:
            return external_objects[reference]
        return store.resolve(reference)

    verification = EHSWorkflow(store, resolver=resolve).verify_product_candidate(product_ref)
    store.verify()
    if not verification.complete:
        raise AssertionError(verification.reason_codes)
    if any(record.ref.kind in {"world-state", "actual", "canon"} for record in store.records()):
        raise AssertionError("EHS store contains a forbidden world/Actual/Canon object")

    result = {
        "status": "PASS_COMPLETE_GOVERNED_PRODUCT_CANDIDATE",
        "observation_ref": {
            "kind": observation_binding_ref.kind,
            "object_id": observation_binding_ref.object_id,
            "revision": observation_binding_ref.revision,
            "sha256": observation_binding_ref.sha256,
        },
        "evidence_ref": {
            "kind": evidence_ref.kind,
            "object_id": evidence_ref.object_id,
            "revision": evidence_ref.revision,
            "sha256": evidence_ref.sha256,
        },
        "claim_v1_ref": {
            "kind": claim_v1_ref.kind,
            "object_id": claim_v1_ref.object_id,
            "revision": claim_v1_ref.revision,
            "sha256": claim_v1_ref.sha256,
        },
        "claim_v2_ref": {
            "kind": claim_v2_ref.kind,
            "object_id": claim_v2_ref.object_id,
            "revision": claim_v2_ref.revision,
            "sha256": claim_v2_ref.sha256,
        },
        "explanation_ref": {
            "kind": explanation_v2_ref.kind,
            "object_id": explanation_v2_ref.object_id,
            "revision": explanation_v2_ref.revision,
            "sha256": explanation_v2_ref.sha256,
        },
        "revision_ref": {
            "kind": revision_ref.kind,
            "object_id": revision_ref.object_id,
            "revision": revision_ref.revision,
            "sha256": revision_ref.sha256,
        },
        "initial_review": {
            "independence": review_v1["assessment"].result.value,
            "report_sha256": review_v1["report_ref"].sha256,
            "adjudication_sha256": review_v1["adjudication_ref"].sha256,
            "revision_required": True,
        },
        "final_review": {
            "independence": review_v2["assessment"].result.value,
            "report_sha256": review_v2["report_ref"].sha256,
            "adjudication_sha256": review_v2["adjudication_ref"].sha256,
            "revision_required": False,
        },
        "product_ref": {
            "kind": product_ref.kind,
            "object_id": product_ref.object_id,
            "revision": product_ref.revision,
            "sha256": product_ref.sha256,
        },
        "chain_complete": verification.complete,
        "chain_reason_codes": list(verification.reason_codes),
        "checked_ref_count": len(verification.checked_refs),
        "record_count": len(store.records()),
        "world_truth_objects_stored": 0,
        "input_boundary": "EhsObservationEvidenceInput",
        "world_mapping_received": False,
        "world_repository_handle_received": False,
        "simulation_control_capability": False,
        "publication_decision_ref": None,
        "canon_relation_ref": None,
        "publication_performed": False,
        "authority_effect": "NONE_NONOFFICIAL_SCENARIO_PERMISSIONS_ONLY",
    }
    result["content_sha256"] = canonical_sha256(result)
    return result, store


def run_control_scenario(
    world: Mapping[str, Any],
    ehs: Mapping[str, Any],
    ehs_store: Any,
    state_root: Path,
) -> dict[str, Any]:
    """Inspect every independent lane and audit allowed plus denied diagnostics."""

    from elba_control.adapters.ehs import EhsStoreQueryPort
    from elba_control.composition import ControlPlaneConfiguration, compose_control_plane
    from elba_control.contracts import typed_ref_document
    from elba_control.protocol.handshake import build_server_hello
    from elba_control.protocol.routes import RouteCatalog
    from elba_control.security.authorization import AuthorizationEvaluator, CapabilityGrant
    from elba_control.server import ControlServer
    from elba_control.status.clocks import REQUIRED_FRONTIER_KINDS

    state_root.mkdir(parents=True, exist_ok=False)
    import_records = {
        path.stem: load_json(path)
        for path in IMPORT_RECORDS.glob("*.json")
        if load_json(path).get("subject_id")
    }
    legacy_actual = import_records["latest-actual-state"]
    canon = import_records["february-canon-checkpoint"]
    subject = lambda kind, object_id, digest: _control_ref(
        f"urn:elba:{kind}:{object_id}", digest
    )
    frontiers = {
        "EXECUTION_ACTUAL": {
            "kind": "EXECUTION_ACTUAL",
            "value": str(world["migration"]["identities"]["checkpoint_id"]),
            "status": "IMMUTABLE_LEGACY_ACTUAL_READ_ONLY",
            "subject_ref": subject(
                "legacy-actual-state",
                "august-actual",
                legacy_actual["content_sha256"],
            ),
            "evidence_refs": [],
            "as_of": "2026-08-25T12:00:00Z",
            "reason_key": None,
        },
        "CANON": {
            "kind": "CANON",
            "value": "1891-02",
            "status": "IMMUTABLE_LOCAL_CANON_READ_ONLY",
            "subject_ref": subject(
                "canon-checkpoint", "1891-02", canon["content_sha256"]
            ),
            "evidence_refs": [],
            "as_of": "2026-08-25T12:00:00Z",
            "reason_key": None,
        },
        "EHS_RESEARCH": {
            "kind": "EHS_RESEARCH",
            "value": str(ehs["product_ref"]["object_id"]),
            "status": "NONOFFICIAL_PRODUCT_CANDIDATE",
            "subject_ref": subject(
                "ehs-product-candidate",
                str(ehs["product_ref"]["object_id"]),
                str(ehs["product_ref"]["sha256"]),
            ),
            "evidence_refs": [],
            "as_of": "2026-08-25T12:00:00Z",
            "reason_key": None,
        },
        "TRANCHE_REVIEW": {
            "kind": "TRANCHE_REVIEW",
            "value": None,
            "status": "UNKNOWN",
            "subject_ref": None,
            "evidence_refs": [],
            "as_of": "2026-08-25T12:00:00Z",
            "reason_key": "EXTERNAL_AUTHORITY_RECONCILIATION_REQUIRED",
        },
        "QUALIFICATION_BY_PROFILE": {
            "kind": "QUALIFICATION_BY_PROFILE",
            "value": None,
            "status": "NOT_AUTHORIZED_IN_CURRENT_ROUND",
            "subject_ref": None,
            "evidence_refs": [],
            "as_of": "2026-08-25T12:00:00Z",
            "reason_key": "EXTERNAL_AUTHORITY_RECONCILIATION_REQUIRED",
        },
        "PUBLICATION_PRODUCT": {
            "kind": "PUBLICATION_PRODUCT",
            "value": None,
            "status": "NOT_AUTHORIZED_IN_CURRENT_ROUND",
            "subject_ref": None,
            "evidence_refs": [],
            "as_of": "2026-08-25T12:00:00Z",
            "reason_key": "NO_PUBLICATION_DECISION",
        },
        "CONTROL_CENTER_DISPLAY": {
            "kind": "CONTROL_CENTER_DISPLAY",
            "value": "WP17_NONOFFICIAL_INTEGRATION",
            "status": "AVAILABLE",
            "subject_ref": subject(
                "nonofficial-checkpoint",
                "wp17-final",
                str(world["checkpoint"]["final_manifest_sha256"]),
            ),
            "evidence_refs": [],
            "as_of": "2026-08-25T12:00:00Z",
            "reason_key": None,
        },
        "CONTROL_PLANE_RUNTIME": {
            "kind": "CONTROL_PLANE_RUNTIME",
            "value": "3.0.0",
            "status": "AVAILABLE",
            "subject_ref": None,
            "evidence_refs": [],
            "as_of": "2026-08-25T12:00:00Z",
            "reason_key": None,
        },
    }
    projection = {
        "projection_version": "1.0.0",
        "services": {
            "project-status-aggregator": {
                "get-snapshot": {
                    "status": "READY",
                    "frontiers": frontiers,
                    "items": list(frontiers.values()),
                    "partial": False,
                    "integrity_summary": "CONTENT_BOUND_NONOFFICIAL_WP17_STATUS",
                },
                "get-lane-evidence": {
                    "status": "READY",
                    "frontiers": frontiers,
                    "items": list(frontiers.values()),
                    "partial": False,
                    "integrity_summary": "INDEPENDENT_FRONTIERS_NOT_MERGED",
                },
            },
            "world-read-service": {
                "get-world": {
                    "status": "READY",
                    "items": [
                        {
                            "world_id": world["migration"]["identities"]["world_id"],
                            "branch_id": world["migration"]["identities"]["branch_id"],
                            "lane": "DERIVED_NONOFFICIAL_MIGRATION",
                            "checkpoint_sha256": world["checkpoint"]["final_manifest_sha256"],
                            "actual_write": False,
                            "canon_write": False,
                        }
                    ],
                    "partial": False,
                    "integrity_summary": "NONOFFICIAL_WORLD_CANDIDATE",
                }
            },
            "branch-read-service": {
                "list-branches": {
                    "status": "READY",
                    "items": [
                        {"branch_id": value, "read_only": True}
                        for value in (
                            world["branches"]["source_actual_read_only"],
                            world["branches"]["nonofficial_uncertainty_branch"],
                            world["branches"]["counterfactual_branch"],
                            world["branches"]["intervention_branch"],
                        )
                    ],
                    "partial": False,
                    "integrity_summary": "DISTINCT_BRANCH_IDENTITIES",
                }
            },
            "governance-read-service": {
                "query-authorities": {
                    "status": "READY",
                    "items": [],
                    "partial": False,
                    "integrity_summary": "NO_EXTERNAL_AUTHORITY_INFERRED",
                }
            },
        },
    }
    projection_path = state_root / "projection-catalog.json"
    projection_path.write_text(
        json.dumps(projection, ensure_ascii=False, indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
        newline="\n",
    )
    configuration_path = state_root / "control-configuration.json"
    configuration = {
        "configuration_version": "1.0.0",
        "profile": "NONOFFICIAL_DEVELOPMENT",
        "projection_catalog": projection_path.relative_to(WORKSPACE_ROOT).as_posix(),
    }
    configuration_path.write_text(
        json.dumps(configuration, ensure_ascii=False, indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
        newline="\n",
    )
    catalog_path = WORKSPACE_ROOT / "contracts" / "v3" / "protocol" / "route-catalog.json"
    schema_path = WORKSPACE_ROOT / "contracts" / "v3" / "schema_catalog.json"
    catalog = RouteCatalog.load(catalog_path)
    command_types = tuple(
        sorted(str(entry.command_type) for entry in catalog.entries if entry.kind == "command")
    )
    query_count = sum(entry.kind == "query" for entry in catalog.entries)
    if len(catalog.entries) != 150 or query_count != 81 or len(command_types) != 69:
        raise AssertionError("Control route catalog is not the exact 81-query/69-command surface")
    hello = build_server_hello(
        schema_catalog_path=schema_path,
        route_catalog_path=catalog_path,
        capabilities=(entry.key for entry in catalog.entries),
    )
    control_configuration = ControlPlaneConfiguration.load(
        workspace_root=WORKSPACE_ROOT,
        state_root=state_root / "state",
        configuration_path=configuration_path,
    )
    requested_at = datetime.now(timezone.utc)
    envelope, signature_verifier = build_diagnostic_command(
        snapshot_id="PENDING",
        branch_id=str(world["migration"]["identities"]["branch_id"]),
        checkpoint_sha256=str(world["checkpoint"]["final_manifest_sha256"]),
        requested_at=requested_at,
    )
    diagnostic_action = envelope["requested_action"]
    diagnostic_principal = str(envelope["principal_ref"]["object_id"])
    diagnostic_subject = str(envelope["target_subject_ref"]["object_id"])
    diagnostic_branch = str(envelope["branch_ref"]["object_id"])
    diagnostic_grant = CapabilityGrant(
        grant_id="urn:elba:grant:wp17-diagnostics-only",
        principal_id=diagnostic_principal,
        capabilities=(diagnostic_action,),
        subject_ids=(diagnostic_subject,),
        lanes=("DIAGNOSTIC",),
        branches=(diagnostic_branch,),
        valid_from=requested_at - timedelta(hours=1),
        valid_until=requested_at + timedelta(hours=1),
        verification_receipt_ref=_ref(
            "authority-verification-receipt", "wp17-diagnostics-only"
        ),
    )
    composition = compose_control_plane(
        catalog,
        control_configuration,
        authorization=AuthorizationEvaluator((diagnostic_grant,)),
        command_signature_verifier=signature_verifier,
        ehs_query_port=EhsStoreQueryPort(
            ehs_store, projection_build_id="elba-control-wp17-live-ehs"
        ),
    )
    server = ControlServer(
        catalog,
        hello,
        queries=composition.queries,
        command_handlers=composition.command_handlers,
        audit_receipt_query=composition.audit_receipts.query,
    )
    bootstrap = {"snapshot_token": "BOOTSTRAP", "page": {"limit": 100}}
    status = server.handle(
        "GET", "/api/v3/query/project-status-aggregator/get-snapshot", bootstrap
    )
    snapshot_id = status["snapshot_id"]
    request = {"snapshot_token": snapshot_id, "page": {"limit": 100}}
    lane_evidence = server.handle(
        "GET", "/api/v3/query/project-status-aggregator/get-lane-evidence", request
    )
    world_projection = server.handle(
        "GET", "/api/v3/query/world-read-service/get-world", request
    )
    branch_projection = server.handle(
        "GET", "/api/v3/query/branch-read-service/list-branches", request
    )
    product_projection = server.handle(
        "GET", "/api/v3/query/ehs-query-service/query-products", request
    )
    governance_projection = server.handle(
        "GET", "/api/v3/query/governance-read-service/query-authorities", request
    )
    if set(lane_evidence["frontiers"]) != set(REQUIRED_FRONTIER_KINDS):
        raise AssertionError("Control Plane did not expose every independent frontier")
    if "current_month" in lane_evidence:
        raise AssertionError("independent clocks were collapsed into current_month")
    if product_projection.get("integrity_summary") != "WP14_CANONICAL_EHS_LEDGER":
        raise AssertionError("Control did not use the real typed WP14 EHS query gateway")
    products = product_projection.get("items")
    if not isinstance(products, list) or len(products) != 1:
        raise AssertionError("Control EHS query did not return the exact product candidate")
    product_item = products[0]
    if (
        product_item.get("product_id") != ehs["product_ref"]["object_id"]
        or product_item.get("publication_decision_ref") is not None
        or product_item.get("canon_relation_ref") is not None
    ):
        raise AssertionError("Control EHS product projection changed identity or authority state")
    for reference in product_projection.get("source_refs", []):
        typed_ref_document(reference)

    envelope, _ = build_diagnostic_command(
        snapshot_id=snapshot_id,
        branch_id=str(world["migration"]["identities"]["branch_id"]),
        checkpoint_sha256=str(world["checkpoint"]["final_manifest_sha256"]),
        requested_at=requested_at,
    )
    diagnostic = server.handle(
        "POST", "/api/v3/commands/diagnostics_bundle.export", envelope
    )
    denied_envelope, _ = build_diagnostic_command(
        snapshot_id=snapshot_id,
        branch_id=str(world["migration"]["identities"]["branch_id"]),
        checkpoint_sha256=str(world["checkpoint"]["final_manifest_sha256"]),
        requested_at=requested_at,
        command_suffix="diagnostic-denied-scope",
        target_subject_id="urn:elba:diagnostic:wp17-denied-scope",
    )
    denied_diagnostic = server.handle(
        "POST", "/api/v3/commands/diagnostics_bundle.export", denied_envelope
    )
    receipts = server.handle("GET", "/api/v3/audit/receipts", request)
    correlated = [
        item
        for item in receipts["items"]
        if item.get("correlation_id") == "urn:elba:correlation:wp17-diagnostic"
    ]
    denied_correlated = [
        item
        for item in receipts["items"]
        if item.get("correlation_id")
        == "urn:elba:correlation:wp17-diagnostic-denied-scope"
    ]
    if (
        diagnostic["status"] != "COMPLETED"
        or diagnostic["outcome"] != "NO_OP"
        or diagnostic["changed_destinations"]
    ):
        raise AssertionError("authorized diagnostic dry-run did not complete as a zero-write NO_OP")
    receipt_kinds = [item.get("kind") for item in correlated]
    if receipt_kinds != [
        "authorization.decision",
        "control.write-plan.validated",
        "command.completed",
    ]:
        raise AssertionError(
            "diagnostic command did not produce the exact authorization/validation/completion receipt chain"
        )
    allow_decision = correlated[0]["payload"]
    if allow_decision["decision"] != "ALLOW" or allow_decision["reason_key"] != "EFFECTIVE_CAPABILITY":
        raise AssertionError("diagnostic success was not bound to the exact effective capability")
    validation_payload = correlated[1]["payload"]
    completion_payload = correlated[2]["payload"]
    if (
        validation_payload.get("binding", {}).get("write_plan_hash")
        != diagnostic.get("write_plan_hash")
        or completion_payload.get("write_plan_hash")
        != diagnostic.get("write_plan_hash")
    ):
        raise AssertionError("diagnostic receipt chain changed the validated write-plan identity")
    denied_receipt_kinds = [item.get("kind") for item in denied_correlated]
    if (
        denied_diagnostic["status"] != "REJECTED"
        or denied_diagnostic["changed_destinations"]
        or denied_receipt_kinds != ["authorization.decision", "command.rejected"]
    ):
        raise AssertionError("out-of-scope diagnostic did not fail closed with an audit pair")
    rejection_reason = denied_correlated[-1]["payload"]["error"]["reason_key"]
    if (
        denied_diagnostic["error_code"] != "EW-AUTH-403-ACCESS_DENIED"
        or rejection_reason != "ACCESS_DENIED"
    ):
        raise AssertionError("out-of-scope diagnostic did not fail at authorization")

    result = {
        "status": "PASS_ALL_LANES_AND_AUDITED_DIAGNOSTIC",
        "frontier_kinds": sorted(lane_evidence["frontiers"]),
        "frontier_count": len(lane_evidence["frontiers"]),
        "frontiers_independent": True,
        "current_month_field_present": False,
        "world_lane": world_projection["items"][0]["lane"],
        "branch_ids": [item["branch_id"] for item in branch_projection["items"]],
        "route_count": len(catalog.entries),
        "query_route_count": query_count,
        "command_route_count": len(command_types),
        "ehs_product_status": product_item["product_status"],
        "ehs_query_integrity": product_projection["integrity_summary"],
        "ehs_query_source_refs_exact": True,
        "governance_authority_inferred": bool(governance_projection["items"]),
        "hosted_projection_binding": {
            "configuration_path": configuration_path.relative_to(WORKSPACE_ROOT).as_posix(),
            "configuration_sha256": sha256_file(configuration_path),
            "projection_path": projection_path.relative_to(WORKSPACE_ROOT).as_posix(),
            "projection_sha256": sha256_file(projection_path),
            "expected_world_id": world["migration"]["identities"]["world_id"],
            "expected_branch_id": world["migration"]["identities"]["branch_id"],
            "expected_checkpoint_sha256": world["checkpoint"]["final_manifest_sha256"],
            "expected_lane": "DERIVED_NONOFFICIAL_MIGRATION",
            "expected_ehs_product_id": ehs["product_ref"]["object_id"],
            "expected_ehs_product_sha256": ehs["product_ref"]["sha256"],
        },
        "diagnostic": {
            "command_id": "urn:elba:command:wp17-diagnostic",
            "dry_run": True,
            "status": diagnostic["status"],
            "outcome": diagnostic["outcome"],
            "error_code": diagnostic["error_code"],
            "reason_key": allow_decision["reason_key"],
            "changed_destinations": diagnostic["changed_destinations"],
            "correlated_receipt_count": len(correlated),
            "receipt_kinds": receipt_kinds,
            "signature_verified": True,
            "exact_capability_grant_applied": True,
            "audited": True,
        },
        "default_deny_probe": {
            "command_id": denied_envelope["command_id"],
            "dry_run": True,
            "status": denied_diagnostic["status"],
            "outcome": denied_diagnostic["outcome"],
            "error_code": denied_diagnostic["error_code"],
            "reason_key": rejection_reason,
            "changed_destinations": denied_diagnostic["changed_destinations"],
            "correlated_receipt_count": len(denied_correlated),
            "receipt_kinds": denied_receipt_kinds,
            "audited": True,
        },
        "official_execution_command_invoked": False,
        "actual_write": False,
        "canon_write": False,
        "qualification_grant": False,
        "publication": False,
    }
    result["semantic_sha256"] = canonical_sha256(result)
    return result


def exercise_legacy_adapter(migrated: Mapping[str, Any]) -> dict[str, Any]:
    """Bind HWS 3.5.0 artifacts and adapters without executing legacy HWS."""

    wheel_path, wheel_record = imported_file("hws-3.5-wheel")
    checkpoint_path, checkpoint_record = imported_file("latest-actual-checkpoint")
    Hws35KernelAdapter.verify_artifact(wheel_path, wheel_record["content_sha256"])
    legacy_checkpoint = load_json(checkpoint_path)
    migration_checkpoint_sha = migration_canonical_sha256(legacy_checkpoint)
    adapter_checkpoint_sha = canonical_sha256(legacy_checkpoint)
    development_projection = import_development_fixture(
        legacy_checkpoint, adapter_checkpoint_sha
    )
    identity = LegacyKernelIdentity(
        "3.5.0",
        wheel_record["content_sha256"],
        sha256_file(IMPORT_RECORDS / "hws-3.5-wheel.json"),
        qualification_inherited=False,
    )
    adapter = Hws35KernelAdapter(
        identity,
        lambda projection: {
            "projection_authority": projection["projection_authority"],
            "source_checkpoint_hash": projection["source_checkpoint_hash"],
            "transition": "IDENTITY_ADAPTER_CONFORMANCE_ONLY",
        },
    )
    adapter_result = adapter.invoke(
        {
            "projection_authority": "DERIVED_NONAUTHORITATIVE",
            "source_checkpoint_hash": checkpoint_record["content_sha256"],
        }
    )
    if migrated["parent"]["legacy_checkpoint_file_sha256"] != checkpoint_record["content_sha256"]:
        raise AssertionError("migration and HWS adapter bind different August checkpoints")
    return {
        "status": "PASS_HASH_BOUND_NONEXECUTING_ADAPTER",
        "hws_version": identity.version,
        "wheel_sha256": identity.artifact_sha256,
        "checkpoint_file_sha256": checkpoint_record["content_sha256"],
        "checkpoint_migration_canonical_sha256": migration_checkpoint_sha,
        "checkpoint_adapter_jcs_sha256": adapter_checkpoint_sha,
        "development_projection_sha256": development_projection.v3_checkpoint_sha256,
        "development_projection_lane": development_projection.lane,
        "adapter_result": adapter_result,
        "qualification_inherited": False,
        "legacy_kernel_executed": False,
        "simulation_performed": False,
    }


def build_identity_graph(
    imports: Mapping[str, Any],
    migrated: Mapping[str, Any],
    coverage: Mapping[str, Any],
    world: Mapping[str, Any],
    ehs: Mapping[str, Any],
    control: Mapping[str, Any] | None,
) -> dict[str, Any]:
    """Create the complete content-identity graph for the exercised chain."""

    nodes: dict[tuple[str, str, str], dict[str, Any]] = {}
    edges: set[tuple[str, str, str]] = set()

    def add_node(
        kind: str,
        object_id: str,
        digest: str,
        *,
        lane: str,
        status: str,
        revision: str | int | None = None,
    ) -> str:
        if len(digest) != 64:
            raise ValueError(f"identity graph digest is not SHA-256: {kind}:{object_id}")
        revision_id = "" if revision is None else str(revision)
        key = (kind, object_id, revision_id)
        value = {
            "kind": kind,
            "id": object_id,
            "sha256": digest,
            "lane": lane,
            "status": status,
        }
        if revision is not None:
            value["revision"] = revision_id
        prior = nodes.get(key)
        if prior is not None and prior != value:
            raise ValueError(f"identity graph collision: {key}")
        nodes[key] = value
        suffix = "" if revision is None else f"@{revision_id}"
        return f"{kind}:{object_id}{suffix}"

    def edge(source: str, target: str, relation: str) -> None:
        edges.add((source, target, relation))

    import_ids: dict[str, str] = {}
    for record in imports["records"]:
        node_id = add_node(
            "imported-dependency",
            record["subject_id"],
            record["content_sha256"],
            lane="IMMUTABLE_LEGACY_INPUT",
            status="VERIFIED_READ_ONLY",
        )
        import_ids[record["subject_id"]] = node_id
    migration_id = add_node(
        "migration",
        migrated["identities"]["migration_id"],
        migrated["content_identity"],
        lane="DERIVED_NONOFFICIAL_MIGRATION",
        status="CANDIDATE",
    )
    for subject_id in ("latest-actual-state", "latest-actual-checkpoint", "europe1890-capability"):
        edge(import_ids[subject_id], migration_id, "INPUT_TO")
    world_id = add_node(
        "world",
        migrated["identities"]["world_id"],
        world["content_sha256"],
        lane="DERIVED_NONOFFICIAL_MIGRATION",
        status="INTEGRATION_CANDIDATE",
    )
    baseline_id = add_node(
        "baseline",
        migrated["identities"]["baseline_id"],
        migrated["parent"]["capability_pack_sha256"],
        lane="DERIVED_NONOFFICIAL_MIGRATION",
        status="HASH_BOUND",
    )
    branch_id = add_node(
        "branch",
        migrated["identities"]["branch_id"],
        canonical_sha256(migrated["identities"]),
        lane="DERIVED_NONOFFICIAL_MIGRATION",
        status="CANDIDATE",
    )
    for target, relation in ((world_id, "CREATES"), (baseline_id, "BINDS"), (branch_id, "CREATES")):
        edge(migration_id, target, relation)
    for entity in migrated["entities"]:
        entity_node = add_node(
            "entity",
            entity["entity_id"],
            canonical_sha256(entity),
            lane="DERIVED_NONOFFICIAL_MIGRATION",
            status=entity["lifecycle_status"],
        )
        edge(migration_id, entity_node, "MIGRATES_ENTITY")
    for episode in migrated["agency_episodes"]:
        episode_node = add_node(
            "agency-episode",
            episode["episode_id"],
            canonical_sha256(episode),
            lane="DERIVED_NONOFFICIAL_MIGRATION",
            status=episode["episode_status"],
        )
        edge(migration_id, episode_node, "MIGRATES_AGENCY_EPISODE")
    for domain, digest in coverage["domain_file_sha256"].items():
        coverage_node = add_node(
            "coverage-domain",
            domain,
            digest,
            lane="CAPABILITY_RESOURCE",
            status="BOUNDARY_VALIDATED",
        )
        edge(coverage_node, world_id, "BOUNDS_CAUSAL_DOMAIN")

    intermediate = add_node(
        "checkpoint",
        "wp17-intermediate",
        world["checkpoint"]["intermediate_manifest_sha256"],
        lane="BENCHMARK",
        status="COMMITTED_NONOFFICIAL",
    )
    final = add_node(
        "checkpoint",
        "wp17-final",
        world["checkpoint"]["final_manifest_sha256"],
        lane="BENCHMARK",
        status="COMMITTED_NONOFFICIAL",
    )
    trace = add_node(
        "world-trace",
        world["observation_boundary"]["trace_id"],
        world["observation_boundary"]["trace_sha256"],
        lane="WORLD_TRACE",
        status="COMMITTED",
    )
    source = add_node(
        "generated-source",
        world["observation_boundary"]["source_id"],
        world["observation_boundary"]["source_content_sha256"],
        lane="SOURCE",
        status="EXTANT",
    )
    observation = add_node(
        "observation",
        world["observation_boundary"]["observation_id"],
        world["observation_boundary"]["observation_sha256"],
        lane="OBSERVATION",
        status="ORDINARY_OBSERVATION",
    )
    edge(branch_id, intermediate, "CHECKPOINTS")
    edge(intermediate, final, "RESUMES_TO")
    edge(final, trace, "EMITS")
    edge(trace, source, "MATERIALIZES_AS")
    edge(source, observation, "OBSERVED_AS")

    ehs_nodes: dict[str, str] = {}
    for name in (
        "evidence_ref",
        "claim_v1_ref",
        "claim_v2_ref",
        "explanation_ref",
        "revision_ref",
        "product_ref",
    ):
        ref = ehs[name]
        ehs_nodes[name] = add_node(
            ref["kind"],
            ref["object_id"],
            ref["sha256"],
            lane="HISTORIOGRAPHY",
            status="NONOFFICIAL_CANDIDATE",
            revision=ref["revision"],
        )
    edge(observation, ehs_nodes["evidence_ref"], "ADMITTED_AND_BOUND_AS")
    edge(ehs_nodes["evidence_ref"], ehs_nodes["claim_v1_ref"], "SUPPORTS")
    edge(ehs_nodes["claim_v1_ref"], ehs_nodes["claim_v2_ref"], "REVISED_TO")
    edge(ehs_nodes["claim_v2_ref"], ehs_nodes["explanation_ref"], "EXPLAINED_BY")
    edge(ehs_nodes["claim_v1_ref"], ehs_nodes["revision_ref"], "REVISION_RECORDED_BY")
    edge(ehs_nodes["claim_v2_ref"], ehs_nodes["product_ref"], "INCLUDED_IN")
    edge(ehs_nodes["revision_ref"], ehs_nodes["product_ref"], "BINDS_DEPENDENCY")
    if control is not None:
        command = add_node(
            "control-command",
            control["diagnostic"]["command_id"],
            canonical_sha256(
                {
                    "command_id": control["diagnostic"]["command_id"],
                    "dry_run": True,
                    "status": control["diagnostic"]["status"],
                    "reason_key": control["diagnostic"]["reason_key"],
                }
            ),
            lane="DIAGNOSTIC",
            status="COMPLETED_AUDITED_DIAGNOSTIC_NO_OP",
        )
        edge(final, command, "INSPECTED_BY")
        edge(ehs_nodes["product_ref"], command, "INSPECTED_BY")
        denied_command = add_node(
            "control-command",
            control["default_deny_probe"]["command_id"],
            canonical_sha256(control["default_deny_probe"]),
            lane="DIAGNOSTIC",
            status="REJECTED_AUDITED_OUT_OF_SCOPE",
        )
        edge(final, denied_command, "DEFAULT_DENY_PROBED_BY")

    graph = {
        "schema": "ELBA-V3-WP17-IDENTITY-GRAPH-1",
        "nodes": sorted(
            nodes.values(),
            key=lambda item: (item["kind"], item["id"], item.get("revision", "")),
        ),
        "edges": [
            {"from": source_id, "to": target_id, "relation": relation}
            for source_id, target_id, relation in sorted(edges)
        ],
        "node_count": len(nodes),
        "edge_count": len(edges),
        "authority_effect": "NONE",
    }
    graph["graph_sha256"] = canonical_sha256(graph)
    return graph


def _write_candidate(path: Path, migrated: Mapping[str, Any]) -> str:
    payload = json.dumps(migrated, ensure_ascii=False, indent=2, sort_keys=True) + "\n"
    path.write_text(payload, encoding="utf-8", newline="\n")
    return sha256_file(path)


def run_integrated_scenario(output_root: Path) -> dict[str, Any]:
    """Run two content-identical scenarios plus one authority-safe Control inspection."""

    output_root = output_root.resolve()
    output_root.mkdir(parents=True, exist_ok=False)
    imports = verify_import_catalog()
    migrated = migrate(DEFAULT_PLAN)
    repeated_migration = migrate(DEFAULT_PLAN)
    if canonical_sha256(migrated) != canonical_sha256(repeated_migration):
        raise AssertionError("August migration payload is not deterministic on repeat")
    candidate_file_sha = _write_candidate(
        output_root / "world-v3-derived-nonofficial-candidate.json", migrated
    )
    legacy_adapter = exercise_legacy_adapter(migrated)
    manifests, coverage = load_global_coverage()

    first_world, first_evidence_input = run_world_scenario(
        migrated, manifests, output_root / "first"
    )
    first_ehs, first_ehs_store = run_ehs_scenario(first_evidence_input)
    control = run_control_scenario(
        first_world, first_ehs, first_ehs_store, output_root / "control"
    )
    first_graph = build_identity_graph(
        imports, migrated, coverage, first_world, first_ehs, control
    )

    second_world, second_evidence_input = run_world_scenario(
        migrated, manifests, output_root / "repeat"
    )
    second_ehs, _ = run_ehs_scenario(second_evidence_input)
    second_graph = build_identity_graph(
        imports, migrated, coverage, second_world, second_ehs, control
    )
    comparisons = {
        "migration_content_identity_equal": migrated["content_identity"]
        == repeated_migration["content_identity"],
        "migration_payload_sha256_equal": canonical_sha256(migrated)
        == canonical_sha256(repeated_migration),
        "world_content_sha256_equal": first_world["content_sha256"]
        == second_world["content_sha256"],
        "final_checkpoint_sha256_equal": first_world["checkpoint"]["final_manifest_sha256"]
        == second_world["checkpoint"]["final_manifest_sha256"],
        "trace_sha256_equal": first_world["observation_boundary"]["trace_sha256"]
        == second_world["observation_boundary"]["trace_sha256"],
        "observation_sha256_equal": first_world["observation_boundary"]["observation_sha256"]
        == second_world["observation_boundary"]["observation_sha256"],
        "ehs_product_candidate_sha256_equal": first_ehs["product_ref"]["sha256"]
        == second_ehs["product_ref"]["sha256"],
        "identity_graph_sha256_equal": first_graph["graph_sha256"]
        == second_graph["graph_sha256"],
    }
    if not all(comparisons.values()):
        raise AssertionError(f"deterministic repeat mismatch: {comparisons}")
    deterministic_surface = {
        "migration_content_identity": migrated["content_identity"],
        "world_content_sha256": first_world["content_sha256"],
        "final_checkpoint_sha256": first_world["checkpoint"]["final_manifest_sha256"],
        "trace_sha256": first_world["observation_boundary"]["trace_sha256"],
        "observation_sha256": first_world["observation_boundary"]["observation_sha256"],
        "ehs_product_candidate_sha256": first_ehs["product_ref"]["sha256"],
        "identity_graph_sha256": first_graph["graph_sha256"],
    }
    deterministic_surface["surface_sha256"] = canonical_sha256(deterministic_surface)
    return {
        "imports": imports,
        "legacy_adapter": legacy_adapter,
        "migration_candidate": {
            "file_sha256": candidate_file_sha,
            "content_identity": migrated["content_identity"],
            "status": migrated["status"],
            "official": migrated["official"],
        },
        "coverage": coverage,
        "world": first_world,
        "ehs": first_ehs,
        "control": control,
        "identity_graph": first_graph,
        "determinism": {
            "status": "PASS_HASH_IDENTICAL_ON_REPEAT",
            "comparisons": comparisons,
            "surface": deterministic_surface,
        },
    }
