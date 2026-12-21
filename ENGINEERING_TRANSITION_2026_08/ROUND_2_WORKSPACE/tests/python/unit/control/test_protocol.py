from __future__ import annotations

import io
import json
import tempfile
import unittest
from pathlib import Path

from elba_control.protocol.errors import ControlError
from elba_control.protocol.framing import FrameStreamReader, decode_bytes, encode_frame
from elba_control.protocol.handshake import ServerHello, negotiate
from elba_control.protocol.routes import RouteCatalog


WORKSPACE = Path(__file__).resolve().parents[4]


class ProtocolTests(unittest.TestCase):
    def test_utf8_length_prefixed_frame_round_trip(self) -> None:
        value = {"type": "query", "label": "世界", "number": 7}
        self.assertEqual(value, decode_bytes(encode_frame(value)))

    def test_incremental_reader_and_oversize_rejection(self) -> None:
        encoded = encode_frame({"a": 1}) + encode_frame({"b": 2})
        reader = FrameStreamReader(max_bytes=100)
        self.assertEqual([], reader.feed(encoded[:3]))
        self.assertEqual([{"a": 1}, {"b": 2}], reader.feed(encoded[3:]))
        with self.assertRaises(ControlError):
            decode_bytes((101).to_bytes(4, "big") + b"{}", max_bytes=100)

    def test_normative_route_catalog_is_complete_and_deterministic(self) -> None:
        catalog = RouteCatalog.load(WORKSPACE / "contracts/v3/protocol/route-catalog.json")
        queries = [item for item in catalog.entries if item.kind == "query"]
        commands = [item for item in catalog.entries if item.kind == "command"]
        self.assertEqual(81, len(queries))
        self.assertEqual(69, len(commands))
        self.assertEqual(len(catalog.entries), len({item.key for item in catalog.entries}))
        self.assertEqual("world_execution.start", catalog.resolve("POST", "/api/v3/commands/world_execution.start").command_type)

    def test_handshake_binds_all_contract_identity_fields(self) -> None:
        hello = ServerHello("3.0", "3.0.0", "a" * 64, "b" * 64, "control", "3.0.0", 1, "python", "c" * 64, "module", "d" * 64, ("query:x:y",))
        component_ref = {
            "ref_type": "object", "object_id": "urn:elba:gui:test", "revision_id": "3.0.0",
            "sha256": "e" * 64, "schema_sha256": None, "artifact_path_hint": None,
            "valid_time": None, "selector": None,
        }
        request = {
            "protocol_version": "3.0", "component_identity_ref": component_ref,
            "executable_sha256": "f" * 64, "schema_catalog_sha256": "a" * 64,
            "supported_capabilities": ["query:x:y"], "nonce": "client-nonce",
        }
        accepted = negotiate(request, hello)
        self.assertEqual("ACCEPTED", accepted["status"])
        self.assertEqual(["query:x:y"], accepted["accepted_capabilities"])
        rebound = negotiate(
            {
                **request,
                "component_identity_ref": {
                    **component_ref,
                    "object_id": "urn:elba:gui:different-client",
                },
            },
            hello,
        )
        self.assertNotEqual(accepted["session_id"], rebound["session_id"])
        with self.assertRaises(ControlError):
            negotiate({**request, "schema_catalog_sha256": "0" * 64}, hello)


if __name__ == "__main__":
    unittest.main()
