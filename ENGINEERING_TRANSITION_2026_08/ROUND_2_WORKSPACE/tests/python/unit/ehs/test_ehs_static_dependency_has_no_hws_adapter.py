from __future__ import annotations

from pathlib import Path
import unittest

import elba_ehs
from elba_ehs.validation.invariants import (
    ALLOWED_SHARED_FOUNDATION_MODULES,
    assert_no_controller_dependencies,
)


class StaticDependencyTests(unittest.TestCase):
    def test_package_has_no_hws_or_control_import(self) -> None:
        root = Path(elba_ehs.__file__).resolve().parent
        assert_no_controller_dependencies(root)
        self.assertEqual(
            frozenset({"elba_world_runtime.canonical_json"}),
            ALLOWED_SHARED_FOUNDATION_MODULES,
        )
        forbidden_path_names = {"hws35", "hwsctl", "tranchectl", "adapters"}
        self.assertFalse(any(path.name.casefold() in forbidden_path_names for path in root.rglob("*")))
