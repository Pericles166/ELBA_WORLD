"""Generate or verify a complete, hash-bound Round-2 evidence index.

Completion is derived from the explicit WP18/WP19 phase contract; callers
cannot turn an incomplete inventory into ``COMPLETE`` with a free-form flag.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import sys
import uuid
from pathlib import Path
from typing import Any, Iterable, Mapping


ROOT = Path(__file__).resolve().parents[1]
EVIDENCE_ROOT = ROOT / "evidence"
INDEX = EVIDENCE_ROOT / "EVIDENCE_INDEX.json"
WP19_RELEASE_MANIFEST = EVIDENCE_ROOT / "release/ELBA_WORLD_V3_RELEASE_CANDIDATE_MANIFEST.json"
PRETERMINAL_BINDING_FIELD = "evidence_preterminal_content_root_sha256"
FILE_ATTRIBUTE_REPARSE_POINT = 0x400
WP18_REQUIRED_FIXED_PATHS = frozenset({
    "evidence/conformance/architecture-conformance-index.json",
    "evidence/qualification-candidates/qualification-subject-manifest.json",
    "evidence/qualification-candidates/qualification-candidate-index.json",
    "evidence/qualification-candidates/qualification-invalidation-graph.json",
    "evidence/reproducibility/wp18-conformance-reproducibility.json",
    "evidence/tests/nonofficial-e2e-summary.json",
})
WP19_REQUIRED_RELEASE_PATHS = frozenset({
    "evidence/release/ELBA_WORLD_V3_ACTIVATION_GATE_MATRIX.json",
    "evidence/release/ELBA_WORLD_V3_CLAIM_REGISTER.json",
    "evidence/release/ELBA_WORLD_V3_CLEAN_BUILD_RECEIPT.json",
    "evidence/release/ELBA_WORLD_V3_CONTROL_CENTER_COMPONENT_MANIFEST.json",
    "evidence/release/ELBA_WORLD_V3_LIMITATIONS_REGISTER.json",
    "evidence/release/ELBA_WORLD_V3_MIGRATION_DRY_RUN_RECEIPT.json",
    "evidence/release/ELBA_WORLD_V3_MIGRATION_PACKAGE_MANIFEST.json",
    "evidence/release/ELBA_WORLD_V3_PACKAGE_MANIFEST.json",
    "evidence/release/ELBA_WORLD_V3_RELEASE_CANDIDATE_MANIFEST.json",
    "evidence/release/ELBA_WORLD_V3_ROLLBACK_PACKAGE_MANIFEST.json",
    "evidence/release/ELBA_WORLD_V3_ROLLBACK_REHEARSAL.json",
    "evidence/release/ELBA_WORLD_V3_RUNTIME_MANIFEST.json",
    "evidence/release/ELBA_WORLD_V3_SBOM.spdx.json",
    "evidence/release/ELBA_WORLD_V3_SOURCE_MANIFEST.json",
    "evidence/release/ELBA_WORLD_V3_UNGRANTED_AUTHORITY_LIST.json",
})


class EvidenceIndexError(RuntimeError):
    """The evidence tree is incomplete, unsafe, or internally inconsistent."""


def sha256_bytes(payload: bytes) -> str:
    return hashlib.sha256(payload).hexdigest()


def canonical_sha(value: Any) -> str:
    return sha256_bytes(
        json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode("utf-8")
    )


def _relative(path: Path) -> str:
    return path.relative_to(ROOT).as_posix()


def _is_reparse_point(path: Path) -> bool:
    try:
        return bool(getattr(path.lstat(), "st_file_attributes", 0) & FILE_ATTRIBUTE_REPARSE_POINT)
    except OSError as error:
        raise EvidenceIndexError(f"cannot inspect evidence path: {path}: {error}") from error


def _assert_safe_path(path: Path) -> None:
    evidence_root = EVIDENCE_ROOT.resolve()
    try:
        resolved = path.resolve(strict=True)
    except OSError as error:
        raise EvidenceIndexError(f"cannot resolve evidence path: {path}: {error}") from error
    if not resolved.is_relative_to(evidence_root):
        raise EvidenceIndexError(f"evidence path escapes evidence root: {path}")
    cursor = path
    while cursor != EVIDENCE_ROOT:
        if cursor.is_symlink() or _is_reparse_point(cursor):
            raise EvidenceIndexError(f"symlink/reparse evidence path is prohibited: {_relative(cursor)}")
        cursor = cursor.parent


def _is_partial_index(path: Path) -> bool:
    return path.parent == EVIDENCE_ROOT and path.name.startswith(f".{INDEX.name}.partial-")


def evidence_paths() -> tuple[Path, ...]:
    if not EVIDENCE_ROOT.is_dir():
        raise EvidenceIndexError("evidence root is missing")
    _assert_safe_path(EVIDENCE_ROOT)
    collected: list[Path] = []
    seen_casefold: dict[str, str] = {}
    for directory, directory_names, file_names in os.walk(EVIDENCE_ROOT, topdown=True, followlinks=False):
        parent = Path(directory)
        _assert_safe_path(parent)
        for name in tuple(directory_names):
            _assert_safe_path(parent / name)
        for name in file_names:
            path = parent / name
            if path == INDEX or _is_partial_index(path):
                continue
            _assert_safe_path(path)
            relative = _relative(path)
            key = relative.casefold()
            if key in seen_casefold and seen_casefold[key] != relative:
                raise EvidenceIndexError(
                    f"case-insensitive evidence path collision: {seen_casefold[key]} vs {relative}"
                )
            seen_casefold[key] = relative
            collected.append(path)
    return tuple(sorted(collected, key=lambda item: _relative(item).casefold()))


def _media_type(path: Path) -> str:
    return {
        ".json": "application/json",
        ".md": "text/markdown",
        ".png": "image/png",
        ".zip": "application/zip",
    }.get(path.suffix.casefold(), "application/octet-stream")


def entry(path: Path) -> dict[str, Any]:
    payload = path.read_bytes()
    result: dict[str, Any] = {
        "artifact_id": f"urn:elba:v3:evidence:{sha256_bytes(payload)}",
        "path": _relative(path),
        "bytes": len(payload),
        "sha256": sha256_bytes(payload),
        "media_type": _media_type(path),
    }
    if path.suffix.casefold() == ".json":
        try:
            value = json.loads(payload.decode("utf-8-sig"))
        except (UnicodeError, json.JSONDecodeError) as error:
            raise EvidenceIndexError(f"invalid evidence JSON {_relative(path)}: {error}") from error
        result["canonical_sha256"] = canonical_sha(value)
        if isinstance(value, dict):
            result["schema"] = value.get("schema")
            result["status"] = value.get("status")
            result["official"] = value.get("official")
    return result


def _select_json_pointer(document: Any, selector: str) -> Any:
    if selector == "":
        return document
    if not selector.startswith("/"):
        raise EvidenceIndexError(f"JSON pointer is not absolute: {selector!r}")
    current = document
    for raw in selector[1:].split("/"):
        token = raw.replace("~1", "/").replace("~0", "~")
        if isinstance(current, list):
            try:
                current = current[int(token)]
            except (ValueError, IndexError) as error:
                raise EvidenceIndexError(f"JSON pointer list token is invalid: {selector!r}") from error
        elif isinstance(current, dict) and token in current:
            current = current[token]
        else:
            raise EvidenceIndexError(f"JSON pointer does not resolve: {selector!r}")
    return current


def _walk_json(value: Any) -> Iterable[Mapping[str, Any]]:
    if isinstance(value, dict):
        yield value
        for child in value.values():
            yield from _walk_json(child)
    elif isinstance(value, list):
        for child in value:
            yield from _walk_json(child)


def _resolve_evidence_reference(path_text: str) -> Path:
    if not path_text.startswith("evidence/"):
        raise EvidenceIndexError(f"internal evidence reference has an invalid path: {path_text!r}")
    target = ROOT / path_text
    if not target.is_file():
        raise EvidenceIndexError(f"internal evidence reference target is missing: {path_text}")
    _assert_safe_path(target)
    return target


def re_full_sha256(value: Any) -> bool:
    return isinstance(value, str) and len(value) == 64 and all(character in "0123456789abcdef" for character in value)


def validate_internal_references(paths: Iterable[Path]) -> None:
    for source in paths:
        if source.suffix.casefold() != ".json":
            continue
        try:
            document = json.loads(source.read_text(encoding="utf-8-sig"))
        except (OSError, UnicodeError, json.JSONDecodeError) as error:
            raise EvidenceIndexError(f"invalid evidence JSON {_relative(source)}: {error}") from error
        for record in _walk_json(document):
            artifact_hint = record.get("artifact_path_hint")
            if isinstance(artifact_hint, str) and artifact_hint.startswith("evidence/"):
                target = _resolve_evidence_reference(artifact_hint)
                declared = record.get("sha256")
                selector = record.get("selector")
                if not re_full_sha256(declared):
                    raise EvidenceIndexError(f"artifact reference has no exact SHA-256: {_relative(source)}:{artifact_hint}")
                if selector is None:
                    observed = sha256_bytes(target.read_bytes())
                elif isinstance(selector, str) and target.suffix.casefold() == ".json":
                    selected = _select_json_pointer(json.loads(target.read_text(encoding="utf-8-sig")), selector)
                    observed = canonical_sha(selected)
                else:
                    raise EvidenceIndexError(
                        f"selected evidence reference is not a JSON artifact: {_relative(source)}:{artifact_hint}"
                    )
                if declared != observed:
                    raise EvidenceIndexError(
                        f"artifact reference drift: {_relative(source)}:{artifact_hint}:{selector}"
                    )
                continue

            direct_path = record.get("path")
            declared = record.get("sha256")
            if (
                isinstance(direct_path, str)
                and direct_path.startswith("evidence/")
                and re_full_sha256(declared)
            ):
                target = _resolve_evidence_reference(direct_path)
                if declared != sha256_bytes(target.read_bytes()):
                    raise EvidenceIndexError(f"direct evidence reference drift: {_relative(source)}:{direct_path}")
                if "bytes" in record and record.get("bytes") != target.stat().st_size:
                    raise EvidenceIndexError(f"direct evidence reference byte-count drift: {_relative(source)}:{direct_path}")


def _content_root(entries: Iterable[Mapping[str, Any]]) -> str:
    return canonical_sha([
        {"path": item["path"], "sha256": item["sha256"]}
        for item in entries
    ])


def _validate_qualification_artifacts(
    records: list[Any],
    path_set: set[str],
    *,
    path_prefix: str,
    identity_field: str,
) -> set[str]:
    artifact_paths: set[str] = set()
    for record in records:
        artifact = record.get("artifact") if isinstance(record, dict) else None
        relative = artifact.get("path") if isinstance(artifact, dict) else None
        declared_sha = artifact.get("sha256") if isinstance(artifact, dict) else None
        if (
            not isinstance(relative, str)
            or not relative.startswith(path_prefix)
            or not relative.endswith(".json")
            or relative not in path_set
            or not re_full_sha256(declared_sha)
            or record.get("status") != "CANDIDATE"
            or not isinstance(record.get(identity_field), str)
        ):
            raise EvidenceIndexError(f"qualification {identity_field} artifact record is malformed")
        target = _resolve_evidence_reference(relative)
        payload = target.read_bytes()
        if declared_sha != sha256_bytes(payload):
            raise EvidenceIndexError(f"qualification artifact hash drift: {relative}")
        if "bytes" in artifact and artifact.get("bytes") != len(payload):
            raise EvidenceIndexError(f"qualification artifact byte-count drift: {relative}")
        try:
            document = json.loads(payload.decode("utf-8-sig"))
        except (UnicodeError, json.JSONDecodeError) as error:
            raise EvidenceIndexError(f"qualification artifact JSON is invalid: {relative}: {error}") from error
        if (
            not isinstance(document, dict)
            or document.get(identity_field) != record.get(identity_field)
            or document.get("status") != "CANDIDATE"
        ):
            raise EvidenceIndexError(f"qualification artifact identity/status drift: {relative}")
        if relative in artifact_paths:
            raise EvidenceIndexError(f"qualification artifact path is duplicated: {relative}")
        artifact_paths.add(relative)
    return artifact_paths


def _validate_phase_completion(phase: str, paths: tuple[Path, ...]) -> dict[str, Any]:
    path_set = {_relative(path) for path in paths}
    missing_fixed = sorted(WP18_REQUIRED_FIXED_PATHS - path_set)
    if missing_fixed:
        raise EvidenceIndexError(f"{phase} completion evidence is missing fixed artifacts: {missing_fixed}")
    qualification_path = ROOT / "evidence/qualification-candidates/qualification-candidate-index.json"
    try:
        qualification = json.loads(qualification_path.read_text(encoding="utf-8-sig"))
    except (OSError, UnicodeError, json.JSONDecodeError) as error:
        raise EvidenceIndexError(f"cannot read WP18 qualification completion index: {error}") from error
    candidates = qualification.get("candidates") if isinstance(qualification, dict) else None
    profiles = qualification.get("primary_profiles") if isinstance(qualification, dict) else None
    if (
        not isinstance(candidates, list)
        or len(candidates) != 23
        or not isinstance(profiles, list)
        or len(profiles) != 5
        or qualification.get("status") != "Q0_QUALIFICATION_READY_CANDIDATE_ONLY"
        or qualification.get("candidate_only") is not True
    ):
        raise EvidenceIndexError("WP18 qualification completion index is not the exact 23-candidate/5-profile set")
    candidate_paths = _validate_qualification_artifacts(
        candidates,
        path_set,
        path_prefix="evidence/qualification-candidates/candidate-",
        identity_field="candidate_id",
    )
    profile_paths = _validate_qualification_artifacts(
        profiles,
        path_set,
        path_prefix="evidence/qualification-candidates/profiles/profile-",
        identity_field="profile_id",
    )
    qualification_paths = candidate_paths | profile_paths
    if len(qualification_paths) != 28:
        raise EvidenceIndexError("WP18 qualification candidate/profile artifacts are incomplete")

    release_paths = {path for path in path_set if path.startswith("evidence/release/")}
    if phase == "WP18" and release_paths:
        raise EvidenceIndexError("WP18 completion cannot contain later WP19 release evidence")
    if phase == "WP19" and release_paths != WP19_REQUIRED_RELEASE_PATHS:
        raise EvidenceIndexError(
            "WP19 release evidence set is inexact: "
            f"missing={sorted(WP19_REQUIRED_RELEASE_PATHS - release_paths)} "
            f"extra={sorted(release_paths - WP19_REQUIRED_RELEASE_PATHS)}"
        )
    return {
        "candidate_artifact_count": 23,
        "fixed_artifact_paths": sorted(WP18_REQUIRED_FIXED_PATHS),
        "primary_profile_artifact_count": 5,
        "release_artifact_count": len(release_paths),
        "status": "EXACT_PHASE_COMPLETION_CONTRACT_SATISFIED",
    }


def build(phase: str) -> dict[str, Any]:
    if phase not in {"WP18", "WP19"}:
        raise EvidenceIndexError(f"unsupported evidence completion phase: {phase!r}")
    paths = evidence_paths()
    validate_internal_references(paths)
    completion_basis = _validate_phase_completion(phase, paths)
    release_relative = _relative(WP19_RELEASE_MANIFEST)
    path_set = {_relative(path) for path in paths}
    if phase == "WP18" and release_relative in path_set:
        raise EvidenceIndexError("WP18 evidence index cannot include the later WP19 terminal release manifest")
    if phase == "WP19" and release_relative not in path_set:
        raise EvidenceIndexError("WP19 terminal release manifest is missing")

    all_entries = [entry(path) for path in paths]
    preterminal_entries = [item for item in all_entries if item["path"] != release_relative]
    preterminal_root = _content_root(preterminal_entries)
    terminal_layer: dict[str, Any]
    if phase == "WP19":
        release_document = json.loads(WP19_RELEASE_MANIFEST.read_text(encoding="utf-8-sig"))
        if not isinstance(release_document, dict) or release_document.get(PRETERMINAL_BINDING_FIELD) != preterminal_root:
            raise EvidenceIndexError(
                f"WP19 release manifest must bind {PRETERMINAL_BINDING_FIELD} to the exact preterminal evidence root"
            )
        release_entry = next(item for item in all_entries if item["path"] == release_relative)
        terminal_layer = {
            "binding_field": PRETERMINAL_BINDING_FIELD,
            "included_paths": [release_relative],
            "release_manifest_sha256": release_entry["sha256"],
            "status": "ACYCLIC_TERMINAL_LAYER_BOUND",
        }
    else:
        terminal_layer = {
            "included_paths": [],
            "status": "NO_TERMINAL_RELEASE_LAYER_IN_WP18",
        }

    return {
        "schema": "ELBA-V3-EVIDENCE-INDEX-2",
        "version": "2.0.0",
        "status": "COMPLETE",
        "completion_phase": phase,
        "completion_basis": completion_basis,
        "entry_count": len(all_entries),
        "preterminal_content_root_sha256": preterminal_root,
        "content_root_sha256": _content_root(all_entries),
        "entries": all_entries,
        "terminal_layer": terminal_layer,
        "authority_disclaimer": {
            "implementation_evidence_grants_qualification": False,
            "implementation_evidence_grants_activation": False,
            "implementation_evidence_grants_official_execution": False,
            "implementation_evidence_grants_canon": False,
            "implementation_evidence_grants_publication": False,
        },
    }


def render(value: Any) -> str:
    return json.dumps(value, ensure_ascii=False, indent=2, sort_keys=True) + "\n"


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--write", action="store_true")
    group.add_argument("--check", action="store_true")
    parser.add_argument("--phase", choices=("WP18", "WP19"), required=True)
    args = parser.parse_args(argv)
    try:
        expected_document = build(args.phase)
        expected = render(expected_document)
        if args.write:
            temporary = INDEX.with_name(f".{INDEX.name}.partial-{uuid.uuid4().hex}")
            try:
                temporary.write_text(expected, encoding="utf-8", newline="\n")
                os.replace(temporary, INDEX)
            finally:
                temporary.unlink(missing_ok=True)
        elif not INDEX.is_file() or INDEX.read_text(encoding="utf-8") != expected:
            print("FAIL: evidence index is stale", file=sys.stderr)
            return 2
    except EvidenceIndexError as error:
        print(f"FAIL: {error}", file=sys.stderr)
        return 2
    print(json.dumps({
        "status": "PASS",
        "mode": "WRITE" if args.write else "CHECK",
        "phase": args.phase,
        "entry_count": expected_document["entry_count"],
    }, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
