from __future__ import annotations

import json
from pathlib import Path

import pytest

from elba_world_runtime.canonical_json import canonical_bytes, canonical_sha256
from elba_world_runtime.checkpoint import CheckpointManifest, CheckpointRepository
from elba_world_runtime.identity import HistoricalInstant, TypedRef
from elba_world_runtime.processes import CausalProcess, ProcessQueue, ScheduledTransition
from elba_world_runtime.traces import TraceLedger, WorldTrace


pytestmark = pytest.mark.long_horizon


def _ref(object_id: str, digest: str = "0" * 64) -> TypedRef:
    return TypedRef("object", digest, object_id, object_id + ":rev1")


def _checkpoint_ref(manifest: CheckpointManifest) -> TypedRef:
    return TypedRef(
        "object",
        manifest.content_sha256,
        manifest.checkpoint_id,
        f"{manifest.checkpoint_id}:{manifest.content_sha256}",
    )


def test_century_process_queue_and_committed_trace_archive_remain_continuous(tmp_path: Path):
    start = HistoricalInstant.parse("1800-01-01T00:00:00")
    transitions = tuple(
        ScheduledTransition(
            HistoricalInstant.parse(f"{year:04d}-01-01T00:00:00").normalized_ordinal,
            f"transition-{year}",
            "century-process",
            "long-process-owner",
            {"milestone_year": year},
        )
        for year in (1825, 1850, 1875, 1900)
    )
    process = CausalProcess(
        "century-process",
        "institutional-path-dependence",
        ("institution",),
        ("population",),
        ("polity",),
        start,
        {"stage": "active"},
        transitions,
    )
    queue = ProcessQueue((process,))
    repository = CheckpointRepository(tmp_path / "checkpoint-repository")
    branch_id = "century-branch"
    trace_ledger = TraceLedger(repository, branch_id)
    observed: list[str] = []
    parent: CheckpointManifest | None = None

    for year in (1825, 1850, 1875, 1900):
        at = HistoricalInstant.parse(f"{year:04d}-01-01T00:00:00")
        checkpoint_payload = queue.content()
        assert json.loads(canonical_bytes(checkpoint_payload)) == checkpoint_payload
        due = queue.due(at)
        assert due and due[0].transition_id == f"transition-{year}"
        observed.append(due[0].transition_id)

        queue_hash = canonical_sha256(checkpoint_payload)
        fixed_hashes = tuple(canonical_sha256({"year": year, "component": index}) for index in range(8))
        manifest = CheckpointManifest(
            f"checkpoint-{year}",
            "century-world",
            branch_id,
            "DIAGNOSTIC",
            _ref("baseline"),
            _checkpoint_ref(parent) if parent else None,
            at,
            f"2026-08-25T{year % 24:02d}:00:00Z",
            fixed_hashes[0],
            fixed_hashes[1],
            queue_hash,
            fixed_hashes[2],
            fixed_hashes[3],
            fixed_hashes[4],
            fixed_hashes[5],
            fixed_hashes[6],
            fixed_hashes[7],
        )
        sealed = repository.commit(
            manifest,
            expected_parent_hash=parent.content_sha256 if parent else None,
            payloads={"process-queue.json": canonical_bytes(checkpoint_payload)},
        )
        checkpoint_ref = _checkpoint_ref(sealed)
        emitted_hash = canonical_sha256({"transition_id": due[0].transition_id, "year": year})
        trace = WorldTrace(
            f"trace-{year}",
            checkpoint_ref,
            _ref(due[0].transition_id),
            "PUBLIC_SOURCE_ELIGIBLE",
            emitted_hash,
            at,
            ("HISTORICAL_SOURCE",),
            (_ref("provenance"),),
        )
        trace_ledger.append_committed(trace)
        queue = ProcessQueue((queue.processes[0].acknowledge({due[0].transition_id}),))
        parent = sealed

    assert observed == ["transition-1825", "transition-1850", "transition-1875", "transition-1900"]
    assert queue.due(HistoricalInstant.parse("1901-01-01T00:00:00")) == ()
    assert [trace_ledger.get(f"trace-{year}").checkpoint_ref.object_id for year in (1825, 1850, 1875, 1900)] == [
        "checkpoint-1825",
        "checkpoint-1850",
        "checkpoint-1875",
        "checkpoint-1900",
    ]
