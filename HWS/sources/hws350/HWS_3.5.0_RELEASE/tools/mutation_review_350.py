from __future__ import annotations

"""Targeted semantic mutation review for HWS 3.5 procedure invariants."""

import argparse
import hashlib
import json
import os
import shutil
import subprocess
import sys
import tempfile
from dataclasses import dataclass
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]


@dataclass(frozen=True)
class Mutation:
    mutation_id: str
    relative_path: str
    original: str
    replacement: str
    test_node: str
    property: str


MUTATIONS = (
    Mutation(
        "MUT-ALL-TO-ANY",
        "hws32/agency.py",
        'threshold_passed = all(item["passed"] for item in clause_reports)',
        'threshold_passed = any(item["passed"] for item in clause_reports)',
        "tests/test_procedure_semantics_350.py::test_two_of_four_with_seventy_percent_weight_rejects",
        "No cross-axis compensation; every threshold clause must pass.",
    ),
    Mutation(
        "MUT-BOUNDARY-GE-TO-GT",
        "hws32/agency.py",
        "passed = denominator > 0 and numerator / denominator >= threshold",
        "passed = denominator > 0 and numerator / denominator > threshold",
        "tests/test_procedure_semantics_350.py::test_exact_two_thirds_boundary_uses_rational_comparison",
        "An exact threshold boundary authorizes.",
    ),
    Mutation(
        "MUT-MEMBER-CONFLICT-IGNORED",
        "hws32/agency.py",
        "if conflicts:\n        raise ValueError",
        "if False and conflicts:\n        raise ValueError",
        "tests/test_procedure_semantics_350.py::test_conflicting_duplicate_office_ballots_fail_closed",
        "Conflicting office ballots for one member fail closed.",
    ),
    Mutation(
        "MUT-CONSENT-ALL-TO-ANY",
        "hws32/agency.py",
        'return resolution, results, all(item["passed"] for item in results)',
        'return resolution, results, any(item["passed"] for item in results)',
        "tests/test_procedure_semantics_350.py::test_multiple_affected_members_one_negative_rejects",
        "Every dynamically affected member must consent.",
    ),
    Mutation(
        "MUT-DEADLINE-CLOSED-TO-OPEN-END",
        "hws32/temporal.py",
        "return parse_hws_time(start) < instant <= parse_hws_time(end)",
        "return parse_hws_time(start) < instant < parse_hws_time(end)",
        "tests/test_procedure_semantics_350.py::test_equal_timestamp_expiry_precedes_ratification",
        "A deadline equal to the crossed boundary fires before that boundary's procedures.",
    ),
    Mutation(
        "MUT-DEADLINE-WRONG-TARGET",
        "hws32/agency.py",
        'authorization_id = deadline.get("target_id")',
        'authorization_id = sorted(agency.get("temporary_authorizations", {}))[0]',
        "tests/test_procedure_semantics_350.py::test_two_temporary_authorizations_expire_their_own_targets",
        "Each expiry targets its causally bound temporary authorization.",
    ),
    Mutation(
        "MUT-ALLOW-REEXECUTION",
        "hws32/agency.py",
        'if proposal.get("status") != "authorized":',
        'if proposal.get("status") not in {"authorized", "effect_applied"}:',
        "tests/test_procedure_semantics_350.py::test_temporary_authorization_is_created_once_and_effect_applied_once",
        "An already applied temporary action cannot be executed twice.",
    ),
)


def _source_hash() -> str:
    digest = hashlib.sha256()
    for relative in ("hws32/agency.py", "hws32/temporal.py"):
        data = (ROOT / relative).read_bytes()
        digest.update(relative.encode("utf-8"))
        digest.update(b"\0")
        digest.update(data)
    return digest.hexdigest()


def _copy_tree(parent: Path) -> Path:
    target = parent / "candidate"
    shutil.copytree(
        ROOT,
        target,
        ignore=shutil.ignore_patterns(".git", "__pycache__", ".pytest_cache", "dist"),
    )
    return target


def _run(root: Path, nodes: list[str]) -> int:
    environment = dict(os.environ)
    environment["PYTHONDONTWRITEBYTECODE"] = "1"
    completed = subprocess.run(
        [sys.executable, "-m", "pytest", "-q", "--tb=no", *nodes],
        cwd=root,
        env=environment,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
        timeout=90,
        check=False,
    )
    return int(completed.returncode)


def _apply(root: Path, mutation: Mutation) -> None:
    path = root / mutation.relative_path
    content = path.read_text(encoding="utf-8")
    if content.count(mutation.original) != 1:
        raise RuntimeError(
            f"{mutation.mutation_id}: mutation anchor coverage is not exactly one"
        )
    path.write_text(content.replace(mutation.original, mutation.replacement), encoding="utf-8")


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--output",
        type=Path,
        default=ROOT / "provenance" / "MUTATION_REVIEW_3.5.0.json",
    )
    args = parser.parse_args()
    baseline_nodes = sorted({mutation.test_node for mutation in MUTATIONS})
    with tempfile.TemporaryDirectory(prefix="hws350-mutation-review-") as temp_name:
        parent = Path(temp_name)
        baseline_root = _copy_tree(parent / "baseline")
        baseline_returncode = _run(baseline_root, baseline_nodes)
        results = []
        if baseline_returncode == 0:
            for index, mutation in enumerate(MUTATIONS):
                mutant_root = _copy_tree(parent / f"mutant-{index:02d}")
                _apply(mutant_root, mutation)
                returncode = _run(mutant_root, [mutation.test_node])
                results.append(
                    {
                        "mutation_id": mutation.mutation_id,
                        "property": mutation.property,
                        "relative_path": mutation.relative_path,
                        "test_node": mutation.test_node,
                        "result": "KILLED" if returncode != 0 else "SURVIVED",
                    }
                )
    survivors = [result["mutation_id"] for result in results if result["result"] == "SURVIVED"]
    report = {
        "schema": "HWS350-TARGETED-MUTATION-REVIEW-1",
        "generated_on": "2026-08-13",
        "scope": "TARGETED_SEMANTIC_GUARDS_NOT_GENERAL_MUTATION_SCORE",
        "source_sha256": _source_hash(),
        "baseline_tests": baseline_nodes,
        "baseline_passed": baseline_returncode == 0,
        "mutation_count": len(MUTATIONS),
        "killed_count": sum(result["result"] == "KILLED" for result in results),
        "survived_count": len(survivors),
        "survivors": survivors,
        "results": results,
        "passed": baseline_returncode == 0 and not survivors and len(results) == len(MUTATIONS),
    }
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(report, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print(json.dumps({key: report[key] for key in ("passed", "mutation_count", "killed_count", "survived_count")}, indent=2))
    if not report["passed"]:
        raise SystemExit(1)


if __name__ == "__main__":
    main()

