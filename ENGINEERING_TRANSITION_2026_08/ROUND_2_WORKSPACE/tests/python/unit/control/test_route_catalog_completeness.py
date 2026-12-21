import unittest
from datetime import datetime, timedelta, timezone
from pathlib import Path

from elba_control.protocol.command_actions import COMMAND_ACTIONS
from elba_control.commands.write_plan import (
    PLAN_PRODUCING_VALIDATORS,
    PLAN_REQUIRED_COMMANDS,
    NULL_PLAN_ZERO_WRITE_COMMANDS,
    WRITE_PLAN_DISPOSITION,
    ZERO_DOMAIN_WRITE_COMMANDS,
    command_family,
    commit_command_types,
)
from elba_control.protocol.errors import ControlError
from elba_control.protocol.handshake import ServerHello
from elba_control.protocol.messages import requested_action_for, sha256_json
from elba_control.protocol.routes import RouteCatalog
from elba_control.queries.base import QueryService
from elba_control.queries.registry import QueryRegistry
from elba_control.server import ControlServer


WORKSPACE = Path(__file__).resolve().parents[4]


def _command(command_type: str) -> dict:
    now = datetime.now(timezone.utc)
    parameters = {"diagnostic": True}
    zero_ref = {
        "ref_type": "object", "object_id": "urn:elba:fixture", "revision_id": "1", "sha256": "0" * 64,
        "schema_sha256": None, "artifact_path_hint": None, "valid_time": None, "selector": None,
    }
    signature = {
        "profile": "ED25519/JCS-SHA256/v1", "key_id": "fixture", "signer_subject": "urn:elba:fixture",
        "signature_base64url": "fixture", "signed_at": now.isoformat(), "trust_policy_ref": zero_ref,
    }
    return {
        "command_id": f"cmd:{command_type}", "command_type": command_type,
        "idempotency_key": f"idem:{command_type}", "requested_action": requested_action_for(command_type),
        "target_subject_ref": zero_ref, "target_lane": "DIAGNOSTIC", "expected_snapshot_id": "snapshot:1",
        "branch_ref": zero_ref, "realization_ref": zero_ref, "expected_revision": 0,
        "principal_ref": zero_ref, "session_ref": zero_ref,
        "permission_context_ref": zero_ref, "authority_refs": [], "qualification_refs": [], "input_refs": [],
        "parameters": parameters, "parameters_sha256": sha256_json(parameters),
        "requested_at": now.isoformat(), "not_after": (now + timedelta(minutes=5)).isoformat(),
        "nonce": f"nonce:{command_type}", "dry_run": True, "write_plan_hash": None,
        "confirmation_token": None, "correlation_id": f"corr:{command_type}", "signature": signature,
    }

class RouteCatalogCompletenessTest(unittest.TestCase):
    def test_exact_81_query_69_command_surface(self):
        catalog=RouteCatalog.load(WORKSPACE/"contracts/v3/protocol/route-catalog.json")
        self.assertEqual((81,69),(sum(x.kind=="query" for x in catalog.entries),sum(x.kind=="command" for x in catalog.entries)))
        self.assertEqual(150,len({x.key for x in catalog.entries}))
        command_types = {str(item.command_type) for item in catalog.entries if item.kind == "command"}
        self.assertEqual(command_types, set(COMMAND_ACTIONS))
        self.assertEqual(69, len(set(COMMAND_ACTIONS.values())))

    def test_unknown_command_cannot_synthesize_a_capability(self):
        with self.assertRaises(ControlError) as rejected:
            requested_action_for("untracked.future.command")
        self.assertEqual("EW-PROTO-404-ROUTE_NOT_FOUND", rejected.exception.descriptor.code)

    def test_all_69_routes_have_one_closed_write_plan_disposition(self):
        command_types = set(COMMAND_ACTIONS)
        self.assertFalse(ZERO_DOMAIN_WRITE_COMMANDS & PLAN_REQUIRED_COMMANDS)
        self.assertEqual(command_types, ZERO_DOMAIN_WRITE_COMMANDS | PLAN_REQUIRED_COMMANDS)
        self.assertEqual(69, len(ZERO_DOMAIN_WRITE_COMMANDS) + len(PLAN_REQUIRED_COMMANDS))
        self.assertLessEqual(PLAN_PRODUCING_VALIDATORS, ZERO_DOMAIN_WRITE_COMMANDS)
        self.assertEqual(command_types, set(WRITE_PLAN_DISPOSITION))
        self.assertEqual(
            {"ZERO_DOMAIN_WRITE", "PLAN_PRODUCING_VALIDATOR", "AUTHORITATIVE_PLAN_REQUIRED"},
            set(WRITE_PLAN_DISPOSITION.values()),
        )
        self.assertEqual(
            command_types,
            NULL_PLAN_ZERO_WRITE_COMMANDS | PLAN_PRODUCING_VALIDATORS | PLAN_REQUIRED_COMMANDS,
        )
        for command_type in command_types:
            self.assertTrue(command_family(command_type))
            self.assertTrue(commit_command_types(command_type))

    def test_convenience_aliases_reach_same_normative_handlers(self):
        catalog = RouteCatalog.load(WORKSPACE / "contracts/v3/protocol/route-catalog.json")
        queries = QueryRegistry()
        queries.register("project-status-aggregator", QueryService("project-status-aggregator", {"get-snapshot": lambda _: "STATUS-HANDLER"}))
        queries.register("proposal-query-service", QueryService("proposal-query-service", {"query-proposals": lambda _: "PROPOSAL-HANDLER"}))
        hello = ServerHello("3.0", "3.0.0", "a" * 64, catalog.source_sha256, "control", "3.0.0", 1, "python", "b" * 64, "module", "c" * 64, ())
        handlers = {
            "world_execution.preflight": lambda envelope: envelope.command_type,
            "resolution_proposal.create": lambda envelope: envelope.command_type,
        }
        server = ControlServer(catalog, hello, queries=queries, command_handlers=handlers)

        request = {"snapshot_token": "snapshot:1", "page": {"limit": 10}}
        normative = server.handle("GET", "/api/v3/query/project-status-aggregator/get-snapshot", request)
        alias = server.handle("GET", "/api/v3/status", request)
        self.assertEqual(normative["result"], alias["result"])
        proposals = server.handle("GET", "/api/v3/proposals", {**request, "operation_id": "get-proposal"})
        self.assertEqual("PROPOSAL-HANDLER", proposals["result"])

        preflight = _command("world_execution.preflight")
        self.assertEqual(
            server.handle("POST", "/api/v3/commands/world_execution.preflight", preflight),
            server.handle("POST", "/api/v3/commands/execution/preflight", preflight),
        )
        proposal = _command("resolution_proposal.create")
        self.assertEqual(
            "resolution_proposal.create",
            server.handle("POST", "/api/v3/commands/proposals", proposal),
        )
        with self.assertRaises(ControlError):
            server.handle("POST", "/api/v3/commands/proposals", _command("world_execution.start"))

    def test_all_mandatory_aliases_are_bound_at_startup(self):
        catalog = RouteCatalog.load(WORKSPACE / "contracts/v3/protocol/route-catalog.json")
        hello = ServerHello("3.0", "3.0.0", "a" * 64, catalog.source_sha256, "control", "3.0.0", 1, "python", "b" * 64, "module", "c" * 64, ())
        server = ControlServer(catalog, hello)
        self.assertEqual(34, len(server.aliases.mandatory_aliases))
