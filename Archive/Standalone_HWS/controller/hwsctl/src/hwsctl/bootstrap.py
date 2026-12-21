from __future__ import annotations

import hashlib
import importlib.resources
from pathlib import Path
from typing import Any

from .config import _default_document
from .errors import IntegrityError
from .util import sha256_file

RESOURCES = {
    "windows_platform_qualification_v1.0.0.json": (
        "governance/EUROPE1890_WINDOWS_EXECUTION_PLATFORM_QUALIFICATION_v1.0.0.json",
        "bd6c6d2d8622767f62a9842ecdca3c17ff517017d5bee3571b8df41bb0aace32",
    ),
    "standing_delegation_v1.0.json": (
        "governance/ELBA_WORLD_MAIN_GOVERNANCE_STANDING_DELEGATION_v1.0.json",
        "46909f362e7f8ca4236495984942da626d0d0e187f49303f76e5296323b18af6",
    ),
    "continuation_qualification_v1.0.json": (
        "governance/ELBA_WORLD_OFFICIAL_LOCAL_CONTINUATION_AUTHORITY_QUALIFICATION_v1.0.json",
        "0f11006795a5a0a19ee4970ef8b26c9f1ee74ff634cbd540aca3e25b2964e48f",
    ),
    "january_canon_decision_v1.0.json": (
        "governance/ELBA_WORLD_JANUARY_1891_FREEZE_GATE_PROJECT_AUTHOR_DECISION_v1.0.json",
        "9ad9974ca468be4a262cf7a9dc8ce0cffbdb42935e5563429cd914a735dbb859",
    ),
    "official_mode_activation_authority_v1.0.json": (
        "governance/ELBA_WORLD_HWSCTL_V1_1_OFFICIAL_MODE_POLICY_ACTIVATION_AUTHORITY_v1.0.json",
        "ca9f6bef6e658a761928c606e7a12046d2c174f9d332e0f9b49e2633a8ce5cd8",
    ),
}


def _resource_bytes(name: str) -> bytes:
    return importlib.resources.files("hwsctl.defaults").joinpath(name).read_bytes()


def _install_exact(target: Path, payload: bytes, expected_sha256: str) -> str:
    actual = hashlib.sha256(payload).hexdigest()
    if actual != expected_sha256:
        raise IntegrityError(f"bundled bootstrap resource hash mismatch: {target.name}")
    if target.exists():
        if not target.is_file() or sha256_file(target) != expected_sha256:
            raise IntegrityError(f"bootstrap target exists with different content: {target}")
        return "UNCHANGED_ALREADY_EXACT"
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_bytes(payload)
    if sha256_file(target) != expected_sha256:
        raise IntegrityError(f"post-write hash mismatch: {target}")
    return "INSTALLED"


def initialize(root: Path) -> dict[str, Any]:
    root = root.resolve()
    config_target = root / "config/hwsctl/europe1890.json"
    if config_target.exists():
        config_status = "UNCHANGED_EXISTING_CONFIG"
    else:
        import json
        doc = _default_document()
        payload = (json.dumps(doc, ensure_ascii=False, indent=2) + "\n").encode("utf-8")
        config_target.parent.mkdir(parents=True, exist_ok=True)
        config_target.write_bytes(payload)
        config_status = "INSTALLED"

    installed = {}
    for resource_name, (relative_target, expected_sha) in RESOURCES.items():
        target = root / relative_target
        status = _install_exact(target, _resource_bytes(resource_name), expected_sha)
        installed[resource_name] = {
            "path": str(target),
            "sha256": expected_sha,
            "status": status,
        }

    return {
        "schema": "HWSCTL-INIT-1",
        "passed": True,
        "root": str(root),
        "config": {"path": str(config_target), "status": config_status},
        "governance_resources": installed,
    }
