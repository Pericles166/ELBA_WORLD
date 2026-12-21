#!/usr/bin/env python3
from __future__ import annotations

"""Fail-closed Day-1 launcher.

The sealed package is intentionally *not* launch authority.  This entrypoint
will not construct or advance an HWS core unless a later, separate authority
record binds the exact frozen execution and launch configuration identities.
"""

import argparse
import copy
import hashlib
from pathlib import Path
from typing import Any

from common import (
    DAY1_BOUNDARY,
    actual_federates,
    canonical_json_bytes,
    extracted_baseline,
    file_sha256,
    imported_hws,
    load_json,
    package_root,
    write_json,
)


LAUNCH_CONFIG = "launch/EUROPE1890_DAY1_LAUNCH_CONFIG.json"
CHECKPOINT = "checkpoint/EUROPE1890_PRELAUNCH_CHECKPOINT.json"


class LaunchAuthorityError(RuntimeError):
    pass


class RuntimeRepresentationError(RuntimeError):
    pass


_ALLOWED_CONTRACT_CONTAINER_FIELDS = ("reads", "writes")


def _require_exact_value(expected: Any, actual: Any, path: str) -> None:
    if type(expected) is not type(actual) or expected != actual:
        raise RuntimeRepresentationError(f"runtime descriptor mismatch at {path}")


def build_runtime_compatible_execution_manifest(
    stored_manifest: dict[str, Any],
    runtime_descriptors: list[dict[str, Any]],
) -> tuple[dict[str, Any], dict[str, Any]]:
    """Bridge only the known JSON-list/runtime-tuple contract representation.

    Every descriptor field is compared against the frozen stored manifest before
    the two approved contract containers are converted in a deep in-memory copy.
    The runtime descriptors are never substituted wholesale into the manifest.
    """

    if type(stored_manifest) is not dict:
        raise RuntimeRepresentationError("stored execution manifest is not an object")
    stored_descriptors = stored_manifest.get("federates")
    if type(stored_descriptors) is not list:
        raise RuntimeRepresentationError("stored federate descriptors are not a JSON array")
    if type(runtime_descriptors) is not list:
        raise RuntimeRepresentationError("runtime federate descriptors are not a list")
    if len(stored_descriptors) != len(runtime_descriptors):
        raise RuntimeRepresentationError("runtime federate descriptor count mismatch")

    compatible = copy.deepcopy(stored_manifest)
    compatible_descriptors = compatible["federates"]
    normalized_paths: list[str] = []

    for index, (stored, runtime) in enumerate(zip(stored_descriptors, runtime_descriptors)):
        base = f"federates[{index}]"
        if type(stored) is not dict or type(runtime) is not dict:
            raise RuntimeRepresentationError(f"descriptor is not an object at {base}")
        if set(stored) != set(runtime):
            raise RuntimeRepresentationError(f"runtime descriptor field set mismatch at {base}")

        for field in stored:
            if field == "contract":
                continue
            _require_exact_value(stored[field], runtime[field], f"{base}.{field}")

        stored_contract = stored.get("contract")
        runtime_contract = runtime.get("contract")
        if type(stored_contract) is not dict or type(runtime_contract) is not dict:
            raise RuntimeRepresentationError(f"contract is not an object at {base}.contract")
        if set(stored_contract) != set(runtime_contract):
            raise RuntimeRepresentationError(f"contract field set mismatch at {base}.contract")

        for field in stored_contract:
            path = f"{base}.contract.{field}"
            stored_value = stored_contract[field]
            runtime_value = runtime_contract[field]
            if field in _ALLOWED_CONTRACT_CONTAINER_FIELDS:
                if type(stored_value) is not list or type(runtime_value) is not tuple:
                    raise RuntimeRepresentationError(
                        f"unapproved contract container representation at {path}"
                    )
                if stored_value != list(runtime_value):
                    raise RuntimeRepresentationError(f"runtime descriptor mismatch at {path}")
                compatible_descriptors[index]["contract"][field] = tuple(stored_value)
                normalized_paths.append(path)
            else:
                _require_exact_value(stored_value, runtime_value, path)

    if compatible_descriptors != runtime_descriptors:
        raise RuntimeRepresentationError(
            "runtime-compatible manifest does not exactly match runtime descriptors"
        )

    stored_canonical = canonical_json_bytes(stored_manifest)
    compatible_canonical = canonical_json_bytes(compatible)
    if stored_canonical != compatible_canonical:
        raise RuntimeRepresentationError(
            "runtime representation bridge changed canonical execution-manifest JSON"
        )
    if compatible.get("execution_id") != stored_manifest.get("execution_id"):
        raise RuntimeRepresentationError("runtime representation bridge changed Execution ID")

    evidence = {
        "descriptor_count": len(stored_descriptors),
        "raw_representation_mismatch_detected": stored_descriptors != runtime_descriptors,
        "normalized_paths": normalized_paths,
        "normalized_path_count": len(normalized_paths),
        "canonical_json_sha256": hashlib.sha256(stored_canonical).hexdigest(),
        "canonical_json_byte_equivalent": True,
        "execution_id": stored_manifest.get("execution_id"),
        "execution_id_unchanged": True,
    }
    return compatible, evidence


def validate_external_launch_authority(
    authority: dict,
    *,
    authority_file_sha256: str,
    expected_authority_file_sha256: str,
    expected_execution_id: str,
    expected_launch_config_sha256: str,
) -> None:
    if authority_file_sha256 != expected_authority_file_sha256:
        raise LaunchAuthorityError("external authority artifact SHA-256 was not explicitly bound")
    required = {
        "schema": "EUROPE1890-DAY1-LAUNCH-AUTHORITY-1",
        "decision": "DAY-1 LAUNCH AUTHORIZED",
        "project": "ELBA_WORLD_EUROPE_1890",
        "authority_class": "PROJECT_AUTHOR_OR_DELEGATED_MAIN_GOVERNANCE",
        "execution_id": expected_execution_id,
        "launch_config_sha256": expected_launch_config_sha256,
        "effective_not_before": DAY1_BOUNDARY,
    }
    mismatches = [key for key, expected in required.items() if authority.get(key) != expected]
    if mismatches:
        raise LaunchAuthorityError(
            "external launch authority does not bind the sealed package: "
            + ", ".join(sorted(mismatches))
        )
    if authority.get("self_granted") is not False:
        raise LaunchAuthorityError("self-granted launch authority is prohibited")
    if authority.get("status") != "FORMAL_PROJECT_AUTHORITY_GRANT":
        raise LaunchAuthorityError("authority record is not a formal project-author grant")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--root", type=Path, default=package_root())
    parser.add_argument("--authority", type=Path, required=True)
    parser.add_argument("--authority-sha256", required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    root = args.root.resolve()
    launch_path = root / LAUNCH_CONFIG
    launch = load_json(launch_path)
    authority_path = args.authority.resolve()
    authority = load_json(authority_path)
    validate_external_launch_authority(
        authority,
        authority_file_sha256=file_sha256(authority_path),
        expected_authority_file_sha256=args.authority_sha256,
        expected_execution_id=launch["hws_execution_manifest"]["execution_id"],
        expected_launch_config_sha256=file_sha256(launch_path),
    )

    months = int(launch["planned_launch_batch_months"])
    if months != 1:
        raise LaunchAuthorityError("sealed first launch batch must be exactly one month")
    output = args.output.resolve()
    if output.exists():
        raise LaunchAuthorityError("launch output target already exists; overwrite prohibited")
    output.mkdir(parents=True, exist_ok=False)

    with extracted_baseline(root) as paths, imported_hws(paths):
        from hws32.checkpoint import read_checkpoint, write_checkpoint
        from hws32.core import HWS32Core, federate_descriptor

        federates = actual_federates()
        runtime_descriptors = [federate_descriptor(federate) for federate in federates]
        runtime_execution_manifest, _bridge_evidence = (
            build_runtime_compatible_execution_manifest(
                launch["hws_execution_manifest"], runtime_descriptors
            )
        )
        checkpoint = read_checkpoint(root / CHECKPOINT)
        core = HWS32Core(
            checkpoint["state"],
            master_seed=int(checkpoint["master_seed"]),
            existing_events=checkpoint["events"],
            genesis_state=checkpoint["genesis_state"],
            realization_manifest=launch["realization_manifest"],
            execution_manifest=runtime_execution_manifest,
        )
        core.contribution_log = checkpoint["contributions"]
        core.run(federates, months)
        write_json(output / "EUROPE1890_DAY1_POST_BATCH_STATE.json", core.state)
        write_json(output / "EUROPE1890_DAY1_POST_BATCH_EVENTS.json", core.event_log)
        write_checkpoint(
            core.state,
            core.event_log,
            core.contribution_log,
            output / "EUROPE1890_DAY1_POST_BATCH_CHECKPOINT.json",
            master_seed=int(core.master_seed),
            genesis_state=core.genesis_state,
        )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
