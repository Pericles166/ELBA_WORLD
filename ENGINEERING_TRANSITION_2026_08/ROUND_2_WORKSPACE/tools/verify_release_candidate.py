"""Verify the frozen ELBA WORLD V3 release candidate from its evidence bindings."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any, Sequence

import release_candidate


ROOT = Path(__file__).absolute().parents[1]
CLEAN_RECEIPT = (
    ROOT / "evidence" / "release" / "ELBA_WORLD_V3_CLEAN_BUILD_RECEIPT.json"
)
RELEASE_MANIFEST = (
    ROOT / "evidence" / "release" / "ELBA_WORLD_V3_RELEASE_CANDIDATE_MANIFEST.json"
)


def _load_object(path: Path, label: str) -> dict[str, Any]:
    try:
        value = json.loads(path.read_text(encoding="utf-8-sig"))
    except (OSError, UnicodeError, json.JSONDecodeError) as exc:
        raise release_candidate.ReleaseError(f"{label} is absent or invalid") from exc
    if not isinstance(value, dict):
        raise release_candidate.ReleaseError(f"{label} is not a JSON object")
    return value


def _artifact_path(records: dict[str, Any], name: str) -> str:
    record = records.get(name)
    if not isinstance(record, dict):
        raise release_candidate.ReleaseError(f"selected release input is absent: {name}")
    path = record.get("path")
    if not isinstance(path, str) or not path or Path(path).is_absolute():
        raise release_candidate.ReleaseError(f"selected release input path is invalid: {name}")
    return path


def verification_arguments(
    *,
    release_reproduction_input: Path,
    require_final_tag: bool,
) -> list[str]:
    manifest = _load_object(RELEASE_MANIFEST, "release candidate manifest")
    clean_document = _load_object(CLEAN_RECEIPT, "clean-build receipt")
    clean = clean_document.get("clean_checkout_verification")
    if (
        manifest.get("schema") != "ELBA-V3-WP19-RELEASE-CANDIDATE-MANIFEST-1"
        or clean_document.get("schema") != "ELBA-V3-WP19-CLEAN-BUILD-RECEIPT-2"
        or not isinstance(clean, dict)
    ):
        raise release_candidate.ReleaseError("frozen release evidence schema is invalid")
    subject = manifest.get("subject")
    source = subject.get("source") if isinstance(subject, dict) else None
    source_commit = source.get("commit") if isinstance(source, dict) else None
    if not isinstance(source_commit, str) or not release_candidate.HEX40.fullmatch(source_commit):
        raise release_candidate.ReleaseError("frozen release source commit is invalid")
    selected = clean.get("selected_release_inputs")
    input_receipt = clean.get("input_receipt")
    if not isinstance(selected, dict) or not isinstance(input_receipt, dict):
        raise release_candidate.ReleaseError("clean-build selected inputs are invalid")
    arguments = [
        "--check",
        "--source-commit",
        source_commit,
        "--control-center-build-receipt",
        _artifact_path(selected, "control_center_build_receipt"),
        "--control-center-rehearsal-receipt",
        _artifact_path(selected, "control_center_rehearsal_receipt"),
        "--installer-security-result",
        _artifact_path(selected, "installer_security_result"),
        "--migration-dry-run-input",
        _artifact_path(selected, "migration_dry_run_input"),
        "--clean-build-input",
        _artifact_path({"input": input_receipt}, "input"),
        "--release-reproduction-input",
        str(release_reproduction_input),
        "--python-wheel",
        _artifact_path(selected, "python_wheel"),
    ]
    if require_final_tag:
        arguments.append("--require-final-tag")
    return arguments


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--release-reproduction-input", type=Path, required=True)
    parser.add_argument("--require-final-tag", action="store_true")
    args = parser.parse_args(argv)
    return release_candidate.main(
        verification_arguments(
            release_reproduction_input=args.release_reproduction_input,
            require_final_tag=args.require_final_tag,
        )
    )


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except (
        release_candidate.ReleaseError,
        OSError,
        KeyError,
        TypeError,
        ValueError,
    ) as exc:
        print(f"FAIL: {exc}", file=sys.stderr)
        raise SystemExit(2) from exc
