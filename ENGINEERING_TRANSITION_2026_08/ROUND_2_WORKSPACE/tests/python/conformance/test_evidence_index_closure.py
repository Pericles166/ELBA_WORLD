from __future__ import annotations

import inspect
import json

import generate_evidence_index as indexer
import pytest


def _bind_temp_tree(monkeypatch, tmp_path):
    root = tmp_path / "round2"
    evidence = root / "evidence"
    evidence.mkdir(parents=True)
    monkeypatch.setattr(indexer, "ROOT", root)
    monkeypatch.setattr(indexer, "EVIDENCE_ROOT", evidence)
    monkeypatch.setattr(indexer, "INDEX", evidence / "EVIDENCE_INDEX.json")
    monkeypatch.setattr(
        indexer,
        "WP19_RELEASE_MANIFEST",
        evidence / "release/ELBA_WORLD_V3_RELEASE_CANDIDATE_MANIFEST.json",
    )
    return root, evidence


def _write_json(path, value) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value, sort_keys=True) + "\n", encoding="utf-8")


def _populate_wp18_completion(root, evidence) -> None:
    for relative in indexer.WP18_REQUIRED_FIXED_PATHS - {
        "evidence/qualification-candidates/qualification-candidate-index.json"
    }:
        _write_json(root / relative, {"schema": "test", "status": "PASS"})
    candidate_records = []
    profile_records = []
    for kind, count, records in (
        ("candidate", 23, candidate_records),
        ("profile", 5, profile_records),
    ):
        for index in range(count):
            identity_field = "candidate_id" if kind == "candidate" else "profile_id"
            identity = f"urn:test:{kind}:{index:02d}"
            relative = (
                f"qualification-candidates/candidate-{index:02d}.json"
                if kind == "candidate"
                else f"qualification-candidates/profiles/profile-{index:02d}.json"
            )
            path = evidence / relative
            _write_json(path, {
                identity_field: identity,
                "kind": kind,
                "ordinal": index,
                "status": "CANDIDATE",
            })
            records.append({
                "artifact": {
                    "bytes": path.stat().st_size,
                    "path": path.relative_to(root).as_posix(),
                    "sha256": indexer.sha256_bytes(path.read_bytes()),
                },
                identity_field: identity,
                "status": "CANDIDATE",
            })
    _write_json(
        evidence / "qualification-candidates/qualification-candidate-index.json",
        {
            "candidate_only": True,
            "candidates": candidate_records,
            "primary_profiles": profile_records,
            "status": "Q0_QUALIFICATION_READY_CANDIDATE_ONLY",
        },
    )


def test_wp18_index_closes_binary_and_json_evidence_without_arbitrary_complete_flag(monkeypatch, tmp_path) -> None:
    root, evidence = _bind_temp_tree(monkeypatch, tmp_path)
    with pytest.raises(indexer.EvidenceIndexError, match="missing fixed artifacts"):
        indexer.build("WP18")
    _populate_wp18_completion(root, evidence)
    base = evidence / "conformance/base.json"
    image = evidence / "captures/view.png"
    image.parent.mkdir(parents=True)
    image.write_bytes(b"\x89PNG\r\n\x1a\nclosed-binary-evidence")
    _write_json(base, {"schema": "test", "status": "PASS", "value": {"bound": True}})
    reference = evidence / "conformance/reference.json"
    _write_json(reference, {
        "base_ref": {
            "artifact_path_hint": base.relative_to(root).as_posix(),
            "selector": "/value",
            "sha256": indexer.canonical_sha({"bound": True}),
        },
        "capture": {
            "bytes": image.stat().st_size,
            "path": image.relative_to(root).as_posix(),
            "sha256": indexer.sha256_bytes(image.read_bytes()),
        },
        "status": "PASS",
    })

    document = indexer.build("WP18")
    entries = {item["path"]: item for item in document["entries"]}
    assert document["status"] == "COMPLETE"
    assert document["completion_phase"] == "WP18"
    assert entries["evidence/captures/view.png"]["media_type"] == "image/png"
    assert entries["evidence/conformance/base.json"]["canonical_sha256"] == indexer.canonical_sha(
        {"schema": "test", "status": "PASS", "value": {"bound": True}}
    )
    assert document["terminal_layer"] == {
        "included_paths": [],
        "status": "NO_TERMINAL_RELEASE_LAYER_IN_WP18",
    }
    assert "complete" not in inspect.signature(indexer.build).parameters


def test_wp18_completion_rejects_unbound_qualification_artifact(monkeypatch, tmp_path) -> None:
    root, evidence = _bind_temp_tree(monkeypatch, tmp_path)
    _populate_wp18_completion(root, evidence)
    index_path = evidence / "qualification-candidates/qualification-candidate-index.json"
    qualification = json.loads(index_path.read_text(encoding="utf-8"))
    qualification["candidates"][0]["artifact"]["sha256"] = "z" * 64
    _write_json(index_path, qualification)
    with pytest.raises(indexer.EvidenceIndexError, match="qualification candidate_id artifact record is malformed"):
        indexer.build("WP18")


def test_wp19_terminal_layer_is_acyclic(monkeypatch, tmp_path) -> None:
    root, evidence = _bind_temp_tree(monkeypatch, tmp_path)
    _populate_wp18_completion(root, evidence)
    _write_json(evidence / "conformance/base.json", {"schema": "test", "status": "PASS"})
    indexer.build("WP18")
    release_relative = "evidence/release/ELBA_WORLD_V3_RELEASE_CANDIDATE_MANIFEST.json"
    for relative in indexer.WP19_REQUIRED_RELEASE_PATHS - {release_relative}:
        _write_json(root / relative, {"schema": "test-release", "status": "PASS"})
    preterminal_root = indexer._content_root(
        indexer.entry(path) for path in indexer.evidence_paths()
    )
    release_manifest = evidence / "release/ELBA_WORLD_V3_RELEASE_CANDIDATE_MANIFEST.json"
    _write_json(release_manifest, {
        indexer.PRETERMINAL_BINDING_FIELD: preterminal_root,
        "schema": "ELBA-V3-WP19-RELEASE-CANDIDATE-MANIFEST-TEST",
        "status": "RELEASE_BLOCKED_EXTERNAL_AUTHORITY",
    })

    wp19 = indexer.build("WP19")
    assert wp19["completion_phase"] == "WP19"
    assert wp19["preterminal_content_root_sha256"] == preterminal_root
    assert wp19["content_root_sha256"] != wp19["preterminal_content_root_sha256"]
    assert wp19["terminal_layer"]["binding_field"] == indexer.PRETERMINAL_BINDING_FIELD
    assert wp19["terminal_layer"]["included_paths"] == [
        "evidence/release/ELBA_WORLD_V3_RELEASE_CANDIDATE_MANIFEST.json"
    ]
    assert all(item["path"] != "evidence/EVIDENCE_INDEX.json" for item in wp19["entries"])
