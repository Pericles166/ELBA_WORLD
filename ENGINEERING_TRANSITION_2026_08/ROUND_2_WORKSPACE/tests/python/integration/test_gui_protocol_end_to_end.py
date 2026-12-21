from __future__ import annotations

import ast
import json
import os
import re
import shutil
import tempfile
import unittest
from datetime import datetime, timedelta, timezone
from pathlib import Path

from dataclasses import replace
import hashlib

from elba_control.commands.tranche_admission import bind_verified_admission_evidence, evaluate_successor_tranche_admission
from elba_control.contracts import (
    CLIENT_HELLO_SCHEMA,
    CONTRACT_ROOT,
    _REQUIRED_CONTRACT_FILES,
    _catalog_relative,
    _discover_contract_root,
    _validate_contract_root,
    registry,
)
from elba_control.protocol.routes import RouteCatalog
from elba_control.security.authorization import AuthorizationEvaluator, CapabilityGrant
from elba_world_runtime.canonical_json import canonical_sha256
from elba_world_runtime.contracts import SchemaRegistry
from elba_world_runtime.identity import TypedRef


WORKSPACE = Path(__file__).resolve().parents[3]
GUI_ROOT = WORKSPACE / "src/dotnet/ElbaWorld.ControlCenter/src/ElbaWorld.ControlCenter"


class GuiProtocolEndToEndTests(unittest.TestCase):
    def test_gui_lane_and_authority_safety(self) -> None:
        now = datetime.now(timezone.utc)
        exact = CapabilityGrant(
            "grant:canon", "principal:operator", ("CANON_COMMIT",), ("canon:delivery",),
            ("CANON",), (), now - timedelta(minutes=1), now + timedelta(minutes=10),
            TypedRef("object", "a" * 64, "urn:elba:verification:canon-grant", "1"),
        )
        evaluator = AuthorizationEvaluator((exact,))
        allowed = evaluator.evaluate(principal_id="principal:operator", requested_action="CANON_COMMIT", subject_id="canon:delivery", lane="CANON")
        wrong_lane = evaluator.evaluate(principal_id="principal:operator", requested_action="CANON_COMMIT", subject_id="canon:delivery", lane="EXECUTION_ACTUAL")
        role_label = evaluator.evaluate(principal_id="Governance Administrator", requested_action="CANON_COMMIT", subject_id="canon:delivery", lane="CANON")
        self.assertEqual("ALLOW", allowed.decision)
        self.assertEqual(("DENY", "SCOPE_MISMATCH"), (wrong_lane.decision, wrong_lane.reason_key))
        self.assertEqual(("DENY", "NO_EFFECTIVE_LOCAL_AUTHORITY"), (role_label.decision, role_label.reason_key))

        view_model = (GUI_ROOT / "ViewModels/ViewModelBase.cs").read_text(encoding="utf-8")
        permission_model = (GUI_ROOT / "Models/Protocol/ProtocolModels.cs").read_text(encoding="utf-8")
        self.assertIn("item.IsContentBound", view_model)
        self.assertIn('Decision == "ALLOW"', permission_model)
        facade = (GUI_ROOT / "Services/ControlPlaneFacade.cs").read_text(encoding="utf-8")
        prepare_start = facade.index("public Task<PreparedCommand> PrepareCommandAsync")
        prepare_end = facade.index("public async Task<PageProjection>", prepare_start)
        prepare_member = facade[prepare_start:prepare_end]
        self.assertEqual(1, len(re.findall(r"commandDraftProvider\.PrepareAsync\(\s*request\s*,\s*cancellationToken\s*\)", prepare_member)))
        self.assertNotRegex(prepare_member, r"new\s+CommandPreparationRequest|request\s+with|\.TargetLane|TargetLaneFor")

        workflow = (GUI_ROOT / "ViewModels/ViewModelBase.cs").read_text(encoding="utf-8")
        validation_start = workflow.index("private void ValidatePrepared")
        validation_end = workflow.index("private void CaptureAuthoritativeResult", validation_start)
        validation_member = workflow[validation_start:validation_end]
        self.assertRegex(validation_member, r"envelope\.TargetLane\s*!=\s*request\.TargetLane")
        workflow_tests = (WORKSPACE / "src/dotnet/ElbaWorld.ControlCenter/tests/ElbaWorld.ControlCenter.UnitTests/CommandWorkflowTests.cs").read_text(encoding="utf-8")
        self.assertIn("signer-or-broker-target-lane-mutation-fails-before-submit", workflow_tests)

    def test_all_twelve_navigation_pages_and_views_exist(self) -> None:
        navigation = (GUI_ROOT / "Shell/NavigationRegistry.cs").read_text(encoding="utf-8")
        self.assertEqual(12, navigation.count("new("))
        expected = {
            "OverviewView", "OperationsView", "WorldExplorerView", "EntityExplorerView",
            "TimelineCausalityView", "BranchUncertaintyView", "SourcesObservationsView",
            "ResearchClaimsView", "ReviewProductsView", "GovernanceQualificationView",
            "ProvenanceIntegrityView", "DiagnosticsSettingsView",
        }
        self.assertEqual(expected, {path.stem for path in (GUI_ROOT / "Views").glob("*View.xaml")})

    def test_every_gui_backend_command_is_normatively_routed(self) -> None:
        catalog = RouteCatalog.load(WORKSPACE / "contracts/v3/protocol/route-catalog.json")
        routed = {entry.command_type for entry in catalog.entries if entry.kind == "command"}
        source = "\n".join(path.read_text(encoding="utf-8") for path in (GUI_ROOT / "ViewModels").glob("*ViewModel.cs"))
        gui_commands = set(re.findall(r'"([a-z][a-z0-9_]*(?:\.[a-z0-9_]+)+)"', source))
        self.assertFalse(gui_commands - routed, f"unrouted GUI commands: {sorted(gui_commands - routed)}")

        self.assertTrue(os.path.samefile(WORKSPACE / "contracts/v3", CONTRACT_ROOT))
        self.assertEqual(CLIENT_HELLO_SCHEMA, registry().resolve(CLIENT_HELLO_SCHEMA)["$id"])
        with tempfile.TemporaryDirectory(prefix="elba-wp16-packaged-contract-layout-") as temporary:
            temporary_root = Path(temporary)

            def make_package(name: str) -> tuple[Path, Path]:
                package_root = temporary_root / name
                module = package_root / "control/python/elba_control/contracts.py"
                module.parent.mkdir(parents=True)
                module.write_text("# packaged-layout-probe\n", encoding="utf-8")
                packaged_contracts = package_root / "control/contracts/v3"
                shutil.copytree(CONTRACT_ROOT, packaged_contracts)
                return module, packaged_contracts

            def write_json(path: Path, document: object) -> None:
                path.write_text(json.dumps(document, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

            def rebind_catalog(contract_root: Path, mutate: object | None = None) -> dict[str, object]:
                catalog_path = contract_root / "schema_catalog.json"
                catalog = json.loads(catalog_path.read_text(encoding="utf-8"))
                if callable(mutate):
                    mutate(catalog)
                catalog["catalog_sha256"] = canonical_sha256(
                    {key: value for key, value in catalog.items() if key != "catalog_sha256"}
                )
                write_json(catalog_path, catalog)
                return catalog

            zero_module = temporary_root / "zero/control/python/elba_control/contracts.py"
            zero_module.parent.mkdir(parents=True)
            zero_module.write_text("# zero-layout-probe\n", encoding="utf-8")
            with self.assertRaises(RuntimeError):
                _discover_contract_root(zero_module)

            module, packaged_contracts = make_package("valid")
            self.assertEqual(packaged_contracts, _discover_contract_root(module))
            _validate_contract_root(packaged_contracts)
            self.assertEqual(
                CLIENT_HELLO_SCHEMA,
                SchemaRegistry(packaged_contracts).resolve(CLIENT_HELLO_SCHEMA)["$id"],
            )

            ambiguous_module, _ = make_package("ambiguous")
            shutil.copytree(CONTRACT_ROOT, temporary_root / "ambiguous/contracts/v3")
            with self.assertRaises(RuntimeError):
                _discover_contract_root(ambiguous_module)

            for malformed in (
                "contracts/v3/protocol//client-hello.schema.json",
                "contracts/v3/protocol/./client-hello.schema.json",
                "contracts/v3/C:/outside.schema.json",
                "contracts/v3/protocol/member:stream.schema.json",
                "contracts/v3/../outside.schema.json",
            ):
                with self.subTest(malformed=malformed), self.assertRaises(RuntimeError):
                    _catalog_relative(malformed)

            _, hash_drift = make_package("hash-drift")
            drift_member = hash_drift / "protocol/client-hello.schema.json"
            drift_member.write_bytes(drift_member.read_bytes() + b"\n")
            with self.assertRaisesRegex(RuntimeError, "member hash"):
                _validate_contract_root(hash_drift)

            _, extra_member = make_package("extra-member")
            shutil.copy2(
                extra_member / "protocol/client-hello.schema.json",
                extra_member / "protocol/unlisted.schema.json",
            )
            with self.assertRaisesRegex(RuntimeError, "member closure"):
                _validate_contract_root(extra_member)

            _, invalid_id = make_package("invalid-id")
            invalid_id_member = invalid_id / "protocol/client-hello.schema.json"
            invalid_id_schema = json.loads(invalid_id_member.read_text(encoding="utf-8"))
            invalid_id_schema["$id"] = None
            write_json(invalid_id_member, invalid_id_schema)

            def bind_invalid_id(catalog: dict[str, object]) -> None:
                row = next(item for item in catalog["schemas"] if item["path"].endswith("client-hello.schema.json"))
                row["id"] = None
                row["sha256"] = hashlib.sha256(invalid_id_member.read_bytes()).hexdigest()

            rebind_catalog(invalid_id, bind_invalid_id)
            with self.assertRaisesRegex(RuntimeError, "member identity"):
                _validate_contract_root(invalid_id)

            _, duplicate_id = make_package("duplicate-id")
            duplicate_member = duplicate_id / "protocol/server-hello.schema.json"
            duplicate_schema = json.loads(duplicate_member.read_text(encoding="utf-8"))
            duplicate_schema["$id"] = CLIENT_HELLO_SCHEMA
            write_json(duplicate_member, duplicate_schema)

            def bind_duplicate_id(catalog: dict[str, object]) -> None:
                row = next(item for item in catalog["schemas"] if item["path"].endswith("server-hello.schema.json"))
                row["id"] = CLIENT_HELLO_SCHEMA
                row["sha256"] = hashlib.sha256(duplicate_member.read_bytes()).hexdigest()

            rebind_catalog(duplicate_id, bind_duplicate_id)
            with self.assertRaisesRegex(RuntimeError, "member identity"):
                _validate_contract_root(duplicate_id)

            _, bad_count = make_package("bad-count")
            rebind_catalog(bad_count, lambda catalog: catalog.__setitem__("schema_count", True))
            with self.assertRaisesRegex(RuntimeError, "count"):
                _validate_contract_root(bad_count)

            _, error_drift = make_package("error-drift")
            error_member = error_drift / "protocol/error-code-catalog.json"
            error_document = json.loads(error_member.read_text(encoding="utf-8"))
            error_document["entry_count"] = 0
            write_json(error_member, error_document)

            def bind_error_drift(catalog: dict[str, object]) -> None:
                catalog["error_code_catalog"]["sha256"] = hashlib.sha256(error_member.read_bytes()).hexdigest()

            rebind_catalog(error_drift, bind_error_drift)
            with self.assertRaisesRegex(RuntimeError, "semantic binding"):
                _validate_contract_root(error_drift)

            _, reparse_root = make_package("reparse")
            reparse_member = reparse_root / "protocol/reparse-probe.schema.json"
            try:
                os.symlink(reparse_root / "protocol/client-hello.schema.json", reparse_member)
            except OSError:
                pass
            else:
                with self.assertRaisesRegex(RuntimeError, "reparse point"):
                    _validate_contract_root(reparse_root)

    def test_ehs_unavailable_does_not_change_hws_admission(self) -> None:
        names = ("execution_authority", "controller_runtime", "simulation_qualification", "branch", "run_profile", "input_checkpoint")
        def reference(name: str) -> TypedRef:
            return TypedRef("object", hashlib.sha256(name.encode()).hexdigest(), f"urn:elba:test:{name}", "1")
        registry, inputs = bind_verified_admission_evidence(
            {name: reference(name) for name in names},
            verification_receipt_ref=reference("verification"),
        )
        first = evaluate_successor_tranche_admission(replace(inputs, non_execution_observations={"EHS": "READY"}), registry)
        second = evaluate_successor_tranche_admission(replace(inputs, non_execution_observations={"EHS": "UNAVAILABLE"}), registry)
        self.assertEqual((first.decision, first.binding_sha256), (second.decision, second.binding_sha256))


if __name__ == "__main__":
    unittest.main()
