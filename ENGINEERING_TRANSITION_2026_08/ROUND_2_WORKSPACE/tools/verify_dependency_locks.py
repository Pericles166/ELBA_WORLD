"""Fail closed when dependency/toolchain locks are missing, stale, or untracked."""

from __future__ import annotations

import argparse
import json
import re
import shutil
import subprocess
import sys
import tomllib
import xml.etree.ElementTree as ET
from pathlib import Path
from typing import Any


ROOT = Path(__file__).resolve().parents[1]
CORE_FILES = ("pyproject.toml", "uv.lock", "global.json", "Directory.Packages.props")


def _relative(root: Path, path: Path) -> str:
    return path.relative_to(root).as_posix()


def _is_tracked(root: Path, path: Path) -> bool:
    result = subprocess.run(
        [
            "git",
            "-c",
            f"safe.directory={root}",
            "-C",
            str(root),
            "ls-files",
            "--error-unmatch",
            "--",
            _relative(root, path),
        ],
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
        check=False,
    )
    return result.returncode == 0


def _python_document_errors(project: dict[str, Any], lock: dict[str, Any]) -> list[str]:
    errors: list[str] = []
    project_table = project.get("project")
    if not isinstance(project_table, dict):
        return ["pyproject.toml has no [project] table"]
    name = project_table.get("name")
    version = project_table.get("version")
    requires_python = project_table.get("requires-python")
    if not all(isinstance(value, str) and value for value in (name, version, requires_python)):
        errors.append("pyproject project name/version/requires-python must be explicit strings")

    if lock.get("version") != 1 or not isinstance(lock.get("revision"), int):
        errors.append("uv.lock format version/revision is unsupported or missing")
    if lock.get("requires-python") != requires_python:
        errors.append("uv.lock requires-python does not match pyproject.toml")

    packages = lock.get("package")
    if not isinstance(packages, list):
        errors.append("uv.lock has no package array")
        return errors
    roots = [
        item
        for item in packages
        if isinstance(item, dict)
        and item.get("name") == name
        and item.get("source") in ({"virtual": "."}, {"editable": "."})
    ]
    if len(roots) != 1:
        errors.append("uv.lock must contain exactly one virtual root package for pyproject")
        return errors
    root_package = roots[0]
    if root_package.get("version") != version:
        errors.append("uv.lock root version does not match pyproject.toml")

    declared = project_table.get("dependencies", [])
    if not isinstance(declared, list) or not all(isinstance(item, str) for item in declared):
        errors.append("pyproject dependencies must be an array of PEP 508 strings")
        return errors
    # An available uv executable performs the authoritative PEP 508 and graph
    # stale check. This deterministic normalization provides a fail-closed
    # structural check even on dependency-free/offline release hosts.
    declared_names = {
        re.split(r"[\s\[<>=!~;@]", requirement, maxsplit=1)[0].lower().replace("_", "-")
        for requirement in declared
    }
    locked_dependencies = root_package.get("dependencies", [])
    if not isinstance(locked_dependencies, list):
        errors.append("uv.lock root dependencies must be an array")
        return errors
    locked_names = {
        str(item.get("name", "")).lower().replace("_", "-")
        for item in locked_dependencies
        if isinstance(item, dict)
    }
    if declared_names != locked_names:
        errors.append("uv.lock root dependency identities do not match pyproject.toml")
    package_names = {
        str(item.get("name", "")).lower().replace("_", "-")
        for item in packages
        if isinstance(item, dict)
    }
    unresolved = sorted(locked_names - package_names)
    if unresolved:
        errors.append(f"uv.lock root dependencies have no locked package records: {unresolved}")

    package_versions = {
        str(item.get("name", "")).lower().replace("_", "-"): item.get("version")
        for item in packages
        if isinstance(item, dict)
    }

    declared_extras = project_table.get("optional-dependencies", {})
    locked_extras = root_package.get("optional-dependencies", {})
    if not isinstance(declared_extras, dict) or not isinstance(locked_extras, dict):
        errors.append("Python optional dependency tables must be objects")
        return errors
    if set(declared_extras) != set(locked_extras):
        errors.append("uv.lock optional dependency groups do not match pyproject.toml")
    for extra, requirements in declared_extras.items():
        if not isinstance(requirements, list) or not all(isinstance(item, str) for item in requirements):
            errors.append(f"pyproject optional dependency group is malformed: {extra}")
            continue
        expected = {
            re.split(r"[\s\[<>=!~;@]", requirement, maxsplit=1)[0].lower().replace("_", "-")
            for requirement in requirements
        }
        actual_items = locked_extras.get(extra, [])
        actual = {
            str(item.get("name", "")).lower().replace("_", "-")
            for item in actual_items
            if isinstance(item, dict)
        }
        if expected != actual:
            errors.append(f"uv.lock optional dependency identities differ for extra: {extra}")
        missing_packages = sorted(actual - package_names)
        if missing_packages:
            errors.append(f"uv.lock extra {extra} has no locked package records: {missing_packages}")
        for requirement in requirements:
            exact = re.fullmatch(r"\s*([A-Za-z0-9_.-]+)==([^\s;]+)\s*", requirement)
            if exact:
                dependency_name = exact.group(1).lower().replace("_", "-")
                if package_versions.get(dependency_name) != exact.group(2):
                    errors.append(
                        f"uv.lock exact version differs for {dependency_name} in extra: {extra}"
                    )

    metadata = root_package.get("metadata", {})
    provides_extras = metadata.get("provides-extras", []) if isinstance(metadata, dict) else []
    if set(provides_extras) != set(declared_extras):
        errors.append("uv.lock metadata provides-extras does not match pyproject.toml")
    metadata_requirements = metadata.get("requires-dist", []) if isinstance(metadata, dict) else []
    if not isinstance(metadata_requirements, list):
        errors.append("uv.lock metadata requires-dist must be an array")
    else:
        for extra, requirements in declared_extras.items():
            for requirement in requirements:
                dependency_name = re.split(r"[\s\[<>=!~;@]", requirement, maxsplit=1)[0].lower().replace("_", "-")
                if not any(
                    isinstance(item, dict)
                    and str(item.get("name", "")).lower().replace("_", "-") == dependency_name
                    and f"extra == '{extra}'" in str(item.get("marker", ""))
                    for item in metadata_requirements
                ):
                    errors.append(
                        f"uv.lock metadata does not bind {dependency_name} to extra: {extra}"
                    )
    return errors


def _python_lock_errors(root: Path) -> list[str]:
    try:
        project = tomllib.loads((root / "pyproject.toml").read_text(encoding="utf-8"))
        lock = tomllib.loads((root / "uv.lock").read_text(encoding="utf-8"))
    except (OSError, UnicodeError, tomllib.TOMLDecodeError) as exc:
        return [f"invalid Python project/lock TOML: {exc}"]
    return _python_document_errors(project, lock)


def _dotnet_inventory_errors(
    root: Path,
    projects: list[Path],
    locks: list[Path],
    *,
    exists: Any | None = None,
) -> list[str]:
    file_exists = exists or (lambda path: path.is_file())
    errors: list[str] = []
    lock_by_parent = {path.parent.resolve(): path for path in locks}
    project_by_parent: dict[Path, list[Path]] = {}
    for project in projects:
        project_by_parent.setdefault(project.parent.resolve(), []).append(project)
        expected = project.with_name("packages.lock.json")
        if not file_exists(expected):
            errors.append(f"missing lock for .NET project: {_relative(root, project)}")
    for lock in locks:
        siblings = project_by_parent.get(lock.parent.resolve(), [])
        if len(siblings) != 1:
            errors.append(
                f"orphan or ambiguous .NET lock: {_relative(root, lock)} has {len(siblings)} sibling projects"
            )
    if len(lock_by_parent) != len(locks):
        errors.append("multiple .NET locks resolve to the same project directory")
    return errors


def _dotnet_lock_errors(root: Path, projects: list[Path], locks: list[Path]) -> list[str]:
    errors = _dotnet_inventory_errors(root, projects, locks)

    for project in projects:
        lock_path = project.with_name("packages.lock.json")
        if not lock_path.is_file():
            continue
        try:
            document = json.loads(lock_path.read_text(encoding="utf-8"))
            if document.get("version") != 2 or not isinstance(document.get("dependencies"), dict):
                errors.append(f"invalid .NET lock structure: {_relative(root, lock_path)}")
                continue
            xml_root = ET.parse(project).getroot()
        except (OSError, UnicodeError, json.JSONDecodeError, ET.ParseError) as exc:
            errors.append(f"invalid .NET project/lock pair {_relative(root, project)}: {exc}")
            continue

        target_frameworks: list[str] = []
        for node in xml_root.iter():
            local_name = node.tag.rsplit("}", 1)[-1]
            if local_name == "TargetFramework" and node.text:
                target_frameworks.append(node.text.strip())
            elif local_name == "TargetFrameworks" and node.text:
                target_frameworks.extend(item.strip() for item in node.text.split(";") if item.strip())
        locked_frameworks = tuple(document["dependencies"])
        for framework in target_frameworks:
            if not any(value == framework or value.startswith(framework) for value in locked_frameworks):
                errors.append(
                    f".NET lock has no target matching {framework}: {_relative(root, lock_path)}"
                )

        direct_packages = {
            str(node.attrib.get("Include") or node.attrib.get("Update"))
            for node in xml_root.iter()
            if node.tag.rsplit("}", 1)[-1] == "PackageReference"
            and (node.attrib.get("Include") or node.attrib.get("Update"))
        }
        locked_direct = {
            package
            for framework in document["dependencies"].values()
            if isinstance(framework, dict)
            for package, metadata in framework.items()
            if isinstance(metadata, dict) and metadata.get("type") == "Direct"
        }
        if direct_packages != locked_direct:
            errors.append(
                f".NET direct dependency identities differ from lock: {_relative(root, project)}"
            )
    return errors


def verify(root: Path = ROOT, *, check_uv: bool = True) -> dict[str, Any]:
    root = root.resolve()
    projects = sorted(root.glob("src/dotnet/**/*.csproj"))
    locks = sorted(root.glob("src/dotnet/**/packages.lock.json"))
    required = [root / name for name in CORE_FILES]
    required.extend(locks)
    errors = [
        f"missing required dependency identity file: {_relative(root, path)}"
        for path in required[:4]
        if not path.is_file()
    ]

    if not errors:
        errors.extend(_python_lock_errors(root))
        try:
            sdk = json.loads((root / "global.json").read_text(encoding="utf-8"))["sdk"]["version"]
            if not re.fullmatch(r"\d+\.\d+\.\d+", sdk):
                errors.append("global.json SDK is not exact")
        except (OSError, UnicodeError, json.JSONDecodeError, KeyError, TypeError) as exc:
            errors.append(f"invalid global.json SDK binding: {exc}")

    errors.extend(_dotnet_lock_errors(root, projects, locks))

    track_subjects = [path for path in [*required[:4], *projects, *locks] if path.is_file()]
    for path in track_subjects:
        if not _is_tracked(root, path):
            errors.append(f"dependency identity file is untracked: {_relative(root, path)}")

    uv_executable = shutil.which("uv") if check_uv else None
    uv_check = "NOT_AVAILABLE"
    if uv_executable and not errors:
        result = subprocess.run(
            [uv_executable, "lock", "--check", "--directory", str(root)],
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            check=False,
        )
        uv_check = "PASS" if result.returncode == 0 else "FAIL"
        if result.returncode != 0:
            details = (result.stderr or result.stdout).strip()
            errors.append(f"uv lock --check rejected uv.lock: {details}")

    checked = sorted({_relative(root, path) for path in track_subjects})
    return {
        "status": "PASS" if not errors else "FAIL",
        "checked": checked,
        "python_lock_semantics": "STRUCTURAL_PASS" if not any("uv.lock" in item for item in errors) else "FAIL",
        "uv_lock_check": uv_check,
        "dotnet_project_count": len(projects),
        "dotnet_lock_count": len(locks),
        "errors": errors,
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=ROOT)
    parser.add_argument(
        "--skip-uv",
        action="store_true",
        help="Skip external uv lock --check; structural checks still run",
    )
    args = parser.parse_args(argv)
    report = verify(args.root, check_uv=not args.skip_uv)
    print(json.dumps(report, indent=2))
    return 0 if report["status"] == "PASS" else 2


if __name__ == "__main__":
    sys.exit(main())
