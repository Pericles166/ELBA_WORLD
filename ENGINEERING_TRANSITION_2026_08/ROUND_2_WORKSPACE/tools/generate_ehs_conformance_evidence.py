"""Run WP14 tests and generate deterministic, nonauthoritative EHS evidence."""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import subprocess
import sys
import tempfile
from pathlib import Path
from typing import Any, Iterable


ROOT = Path(__file__).resolve().parents[1]
ROUND1 = ROOT.parent / "ROUND_1"
OUTPUT_ROOT = ROOT / "evidence" / "conformance"
GENERATOR_PATH = ROOT / "tools" / "generate_ehs_conformance_evidence.py"

AUTHORITATIVE_SOURCE_PATHS = (
    ROUND1 / "ELBA_WORLD_V3_FINAL_ENGINEERING_SPECIFICATION_v1.0.md",
    ROUND1 / "ELBA_WORLD_V3_ROUND2_IMPLEMENTATION_BLUEPRINT_v1.0.md",
)
PREDECESSOR_TAG = "round2/wp13-observation-boundary-complete"
COMPLETION_TAG = "round2/wp14-ehs-complete"
TEST_TARGETS = ("tests/python/unit/ehs", "tests/python/integration/ehs")


class EvidenceGenerationError(RuntimeError):
    """Evidence inputs or execution results are missing, failing, or stale."""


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


def display_path(path: Path) -> str:
    try:
        return path.relative_to(ROOT).as_posix()
    except ValueError:
        return os.path.relpath(path, ROOT).replace("\\", "/")


def artifact_record(path: Path, kind: str) -> dict[str, Any]:
    if not path.is_file():
        raise EvidenceGenerationError(f"missing {kind}: {display_path(path)}")
    return {
        "kind": kind,
        "path": display_path(path),
        "bytes": path.stat().st_size,
        "sha256": sha256_file(path),
    }


def records(paths: Iterable[Path], kind: str) -> list[dict[str, Any]]:
    ordered = sorted(set(paths), key=lambda item: display_path(item).casefold())
    return [artifact_record(path, kind) for path in ordered]


def git_output(*arguments: str) -> str:
    process = subprocess.run(
        ["git", "-c", f"safe.directory={ROOT.as_posix()}", *arguments],
        cwd=ROOT,
        check=False,
        capture_output=True,
        text=True,
        encoding="utf-8",
    )
    if process.returncode:
        raise EvidenceGenerationError(
            f"git {' '.join(arguments)} failed: {process.stderr.strip()}"
        )
    return process.stdout.strip()


def predecessor_binding() -> dict[str, Any]:
    commit = git_output("rev-parse", f"{PREDECESSOR_TAG}^{{commit}}")
    if not re.fullmatch(r"[0-9a-f]{40}", commit):
        raise EvidenceGenerationError("predecessor tag did not resolve to a commit")
    if subprocess.run(
        [
            "git",
            "-c",
            f"safe.directory={ROOT.as_posix()}",
            "merge-base",
            "--is-ancestor",
            commit,
            "HEAD",
        ],
        cwd=ROOT,
        check=False,
        capture_output=True,
    ).returncode:
        raise EvidenceGenerationError("WP13 predecessor is not an ancestor of the current branch")
    return {
        "exact_predecessor_tag": PREDECESSOR_TAG,
        "exact_predecessor_commit": commit,
        "completion_tag_candidate": COMPLETION_TAG,
        "predecessor_verified_as_ancestor": True,
    }


def run_owned_tests() -> dict[str, Any]:
    with tempfile.TemporaryDirectory(prefix="elba-wp14-evidence-") as temporary:
        command = [
            sys.executable,
            "-m",
            "pytest",
            *TEST_TARGETS,
            "-q",
            "-p",
            "no:cacheprovider",
            "--basetemp",
            str(Path(temporary) / "pytest"),
        ]
        environment = os.environ.copy()
        environment["PYTHONDONTWRITEBYTECODE"] = "1"
        process = subprocess.run(
            command,
            cwd=ROOT,
            env=environment,
            check=False,
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
        )
    combined = "\n".join((process.stdout, process.stderr))
    passed_matches = re.findall(r"(?:^|\s)(\d+) passed(?:\s|,|$)", combined)
    failed_matches = re.findall(r"(?:^|\s)(\d+) failed(?:\s|,|$)", combined)
    error_matches = re.findall(r"(?:^|\s)(\d+) errors?(?:\s|,|$)", combined)
    if process.returncode or not passed_matches:
        tail = "\n".join(combined.splitlines()[-30:])
        raise EvidenceGenerationError(f"WP14 owned tests failed or were unreadable:\n{tail}")
    return {
        "status": "PASS",
        "passed": int(passed_matches[-1]),
        "failed": int(failed_matches[-1]) if failed_matches else 0,
        "errors": int(error_matches[-1]) if error_matches else 0,
        "command": (
            "python -m pytest tests/python/unit/ehs tests/python/integration/ehs "
            "-q -p no:cacheprovider --basetemp <SYSTEM_TEMP>"
        ),
        "profile": "NONOFFICIAL_WP14_UNIT_AND_INTEGRATION",
        "volatile_test_output_embedded": False,
    }


def source_bindings(test_result: dict[str, Any]) -> dict[str, Any]:
    implementation = records((ROOT / "src/python/elba_ehs").rglob("*.py"), "IMPLEMENTATION_ARTIFACT")
    tests = records(
        (
            path
            for target in TEST_TARGETS
            for path in (ROOT / target).rglob("*.py")
        ),
        "TEST_ARTIFACT",
    )
    bindings: dict[str, Any] = {
        "hash_algorithm": "SHA-256",
        "generator": artifact_record(GENERATOR_PATH, "EVIDENCE_GENERATOR"),
        "authoritative_sources": records(AUTHORITATIVE_SOURCE_PATHS, "AUTHORITATIVE_ROUND1_SOURCE"),
        "implementation_artifacts": implementation,
        "test_sources": tests,
        "verification_result": test_result,
    }
    bindings["source_set_sha256"] = canonical_sha256(bindings)
    return bindings


def authority_disclaimer() -> dict[str, Any]:
    return {
        "classification": "NONOFFICIAL_IMPLEMENTATION_EVIDENCE",
        "authority_inference": "NO_AUTHORITY_INFERRED",
        "grants_official_execution": False,
        "grants_activation": False,
        "grants_canon": False,
        "grants_publication": False,
        "grants_qualification": False,
        "requalification_performed": False,
        "simulation_performed": False,
        "official_run_performed": False,
    }


def base_record(
    *, schema: str, evidence_id: str, title: str, bindings: dict[str, Any], dependency: dict[str, Any]
) -> dict[str, Any]:
    return {
        "schema": schema,
        "version": "1.0.0",
        "evidence_id": evidence_id,
        "work_package": "WP14",
        "title": title,
        "status": "PASS_NONOFFICIAL_CONFORMANCE",
        "architecture_decisions": [
            "DEC-ARCH-001",
            "DEC-ARCH-011",
            "DEC-ARCH-012",
            "DEC-ARCH-013",
            "DEC-ARCH-014",
            "DEC-ARCH-015",
            "DEC-ARCH-016",
            "DEC-ARCH-017",
        ],
        "dependency_binding": dependency,
        "artifact_source_hashes": bindings,
        "authority": authority_disclaimer(),
        "determinism": {
            "volatile_timestamps_included": False,
            "filesystem_mtime_used": False,
            "filename_recency_used": False,
            "json_key_order": "LEXICOGRAPHIC",
            "text_encoding": "UTF-8",
        },
    }


def workflow_record(bindings: dict[str, Any], dependency: dict[str, Any]) -> dict[str, Any]:
    record = base_record(
        schema="ELBA-V3-EHS-WORKFLOW-CONFORMANCE-1",
        evidence_id="urn:elba:v3:evidence:conformance:wp14:workflow:v1",
        title="Complete governed EHS V3 workflow",
        bindings=bindings,
        dependency=dependency,
    )
    record["workflow_chain"] = [
        "RESEARCH_CHARTER",
        "RESEARCH_QUESTION",
        "CANONICAL_OBSERVATION_BINDING",
        "EVIDENCE_ADMISSION",
        "EVIDENCE_ITEM",
        "CLAIM_EVIDENCE_LINK",
        "CLAIM",
        "HYPOTHESIS",
        "CAUSAL_EXPLANATION",
        "COUNTERFACTUAL_COMPARISON",
        "IMMUTABLE_REVIEW_SUBMISSION",
        "STRUCTURAL_INDEPENDENCE_ASSESSMENT",
        "SIGNED_REVIEW_ASSIGNMENT",
        "REVIEW_REPORT",
        "AUTHORIZED_ADJUDICATION",
        "CLOSED_REVIEW_RECORD",
        "SYNTHESIS",
        "REVISION_AND_DEPENDENCY_IMPACT",
        "HISTORIOGRAPHICAL_PRODUCT_CANDIDATE",
    ]
    record["acceptance_assertions"] = [
        "All authoritative EHS object writes reproject exact typed values through WP01 canonical schemas before immutable persistence.",
        "Research use begins only with a canonical WP13 observation and a separately governed evidence-admission decision.",
        "Claims, hypotheses, explanations, comparisons, citations, review artifacts, synthesis, revisions and products bind exact immutable dependencies.",
        "Official-level claim policy requires an exact active authority-bound policy and can downgrade or force abstention.",
        "Publication approval, Canon incorporation, Actual replacement, reroll, official-run admission and simulation control remain outside EHS capabilities.",
        "A failed or unavailable EHS activity cannot veto world progression.",
    ]
    record["verification"] = bindings["verification_result"]
    return record


def independence_record(bindings: dict[str, Any], dependency: dict[str, Any]) -> dict[str, Any]:
    record = base_record(
        schema="ELBA-V3-EHS-REVIEWER-INDEPENDENCE-MATRIX-1",
        evidence_id="urn:elba:v3:evidence:conformance:wp14:reviewer-independence:v1",
        title="Structural reviewer-independence decision matrix",
        bindings=bindings,
        dependency=dependency,
    )
    record["matrix"] = [
        {"case": "DISTINCT_FROZEN_PACKET_NO_DECLARED_CONFLICT", "expected": "PASS"},
        {"case": "SAME_REVIEWER_AGENT_INSTANCE", "expected": "FAIL"},
        {"case": "SAME_REVIEWER_PRINCIPAL", "expected": "FAIL"},
        {"case": "SHARED_MUTABLE_SESSION", "expected": "FAIL"},
        {"case": "SHARED_MUTABLE_MEMORY_OR_SCRATCH", "expected": "FAIL"},
        {"case": "PACKET_HASH_OR_SUBMISSION_BINDING_MISMATCH", "expected": "FAIL"},
        {"case": "UNKNOWN_CONFLICT_DECLARATION", "expected": "UNRESOLVED"},
        {"case": "DIRECT_ORGANIZATIONAL_OR_PERSONNEL_CONFLICT", "expected": "FAIL"},
        {"case": "PROHIBITED_MODEL_OR_PROVIDER_OVERLAP", "expected": "FAIL"},
        {"case": "MISSING_INDEPENDENT_PERMISSION_OR_EXECUTION_PROVENANCE", "expected": "UNRESOLVED"},
    ]
    record["gate_rule"] = "Only PASS satisfies a material official/public review gate; FAIL and UNRESOLVED fail closed."
    record["structural_not_persona_only"] = True
    return record


def agent_provenance_record(bindings: dict[str, Any], dependency: dict[str, Any]) -> dict[str, Any]:
    record = base_record(
        schema="ELBA-V3-EHS-AGENT-PROVENANCE-SAMPLE-1",
        evidence_id="urn:elba:v3:evidence:conformance:wp14:agent-provenance:v1",
        title="Hash-bound governed Agent provenance sample",
        bindings=bindings,
        dependency=dependency,
    )
    sample = {
        "activity_plan": "IMMUTABLE_CANONICAL_REF_REQUIRED",
        "agent_identity": "EXACT_REVISION_AND_HASH_REQUIRED",
        "provider_identity": "EXACT_REVISION_AND_HASH_REQUIRED",
        "model_revision_or_digest": "KNOWN_AND_RESPONSE_MATCHED",
        "system_prompt": "PAYLOAD_SENT_AND_SHA256_VERIFIED",
        "instruction_bundles": "PAYLOADS_SENT_AND_EACH_REF_HASH_VERIFIED",
        "input_bundle": "PAYLOADS_SENT_AND_EACH_REF_HASH_VERIFIED",
        "tool_registry_and_policy": "EXACT_CANONICAL_REFS_REQUIRED",
        "tool_invocations": "IMMUTABLE_CANONICAL_RECORDS_WITH_PERMISSION_SNAPSHOT",
        "permission_snapshot": "EXACT_HASH_AND_PRINCIPAL_BOUND",
        "agent_outputs": "CONTENT_ADDRESSED_AND_IMMUTABLE",
        "agent_run": "CANONICAL_RECORD_BINDING_OUTPUT_AND_RECEIPT_REFS",
        "retry": "NEW_ATTEMPT_AND_RUN_IDENTITIES_REQUIRED",
        "credentials": "EXTERNAL_SECRET_IDENTIFIER_ONLY_NEVER_RECORDED",
    }
    record["sample"] = sample
    record["sample_sha256"] = canonical_sha256(sample)
    record["prohibited_capabilities"] = [
        "WORLD_TRUTH_READ",
        "ACTUAL_WRITE",
        "CANON_WRITE",
        "SIMULATION_CONTROL",
        "REROLL",
        "QUALIFICATION_SIGN",
        "PUBLICATION_SIGN",
    ]
    return record


def dependency_record(bindings: dict[str, Any], dependency: dict[str, Any]) -> dict[str, Any]:
    record = base_record(
        schema="ELBA-V3-EHS-DEPENDENCY-PROPAGATION-GRAPH-1",
        evidence_id="urn:elba:v3:evidence:conformance:wp14:dependency-propagation:v1",
        title="Automatic EHS dependency invalidation graph",
        bindings=bindings,
        dependency=dependency,
    )
    record["graph"] = {
        "nodes": [
            {"id": "EVIDENCE_REVISION", "initial": "CURRENT"},
            {"id": "CLAIM_REVISION", "initial": "CURRENT"},
            {"id": "EXPLANATION_REVISION", "initial": "CURRENT"},
            {"id": "SYNTHESIS_REVISION", "initial": "CURRENT"},
            {"id": "PRODUCT_REVISION", "initial": "CURRENT"},
        ],
        "edges": [
            {"from": "EVIDENCE_REVISION", "to": "CLAIM_REVISION", "materiality": "MATERIAL"},
            {"from": "CLAIM_REVISION", "to": "EXPLANATION_REVISION", "materiality": "MATERIAL"},
            {"from": "CLAIM_REVISION", "to": "SYNTHESIS_REVISION", "materiality": "MATERIAL"},
            {"from": "EXPLANATION_REVISION", "to": "SYNTHESIS_REVISION", "materiality": "MATERIAL"},
            {"from": "SYNTHESIS_REVISION", "to": "PRODUCT_REVISION", "materiality": "MATERIAL"},
        ],
        "material_change_result": {
            "CLAIM_REVISION": "STALE_PENDING_REVIEW",
            "EXPLANATION_REVISION": "STALE_PENDING_REVIEW",
            "SYNTHESIS_REVISION": "STALE_PENDING_REVIEW",
            "PRODUCT_REVISION": "SUSPENDED",
        },
        "old_objects_rewritten": False,
        "canonical_revision_impact_emitted": True,
        "change_and_replacement_refs_preserved_in_provenance": True,
    }
    record["graph_sha256"] = canonical_sha256(record["graph"])
    return record


def expected_outputs() -> dict[Path, str]:
    test_result = run_owned_tests()
    bindings = source_bindings(test_result)
    dependency = predecessor_binding()
    values = {
        OUTPUT_ROOT / "ehs-workflow.json": workflow_record(bindings, dependency),
        OUTPUT_ROOT / "ehs-reviewer-independence-matrix.json": independence_record(bindings, dependency),
        OUTPUT_ROOT / "ehs-agent-provenance-sample.json": agent_provenance_record(bindings, dependency),
        OUTPUT_ROOT / "ehs-dependency-propagation-graph.json": dependency_record(bindings, dependency),
    }
    return {
        path: json.dumps(value, ensure_ascii=False, indent=2, sort_keys=True) + "\n"
        for path, value in values.items()
    }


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
    mode.add_argument("--write", action="store_true")
    mode.add_argument("--check", action="store_true")
    arguments = parser.parse_args()
    outputs = expected_outputs()
    if arguments.write:
        for path, payload in outputs.items():
            write_atomic(path, payload)
    else:
        stale = [
            display_path(path)
            for path, payload in outputs.items()
            if not path.is_file() or path.read_text(encoding="utf-8") != payload
        ]
        if stale:
            raise EvidenceGenerationError(f"WP14 conformance evidence is stale or missing: {stale}")
    print(
        json.dumps(
            {
                "status": "PASS",
                "mode": "WRITE" if arguments.write else "CHECK",
                "output_count": len(outputs),
                "outputs": [display_path(path) for path in outputs],
                "test_result": "PASS",
                "authority_inference": "NO_AUTHORITY_INFERRED",
            },
            ensure_ascii=False,
            indent=2,
            sort_keys=True,
        )
    )
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except (EvidenceGenerationError, OSError, ValueError, KeyError, json.JSONDecodeError) as error:
        print(f"FAIL: {error}", file=sys.stderr)
        raise SystemExit(2) from error
