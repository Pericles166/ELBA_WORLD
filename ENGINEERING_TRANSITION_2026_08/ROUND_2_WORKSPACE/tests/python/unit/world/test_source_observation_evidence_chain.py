from __future__ import annotations

from dataclasses import dataclass, replace
from pathlib import Path

import pytest

from elba_world_runtime.canonical_json import canonical_sha256
from elba_world_runtime.checkpoint import CheckpointManifest, CheckpointRepository
from elba_world_runtime.contracts import SchemaRegistry
from elba_world_runtime.federates.observation_generation import ObservationGenerationFederate
from elba_world_runtime.identity import TypedRef
from elba_world_runtime.observation import (
    DiagnosticObservation,
    EhsObservationReader,
    EvidenceAdmission,
    EvidenceBoundary,
    EvidenceItem,
    Observation,
    ObservationBoundary,
)
from elba_world_runtime.sources import AccessEvent, AccessPolicy, SourceArchive, SourceArtifact
from elba_world_runtime.traces import TraceLedger, WorldTrace

from .helpers import instant, ref


SCHEMA_ROOT = Path(__file__).resolve().parents[4] / "contracts" / "v3"


@dataclass(frozen=True)
class SourceChain:
    trace: WorldTrace
    ledger: TraceLedger
    archive: SourceArchive
    boundary: ObservationBoundary
    source: SourceArtifact
    source_ref: TypedRef
    observer_ref: TypedRef
    access: AccessEvent | None


def _committed_trace(tmp_path: Path, *, diagnostic: bool) -> tuple[TraceLedger, WorldTrace]:
    branch_id = "observation-boundary"
    repository = CheckpointRepository(tmp_path / "checkpoint-repository")
    component_hashes = tuple(canonical_sha256({"component": index}) for index in range(9))
    manifest = CheckpointManifest(
        "checkpoint-1891-01-01",
        "world-test",
        branch_id,
        "DIAGNOSTIC",
        ref("baseline"),
        None,
        instant(),
        "2026-08-25T00:00:00Z",
        *component_hashes,
    )
    sealed = repository.commit(
        manifest,
        expected_parent_hash=None,
        payloads={"world-state.json": b"{}"},
    )
    checkpoint_ref = TypedRef(
        "object",
        sealed.content_sha256,
        sealed.checkpoint_id,
        f"{sealed.checkpoint_id}:{sealed.content_sha256}",
    )
    emitted = canonical_sha256({"document": "committed historical record", "diagnostic": diagnostic})
    trace = WorldTrace(
        "trace-diagnostic" if diagnostic else "trace-historical",
        checkpoint_ref,
        ref("event"),
        "OMNISCIENT_DIAGNOSTIC" if diagnostic else "PUBLIC_SOURCE_ELIGIBLE",
        emitted,
        instant(),
        ("DIAGNOSTIC_SOURCE",) if diagnostic else ("HISTORICAL_SOURCE",),
        (ref("runtime-provenance"),),
    )
    ledger = TraceLedger(repository, branch_id)
    ledger.append_committed(trace)
    return ledger, trace


def source_chain(tmp_path: Path, diagnostic: bool = False, *, include_access: bool = True) -> SourceChain:
    ledger, trace = _committed_trace(tmp_path, diagnostic=diagnostic)
    archive = SourceArchive()
    policy = AccessPolicy(
        "policy-public",
        frozenset({"urn:test:observer"}),
        frozenset({"researcher"}),
        instant("1890-01-01T00:00:00"),
        redacted_selectors=("$.private_note",),
    )
    policy_ref = archive.register_policy(policy)
    source = SourceArtifact(
        "source-diagnostic" if diagnostic else "source-historical",
        ref("producer"),
        ref("representation"),
        ref("perspective"),
        instant(),
        "document",
        trace.emitted_content_sha256,
        TypedRef("blob", trace.emitted_content_sha256),
        policy_ref,
        "research readers",
        "EXTANT",
        (),
        (),
        "RUNTIME_DIAGNOSTIC" if diagnostic else "HISTORICAL_WORLD_SOURCE",
        (trace.object_ref, ref("source-provenance")),
    )
    boundary = ObservationBoundary(ledger, archive)
    if diagnostic:
        boundary.materialize_diagnostic_source(trace.trace_id, source)
    else:
        ObservationGenerationFederate(boundary).materialize(trace.trace_id, source)
    source_ref = archive.head_ref(source.source_id)
    observer_ref = ref("observer")
    access = None
    if include_access:
        access = archive.access(
            source_id=source.source_id,
            observer_ref=observer_ref,
            observer_roles=frozenset(),
            historical_access_time=instant("1891-01-02T00:00:00"),
            recorded_access_time="2026-08-25T00:01:00Z",
            mechanism="archive-reading-room",
            authorization_ref=ref("access-authorization"),
            result_sha256=canonical_sha256({"source": source.source_id, "redacted": True}),
            access_event_id="access-1",
            custody_refs=(ref("custody"),),
        )
    return SourceChain(trace, ledger, archive, boundary, source, source_ref, observer_ref, access)


def _observe(
    chain: SourceChain,
    *,
    observation_id: str = "observation-1",
    cutoff: str = "1891-02-01T00:00:00",
    world_scope: str = "1891-01-01T00:00:00",
) -> Observation:
    assert chain.access is not None
    return chain.boundary.observe(
        observation_id=observation_id,
        source_ref=chain.source_ref,
        access_event_id=chain.access.access_event_id,
        observer_ref=chain.observer_ref,
        observation_time=instant("1891-01-03T00:00:00"),
        world_valid_time_scope=instant(world_scope),
        information_cutoff=instant(cutoff),
        method_ref=ref("extraction-method"),
        extraction_output_sha256=canonical_sha256({"extract": "public passage"}),
        uncertainty_refs=(ref("extraction-uncertainty"),),
    )


def test_source_observation_admission_evidence_chain_is_canonical_and_exact(tmp_path: Path):
    chain = source_chain(tmp_path)
    observation = _observe(chain)
    assert chain.access is not None

    admission = EvidenceAdmission(
        "admission-1",
        "admission-1:rev1",
        observation.object_ref,
        chain.source_ref,
        {"question": "recorded institutional response"},
        ref("admissibility-rule"),
        "ADMIT",
        ref("evidence-reviewer"),
        (),
        ("archive redaction retained",),
        instant("1891-01-04T00:00:00"),
        ref("admission-receipt"),
        "ADMITTED",
        (observation.object_ref,),
    )
    evidence_boundary = EvidenceBoundary(chain.boundary, chain.archive)
    admission_ref = evidence_boundary.append_admission(admission)
    evidence = EvidenceItem(
        "evidence-1",
        "evidence-1:rev1",
        admission_ref,
        observation.object_ref,
        chain.source_ref,
        "$.public_passage",
        "EXTRACT_VERBATIM",
        "DIRECT",
        "HIGH",
        ("policy-redacted private note",),
        {"valid_from": "1891-01-01"},
        (ref("evidence-uncertainty"),),
        chain.access.custody_refs,
        "ACTIVE",
    )
    assert evidence_boundary.append_evidence(evidence) == evidence.object_ref

    schemas = SchemaRegistry(SCHEMA_ROOT)
    for uri, value in (
        ("https://schemas.elba.world/v3/world/world-trace.schema.json", chain.trace.to_dict()),
        ("https://schemas.elba.world/v3/world/generated-source.schema.json", chain.source.to_dict()),
        ("https://schemas.elba.world/v3/world/access-event.schema.json", chain.access.to_dict()),
        ("https://schemas.elba.world/v3/world/observation.schema.json", observation.to_dict()),
        ("https://schemas.elba.world/v3/ehs/evidence-admission.schema.json", admission.to_dict()),
        ("https://schemas.elba.world/v3/ehs/evidence-item.schema.json", evidence.to_dict()),
    ):
        schemas.validate(uri, value)

    reader = chain.boundary.ehs_reader()
    assert reader.get(observation.observation_id).source_refs == (chain.source_ref,)
    assert not hasattr(reader, "__dict__")
    assert not hasattr(reader, "world_repository")
    assert not hasattr(reader, "source_archive")


def test_uncommitted_or_diagnostic_trace_cannot_masquerade_as_historical_evidence(tmp_path: Path):
    historical = source_chain(tmp_path / "historical", include_access=False)
    with pytest.raises(KeyError):
        historical.boundary.materialize_source("trace-not-committed", historical.source)

    diagnostic = source_chain(tmp_path / "diagnostic", diagnostic=True, include_access=False)
    false_historical = replace(diagnostic.source, source_id="false-historical", source_class="HISTORICAL_WORLD_SOURCE")
    with pytest.raises(ValueError, match="diagnostic truth"):
        diagnostic.boundary.materialize_source(diagnostic.trace.trace_id, false_historical)
    diagnostic_observation = DiagnosticObservation(
        "diagnostic-observation",
        diagnostic.trace.object_ref,
        diagnostic.source_ref,
        canonical_sha256({"diagnostic": True}),
    )
    with pytest.raises(PermissionError, match="ordinary canonical observations"):
        EhsObservationReader((diagnostic_observation,))  # type: ignore[arg-type]


def test_observation_rejects_future_information(tmp_path: Path):
    chain = source_chain(tmp_path)
    with pytest.raises(ValueError, match="world-valid scope exceeds observation information cutoff"):
        _observe(
            chain,
            observation_id="future-leakage",
            cutoff="1891-02-01T00:00:00",
            world_scope="1892-01-01T00:00:00",
        )
