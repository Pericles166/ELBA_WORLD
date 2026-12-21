"""The shared V3 error catalog is the only wire-error vocabulary authority."""

from __future__ import annotations

import ast
import hashlib
import importlib.util
import re
import sys
from pathlib import Path

import pytest

from generate_schema_models import CONTRACT_ROOT, DOTNET_TARGET, PYTHON_TARGET, load_json


ROOT = CONTRACT_ROOT.parents[1]
CATALOG_PATH = CONTRACT_ROOT / "protocol/error-code-catalog.json"

GUI_SPEC_REASON_KEYS = {
    "HASH_MISMATCH", "MANIFEST_MISMATCH", "RUNTIME_IDENTITY_DRIFT",
    "MODULE_ORIGIN_DRIFT", "SIGNATURE_INVALID", "SIGNER_UNTRUSTED",
    "REFERENCE_BROKEN", "PROTOCOL_INCOMPATIBLE", "SCHEMA_UNSUPPORTED",
    "FRAME_INVALID", "RESPONSE_INVALID", "PROPOSAL_KIND_MISMATCH",
    "SNAPSHOT_STALE", "REVISION_CONFLICT", "PARTIAL_DATA", "DEPENDENCY_DIRTY",
    "SUBMISSION_CHANGED", "ACCESS_DENIED", "DATA_REDACTED", "AUTHORITY_MISSING",
    "AUTHORITY_EXPIRED", "AUTHORITY_REVOKED", "DELEGATION_INVALID",
    "EXTERNAL_AUTHORITY_RECONCILIATION_REQUIRED", "NO_EFFECTIVE_LOCAL_AUTHORITY",
    "NOT_AUTHORIZED_IN_CURRENT_ROUND", "QUALIFICATION_MISSING",
    "QUALIFICATION_EXPIRED", "QUALIFICATION_DRIFTED",
    "QUALIFICATION_PROFILE_MISMATCH", "LANE_CONFLICT", "FRONTIER_INCONSISTENT",
    "BRANCH_BINDING_MISMATCH", "CANON_BINDING_MISMATCH",
    "CANON_BINDING_MISSING", "REVIEWER_CONFLICT",
    "INDEPENDENCE_PROFILE_UNASSIGNED", "INDEPENDENCE_FAILED",
    "AGENT_PROVENANCE_INCOMPLETE", "CITATION_BROKEN", "EVIDENCE_UNAVAILABLE",
    "HARM_POLICY_UNASSIGNED", "HARM_REVIEW_REQUIRED",
    "PACKAGE_MEMBER_NOT_ALLOWED", "TRUST_ROOT_MUTATION_PROHIBITED",
    "WRITE_BOUNDARY_VIOLATION", "WRITE_PLAN_CHANGED", "ATOMIC_COMMIT_FAILED",
    "COMMAND_REJECTED", "EXECUTION_STOPPED_NO_RETRY", "HWS_UNAVAILABLE",
    "EHS_DEPENDENCY_FOR_EXECUTION_PROHIBITED", "SERVICE_UNAVAILABLE",
    "PROJECT_ROOT_UNAVAILABLE", "UNKNOWN_STATE",
}


def _entries() -> list[dict]:
    return load_json(CATALOG_PATH)["errors"]


@pytest.mark.contract
def test_round1_required_reason_keys_and_invariant_codes_are_catalog_bound() -> None:
    entries = _entries()
    reasons = {item["reason_key"] for item in entries}
    codes = {item["code"] for item in entries}
    assert GUI_SPEC_REASON_KEYS <= reasons
    invariants = load_json(CONTRACT_ROOT / "invariant_catalog.json")["invariants"]
    assert {item["error"] for item in invariants} <= codes


@pytest.mark.contract
def test_error_descriptor_and_receipt_schemas_use_the_exact_shared_vocabulary() -> None:
    entries = _entries()
    codes = [item["code"] for item in entries]
    reasons = [item["reason_key"] for item in entries]
    schema = load_json(CONTRACT_ROOT / "protocol/error-descriptor.schema.json")
    assert schema["properties"]["code"]["enum"] == codes
    assert schema["properties"]["reason_key"]["enum"] == reasons
    branches = schema["allOf"][0]["oneOf"]
    actual = {
        (
            branch["properties"]["code"]["const"],
            branch["properties"]["reason_key"]["const"],
            branch["properties"]["domain"]["const"],
            branch["properties"]["severity"]["const"],
            branch["properties"]["retryable"]["const"],
            branch["properties"]["remediation_authority_class"]["const"],
        )
        for branch in branches
    }
    expected = {
        (
            item["code"], item["reason_key"], item["domain"], item["severity"],
            item["retryable"], item["remediation_authority_class"],
        )
        for item in entries
    }
    assert actual == expected
    for relative in (
        "operation/command-result.schema.json",
        "operation/audit-receipt.schema.json",
    ):
        error_code = load_json(CONTRACT_ROOT / relative)["properties"]["error_code"]
        assert error_code["oneOf"][0]["enum"] == codes
        assert error_code["oneOf"][1] == {"type": "null"}


@pytest.mark.contract
def test_every_production_wire_code_and_literal_control_pair_is_cataloged() -> None:
    entries = _entries()
    by_code = {item["code"]: item["reason_key"] for item in entries}
    code_pattern = re.compile(r"EW-[A-Z0-9]+-[0-9]{3}-[A-Z0-9_]+")
    production_codes: set[str] = set()

    for source_root, suffixes in (
        (ROOT / "src/python", {".py"}),
        (ROOT / "src/dotnet", {".cs"}),
    ):
        for path in source_root.rglob("*"):
            if path.suffix.lower() not in suffixes or "Generated" in path.parts:
                continue
            production_codes.update(code_pattern.findall(path.read_text(encoding="utf-8")))
    assert production_codes <= set(by_code)

    for path in (ROOT / "src/python/elba_control").rglob("*.py"):
        tree = ast.parse(path.read_text(encoding="utf-8"), filename=str(path))
        for node in ast.walk(tree):
            if not isinstance(node, ast.Call) or len(node.args) < 2:
                continue
            name = (
                node.func.id if isinstance(node.func, ast.Name)
                else node.func.attr if isinstance(node.func, ast.Attribute)
                else ""
            )
            if name not in {"ErrorDescriptor", "error"}:
                continue
            code_node, reason_node = node.args[:2]
            if not (
                isinstance(code_node, ast.Constant)
                and isinstance(code_node.value, str)
                and code_node.value.startswith("EW-")
            ):
                continue
            assert isinstance(reason_node, ast.Constant) and isinstance(reason_node.value, str), (
                path, node.lineno, "literal wire code cannot carry a private dynamic reason"
            )
            assert by_code.get(code_node.value) == reason_node.value, (
                path, node.lineno, code_node.value, reason_node.value
            )

    dotnet_text = "\n".join(
        path.read_text(encoding="utf-8")
        for path in (ROOT / "src/dotnet").rglob("*.cs")
        if "Generated" not in path.parts
    )
    emitted_pairs = set(re.findall(
        r'new\(\s*"(EW-[A-Z0-9]+-[0-9]{3}-[A-Z0-9_]+)"\s*,\s*"([A-Z][A-Z0-9_]+)"',
        dotnet_text,
    ))
    assert emitted_pairs
    assert all(by_code.get(code) == reason for code, reason in emitted_pairs)


@pytest.mark.contract
def test_control_consumer_is_a_strict_view_of_the_shared_catalog() -> None:
    from elba_control.protocol import error_catalog

    entries = _entries()
    expected_by_code = {item["code"]: item["reason_key"] for item in entries}
    assert {code: item.reason_key for code, item in error_catalog.BY_CODE.items()} == expected_by_code
    assert {reason: item.code for reason, item in error_catalog.BY_REASON.items()} == {
        reason: code for code, reason in expected_by_code.items()
    }
    source = Path(error_catalog.__file__).read_text(encoding="utf-8")
    assert "_ENTRIES" not in source
    with pytest.raises(KeyError):
        error_catalog.resolve("EW-PRIVATE-500-NOT_AUTHORITY")
    with pytest.raises(RuntimeError):
        error_catalog.require_pair(entries[0]["code"], entries[1]["reason_key"])


@pytest.mark.contract
def test_generated_python_and_csharp_error_enums_are_identical_to_shared_catalog() -> None:
    entries = _entries()
    expected_codes = {item["code"] for item in entries}
    expected_reasons = {item["reason_key"] for item in entries}
    expected_pairs = {item["code"]: item["reason_key"] for item in entries}
    expected_hash = hashlib.sha256(CATALOG_PATH.read_bytes()).hexdigest()

    spec = importlib.util.spec_from_file_location("generated_error_contracts", PYTHON_TARGET)
    assert spec and spec.loader
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    assert module.ERROR_CODE_CATALOG_SHA256 == expected_hash
    assert {item.value for item in module.ErrorCode} == expected_codes
    assert {item.value for item in module.ErrorReason} == expected_reasons
    assert module.ERROR_REASON_BY_CODE == expected_pairs
    assert module.ERROR_CODE_BY_REASON == {
        reason: code for code, reason in expected_pairs.items()
    }

    dotnet = DOTNET_TARGET.read_text(encoding="utf-8")
    assert f'public const string Sha256 = "{expected_hash}";' in dotnet
    assert f"public const int Count = {len(entries)};" in dotnet
    assert dict(re.findall(
        r'\["(EW-[A-Z0-9]+-[0-9]{3}-[A-Z0-9_]+)"\] = "([A-Z][A-Z0-9_]+)"',
        dotnet,
    )) == expected_pairs
