from __future__ import annotations

import unittest

from elba_ehs.api.commands import COMMAND_CAPABILITIES
from elba_ehs.permissions.authorization import Authorizer
from elba_ehs.permissions.capabilities import EHS_FORBIDDEN_CAPABILITIES

from .fixtures import snapshot


class EHSBoundaryTests(unittest.TestCase):
    def test_even_explicit_external_grants_cannot_enable_simulation_controls(self) -> None:
        authorizer = Authorizer()
        for capability in EHS_FORBIDDEN_CAPABILITIES:
            permission = snapshot(capability)
            decision = authorizer.evaluate(permission, capability, "any-world")
            self.assertFalse(decision.allowed, capability)
            self.assertEqual("EHS_BOUNDARY_FORBIDS_CAPABILITY", decision.reason_code)

    def test_ehs_can_request_but_cannot_grant_publication(self) -> None:
        self.assertIn("product.request_publication", COMMAND_CAPABILITIES)
        self.assertNotIn("product.publish", COMMAND_CAPABILITIES)
        self.assertNotIn("PUBLICATION_SIGN", {capability.value for capability in COMMAND_CAPABILITIES.values()})
