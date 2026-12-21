from __future__ import annotations

import unittest

from elba_ehs.api.commands import CommandContext, EHSCommandService
from elba_ehs.catalog.store import EHSObjectStore
from elba_ehs.core import EHSValidationError, object_ref_for
from elba_ehs.permissions.capabilities import Capability

from .fixtures import NOW, charter, ref, snapshot


def context(permission, key: str = "key-1") -> CommandContext:
    return CommandContext(
        "command-1",
        key,
        permission.principal_id,
        permission.session_id,
        permission,
        object_ref_for("permission-snapshot", permission.snapshot_id, 1, permission),
        ref("authority", "research-authority"),
        NOW,
        "correlation-1",
    )


class DefaultDenyCommandTests(unittest.TestCase):
    def test_no_role_label_or_empty_snapshot_allows_write(self) -> None:
        service = EHSCommandService(EHSObjectStore())
        value = charter()
        with self.assertRaisesRegex(EHSValidationError, "EHS_PERMISSION_DENIED"):
            service.append(
                command_type="charter.create",
                kind="research-charter",
                object_id=value.charter_id,
                revision=1,
                value=value,
                context=context(snapshot()),
            )

    def test_explicit_capability_commits_once_and_is_idempotent(self) -> None:
        service = EHSCommandService(EHSObjectStore())
        value = charter()
        permission = snapshot(Capability.CHARTER_DRAFT.value)
        command_context = context(permission)
        first = service.append(
            command_type="charter.create",
            kind="research-charter",
            object_id=value.charter_id,
            revision=1,
            value=value,
            context=command_context,
        )
        second = service.append(
            command_type="charter.create",
            kind="research-charter",
            object_id=value.charter_id,
            revision=1,
            value=value,
            context=command_context,
        )
        self.assertEqual(first, second)
        self.assertEqual(1, len(service.store.records()))

    def test_no_simulation_command_route_exists(self) -> None:
        service = EHSCommandService(EHSObjectStore())
        with self.assertRaisesRegex(EHSValidationError, "EHS_COMMAND_NOT_SUPPORTED"):
            service.append(
                command_type="simulation.run",
                kind="world",
                object_id="actual",
                revision=1,
                value={},
                context=context(snapshot("SIMULATION_CONTROL")),
            )
