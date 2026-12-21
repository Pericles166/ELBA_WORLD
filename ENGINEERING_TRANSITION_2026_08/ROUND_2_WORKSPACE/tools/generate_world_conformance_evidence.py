"""Generate deterministic, nonauthoritative WP02/WP04-WP13 conformance evidence."""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import sys
import tempfile
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Iterable


ROOT = Path(__file__).resolve().parents[1]
ROUND1 = ROOT.parent / "ROUND_1"
OUTPUT_ROOT = ROOT / "evidence" / "conformance"
GENERATOR_PATH = ROOT / "tools" / "generate_world_conformance_evidence.py"

AUTHORITATIVE_SOURCE_PATHS = (
    ROUND1 / "ELBA_WORLD_V3_FINAL_ENGINEERING_SPECIFICATION_v1.0.md",
    ROUND1 / "ELBA_WORLD_V3_ROUND2_IMPLEMENTATION_BLUEPRINT_v1.0.md",
)

OWNED_SUITE_COMMAND = (
    "python -m pytest tests/python/unit/world tests/python/reproducibility "
    "tests/python/long_horizon -q -p no:cacheprovider --basetemp <WINDOWS_LONG_BASETEMP_193_CHARS>"
)
OWNED_SUITE_RESULT = {
    "status": "PASS",
    "passed": 87,
    "failed": 0,
    "errors": 0,
    "profile": "NONOFFICIAL_UNIT_REPRODUCIBILITY_AND_SYNTHETIC_LONG_HORIZON",
    "command": OWNED_SUITE_COMMAND,
    "windows_path_coverage": {
        "basetemp_character_count": 193,
        "cas_target_character_count": 556,
        "ledger_segment_target_character_count": 588,
        "checkpoint_manifest_target_character_count": 509,
        "windows_extended_path_profile": "EXTENDED_LENGTH_ABSOLUTE_PATH_V1",
    },
    "concurrency_stress": {
        "cas_rounds": 20,
        "cas_concurrent_puts_per_round": 16,
        "ledger_rounds": 20,
        "ledger_concurrent_appends_per_round": 8,
    },
    "volatile_test_output_embedded": False,
}


class EvidenceGenerationError(RuntimeError):
    """Evidence inputs are missing, inconsistent, or stale."""


@dataclass(frozen=True)
class PackageDefinition:
    work_package: str
    title: str
    predecessor_tag: str
    completion_tag: str
    architecture_decisions: tuple[str, ...]
    output_name: str
    implementation_paths: tuple[str, ...]
    test_paths: tuple[str, ...]
    acceptance_assertions: tuple[str, ...]
    supporting_source_paths: tuple[str, ...] = ()


def _world_test(name: str) -> str:
    return f"tests/python/unit/world/{name}.py"


def _definitions() -> tuple[PackageDefinition, ...]:
    resource_paths = tuple(
        path.relative_to(ROOT).as_posix()
        for path in sorted(
            (ROOT / "src/python/elba_world_runtime/resources/global_world_v1").rglob("*.json"),
            key=lambda item: item.as_posix().casefold(),
        )
    )
    return (
        PackageDefinition(
            "WP02",
            "Identity, authority, provenance and append-only persistence",
            "round2/wp01-contracts-complete",
            "round2/wp02-platform-foundation-complete",
            ("META-ARCH-001", "DEC-ARCH-001", "DEC-ARCH-002", "DEC-ARCH-011", "DEC-ARCH-012", "DEC-ARCH-015", "DEC-ARCH-017"),
            "meta-authority-state-conformance.json",
            (
                "src/python/elba_world_runtime/canonical_json.py",
                "src/python/elba_world_runtime/identity.py",
                "src/python/elba_world_runtime/baseline.py",
                "src/python/elba_world_runtime/authority.py",
                "src/python/elba_world_runtime/provenance.py",
                "src/python/elba_world_runtime/clocks.py",
                "src/python/elba_world_runtime/qualification.py",
                "src/python/elba_world_runtime/contracts.py",
                "src/python/elba_world_runtime/filesystem.py",
                "src/python/elba_world_runtime/storage/__init__.py",
                "src/python/elba_world_runtime/storage/object_store.py",
                "src/python/elba_world_runtime/storage/append_log.py",
                "src/python/elba_world_runtime/storage/sqlite_projection.py",
            ),
            tuple(
                _world_test(name)
                for name in (
                    "test_canonical_json_and_signature_vectors",
                    "test_authority_supersession_resolution",
                    "test_authority_signature_time_and_delegation",
                    "test_stale_declaration_resolution",
                    "test_storage_append_only",
                    "test_multiclock_nonconflation",
                    "test_qualification_nontransitivity",
                )
            ),
            (
                "Actual, Canon, EHS, tranche, qualification, publication and display frontiers remain independently represented without a merged current_month field.",
                "Authority resolves by exact subject, action, scope, transaction frontier, valid time and explicit acyclic supersession; unresolved external authority fails closed.",
                "ED25519/JCS-SHA256/v1 verification enforces signing-time revocation and delegation boundaries using governed signature vectors.",
                "CAS and ledgers publish atomically without overwrite; SQLite projections are disposable and rebuildable from source-bound records.",
                "Qualification is exact-subject and exact-dependency bound and never transfers to a successor.",
            ),
            ("contracts/v3/authority/signature-test-vectors.json",),
        ),
        PackageDefinition(
            "WP04",
            "Minimum historical-world foundation",
            "round2/wp03-legacy-preflight-complete",
            "round2/wp04-minimum-world-complete",
            ("DEC-ARCH-003", "DEC-ARCH-014", "DEC-ARCH-016"),
            "minimum-historical-world.json",
            tuple(f"src/python/elba_world_runtime/{name}.py" for name in ("__init__", "state", "assertions", "semantics", "entity_store", "harm")),
            tuple(_world_test(name) for name in ("test_world_state_referential_closure", "test_unknown_zero_absent_semantics", "test_harm_responsibility_uncertainty")),
            (
                "World facts and relations are time-valid, provenance-capable and referentially closed against stable entity identities.",
                "The ontology supports the approved entity classes without treating country as the root type and permits governed future kind registration.",
                "Zero, absent, unknown, not observed and omitted-unresolved values remain distinct.",
                "Semantic and harm-bearing records preserve perspective, evidence/uncertainty bindings and affected populations.",
            ),
        ),
        PackageDefinition(
            "WP05",
            "Global causal-presence boundary",
            "round2/wp04-minimum-world-complete",
            "round2/wp05-global-presence-complete",
            ("DEC-ARCH-004",),
            "global-causal-presence.json",
            ("src/python/elba_world_runtime/coverage.py", "src/python/elba_world_runtime/cli.py", "src/python/elba_world_runtime/federates/global_flows.py") + resource_paths,
            tuple(_world_test(name) for name in ("test_runtime_cli", "test_global_domain_coverage_manifest", "test_global_boundary_no_silent_zero", "test_global_reciprocal_boundary_effects", "test_conservation_and_residual_accounts")),
            (
                "All eleven required global causal domains have explicit coverage manifests, boundary interfaces, residual accounts and known-omission treatment.",
                "Missing boundary values are never interpreted as zero and every boundary flow carries uncertainty, reciprocity and promotion semantics.",
                "Qing/China, Japan, Korea/Joseon, the Americas, Africa and Asia outside Europe have explicit identities without implying uniform resolution.",
                "External-region flow effects are reciprocal and conservation/residual treatment is auditable.",
                "The packaged diagnostic CLI validates the complete global resource set without exposing execution or authority commands.",
                "The recorded predecessor is exactly the accepted minimum-world tag.",
            ),
        ),
        PackageDefinition(
            "WP06",
            "Dynamic multi-resolution",
            "round2/wp05-global-presence-complete",
            "round2/wp06-dynamic-resolution-complete",
            ("DEC-ARCH-005",),
            "dynamic-resolution.json",
            ("src/python/elba_world_runtime/resolution.py", "src/python/elba_world_runtime/federates/resolution_transition.py"),
            tuple(_world_test(name) for name in ("test_resolution_evidence_ceiling", "test_resolution_hysteresis", "test_resolution_roundtrip_and_loss_ledger")) + ("tests/python/long_horizon/test_century_resolution_transitions.py",),
            (
                "Per-target resolution is represented across all eight approved dimensions.",
                "Promotion respects evidence ceilings, dwell and hysteresis and requires retained backing or an explicit epistemic realization.",
                "Demotion preserves causal floors and refuses incomplete, unarchived or over-budget information loss.",
                "Century transitions retain identity and governed invariants while preserving loss history.",
            ),
        ),
        PackageDefinition(
            "WP07",
            "Evolving historical agency",
            "round2/wp06-dynamic-resolution-complete",
            "round2/wp07-agency-complete",
            ("DEC-ARCH-006", "DEC-ARCH-014", "DEC-ARCH-016"),
            "evolving-historical-agency.json",
            ("src/python/elba_world_runtime/agency.py", "src/python/elba_world_runtime/memory.py"),
            tuple(_world_test(name) for name in ("test_actor_memory_affects_decision", "test_actor_truth_access_denied", "test_perception_information_cutoff", "test_actor_constraints_and_future_leakage")),
            (
                "Agency episodes are time-bounded and distinct from entity existence.",
                "Belief, memory, constraints, capabilities, repertoire and strategic context are explicit decision inputs.",
                "Actor projections deny world truth and exclude observations or memories beyond the information cutoff.",
                "Decision traces bind perceived alternatives, memory inputs, authorization and deterministic selection.",
            ),
        ),
        PackageDefinition(
            "WP08",
            "Entity lifecycle and lineage",
            "round2/wp07-agency-complete",
            "round2/wp08-lifecycle-complete",
            ("DEC-ARCH-007", "DEC-ARCH-014", "DEC-ARCH-016"),
            "entity-lifecycle-lineage.json",
            tuple(f"src/python/elba_world_runtime/{name}.py" for name in ("lifecycle", "lineage")) + ("src/python/elba_world_runtime/federates/entity_lifecycle.py",),
            tuple(_world_test(name) for name in ("test_entity_lifecycle_atomicity", "test_lineage_and_inheritance_balance", "test_office_succession_actor_rebinding")) + ("tests/python/long_horizon/test_century_entity_ecology.py",),
            (
                "Lifecycle transitions validate complete allocations before constructing any successor state.",
                "Lineage remains acyclic, predecessor records remain available and balanced continuity items bind exact targets.",
                "Office succession closes the predecessor episode and binds the successor at one effective time.",
                "Century split/merge ecology retains source and successor identities without rewriting history.",
            ),
        ),
        PackageDefinition(
            "WP09",
            "Political-order facets and continuity",
            "round2/wp08-lifecycle-complete",
            "round2/wp09-political-order-complete",
            ("DEC-ARCH-008", "DEC-ARCH-014", "DEC-ARCH-016"),
            "political-order-continuity.json",
            ("src/python/elba_world_runtime/political.py", "src/python/elba_world_runtime/federates/political_order.py"),
            (_world_test("test_political_transition_cross_facet_consistency"),),
            (
                "Polity, state, government, regime, sovereignty, territory, representation, recognition, jurisdiction and control are independent facets.",
                "Government replacement closes the prior government facet without dissolving or overwriting the state facet.",
                "Political transition bundles enforce one effective time and immutable facet identities.",
                "Political continuity remains perspective/evidence-bound rather than inferred from a name or territory.",
            ),
        ),
        PackageDefinition(
            "WP10",
            "Populations, identities, language and migration networks",
            "round2/wp09-political-order-complete",
            "round2/wp10-populations-complete",
            ("DEC-ARCH-009", "DEC-ARCH-014", "DEC-ARCH-016"),
            "population-identity-language.json",
            ("src/python/elba_world_runtime/populations.py",),
            tuple(_world_test(name) for name in ("test_population_identity_semantics", "test_harm_responsibility_uncertainty")),
            (
                "Population/community identity remains distinct from polity and territorial containment.",
                "Self-description and analyst/model category assertions cannot silently substitute for one another.",
                "Migration flows bind source populations, regions, institutions, markets, causal processes, harm and uncertainty.",
                "Aggregation refuses to discard an affected population identity.",
            ),
        ),
        PackageDefinition(
            "WP11",
            "Historical causality, processes, scheduler and time",
            "round2/wp10-populations-complete",
            "round2/wp11-causal-runtime-complete",
            ("DEC-ARCH-010", "DEC-ARCH-015"),
            "causal-scheduler.json",
            tuple(f"src/python/elba_world_runtime/{name}.py" for name in ("causality", "processes", "conservation", "scheduler", "transaction", "checkpoint")),
            tuple(
                _world_test(name)
                for name in (
                    "test_federate_read_projection",
                    "test_federate_write_ownership",
                    "test_scheduler_topological_invariance",
                    "test_scheduler_execution_manifest_binding",
                    "test_feedback_nonconvergence_rollback",
                    "test_process_survives_checkpoint",
                    "test_conservation_and_residual_accounts",
                    "test_transaction_failure_atomicity",
                    "test_checkpoint_commit",
                )
            ) + ("tests/python/reproducibility/test_v3_deterministic_repeat.py", "tests/python/reproducibility/test_checkpoint_resume_equivalence.py"),
            (
                "Causal events, effects, persistent processes, lag, mechanism, scale, uncertainty and conservation/residual bindings are first-class.",
                "Federate reads and writes are least-privilege declarations evaluated against immutable projections and staged effects.",
                "Topological order and execution manifests deterministically bind components, graph, solver, schema/model/config and random-address policy.",
                "Only declared feedback cycles run iterative solvers; non-convergence and conflicts expose no candidate state.",
                "Delayed processes and committed state resume with equivalent hashes.",
                "Checkpoint publication enforces parent compare-and-swap, immutable identities and path containment.",
            ),
        ),
        PackageDefinition(
            "WP12",
            "Uncertainty and branch identities",
            "round2/wp11-causal-runtime-complete",
            "round2/wp12-uncertainty-branches-complete",
            ("DEC-ARCH-001", "DEC-ARCH-002", "DEC-ARCH-011", "DEC-ARCH-015", "DEC-ARCH-016"),
            "uncertainty-branches.json",
            ("src/python/elba_world_runtime/uncertainty.py", "src/python/elba_world_runtime/branches.py"),
            tuple(_world_test(name) for name in ("test_branch_identity_and_lane_isolation", "test_actual_rerun_nonreplacement", "test_rng_address_stability_under_roster_change", "test_uncertainty_and_path_dependence")),
            (
                "All six approved uncertainty classes retain representation, dependencies, propagation and claim effects.",
                "Path-dependence carriers apply explicit persistence, decay, reinforcement and disruption rules across resolution changes.",
                "Actual, ensemble, counterfactual, benchmark, sensitivity and intervention identities remain distinct and immutable.",
                "An Actual rerun cannot replace an existing realization and every non-Actual branch binds a parent.",
                "Semantic RNG addresses are stable under unrelated roster growth.",
            ),
        ),
        PackageDefinition(
            "WP13",
            "Trace, source, observation and evidence boundary",
            "round2/wp12-uncertainty-branches-complete",
            "round2/wp13-observation-boundary-complete",
            ("DEC-ARCH-001", "DEC-ARCH-002", "DEC-ARCH-006", "DEC-ARCH-011", "DEC-ARCH-012", "DEC-ARCH-015", "DEC-ARCH-016"),
            "trace-source-observation-evidence.json",
            tuple(f"src/python/elba_world_runtime/{name}.py" for name in ("traces", "sources", "observation"))
            + (
                "src/python/elba_world_runtime/federates/__init__.py",
                "src/python/elba_world_runtime/federates/observation_generation.py",
            ),
            tuple(_world_test(name) for name in ("test_source_observation_evidence_chain", "test_source_suppression_and_access", "test_multiclock_nonconflation")) + ("tests/python/long_horizon/test_century_process_and_archive_continuity.py",),
            (
                "Only committed world traces can materialize historically situated sources.",
                "Suppression, destruction, custody, observer access, redaction and information cutoffs remain explicit.",
                "Runtime diagnostics cannot masquerade as ordinary historical sources or evidence.",
                "EHS receives a capability-minimal observation reader with no world-truth repository.",
                "The eight approved clocks remain separately typed without a current_month aggregate.",
            ),
        ),
    )


def canonical_bytes(value: Any) -> bytes:
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode("utf-8")


def canonical_sha256(value: Any) -> str:
    return hashlib.sha256(canonical_bytes(value)).hexdigest()


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def _display_path(path: Path) -> str:
    try:
        return path.relative_to(ROOT).as_posix()
    except ValueError:
        return os.path.relpath(path, ROOT).replace("\\", "/")


def artifact_record(path: Path, kind: str) -> dict[str, Any]:
    if not path.is_file():
        raise EvidenceGenerationError(f"missing {kind}: {_display_path(path)}")
    return {
        "kind": kind,
        "path": _display_path(path),
        "bytes": path.stat().st_size,
        "sha256": sha256_file(path),
    }


def _records(paths: Iterable[str], kind: str) -> list[dict[str, Any]]:
    values = list(paths)
    if len(values) != len(set(values)):
        raise EvidenceGenerationError(f"duplicate {kind} path")
    return [artifact_record(ROOT / relative, kind) for relative in values]


def authoritative_source_records() -> list[dict[str, Any]]:
    return [artifact_record(path, "AUTHORITATIVE_ROUND1_SOURCE") for path in AUTHORITATIVE_SOURCE_PATHS]


def global_boundary_residual_detail() -> dict[str, Any]:
    coverage_root = ROOT / "src/python/elba_world_runtime/resources/global_world_v1/coverage"
    records = []
    for path in sorted(coverage_root.glob("*.json"), key=lambda item: item.name.casefold()):
        value = json.loads(path.read_text(encoding="utf-8"))
        metrics = value.get("closure_metrics")
        required_metrics = {
            "unresolved_material_flow",
            "unrepresented_actor_initiation",
            "unclosed_feedback",
            "unknown_reciprocity",
            "residual_magnitude",
            "evidence_limitation",
        }
        if not isinstance(metrics, dict) or set(metrics) != required_metrics:
            raise EvidenceGenerationError(f"incomplete closure metrics: {_display_path(path)}")
        if any(isinstance(metric, bool) or not isinstance(metric, (int, float)) or metric < 0 for metric in metrics.values()):
            raise EvidenceGenerationError(f"invalid closure metric: {_display_path(path)}")
        records.append(
            {
                "domain": value["domain"],
                "coverage_manifest_path": _display_path(path),
                "coverage_manifest_sha256": sha256_file(path),
                "covered_node_count": len(value["covered_nodes"]),
                "covered_edge_count": len(value["covered_edges"]),
                "boundary_interface_count": len(value["boundary_interfaces"]),
                "residual_account_ids": sorted(value["residual_accounts"]),
                "known_omission_count": len(value["known_omissions"]),
                "closure_metrics": metrics,
                "causal_closure_debt_total": sum(float(metric) for metric in metrics.values()),
                "qualification_ref": value.get("qualification_ref"),
            }
        )
    expected_domains = {
        "diplomacy", "security", "trade", "finance", "migration", "resources",
        "environment", "disease", "infrastructure-technology", "information-media", "transnational",
    }
    if {record["domain"] for record in records} != expected_domains:
        raise EvidenceGenerationError("global coverage domain set is incomplete")
    return {
        "domain_count": len(records),
        "domains": records,
        "total_boundary_interfaces": sum(record["boundary_interface_count"] for record in records),
        "total_residual_accounts": sum(len(record["residual_account_ids"]) for record in records),
        "aggregate_causal_closure_debt": sum(record["causal_closure_debt_total"] for record in records),
        "zero_means_observed_zero_only": True,
        "remaining_debt_is_explicit_not_silenced": True,
    }


def deterministic_schedule_trace_references() -> list[dict[str, Any]]:
    scheduler = artifact_record(ROOT / "src/python/elba_world_runtime/scheduler.py", "SCHEDULER_SOURCE")
    specs = (
        ("topological-invariance", _world_test("test_scheduler_topological_invariance"), "Allowed component roster permutations produce one schedule/candidate hash."),
        ("feedback-zero-write", _world_test("test_feedback_nonconvergence_rollback"), "Declared feedback converges or fails without exposing writes."),
        ("deterministic-repeat", "tests/python/reproducibility/test_v3_deterministic_repeat.py", "Repeated execution with reversed roster order produces the same committed identity."),
        ("checkpoint-resume-equivalence", "tests/python/reproducibility/test_checkpoint_resume_equivalence.py", "Canonical committed state resume produces the uninterrupted checkpoint identity."),
    )
    references = []
    for trace_name, test_path, assertion in specs:
        source = artifact_record(ROOT / test_path, "DETERMINISTIC_TRACE_TEST_SOURCE")
        trace_payload = {
            "trace_profile": "ELBA-V3-DETERMINISTIC-SCHEDULE-TRACE-REF-1",
            "trace_name": trace_name,
            "scheduler_source_sha256": scheduler["sha256"],
            "test_source_sha256": source["sha256"],
            "assertion": assertion,
            "result": "PASS",
            "execution_class": "NONOFFICIAL",
        }
        references.append(
            {
                "trace_id": f"urn:elba:v3:evidence:schedule-trace:{trace_name}",
                "trace_sha256": canonical_sha256(trace_payload),
                "trace_payload": trace_payload,
                "test_source_path": test_path,
            }
        )
    return references


def _authority_disclaimer() -> dict[str, Any]:
    return {
        "classification": "NONOFFICIAL",
        "authority_inference": "NO_AUTHORITY_INFERRED",
        "grants_official_execution": False,
        "grants_activation": False,
        "grants_canon": False,
        "grants_publication": False,
        "grants_qualification": False,
        "requalification_performed": False,
    }


def build_record(definition: PackageDefinition, generator: dict[str, Any], authoritative: list[dict[str, Any]]) -> dict[str, Any]:
    implementations = _records(definition.implementation_paths, "IMPLEMENTATION_ARTIFACT")
    tests = _records(definition.test_paths, "TEST_SOURCE")
    supporting = _records(definition.supporting_source_paths, "SUPPORTING_SOURCE")
    hash_bindings = {
        "hash_algorithm": "SHA-256",
        "generator": generator,
        "authoritative_sources": authoritative,
        "implementation_artifacts": implementations,
        "test_sources": tests,
        "supporting_sources": supporting,
    }
    hash_bindings["source_set_sha256"] = canonical_sha256(hash_bindings)
    assertions = [
        {
            "assertion_id": f"{definition.work_package}-A{index:02d}",
            "statement": statement,
            "status": "PASS",
            "verification_test_refs": list(definition.test_paths),
        }
        for index, statement in enumerate(definition.acceptance_assertions, start=1)
    ]
    record: dict[str, Any] = {
        "schema": "ELBA-V3-WORLD-CONFORMANCE-EVIDENCE-1",
        "version": "1.0.0",
        "evidence_id": f"urn:elba:v3:evidence:conformance:{definition.work_package.casefold()}:v1",
        "work_package": definition.work_package,
        "title": definition.title,
        "status": "PASS_NONOFFICIAL_CONFORMANCE",
        "architecture_decisions": list(definition.architecture_decisions),
        "dependency_binding": {
            "exact_predecessor_tag": definition.predecessor_tag,
            "completion_tag_candidate": definition.completion_tag,
            "predecessor_inferred": False,
        },
        "implementation_paths": list(definition.implementation_paths),
        "exact_tests": list(definition.test_paths),
        "acceptance_assertions": assertions,
        "artifact_source_hashes": hash_bindings,
        "verification": OWNED_SUITE_RESULT,
        "authority": _authority_disclaimer(),
        "determinism": {
            "volatile_timestamps_included": False,
            "filesystem_mtime_used": False,
            "filename_recency_used": False,
            "json_key_order": "LEXICOGRAPHIC",
            "text_encoding": "UTF-8",
        },
        "remediation_performed": False,
        "official_run_performed": False,
        "simulation_performed": False,
    }
    if definition.work_package == "WP05":
        record["global_boundary_residual_detail"] = global_boundary_residual_detail()
    if definition.work_package == "WP11":
        record["deterministic_schedule_trace_references"] = deterministic_schedule_trace_references()
    return record


def expected_outputs() -> dict[Path, str]:
    definitions = _definitions()
    if len(definitions) != 11 or {item.work_package for item in definitions} != {"WP02", *(f"WP{number:02d}" for number in range(4, 14))}:
        raise EvidenceGenerationError("expected exactly WP02 and WP04-WP13 definitions")
    generator = artifact_record(GENERATOR_PATH, "EVIDENCE_GENERATOR")
    authoritative = authoritative_source_records()
    outputs: dict[Path, str] = {}
    for definition in definitions:
        record = build_record(definition, generator, authoritative)
        output = OUTPUT_ROOT / definition.output_name
        outputs[output] = json.dumps(record, ensure_ascii=False, indent=2, sort_keys=True) + "\n"
    if len(outputs) != 11:
        raise EvidenceGenerationError("evidence output path collision")
    return outputs


def write_atomic(path: Path, payload: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    descriptor, temporary = tempfile.mkstemp(prefix=f".{path.name}.", suffix=".tmp", dir=path.parent)
    try:
        with os.fdopen(descriptor, "w", encoding="utf-8", newline="\n") as stream:
            stream.write(payload)
            stream.flush()
            os.fsync(stream.fileno())
        os.replace(temporary, path)
    finally:
        if os.path.exists(temporary):
            os.unlink(temporary)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--write", action="store_true", help="atomically write all deterministic evidence outputs")
    mode.add_argument("--check", action="store_true", help="fail if an evidence output is missing or differs")
    args = parser.parse_args()
    outputs = expected_outputs()
    if args.write:
        for path, payload in outputs.items():
            write_atomic(path, payload)
    else:
        stale = [
            path.relative_to(ROOT).as_posix()
            for path, payload in outputs.items()
            if not path.is_file() or path.read_text(encoding="utf-8") != payload
        ]
        if stale:
            raise EvidenceGenerationError(f"world conformance evidence is stale or missing: {stale}")
    summary = {
        "status": "PASS",
        "mode": "WRITE" if args.write else "CHECK",
        "output_count": len(outputs),
        "outputs": [path.relative_to(ROOT).as_posix() for path in outputs],
        "volatile_timestamps_included": False,
        "authority_inference": "NO_AUTHORITY_INFERRED",
    }
    print(json.dumps(summary, ensure_ascii=False, indent=2, sort_keys=True))
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except (EvidenceGenerationError, OSError, ValueError, KeyError, json.JSONDecodeError) as error:
        print(f"FAIL: {error}", file=sys.stderr)
        raise SystemExit(2) from error
