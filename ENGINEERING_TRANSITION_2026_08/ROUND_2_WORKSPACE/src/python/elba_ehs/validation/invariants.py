from __future__ import annotations

import ast
from pathlib import Path
from typing import Iterable

from ..catalog.store import EHSObjectStore
from ..core import EHSValidationError, ObjectRef


FORBIDDEN_MODULE_PREFIXES = ("elba_world_runtime", "elba_control", "hwsctl", "tranchectl")
ALLOWED_SHARED_FOUNDATION_MODULES = frozenset({"elba_world_runtime.canonical_json"})
ALLOWED_CONTRACT_BOUNDARY_MODULES = frozenset(
    {
        "elba_world_runtime.contracts",
        "elba_world_runtime.generated_contracts",
        "elba_world_runtime.identity",
        "elba_world_runtime.observation",
    }
)


def assert_no_controller_dependencies(package_root: Path) -> None:
    for source_file in package_root.rglob("*.py"):
        tree = ast.parse(source_file.read_text(encoding="utf-8"), filename=str(source_file))
        for node in ast.walk(tree):
            names: list[str] = []
            if isinstance(node, ast.Import):
                names = [alias.name for alias in node.names]
            elif isinstance(node, ast.ImportFrom) and node.module:
                names = [node.module]
            for name in names:
                if name in ALLOWED_SHARED_FOUNDATION_MODULES or name in ALLOWED_CONTRACT_BOUNDARY_MODULES:
                    continue
                if name.startswith(FORBIDDEN_MODULE_PREFIXES):
                    raise EHSValidationError(
                        "EHS_CONTROLLER_DEPENDENCY_FORBIDDEN", f"{source_file.name} imports {name}"
                    )


def validate_ref_closure(store: EHSObjectStore, refs: Iterable[ObjectRef]) -> tuple[ObjectRef, ...]:
    missing: list[ObjectRef] = []
    for ref in refs:
        try:
            store.resolve(ref)
        except KeyError:
            missing.append(ref)
    return tuple(missing)
