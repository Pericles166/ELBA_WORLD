#!/usr/bin/env python3
from __future__ import annotations

"""Independent, standard-library-only validation of sealed pre-launch semantics."""

import argparse
import hashlib
import json
import stat
import zipfile
from pathlib import Path, PurePosixPath
from typing import Any


GENERATED_ON = "2026-08-14"
CAPABILITY_ARCHIVE = (
    "ELBA_WORLD_EUROPE_1890_CAPABILITY_PACK_DYNAMIC_CAMPAIGN_"
    "HARDENED_CANDIDATE_v1.3.1.zip"
)
CAPABILITY_MANIFEST = "EUROPE_1890_DYNAMIC_CAMPAIGN_HARDENED_CANDIDATE_MANIFEST_1.3.1.json"
CAPABILITY_SHA256 = "f0ac5c258612ae2cdbb14ef8febcd6e33649f7eb557250836ffe7aa9bdd0880d"
MANIFEST_SHA256 = "0e5770054558893585913baacc95b856d13420134197608095c1649df588ba77"
FROZEN_REALIZATION_SOURCE_CAPABILITY_SHA256 = "114b8f2037a1194f2886c769df7efde7c890e14c2770341283a2a1b2b793055d"
HWS_SHA256 = "75a1eb96b2d0f3443e969dd1689abb960b4f925bcc16d34c99e41340c3f723af"
ACCEPTANCE_SHA256 = "ecc430c3c19d86261f85e1f6210f3e38e45778e7075c8e91bd4230797da6c458"
AUTHORIZATION_SHA256 = "d977eb204de5d177f7b58ed59029813f1d05852271f5398818259789df875a82"
AUTHORITY_ADMISSION_AUTHORIZATION_SHA256 = "f08b6cbea1f34bf0d492b930587eb7ee176af016c0d9c82ff6b494cb51ce4514"
TECHNICAL_FAILURE_002_REVIEW_SHA256 = "a8de7f1434920e8cf3fae45629ce2a2d3eba7b7d6d06c95532e423a2c02ebeab"
SEED_DIGEST = "209f9ad86f254624378d1f416394f26fe702f6e4a3bd86ac03c685b80f490620"
SEED_MATERIAL = (
    "ELBA_WORLD|EUROPE1890|DAY0_ACTUAL_REALIZATION|v1|"
    f"{FROZEN_REALIZATION_SOURCE_CAPABILITY_SHA256}|{HWS_SHA256}|{ACCEPTANCE_SHA256}"
)
RNG_SCHEMA = "EUROPE1890-SEMANTIC-RNG-ADDRESS-1"
SEMANTICS = "EUROPE1890-DAY0-ACTUAL-REALIZATION-1"
DAY0_TIME = "1890-12-31T23:59:59"


def canonical_bytes(value: Any) -> bytes:
    return json.dumps(
        value,
        ensure_ascii=False,
        sort_keys=True,
        separators=(",", ":"),
        allow_nan=False,
    ).encode("utf-8")


def canonical_hash(value: Any) -> str:
    return hashlib.sha256(canonical_bytes(value)).hexdigest()


def file_hash(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def load(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8"))


def require(condition: bool, message: str) -> None:
    if not condition:
        raise ValueError(message)


def validate_capability_archive(root: Path) -> dict[str, Any]:
    archive_path = root / "baseline" / CAPABILITY_ARCHIVE
    manifest_path = root / "baseline" / CAPABILITY_MANIFEST
    require(file_hash(archive_path) == CAPABILITY_SHA256, "capability archive SHA mismatch")
    require(file_hash(manifest_path) == MANIFEST_SHA256, "capability manifest SHA mismatch")
    manifest = load(manifest_path)
    expected = {row["path"]: row for row in manifest["files"]}
    require(manifest["file_count"] == 328 == len(expected), "capability manifest coverage")
    seen: set[str] = set()
    verified = 0
    hws_seen = False
    with zipfile.ZipFile(archive_path) as bundle:
        for info in bundle.infolist():
            name = info.filename
            path = PurePosixPath(name)
            mode = info.external_attr >> 16
            require(name not in seen, f"duplicate ZIP member {name}")
            seen.add(name)
            require(not path.is_absolute() and ".." not in path.parts, f"unsafe ZIP path {name}")
            require("\\" not in name and "\x00" not in name, f"unsafe ZIP name {name}")
            require(stat.S_IFMT(mode) != stat.S_IFLNK, f"ZIP symlink {name}")
            if info.is_dir():
                continue
            require(name in expected, f"unexpected capability member {name}")
            raw = bundle.read(info)
            require(len(raw) == expected[name]["bytes"], f"member size {name}")
            digest = hashlib.sha256(raw).hexdigest()
            require(digest == expected[name]["sha256"], f"member SHA {name}")
            verified += 1
            if name == "hws/HWS_3.5.0_RELEASE.zip":
                require(digest == HWS_SHA256, "embedded HWS SHA mismatch")
                hws_seen = True
    require(seen == set(expected), "capability member path set mismatch")
    require(verified == 328 and hws_seen, "capability/HWS coverage")
    return {"members_verified": verified, "hws_sha256": HWS_SHA256}


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--root", type=Path, default=Path(__file__).resolve().parents[1])
    parser.add_argument("--no-write", action="store_true")
    args = parser.parse_args()
    root = args.root.resolve()
    checks: list[dict[str, Any]] = []

    def passed(check_id: str, evidence: Any) -> None:
        checks.append({"check_id": check_id, "status": "PASS", "evidence": evidence})

    passed("X-01", validate_capability_archive(root))
    acceptance = root / "docs/authority/EUROPE_1890_CAMPAIGN_QUALIFICATION_ACCEPTANCE_v1.3.0.json"
    authorization = root / "docs/authority/EUROPE_1890_DAY0_ACTUAL_REALIZATION_PREPARATION_AUTHORIZATION.md"
    hardening_authorization = root / "docs/authority/EUROPE_1890_TARGETED_AUTHORITY_ADMISSION_HARDENING_AUTHORIZATION.md"
    failure_review = root / "docs/authority/EUROPE_1890_ACTUAL_RUN_001_ATTEMPT_2_TECHNICAL_FAILURE_002_MAIN_GOVERNANCE_REVIEW.json"
    require(file_hash(acceptance) == ACCEPTANCE_SHA256, "acceptance SHA mismatch")
    require(file_hash(authorization) == AUTHORIZATION_SHA256, "authorization SHA mismatch")
    require(file_hash(hardening_authorization) == AUTHORITY_ADMISSION_AUTHORIZATION_SHA256, "authority-admission authorization SHA mismatch")
    require(file_hash(failure_review) == TECHNICAL_FAILURE_002_REVIEW_SHA256, "Technical Failure 002 review SHA mismatch")
    acceptance_record = load(acceptance)
    require(acceptance_record["accepted_artifact"]["archive"]["sha256"] == FROZEN_REALIZATION_SOURCE_CAPABILITY_SHA256, "historical realization source acceptance")
    passed("X-02", {
        "historical_v1_3_0_acceptance_sha256": ACCEPTANCE_SHA256,
        "day0_authorization_sha256": AUTHORIZATION_SHA256,
        "authority_admission_authorization_sha256": AUTHORITY_ADMISSION_AUTHORIZATION_SHA256,
        "technical_failure_002_review_sha256": TECHNICAL_FAILURE_002_REVIEW_SHA256,
    })

    require(hashlib.sha256(SEED_MATERIAL.encode("utf-8")).hexdigest() == SEED_DIGEST, "seed material derivation")
    seed = load(root / "realization/EUROPE1890_ACTUAL_REALIZATION_SEED.json")
    require(seed["sha256"] == SEED_DIGEST and seed["integer_hex"] == SEED_DIGEST, "seed artifact identity")
    require(int(seed["integer_decimal"]) == int(SEED_DIGEST, 16), "full seed integer")
    require(seed["truncated"] is False and seed["sample_index"] == 0, "seed truncation/index")
    passed("X-03", {"seed_sha256": SEED_DIGEST, "full_integer": True})

    precommit_path = root / "realization/DAY0_ACTUAL_REALIZATION_POLICY_PRECOMMIT.json"
    detached = (root / "realization/DAY0_ACTUAL_REALIZATION_POLICY_PRECOMMIT.sha256").read_text().split()
    require(detached[0] == file_hash(precommit_path), "precommit detached hash")
    precommit = load(precommit_path)
    require(precommit["materialization_state"] == "NOT_STARTED_AT_PRECOMMIT", "precommit chronology")
    require(precommit["authoritative_seed"]["sha256"] == SEED_DIGEST, "precommit seed")
    passed("X-04", {"precommit_sha256": detached[0]})

    trace = load(root / "realization/EUROPE1890_ACTUAL_REALIZATION_DRAW_TRACE.json")
    require(trace["address_schema"] == RNG_SCHEMA, "draw trace RNG schema")
    require(trace["trace_sha256"] == canonical_hash(trace["records"]), "draw trace hash")
    counts = {
        "GROUP_LATENT": 7,
        "PARAMETER_DRAW": 77,
        "MODEL_FORM_SELECTION": 10,
        "ACTOR_RESIDUAL_DRAW": 585,
    }
    for record_type, expected_count in counts.items():
        rows = [row for row in trace["records"] if row["record_type"] == record_type]
        require(len(rows) == expected_count, f"trace count {record_type}")
        for row in rows:
            address = row["address"]
            require(address["schema"] == RNG_SCHEMA, "address schema")
            require(address["realization_semantics_version"] == SEMANTICS, "address semantics")
            require(address["top_level_seed_sha256"] == SEED_DIGEST, "address seed")
            require(hashlib.sha256(canonical_bytes(address)).hexdigest() == row["digest_sha256"], "address digest")
            require(row["future_outcome_consulted"] is False, "future outcome flag")
    require(trace["future_runtime_draw_count"] == 0, "future runtime draws")
    passed("X-05", {"draw_records": sum(counts.values()), "future_draws": 0})

    overlay = load(root / "realization/EUROPE1890_DAY0_ACTUAL_REALIZATION_OVERLAY.json")
    require(len(overlay["parameter_draw"]) == 77, "overlay parameter coverage")
    require(len(overlay["model_forms"]) == 10, "overlay model-form coverage")
    require(overlay["actor_residual_count"] == 585 and overlay["actor_count"] == 195, "actor residual coverage")
    require(overlay["day0_actor_perception_state_sha256_before"] == overlay["day0_actor_perception_state_sha256_after"], "perception mutation")
    require(overlay["runtime_future_processes_predrawn"] is False, "future process predraw")
    passed("X-06", {"parameters": 77, "forms": 10, "actor_residuals": 585})

    state = load(root / "realization/EUROPE1890_DAY0_ACTUAL_REALIZATION.json")
    require(state["time"] == DAY0_TIME, "Day-0 state time")
    require(state["runtime"]["month_index"] == 0, "month index advanced")
    require(state["runtime"]["event_sequence"] == 0, "event sequence advanced")
    require(state["runtime"]["actual_project_tick_count"] == 0, "tick count advanced")
    require(state["runtime"]["launch_authorization"] == "NOT_GRANTED", "launch granted")
    require(state["runtime"]["canonical_freeze"] == "DISABLED", "freeze enabled")
    passed("X-07", {"time": DAY0_TIME, "ticks": 0, "events": 0})

    checkpoint_path = root / "checkpoint/EUROPE1890_PRELAUNCH_CHECKPOINT.json"
    checkpoint = load(checkpoint_path)
    unsigned_checkpoint = {key: value for key, value in checkpoint.items() if key != "checkpoint_payload_sha256"}
    require(checkpoint["checkpoint_payload_sha256"] == canonical_hash(unsigned_checkpoint), "checkpoint payload hash")
    require(checkpoint["state"] == state == checkpoint["genesis_state"], "checkpoint state equality")
    require(checkpoint["events"] == [] and checkpoint["contributions"] == [], "checkpoint runtime records")
    require(checkpoint["state_sha256"] == canonical_hash(state), "checkpoint state hash")
    require(checkpoint["master_seed"] == int(SEED_DIGEST, 16), "checkpoint full master seed")
    passed("X-08", {"checkpoint_file_sha256": file_hash(checkpoint_path), "restore_semantics": "GENESIS_IDENTICAL"})

    launch_path = root / "launch/EUROPE1890_DAY1_LAUNCH_CONFIG.json"
    launch = load(launch_path)
    require(launch["status"] == "CANDIDATE_READY_BUT_NOT_AUTHORIZED", "launch readiness boundary")
    require(launch["launch_authorization"] == "NOT_GRANTED", "launch self grant")
    require(launch["self_grant_permitted"] is False, "self-grant permitted")
    require(launch["actual_project_tick_count"] == launch["actual_project_event_count"] == 0, "launch counters")
    require(launch["required_external_authority"]["currently_present"] is False, "external authority present")
    passed("X-09", {"launch_config_sha256": file_hash(launch_path), "authorization": "NOT_GRANTED"})

    tree_path = root / "realization/EUROPE1890_REALIZATION_INPUT_HASH_TREE.json"
    tree = load(tree_path)
    require(tree["root_sha256"] == canonical_hash(tree["leaves"]), "input tree root")
    require(tree["leaves"]["launch"]["launch_configuration_sha256"] == file_hash(launch_path), "tree launch binding")
    identity = load(root / "realization/EUROPE1890_EXECUTION_IDENTITY.json")
    unsigned_identity = {key: value for key, value in identity.items() if key != "execution_identity_sha256"}
    require(identity["execution_identity_sha256"] == canonical_hash(unsigned_identity), "execution identity hash")
    require(identity["input_hash_tree_root_sha256"] == tree["root_sha256"], "identity tree binding")
    require(identity["launch_configuration_sha256"] == file_hash(launch_path), "identity launch binding")
    require(identity["hws_execution_id"] == launch["hws_execution_manifest"]["execution_id"], "HWS execution binding")
    passed("X-10", {"execution_identity_sha256": identity["execution_identity_sha256"], "input_tree_root_sha256": tree["root_sha256"]})

    attestation = load(root / "audit/EUROPE1890_NO_FUTURE_PEEK_ATTESTATION.json")
    require(attestation["actual_project_tick_count"] == 0, "attested ticks")
    require(attestation["actual_project_event_count"] == 0, "attested events")
    require(attestation["future_runtime_draw_count"] == 0, "attested future draws")
    require(attestation["official_candidate_seed_count"] == 1, "candidate seed count")
    for field in ("seed_shopping", "parameter_shopping", "model_form_shopping", "post_day0_outcome_inspection", "scheduler_invoked_on_actual_project_state"):
        require(attestation[field] is False, f"attestation {field}")
    passed("X-11", {"no_future_peek": True, "candidate_seed_count": 1})

    materializer = (root / "tools/prelaunch/materialize_actual_realization.py").read_text(encoding="utf-8")
    prohibited = ["HWS32Core(", "restore_core(", "core.run(", ".tick("]
    hits = [token for token in prohibited if token in materializer]
    require(not hits, "materializer contains scheduler path: " + ", ".join(hits))
    passed("X-12", {"materializer_scheduler_tokens": 0})

    report = {
        "schema": "EUROPE1890-PRELAUNCH-INDEPENDENT-VALIDATION-1",
        "artifact_id": "EUROPE1890-PRELAUNCH-INDEPENDENT-VALIDATION",
        "artifact_version": "1.0.2",
        "generated_on": GENERATED_ON,
        "status": "PASS_INDEPENDENT_STDLIB_VALIDATION",
        "independence": "STANDARD_LIBRARY_ONLY_NO_PROJECT_HELPER_IMPORTS",
        "check_count": len(checks),
        "pass_count": len(checks),
        "actual_project_tick_count": 0,
        "future_outcomes_inspected": False,
        "checks": checks,
    }
    if not args.no_write:
        output = root / "audit/EUROPE1890_PRELAUNCH_INDEPENDENT_VALIDATION.json"
        output.write_text(json.dumps(report, ensure_ascii=False, sort_keys=True, indent=2) + "\n", encoding="utf-8")
    print({"status": report["status"], "checks": f"{len(checks)}/{len(checks)}", "actual_project_ticks": 0})
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
